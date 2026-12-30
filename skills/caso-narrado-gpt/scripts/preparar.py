"""Etapa preparar: transcreve a narração com o tempo de cada palavra, prepara as mídias e acha o rosto de perfil.

  preparar.py <pasta> [--refazer]

A pasta:  narracao.m4a|mp3|wav (ou um vídeo com a voz)  +  midia/ (fotos e vídeos)  [+ logo.png, termos.txt]
Saídas em <pasta>/_cn/: palavras.json, frases.txt (o que o ChatGPT lê para montar o mapa), clips/<nome>.mp4
(vídeos em 1080x1920, 30 fps), parados/<vídeo>_parado.jpg (o quadro mais parado de 3/4 de cada vídeo, que serve de
foto para a fase 2), pontos.json e pontos_<foto>.png (os pontos do rosto de cada foto, para conferir).
"""
import json
import os
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import cv2
from comum import salvar_imagem

from comum import (CASA, CASA_VF, EXT_AUDIO, EXT_FOTO, EXT_VIDEO, FPS, H, TERMOS_ROSTO, W, ffmpeg, ffprobe,
                   gravar_json, info_video, ler_imagem, ler_json, rodar, tc, trabalho, utf8)

PAUSA_FRASE = 0.6


def achar_narracao(pasta):
    pasta = Path(pasta)
    falas = [p for p in sorted(pasta.iterdir()) if p.is_file() and p.stem.lower().startswith(("narra", "fala"))
             and p.suffix.lower() in EXT_AUDIO | EXT_VIDEO]
    if len(falas) > 1:  # a pessoa gravou em partes (fala1.mov, fala2.mov...): entram todas, na ordem do nome
        return juntar_falas(pasta, falas)
    if falas:
        return falas[0]
    audios = [p for p in sorted(pasta.iterdir()) if p.is_file() and p.suffix.lower() in EXT_AUDIO]
    if len(audios) == 1:
        return audios[0]
    videos = [p for p in sorted(pasta.iterdir()) if p.is_file() and p.suffix.lower() in EXT_VIDEO and not p.stem.startswith("caso-narrado_v")]
    if len(videos) == 1 and not (pasta / "midia").exists():
        return videos[0]
    sys.exit("Não achei a narração. Ponha na pasta um arquivo chamado narracao (áudio .m4a/.mp3/.wav, ou um vídeo com a voz).")


def folha_midias(trab, pasta, midias, fichas):
    """_cn/midias.jpg: cada foto e 3 quadros de cada vídeo (começo, meio, fim), com o nome. É por ela que o ChatGPT vê o
    que há em cada arquivo (a paciente? a profissional? a consulta? o procedimento?) para usar tudo no lugar certo."""
    import numpy as np
    larg, alt, cel = 216, 384, []

    def rotulo(im, txt):
        cv2.rectangle(im, (0, alt - 22), (larg, alt), (0, 0, 0), -1)
        cv2.putText(im, txt[:30], (4, alt - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
        return im

    def caber(bgr):
        s = min(larg / bgr.shape[1], alt / bgr.shape[0])
        im = cv2.resize(bgr, (max(1, int(bgr.shape[1] * s)), max(1, int(bgr.shape[0] * s))), interpolation=cv2.INTER_AREA)
        fundo = np.zeros((alt, larg, 3), np.uint8)
        y, x = (alt - im.shape[0]) // 2, (larg - im.shape[1]) // 2
        fundo[y:y + im.shape[0], x:x + im.shape[1]] = im
        return fundo
    for p in midias:
        f = fichas.get(p.name) or {}
        if f.get("tipo") == "video":
            cap = cv2.VideoCapture(str(trab / f["clip"]))
            n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            for u in (0.1, 0.5, 0.9):
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * u))
                ok, q = cap.read()
                if ok:
                    cel.append(rotulo(caber(q), "%s %.0fs" % (p.name, f.get("duracao", 0) * u)))
            cap.release()
        else:
            cel.append(rotulo(caber(ler_imagem(p)), p.name))
    if not cel:
        return
    col = 6
    while len(cel) % col:
        cel.append(np.zeros_like(cel[0]))
    salvar_imagem(str(trab / "midias.jpg"), np.vstack([np.hstack(cel[i:i + col]) for i in range(0, len(cel), col)]),
                [cv2.IMWRITE_JPEG_QUALITY, 85])


