"""Transcrição PT no próprio ambiente. Os binários nunca recebem fotos nem acesso a APIs."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import wave

import numpy as np

OFFLINE = Path(__file__).resolve().parents[1] / "offline"
VARIANTE = "small" if (OFFLINE / "ggml-small-q5_1.bin").is_file() else "base"
MODELO = OFFLINE / f"ggml-{VARIANTE}-q5_1.bin"
CLI = OFFLINE / "whisper-cli"
PESO_SHA = ("ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb"
            if VARIANTE == "small" else
            "422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898")
CLI_SHA = "0786d51f739390efe6845aee06f68c0ef9add3114d477d138cf93ea9741252f0"
NOME = f"Whisper {VARIANTE.title()} multilíngue (whisper.cpp, local)"
SR = 16000
VERSAO = "13.1.0"


class FalhaVoz(RuntimeError):
    """Ambiente incompatível, pacote incompleto ou erro de reconhecimento."""


def verificar(arquivo, esperado):
    if not arquivo.is_file():
        raise FalhaVoz(f"Falta offline/{arquivo.name}. Extraia o ZIP completo da versão {VERSAO}.")
    h = hashlib.sha256()
    with arquivo.open("rb") as f:
        for bloco in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloco)
    if h.hexdigest() != esperado:
        raise FalhaVoz(f"Integridade de {arquivo.name} inválida. Extraia uma cópia íntegra do ZIP.")


def executavel(tmp):
    if sys.platform != "linux" or platform.machine().lower() not in ("x86_64", "amd64"):
        raise FalhaVoz("O motor do ZIP precisa de uma sessão Linux x86-64 compatível.")
    destino = Path(tmp) / "whisper-cli"
    if not CLI.is_file():
        raise FalhaVoz("Motor de voz ausente. Extraia o ZIP inteiro, incluindo offline.")
    shutil.copyfile(CLI, destino)
    verificar(destino, CLI_SHA)
    verificar(MODELO, PESO_SHA)
    destino.chmod(0o700)
    return destino


def inferir(tmp, cli, mono, prompt):
    wav = Path(tmp) / "parte.wav"
    with wave.open(str(wav), "wb") as f:
        f.setparams((1, 2, SR, 0, "NONE", "NONE"))
        f.writeframes(mono.tobytes())
    prefixo = Path(tmp) / "saida"
    saida = prefixo.with_suffix(".json")
    saida.unlink(missing_ok=True)
    threads = min(4, len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 2)
    cmd = [str(cli), "-m", str(MODELO), "-l", "pt", "-t", str(threads),
           "-ojf", "-of", str(prefixo), "-f", str(wav), "-nfa", "-dtw", VARIANTE, "-bs", "5", "-nf"]
    if prompt:
        cmd.extend(["--prompt", prompt[:650]])
    try:
        p = subprocess.run(cmd, cwd=tmp, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=180)
    except PermissionError as exc:
        raise FalhaVoz("A sessão não permite executar o motor local de voz.") from exc
    except subprocess.TimeoutExpired as exc:
        raise FalhaVoz("O motor excedeu o tempo desta sessão. As partes anteriores estão salvas.") from exc
    if p.returncode or not saida.is_file():
        motivo = {-4: "CPU sem as instruções necessárias", -9: "processo interrompido, confira a memória"}
        raise FalhaVoz("O motor de voz falhou (%s)." % motivo.get(p.returncode, p.returncode))
    try:
        dados = json.loads(saida.read_bytes())
        if not isinstance(dados["transcription"], list):
            raise ValueError()
    except (ValueError, KeyError, TypeError) as exc:
        raise FalhaVoz("O motor retornou uma transcrição incompleta.") from exc
    return dados["transcription"]


def diagnostico():
    # Exercita o mesmo modelo e código de inferência usados na fala, sem acessar um caso.
    with tempfile.TemporaryDirectory(prefix="cn-voz-") as tmp:
        inferir(tmp, executavel(tmp), np.zeros(SR, np.int16), "")
    return NOME


def dividir(pcm, pedacos):
    """Janelas no relógio do áudio, com preferência pelas pausas entre tomadas."""
    flutuante = pcm.astype(np.float32) / 32768
    if len(pcm) < SR // 10:
        return []
    originais = pedacos(flutuante) or [(0, len(pcm))]
    partes = []
    for inicio, fim in originais:
        while fim - inicio > 28 * SR:
            # Mínimo local de energia de 400 ms, sem cortar exatamente na janela do motor.
            a, b = inicio + 14 * SR, inicio + 27 * SR
            energia = np.mean(flutuante[a:b].reshape(-1, 160) ** 2, axis=1)
            centro = int(np.argmin(np.convolve(energia, np.ones(40), "valid"))) + 20
            limite = a + centro * 160
            partes.append((inicio, limite))
            inicio = limite
        if fim > inicio:
            partes.append((inicio, fim))
    return partes


def alinhadas(segmentos, origem, duracao):
    """No whisper.cpp desta versão, a transição DTW marca o fim do token em centésimos.
    A pontuação pode ocupar toda uma pausa. Ela desloca o próximo início, sem esticar a palavra anterior.
    """
    palavras = []
    limite = 0.0
    for seg in segmentos:
        inicio = True
        for tok in seg.get("tokens", []):
            t = tok["text"]
            if tok["id"] >= 50257 or not t:
                continue
            if tok.get("t_dtw", -1) < 0:
                raise FalhaVoz("O reconhecimento não retornou alinhamento DTW.")
            fim = max(limite, min(duracao, tok["t_dtw"] / 100))
            if not any(c.isalnum() for c in t):
                if palavras:
                    palavras[-1]["w"] += t.strip()
            elif inicio or not palavras or t[0].isspace():
                palavras.append(dict(w=t.strip(), s=round(origem + limite, 3),
                                     e=round(origem + fim, 3), p=round(tok["p"], 3)))
                inicio = False
            else:
                w = palavras[-1]
                w["w"] += t
                w["e"] = round(origem + fim, 3)
                w["p"] = min(w["p"], round(tok["p"], 3))
            limite = fim
    # Se o modelo não separou dois termos, conserve o intervalo ouvido e sinalize para revisão.
    # Não distribua o texto uniformemente ou crie horários fictícios.
    saida = []
    pendentes = []
    for w in palavras:
        if w["e"] <= w["s"]:
            if saida:
                saida[-1]["w"] += " " + w["w"]
                saida[-1]["p"] = 0.0
            else:
                pendentes.append(w["w"])
            continue
        if pendentes:
            w["w"] = " ".join(pendentes + [w["w"]])
            w["p"] = 0.0
            pendentes.clear()
        saida.append(w)
    return saida


PROMPT = "Harmonização facial, queixo, lábios, malar, mandíbula, contorno facial, preenchimento, perfil, bigode chinês, olheira, marionete, maçã do rosto, nariz, Botox, papada, têmpora, sulco."


def transcrever(wav, termos, pedacos, refazer=False):
    inicio = time.monotonic()
    tempo = float(os.environ.get("CN_TEMPO") or 0)
    with wave.open(str(wav)) as f:
        if (f.getframerate(), f.getsampwidth(), f.getnchannels()) != (SR, 2, 1):
            raise FalhaVoz("A narração precisa ser preparada em PCM mono a 16 kHz.")
        pcm = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16)
    prompt = PROMPT + (" " + termos if termos else "")
    partes = dividir(pcm, pedacos)
    if not partes:
        return [], NOME
    print(f"Transcrevendo com {NOME}. {len(partes)} parte(s).", flush=True)
    # A retomada é restrita ao áudio, parâmetros e versão atuais. Apaga-se ao concluir.
    h = hashlib.sha256(pcm)
    h.update(repr((partes, prompt, PESO_SHA, CLI_SHA, VERSAO)).encode())
    chave = h.hexdigest()
    progresso = Path(wav).with_suffix(".voz.json")
    palavras, feitas = [], 0
    if progresso.is_file():
        try:
            dados = json.loads(progresso.read_bytes())
            if (dados["chave"] == chave and 0 < dados["feitas"] < len(partes)
                    and isinstance(dados["palavras"], list)):
                palavras, feitas = dados["palavras"], dados["feitas"]
                print(f"Retomando na parte {feitas + 1}.", flush=True)
        except (ValueError, TypeError, KeyError):
            pass
    with tempfile.TemporaryDirectory(prefix="cn-voz-") as tmp:
        cli = executavel(tmp)
        for i in range(feitas, len(partes)):
            t = time.monotonic()
            a, b = partes[i]
            bloco = pcm[a:b]
            if np.max(np.abs(bloco.astype(np.int32))) > 8:
                segs = inferir(tmp, cli, bloco, prompt)
                palavras.extend(alinhadas(segs, a / SR, (b - a) / SR))
            if i + 1 < len(partes):
                from comum import gravar_json
                gravar_json(progresso, dict(chave=chave, feitas=i+1, palavras=palavras))
                agora = time.monotonic()
                if tempo > 0 and agora - inicio + (agora - t) * 1.2 >= tempo:
                    print(f"CONTINUA. Voz {i + 1}/{len(partes)}. Repita o mesmo comando.", flush=True)
                    raise SystemExit(0)
    progresso.unlink(missing_ok=True)
    return palavras, NOME