def juntar_falas(pasta, falas):
    """Várias gravações da narração viram uma só, na ordem do nome, em _cn/ (vídeo se todas forem vídeo; senão, só o
    som). Refeita só quando alguma muda."""
    trab = trabalho(pasta)
    video = all(p.suffix.lower() in EXT_VIDEO for p in falas)
    dest = trab / ("fala_junta.mp4" if video else "narracao_junta.m4a")
    chave = [[p.name, p.stat().st_size, int(p.stat().st_mtime)] for p in falas]
    marca = trab / "falas_juntas.json"
    if dest.exists() and ler_json(marca, None) == chave:
        return dest
    print("Juntando as %d gravações da narração, na ordem do nome: %s" % (len(falas), ", ".join(p.name for p in falas)),
          flush=True)
    cmd, partes = [ffmpeg(), "-v", "error", "-y"], []
    for i, p in enumerate(falas):
        cmd += ["-i", str(p)]
        if video:
            cor = ""
            if hdr(p) and tem_filtro("zscale") and tem_filtro("tonemap"):
                cor = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,"
                       "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,")
            partes.append("[%d:v]%sscale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,setsar=1,fps=%d,"
                          "format=yuv420p[v%d];" % (i, cor, W, H, W, H, FPS, i))
        partes.append("[%d:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a%d];" % (i, i))
    junta = "".join(("[v%d][a%d]" % (i, i)) if video else ("[a%d]" % i) for i in range(len(falas)))
    filtro = "".join(partes) + junta + "concat=n=%d:v=%d:a=1%s" % (len(falas), 1 if video else 0, "[v][a]" if video else "[a]")
    cmd += ["-filter_complex", filtro]
    if video:
        cmd += ["-map", "[v]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16"]
    cmd += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(dest)]
    rodar(cmd)
    gravar_json(marca, chave)
    return dest


def achar_midias(pasta):
    pasta = Path(pasta)
    base = pasta / "midia" if (pasta / "midia").is_dir() else pasta
    return sorted(p for p in base.iterdir() if p.is_file() and p.suffix.lower() in EXT_FOTO | EXT_VIDEO
                  and not p.stem.lower().startswith(("narra", "fala", "logo", "caso-narrado_v")))


def hdr(caminho):
    if not ffprobe():
        try:
            from comum import sondar
            v = next((x for x in sondar(caminho)["streams"] if x["codec_type"] == "video"), {})
            return v.get("color_transfer") in ("arib-std-b67", "smpte2084")
        except Exception:
            return False
    try:
        s = json.loads(subprocess.run([ffprobe(), "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_transfer",
                                       "-of", "json", str(caminho)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout or b"{}")
        return (s.get("streams") or [{}])[0].get("color_transfer") in ("arib-std-b67", "smpte2084")
    except Exception:
        return False


def tem_filtro(nome):
    r = subprocess.run([ffmpeg(), "-hide_banner", "-filters"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return (" %s " % nome).encode() in r.stdout


def padronizar_clip(origem, destino):
    """Cobre 1080x1920 a 30 fps constantes, sem áudio (a voz é só a narração); HDR do celular vira cor normal."""
    cor = ""
    if hdr(origem) and tem_filtro("zscale") and tem_filtro("tonemap"):
        cor = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,"
               "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,")
    filtro = f"{cor}scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={FPS}"
    rodar([ffmpeg(), "-v", "error", "-y", "-i", str(origem), "-an", "-vf", filtro, "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(destino)])


def memoria_gb():
    try:
        if os.name == "nt":
            import ctypes

            class Estado(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + \
                           [(n, ctypes.c_ulonglong) for n in ("total", "livre", "tp", "lp", "tv", "lv", "le")]
            e = Estado()
            e.dwLength = ctypes.sizeof(Estado)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(e))
            return e.total / 2 ** 30
        if sys.platform == "darwin":
            return int(subprocess.run(["sysctl", "-n", "hw.memsize"], stdout=subprocess.PIPE).stdout) / 2 ** 30
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30
    except Exception:
        return 8.0


def hf_home():
    return Path(os.environ.get("HF_HOME") or (CASA_VF / "modelos" if (CASA_VF / "modelos").exists() else CASA / "modelos"))


def pasta_do_modelo(modelo):
    """14/12: no servidor o preparo baixa o modelo em partes que retomam, numa pasta própria (baixar.py)."""
    for p in (CASA/"modelos"/modelo, CASA/"modelos"/("faster-whisper-"+modelo)):
        if all((p/arq).is_file() for arq in ("model.bin","config.json","tokenizer.json")):
            return str(p)
    return modelo


def baixado(modelo):
    if pasta_do_modelo(modelo) != modelo:
        return True
    return any(all((p / arq).is_file() for arq in ("model.bin", "config.json","tokenizer.json"))
               for p in (hf_home()/"hub").glob("models--*--faster-whisper-%s/snapshots/*" % modelo))


def escolher_modelo():
    """large-v3-turbo (~1,6 GB, acerta mais) se o computador aguenta; senão small (~0,5 GB)."""
    if baixado("large-v3-turbo"):
        return "large-v3-turbo"
    if baixado("small") or os.environ.get("CN_LEVE"):   # servidor do ChatGPT: o menor baixa e transcreve bem mais rápido
        return "small"
    return "large-v3-turbo" if memoria_gb() >= 7.5 and (os.cpu_count() or 2) >= 4 else "small"


def motor_local():
    # Só tenta modelos já presentes. Falta de cache ou biblioteca não gera pedidos de rede.
    import importlib.util
    modelo = escolher_modelo()
    if not baixado(modelo) or importlib.util.find_spec("faster_whisper") is None:
        return None
    from faster_whisper import WhisperModel
    pasta = pasta_do_modelo(modelo)
    if pasta == modelo:
        candidatos = (hf_home() / "hub").glob("models--*--faster-whisper-%s/snapshots/*" % modelo)
        pasta = next(str(p) for p in candidatos if all((p / a).is_file()
                     for a in ("model.bin", "config.json", "tokenizer.json")))
    return modelo, WhisperModel(pasta, device="cpu", compute_type="int8", local_files_only=True)


def operar_voz(wav=None, termos="", refazer=False):
    import voz
    try:
        local = motor_local()
        if local:
            modelo, m = local
            if wav is None:
                import numpy as np
                segs, _ = m.transcribe(np.zeros(16000, dtype=np.float32), language="pt",
                                       word_timestamps=True, vad_filter=True)
                list(segs)
                return "Whisper " + modelo + " (faster-whisper local)"
            resultado = transcrever_local(wav, termos, modelo, m)
            if resultado[0]:
                return resultado
    except (ImportError, OSError, RuntimeError, ValueError, TypeError, StopIteration, KeyError) as exc:
        print("Não foi possível usar o modelo em cache (%s). Testando o do ZIP." % type(exc).__name__, flush=True)
    try:
        if wav is None:
            return voz.diagnostico()
        return voz.transcrever(wav, termos, pedacos_de_voz, refazer)
    except (OSError, voz.FalhaVoz) as exc:
        sys.exit("Transcrição indisponível nesta sessão. %s Não invente tempos." % exc)


def transcrever(wav, termos="", refazer=False):
    return operar_voz(wav, termos, refazer)


def transcrever_local(wav, termos, modelo, m):
    import numpy as np
    with wave.open(str(wav)) as f:
        audio = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
    print("Transcrevendo com %s..." % modelo, flush=True)
    prompt = "Narração de um caso de harmonização facial. " + TERMOS_ROSTO + (", " + termos if termos else "") + "."
    pedacos = pedacos_de_voz(audio)
    if pedacos is None:  # narração limpa: de uma vez, como sempre
        segs, _ = m.transcribe(audio, language="pt", word_timestamps=True, vad_filter=True,
                               condition_on_previous_text=False, initial_prompt=prompt)
        out = []
        for s in segs:
            for w in s.words or []:
                t = w.word.strip()
                if t:
                    out.append({"w": t, "s": round(w.start, 3), "e": round(w.end, 3), "p": round(w.probability, 3)})
        return out, "faster-whisper %s (cpu, int8)" % modelo
    # gravação bruta (silêncios longos entre tomadas): de uma vez, o filtro de silêncio do transcritor desloca as
    # palavras perto de um silêncio longo (medido: uma tomada inteira 10-15 s fora do lugar); por pedaço não
    out, ant = [], ""
    for i0, i1 in pedacos:
        segs, _ = m.transcribe(audio[i0:i1], language="pt", word_timestamps=True, vad_filter=False,
                               condition_on_previous_text=False, initial_prompt=(prompt + " " + ant)[-400:])
        txt = []
        for s in segs:
            if s.no_speech_prob > 0.6 and s.avg_logprob < -1.0:  # "fala" inventada no silêncio
                continue
            for w in s.words or []:
                t = w.word.strip()
                if t:
                    out.append({"w": t, "s": round(i0 / 16000 + w.start, 3), "e": round(i0 / 16000 + w.end, 3),
                                "p": round(w.probability, 3)})
                    txt.append(t)
        ant = " ".join(txt)
    return out, "faster-whisper %s (cpu, int8, por pedaços: %d)" % (modelo, len(pedacos))


def pedacos_de_voz(audio, sr=16000, maximo=28.0):
    """Gravação bruta (mais de 75 s, com 3+ silêncios de 1 s entre tomadas): um pedaço por trecho de fala, separado
    nos silêncios de 0,6 s; pedaço curto (< 1,2 s) junta ao vizinho se o silêncio entre eles é menor que 1,5 s. Narração
    limpa: None. Medido no bruto de teste (4 min 18 s): assim, 29 pedaços e as tomadas no lugar; em blocos de 28 s o
    transcritor repetiu frases e engoliu uma tomada inteira."""
    import numpy as np
    passo = sr // 100
    n = len(audio) // passo
    db = 20 * np.log10(np.sqrt((audio[:n * passo].reshape(n, passo) ** 2).mean(1)) + 1e-9)
    fala, piso = np.percentile(db, 75), np.percentile(db, 8)
    voz = db > piso + 0.35 * (fala - piso)
    idx = np.flatnonzero(voz)
    if len(idx) < 2 or n * 0.01 < 75:
        return None
    if sum(1 for a, b in zip(idx, idx[1:]) if (b - a) * 0.01 >= 1.0) < 3:
        return None
    ilhas, k = [], 0
    while k < n:
        if voz[k]:
            j = k
            while j < n and (voz[j] or (j + 60 < n and voz[j:j + 60].any())):
                j += 1
            ilhas.append([k, j])
            k = j
        else:
            k += 1
    juntas = []
    for a, b in ilhas:
        if juntas and (b - a < 120 or juntas[-1][1] - juntas[-1][0] < 120) and a - juntas[-1][1] < 150:
            juntas[-1][1] = b
        else:
            juntas.append([a, b])
    lim = int(maximo * 100)
    blocos = []
    for a, b in juntas:  # fala sem silêncio de 0,6 s por mais de 28 s: parte em pedaços iguais
        partes = max(1, -(-(b - a) // lim))
        blocos += [(a + (b - a) * p // partes, a + (b - a) * (p + 1) // partes) for p in range(partes)]
    folga = int(0.15 * sr)
    return [(max(0, a * passo - folga), min(len(audio), b * passo + folga)) for a, b in blocos]


def refinar_inicios(palavras, wav):
    """O Whisper às vezes põe o começo de uma palavra dentro da pausa que vem antes dela (medido: "percebi" 0,44 s cedo).
    Se o começo marcado está em silêncio, ele vai para onde a voz de fato começa. Corte, traço e legenda dependem disso."""
    import numpy as np
    with wave.open(str(wav)) as f:
        x = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
    sr, passo = 16000, 160  # 10 ms
    n = len(x) // passo
    rms = np.sqrt((x[:n * passo].reshape(n, passo) ** 2).mean(1))
    limiar = max(float(np.percentile(rms, 10)) * 3.0, 0.004)
    mexidos = 0
    for w in palavras:
        a, b = int(w["s"] * 100), min(int(w["e"] * 100), n - 3)
        for k in range(a, b):
            if rms[k] > limiar and rms[k + 1] > limiar and rms[k + 2] > limiar:
                if k - a >= 6:  # os primeiros 60 ms são silêncio: o começo real é mais adiante
                    w["s"] = round(max(k / 100 - 0.03, w["s"]), 3)
                    mexidos += 1
                break
    return mexidos


def baixar_modelo():
    from faster_whisper import WhisperModel
    modelo = escolher_modelo()
    if not baixado(modelo):
        print("Baixando o modelo de fala %s..." % modelo, flush=True)
    WhisperModel(pasta_do_modelo(modelo), device="cpu", compute_type="int8")
    print("Modelo de fala pronto: %s" % modelo)


def frases(palavras, pausa=PAUSA_FRASE, maximo=18):
    out, atual = [], []
    for k, w in enumerate(palavras):
        if atual and (w["s"] - palavras[atual[-1]]["e"] > pausa or len(atual) >= maximo):
            out.append(atual)
            atual = []
        atual.append(k)
        if w["w"].endswith((".", "?", "!", "...")):
            out.append(atual)
            atual = []
    if atual:
        out.append(atual)
    return out


def repetidas(palavras, grupos, olhar=25, minimo=0.6):
    """Frase dita de novo mais adiante (outra tomada): {k: k2}. Na edição do modelo ficou sempre a ÚLTIMA versão
    completa de cada frase; as anteriores eram ensaio."""
    import difflib
    import re

    def norm(g):
        return [re.sub(r"[^\wà-úç]", "", palavras[i]["w"].lower()) for i in g]
    out = {}
    for k, g in enumerate(grupos):
        a = norm(g)
        if len(a) < 3:
            continue
        for k2 in range(k + 1, min(len(grupos), k + 1 + olhar)):
            b = norm(grupos[k2])
            if len(b) < 3:
                continue
            igual = sum(m.size for m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
            if igual / min(len(a), len(b)) >= minimo and igual >= 3:
                out[k] = k2
                break
    return out


def _som(txt):
    """O texto como soa: sem acento, sem espaço, ç/ss/z = s, ch = x (para comparar "amassando o" com "a maçã do")."""
    import re
    import unicodedata
    t = unicodedata.normalize("NFD", txt.lower().replace("ç", "s"))
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = re.sub(r"[^a-z]", "", t)
    for a, b in (("ss", "s"), ("ch", "x"), ("lh", "li"), ("nh", "ni"), ("z", "s"), ("qu", "k"), ("c", "k")):
        t = t.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", t)


def soa_parecido(palavras, g, minimo=0.8):
    """Trechos de 1 a 3 palavras da frase que soam quase como um termo do rosto sem ser ele (13/12: "trabalhamos a
    maçã do rosto" saiu "amassando o rosto" com 96% de certeza e passou sem aviso). [(trecho, termo)]."""
    import difflib
    from comum import SOAM_PARECIDO
    termos = [(t, _som(t)) for t in SOAM_PARECIDO]
    exatos = {_som(t) for t in SOAM_PARECIDO if " " not in t}   # "rosto" e "do" sozinhos não são termos
    achados, usados = [], set()
    for n in (3, 2, 1):
        for a in range(len(g) - n + 1):
            idx = g[a:a + n]
            if usados & set(idx):
                continue
            trecho = " ".join(palavras[i]["w"] for i in idx)
            s = _som(trecho)
            if len(s) < 4 or any(_som(palavras[i]["w"]) in exatos for i in idx) or any(st in s for t, st in termos if " " in t):
                continue   # o trecho já tem o termo certo dentro ("o bigode chinês")
            for termo, st in termos:
                if not 0.75 <= len(s) / len(st) <= 1.34:
                    continue
                if s == st:
                    break
                # uma palavra só precisa soar mais parecido ("deixo" e "queixo" são palavras diferentes)
                if difflib.SequenceMatcher(None, s, st).ratio() >= (minimo if n > 1 else 0.85):
                    achados.append((trecho, termo))
                    usados |= set(idx)
                    break
    return achados


def ouvir_trecho(pasta, de, ate):
    """Transcreve de novo só o trecho [de, ate] (segundos do frases.txt), sozinho: sem o resto da fala em volta, o
    transcritor acerta palavras que errou na narração inteira (13/12: "amassando o" -> "a maçã do")."""
    import tempfile
    trab = trabalho(pasta)
    dados = ler_json(trab / "palavras.json", {})
    nome = dados.get("narracao")
    if not nome:
        sys.exit("Rode a preparação antes.")
    narr = (pasta / nome) if (pasta / nome).exists() else Path(nome)
    if not narr.exists():
        narr = achar_narracao(pasta)
    de, ate = max(0.0, de - 0.3), ate + 0.3
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "trecho.wav"
        rodar([ffmpeg(), "-v", "error", "-y", "-ss", "%.3f" % de, "-t", "%.3f" % (ate - de), "-i", str(narr),
               "-vn", "-ac", "1", "-ar", "16000", str(wav)])
        termos = ""
        if (pasta / "termos.txt").exists():
            termos = ", ".join(l.strip() for l in (pasta / "termos.txt").read_text(encoding="utf-8").splitlines() if l.strip())
        palavras, _ = transcrever(wav, termos)
    from fidelidade import registrar_escuta
    registrar_escuta(trab, dados, de, palavras)
    print("Trecho %.2f–%.2f s, ouvido sozinho:" % (de, ate))
    print("  " + " ".join(w["w"] for w in palavras))
    print("  " + " ".join("%s@%.2f" % (w["w"], de + w["s"]) for w in palavras))
    print('Se for diferente do frases.txt, corrija a legenda com "corrige" no mapa (o texto pode ter mais de uma palavra).')


def nomear(pasta, pares):
    """Fotos e vídeos com o nome do celular (IMG_4402.jpg, VID_2026...mp4): o ChatGPT olha e diz o que cada um é
    (antes_frente, depois_perfil, fala...). Copia com o nome novo: fotos e clipes para midia/, a fala para a pasta.
    Os originais ficam onde estão. A skill depende do nome para saber o perfil (perfil/lado/lateral) e o depois."""
    midia = pasta / "midia"
    midia.mkdir(exist_ok=True)
    feitos = []
    for par in pares:
        if "=" not in par:
            sys.exit("Use ARQUIVO=nome (ex.: IMG_4402.jpg=antes_frente).")
        orig, novo = par.split("=", 1)
        src = pasta / orig if (pasta / orig).exists() else midia / orig
        if not src.exists():
            sys.exit("Não achei %s na pasta." % orig)
        novo = Path(novo).stem
        destino = (pasta if novo.lower().startswith(("fala", "narra")) else midia) / (novo + src.suffix.lower())
        if src.resolve() != destino.resolve():
            shutil.copy2(src, destino)
        feitos.append("%s -> %s" % (src.name, destino.relative_to(pasta)))
    print("\n".join(feitos))
    soltas = [p.name for p in sorted(pasta.iterdir()) if p.is_file() and p.suffix.lower() in EXT_FOTO | EXT_VIDEO
              and not p.stem.lower().startswith(("narra", "fala", "logo", "caso-narrado_v"))
              and not any(p.name == f.split(" -> ")[0] for f in feitos)]
    if soltas:
        print("Ainda sem nome (ficam de fora do vídeo): %s" % ", ".join(soltas))
    print("Agora rode a preparação de novo.")


def grade(pasta, foto):
    """_cn/grade_<foto>.jpg: a foto com linhas a cada 100 px e os números, para o ChatGPT ler onde recortar e onde
    estão as setas e os pontinhos de um print do Instagram."""
    trab = trabalho(pasta)
    p = pasta / foto if (pasta / foto).exists() else pasta / "midia" / foto
    im = ler_imagem(p)
    h, w = im.shape[:2]
    for x in range(0, w, 100):
        cv2.line(im, (x, 0), (x, h), (0, 255, 255), 1)
        cv2.putText(im, str(x), (x + 3, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
    for y in range(0, h, 100):
        cv2.line(im, (0, y), (w, y), (0, 255, 255), 1)
        cv2.putText(im, str(y), (3, y - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
    destino = trab / ("grade_" + Path(foto).stem + ".jpg")
    salvar_imagem(str(destino), im, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print("Foto %dx%d px. Grade: %s" % (w, h, destino))


def limpar(pasta, foto, recorte=None, apagar=()):
    """Print do Instagram (ou foto com moldura): recorta a foto de verdade (`recorte` = x0,y0,x1,y1 em px) e apaga
    as setas e os pontinhos do carrossel (`apagar` = caixas x0,y0,x1,y1, preenchidas com o que há em volta).
    Trabalha na cópia em midia/ (a de `nomear`); o original fica intacto."""
    import numpy as np
    p = pasta / "midia" / foto
    if not p.exists():
        sys.exit("Dê nome à foto antes (nomear): ela é limpa na cópia em midia/, nunca no original.")
    im = ler_imagem(p)
    mascara = np.zeros(im.shape[:2], np.uint8)
    for cx in apagar:
        x0, y0, x1, y1 = (int(round(float(v))) for v in cx.split(","))
        m = max(3, int(0.15 * max(x1 - x0, y1 - y0)))   # folga: a sombra da seta também sai
        cv2.rectangle(mascara, (x0 - m, y0 - m), (x1 + m, y1 + m), 255, -1)
    if apagar:
        im = cv2.inpaint(im, mascara, 9, cv2.INPAINT_TELEA)
    if recorte:
        x0, y0, x1, y1 = (int(round(float(v))) for v in recorte.split(","))
        im = im[max(0, y0):y1, max(0, x0):x1]
    destino = p.with_suffix(".png" if p.suffix.lower() in (".png", ".webp") else ".jpg")
    salvar_imagem(str(destino), im)
    if destino != p:
        p.unlink()
    trab = trabalho(pasta)   # os pontos da foto antiga não valem mais: a próxima preparação acha de novo
    pontos = ler_json(trab / "pontos.json", {})
    if pontos.pop(p.name, None) is not None or pontos.pop(destino.name, None) is not None:
        gravar_json(trab / "pontos.json", pontos)
    print("Pronta: %s (%dx%d px). Rode a preparação de novo." % (destino, im.shape[1], im.shape[0]))


def texto_frases(palavras, grupos, pistas=False):
    linhas = ["# FRASES DA NARRAÇÃO", "# fNNN início–fim (pausa antes)  [n]palavra ...   (n = número fixo da palavra; use no mapa em \"em\")"]
    if pistas:
        linhas.append("# ↻ fNNN = pista: muitas palavras iguais às de uma frase mais adiante (talvez outra tomada; confira se é a mesma frase do roteiro)")
    linhas.append("")
    rep = repetidas(palavras, grupos) if pistas else {}
    ant = None
    for k, g in enumerate(grupos):
        ini, fim = palavras[g[0]]["s"], palavras[g[-1]]["e"]
        pausa = "" if ant is None else " (%.1fs)" % max(0.0, ini - ant)
        pal = " ".join("[%d]%s" % (i, palavras[i]["w"]) for i in g)
        baixa = [palavras[i]["w"] for i in g if palavras[i].get("p", 1) < 0.5]
        baixa += ["%s (%s?)" % (t, termo) for t, termo in soa_parecido(palavras, g)]
        aviso = ("   ⚠ ouvir: " + ", ".join(baixa)) if baixa else ""
        if k in rep:
            aviso += "   ↻ f%03d" % (rep[k] + 1)
        linhas.append("f%03d %s–%s%s  %s%s" % (k + 1, tc(ini), tc(fim), pausa, pal, aviso))
        ant = fim
    return "\n".join(linhas) + "\n"


def trocar_parado(pasta, video, t):
    """Troca o quadro parado de um vídeo pelo quadro do segundo t (o ChatGPT escolhe olhando _cn/pontos_*_parado.png:
    a paciente, rosto virado, boca fechada, sem mão nem lápis no rosto)."""
    import rosto as R
    trab = trabalho(pasta)
    fichas, pontos = ler_json(trab / "midias.json", {}), ler_json(trab / "pontos.json", {})
    if video not in fichas or fichas[video]["tipo"] != "video":
        sys.exit("Vídeo não encontrado nas mídias: %s" % video)
    bgr = R.quadro_de(trab / fichas[video]["clip"], t)
    Pm, giro = R.achar(bgr) if bgr is not None else (None, None)
    if Pm is None:
        sys.exit("Não achei o rosto nesse quadro (%.2f s). Escolha outro segundo." % t)
    nome = Path(video).stem + "_parado.jpg"
    (trab / "parados").mkdir(exist_ok=True)
    salvar_imagem(str(trab / "parados" / nome), bgr, [cv2.IMWRITE_JPEG_QUALITY, 95])
    pontos[nome] = R.ficha(Pm, giro)
    pontos[nome]["de"], pontos[nome]["t"] = video, round(t, 2)
    R.conferir(bgr, Pm, trab / ("pontos_" + Path(video).stem + "_parado.png"))
    fichas[nome] = {"tipo": "foto", "arquivo": "_cn/parados/" + nome, "de": video, "t": round(t, 2), "giro": pontos[nome]["giro"]}
    gravar_json(trab / "pontos.json", pontos)
    gravar_json(trab / "midias.json", fichas)
    print("Quadro parado trocado: %s = %s em %.2f s (giro %+.0f, lado %s)" % (nome, video, t, giro, pontos[nome]["lado"]))


def main():
    utf8()
    if "--baixar-modelo" in sys.argv:
        baixar_modelo()
        return
    if "--parado" in sys.argv:
        i = sys.argv.index("--parado")
        trocar_parado(Path(sys.argv[1]).resolve(), sys.argv[i + 1], float(sys.argv[i + 2]))
        return
    if "--ouvir" in sys.argv:
        i = sys.argv.index("--ouvir")
        ouvir_trecho(Path(sys.argv[1]).resolve(), float(sys.argv[i + 1]), float(sys.argv[i + 2]))
        return
    if "--nomear" in sys.argv:
        i = sys.argv.index("--nomear")
        nomear(Path(sys.argv[1]).resolve(), sys.argv[i + 1:])
        return
    if "--grade" in sys.argv:
        grade(Path(sys.argv[1]).resolve(), sys.argv[sys.argv.index("--grade") + 1])
        return
    if "--limpar" in sys.argv:
        a = sys.argv
        rec = a[a.index("--recorte") + 1] if "--recorte" in a else None
        apg = a[a.index("--apagar") + 1].split(";") if "--apagar" in a else []
        limpar(Path(a[1]).resolve(), a[a.index("--limpar") + 1], rec, [c for c in apg if c.strip()])
        return
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit("Uso: preparar.py <pasta> [--refazer]")
    pasta = Path(args[0]).resolve()
    trab = trabalho(pasta)
    refazer = "--refazer" in sys.argv

    # 1. narração -> áudio 16 kHz (para a transcrição) e a duração
    narr = achar_narracao(pasta)
    wav = trab / "audio16k.wav"
    rodar([ffmpeg(), "-v", "error", "-y", "-i", str(narr), "-vn", "-ac", "1", "-ar", "16000", str(wav)])
    dur = info_video(narr)[3]
    arq = trab / "palavras.json"
    dados = ler_json(arq, {})
    if dados.get("cortado") and not refazer:  # tipo dividido: o corte já foi feito (o bruto está em palavras_bruto.json)
        print("A fala já foi cortada (etapa cortar); para recomeçar do bruto use --refazer.", flush=True)
    elif refazer or not dados.get("palavras"):
        termos = ""
        if (pasta / "termos.txt").exists():
            termos = ", ".join(l.strip() for l in (pasta / "termos.txt").read_text(encoding="utf-8").splitlines() if l.strip())
        manual = pasta / "tempos.json"
        if manual.exists():
            lista = ler_json(manual)
            if isinstance(lista, dict):
                lista = lista.get("palavras")
            if not isinstance(lista,list) or not lista:
                sys.exit("tempos.json precisa de uma lista de palavras.")
            palavras, motor = [], "tempos fornecidos"
            for i, item in enumerate(lista):
                try:
                    txt = item["w"].strip()
                    ini, fim = float(item["s"]), float(item["e"])
                    if not txt or not (0 <= ini < fim <= dur+.05) or (i and ini < palavras[-1]["s"]):
                        raise ValueError()
                except (KeyError,ValueError,TypeError,AttributeError):
                    sys.exit("Confira a palavra de índice %d em tempos.json." % i)
                palavras.append(dict(w=txt, s=ini, e=fim, p=1.0))
        else:
            palavras, motor = transcrever(wav, termos, refazer)
        if not palavras:
            sys.exit("Nenhuma palavra reconhecida. Confira o áudio da narração.")
        if refazer:
            for nome in ("palavras_bruto.json","segmentos.json"):
                (trab/nome).unlink(missing_ok=True)
        for i, w in enumerate(palavras):  # o Whisper às vezes dá duração zero à 1ª palavra depois de uma pausa
            if not manual.exists() and w["e"] - w["s"] < 0.05:
                ant = palavras[i - 1]["e"] if i else 0.0
                w["s"] = round(max(ant, w["e"] - 0.18), 3)
        dados = {"motor": motor, "narracao": narr.name, "duracao": round(dur, 3), "palavras": palavras}
    if dados.get("motor") == "tempos fornecidos":
        dados["refinado"] = 1
    if not dados.get("refinado"):
        dados["refinado"] = refinar_inicios(dados["palavras"], wav) + 1
    for i, w in enumerate(dados["palavras"]):
        w["i"] = i
    gravar_json(arq, dados)
    (trab / "frases.txt").write_text(texto_frases(dados["palavras"], frases(dados["palavras"]), pistas=True), encoding="utf-8")

    # 2. mídias: vídeo -> clip 1080x1920; foto fica como está
    midias, fichas = achar_midias(pasta), {}
    (trab / "clips").mkdir(exist_ok=True)
    for p in midias:
        if p.suffix.lower() in EXT_VIDEO:
            dest = trab / "clips" / (p.stem + ".mp4")
            if refazer or not dest.exists():
                print("Preparando o vídeo %s..." % p.name, flush=True)
                padronizar_clip(p, dest)
            fichas[p.name] = {"tipo": "video", "clip": "clips/" + dest.name, "duracao": round(info_video(dest)[3], 2)}
        else:
            im = ler_imagem(p)
            fichas[p.name] = {"tipo": "foto", "largura": im.shape[1], "altura": im.shape[0]}

    # 3. pontos do rosto. Fotos com "perfil" ou "lado" no nome: pela silhueta (perfil.py, fase 1 – diagnóstico).
    #    Demais fotos e um quadro parado de cada vídeo: pelos 478 pontos do MediaPipe (rosto.py, fase 2 – tratamento,
    #    que no modelo é um quadro parado do vídeo da paciente de 3/4).
    pontos = ler_json(trab / "pontos.json", {})
    import perfil as P
    import rosto as R
    (trab / "parados").mkdir(exist_ok=True)
    for p in midias:
        if p.suffix.lower() in EXT_FOTO and any(k in p.stem.lower() for k in ("perfil", "lado", "lateral")):
            if refazer or p.name not in pontos:
                print("Achando o rosto de perfil em %s..." % p.name, flush=True)
                bgr = ler_imagem(p)
                d = P.analisar(bgr)
                Pm, giro = R.achar(bgr)   # foto virada uns 70° ou fundo escuro: a silhueta erra e a malha acerta
                d = P.escolher(bgr, d, Pm, giro)
                d = P.refinar(d, Pm)       # lábios e olho pelos pontos reais do rosto, quando a malha existe
                if d.get("origem") == "malha":
                    print("  (%s: o rosto não está de perfil puro; pontos pela malha do rosto)" % p.name, flush=True)
                pontos[p.name] = d
                P.conferir(bgr, d, trab / ("pontos_" + p.stem + ".png"))
            fichas[p.name]["perfil"] = True
        elif p.suffix.lower() in EXT_FOTO:
            if refazer or p.name not in pontos:
                bgr = ler_imagem(p)
                Pm, giro = R.achar(bgr)
                if Pm is not None:
                    pontos[p.name] = R.ficha(Pm, giro)
                    R.conferir(bgr, Pm, trab / ("pontos_" + p.stem + ".png"))
            if p.name in pontos:
                fichas[p.name]["giro"] = pontos[p.name]["giro"]
        else:
            nome = p.stem + "_parado.jpg"
            if refazer or nome not in pontos:
                print("Procurando um quadro parado de 3/4 em %s..." % p.name, flush=True)
                r = R.melhor_quadro(trab / fichas[p.name]["clip"])
                if r is None:
                    continue
                t, bgr, Pm, giro = r
                salvar_imagem(str(trab / "parados" / nome), bgr, [cv2.IMWRITE_JPEG_QUALITY, 95])
                pontos[nome] = R.ficha(Pm, giro)
                pontos[nome]["de"], pontos[nome]["t"] = p.name, round(t, 2)
                R.conferir(bgr, Pm, trab / ("pontos_" + p.stem + "_parado.png"))
            if nome in pontos:
                fichas[nome] = {"tipo": "foto", "arquivo": "_cn/parados/" + nome, "de": p.name, "t": pontos[nome]["t"],
                                "giro": pontos[nome]["giro"]}
    gravar_json(trab / "pontos.json", pontos)
    gravar_json(trab / "midias.json", fichas)
    folha_midias(trab, pasta, midias, fichas)
    parados = [n for n, f in fichas.items() if "de" in f]
    print("Pronto: %d palavras em %s de narração; %d vídeos, %d fotos (%d de perfil); quadros parados de 3/4: %s. Leia %s"
          % (len(dados["palavras"]), tc(dados.get("duracao", dur)), sum(1 for f in fichas.values() if f["tipo"] == "video"),
             sum(1 for n, f in fichas.items() if f["tipo"] == "foto" and "de" not in f),
             sum(1 for f in fichas.values() if f.get("perfil")),
             ", ".join("%s (de %s em %.1f s, giro %+.0f)" % (n, fichas[n]["de"], fichas[n]["t"], fichas[n]["giro"]) for n in parados) or "nenhum",
             trab / "frases.txt"))
    print("O que há em cada foto e vídeo: %s" % (trab / "midias.jpg"))
    # 13/12: nos testes com nomes do celular (IMG_4402.jpg) a skill não sabia o que era antes, depois ou perfil, e
    # errava calada (o depois não aproximava, o perfil não era achado pela silhueta)
    sem = [n for n, f in fichas.items() if f["tipo"] == "foto" and "de" not in f
           and not any(k in n.lower() for k in ("antes", "depois", "apos", "após", "after", "before", "resultado"))]
    if sem:
        print("\n⚠ NOMES: estas fotos não dizem no nome se são antes ou depois: %s\n"
              "  Olhe as fotos (e o midias.jpg), decida e dê os nomes, depois rode a preparação de novo:\n"
              "  cn.py nomear <pasta> IMG_4402.jpg=antes_frente IMG_4403.jpg=antes_perfil IMG_5120.jpg=depois_frente ...\n"
              "  (de lado = \"perfil\" no nome; 3/4 = antes_34; o vídeo de quem fala = fala). Os originais ficam intactos."
              % ", ".join(sem))


if __name__ == "__main__":
    main()
