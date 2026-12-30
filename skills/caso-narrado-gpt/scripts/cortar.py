"""Etapa cortar (tipo dividido): a gravação de quem fala vira a fala do vídeo, só com as tomadas boas.

  cortar.py <pasta>

_cn/cortes.json (escrito pelo ChatGPT depois de ler _cn/frases.txt e references/dividido.md, "Quando cortar"):
  {"ficam": [[133, 151], [242, 263], [382, 390], [419, 434, "junto"]], "tirar_palavras": [[120, 125]]}
  ficam           intervalos de palavras (números de frases.txt do bruto, inclusive), na ordem da gravação. Entre um
                  e outro há corte VISÍVEL (a aproximação de baixo troca). Com "junto", o intervalo continua a mesma
                  frase do anterior (outra tomada do fim da frase): corte ESCONDIDO, sem trocar a aproximação.
                  Intervalos colados (o seguinte começa na palavra logo depois) são a mesma fala: não há corte.
  tirar_palavras  pedaços dentro dos que ficam (tropeço no meio da frase): corte escondido
  pausa_max       silêncio (medido pelo som) maior que isto dentro do que fica vira ~0,2 s com corte escondido (0,55)
  velocidade      a fala toda acelera assim, sem mudar o tom da voz (1,1)
Sem o arquivo: fica a fala inteira, só os silêncios longos encurtam.

Regras medidas na edição publicada do modelo 4, que saiu do mesmo bruto do teste (references/dividido.md):
sai no fim da voz, ou antes, no último quadro antes de ela começar a se mexer (sem passar da parte forte da palavra);
entra ~0,06 s antes da palavra seguinte, ou antes do gesto que ela faz antes de falar; silêncios de até 0,53 s ficam, o
de 0,59 s virou 0,19 s; fala a 1,099x com o tom igual, cada trecho acelerado sozinho; a aproximação troca só entre
ideias, nunca no corte escondido.

Saídas em _cn/: narracao_corte.wav (a fala do vídeo), fala.mp4 (o vídeo de quem fala, no tempo do corte, sem som),
fala.json (rosto, cortes e "trocas" = os cortes visíveis), palavras.json no tempo do corte (o bruto fica em
palavras_bruto.json), frases.txt de novo e cortes_conferir.jpg (os quadros de cada corte, para o ChatGPT olhar).
Técnica de corte adaptada da skill video-falado (mesmo autor): borda pela energia do som, rampa de 6 ms, vídeo num
passe só com select.
"""
import math
import os
import time
import shutil
import sys
import wave
from pathlib import Path

import cv2
from comum import salvar_imagem
import numpy as np

from comum import FPS, H, W, ffmpeg, gravar_json, ler_json, rodar, tc, trabalho, utf8
from preparar import achar_narracao, frases, hdr, tem_filtro, texto_frases

SR = 48000
ENTRA, SAI = 0.05, 0.0         # modelo: entra ~0,06 s antes da voz e sai no fim dela (quadro mais perto) — ver ajustar_bordas
VOZ_FORTE = 0.55               # a parte forte da palavra (o "desenho" da onda); a cauda fraca vai daí até o nível 0,35
MEXE = 1.4                     # saída: começou a se mexer = mudança da imagem ≥1,4x a de antes, e crescendo
GESTO = (2.5, 0.4, 4)          # entrada: 0,1 s antes da voz a imagem já muda ≥2,5x o normal da fala (gesto grande feito
                               # antes de falar) → entra no quadro parado antes do gesto, se for ≥4 quadros antes da entrada normal
PARADA = 0.25                  # 14/12: ou ela estava parada (mexe ≤1/4 do normal da fala) nos 0,4 s antes e 0,1 s antes da
                               # voz já faz um dos maiores movimentos da fala (≥2x o normal e ≥ os 10% maiores): quem
                               # gesticula muito tem o normal alto e o gesto não passava de 2,5x. A cabeça mexendo com a
                               # respiração fica bem abaixo disso (paciente: 1,6x o normal) e não conta.
PAUSA_MAX = 0.55               # modelo: silêncios de 0,15–0,53 s ficaram inteiros; o de 0,59 s foi encurtado
PAUSA_FICA = (0.05, 0.14)      # o que sobra do silêncio encurtado: depois da voz / antes da próxima (modelo: 0,04 + 0,15)
VELOCIDADE = 1.1               # modelo: 1,099x, tom da voz igual
PULO_MAX, ESCALA_MAX = 0.04, 0.05  # corte escondido só se a cabeça mexe menos que 4% da largura e 5% do tamanho


def ler_wav(caminho):
    with wave.open(str(caminho)) as f:
        x = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
    return x


def gravar_wav(caminho, x):
    with wave.open(str(caminho), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def energia(x, passo=0.01):
    j = int(SR * passo)
    n = len(x) // j
    return 20 * np.log10(np.sqrt((x[: n * j].reshape(n, j) ** 2).mean(1)) + 1e-9)


ZERO_DIGITAL = -120.0   # dB: abaixo disto não é som de sala, é o celular desligando o microfone na pausa


def limiar_voz(rms, nivel=0.35):
    """14/12: o iPhone zera o som nas pausas (13% da gravação da v01 era zero digital). Com os zeros na conta, o piso
    caía a -157 dB e quase tudo virava voz: a pausa de 3 s não encurtava e a regra do gesto não entrava. O piso e a
    fala são medidos só no som de verdade; gravação sem zeros (todas as aprovadas) dá o mesmo número de antes."""
    real = rms[rms > ZERO_DIGITAL]
    if len(real) < 0.5 * len(rms):
        real = rms
    fala, piso = np.percentile(real, 75), np.percentile(real, 8)
    return piso + nivel * (fala - piso)


def segmentos(palavras, ficam, tirar, rms, pausa_max):
    """Trechos do bruto que ficam, com a borda presa à voz medida (o tempo do transcritor erra) e "visivel" dizendo se o
    corte ANTES do trecho troca a aproximação (entre ideias) ou fica escondido (mesma frase, silêncio encurtado)."""
    voz = rms > limiar_voz(rms)
    forte = rms > limiar_voz(rms, VOZ_FORTE)
    n = len(voz)

    def comeco(t):  # onde a voz da palavra marcada em t começa
        k = min(max(int(t / 0.01), 0), n - 1)
        j = k
        while j < min(k + 40, n) and not voz[j]:  # marcada no silêncio: a voz vem logo depois
            j += 1
        if j >= min(k + 40, n):
            j = k
        while j > max(k - 15, 0) and voz[j - 1]:  # o começo da sílaba às vezes vem antes do tempo da palavra
            j -= 1
        return j * 0.01

    def fim(t, inicio):  # onde a voz da palavra que acaba em t termina
        k = min(max(int(t / 0.01), 0), n - 1)
        if voz[k] or voz[max(k - 1, 0)]:
            while k < min(int(t / 0.01) + 40, n) and voz[k]:  # a cauda da última sílaba
                k += 1
        else:
            while k - 1 > int(inicio / 0.01) and not voz[k - 1]:  # o transcritor esticou a palavra pelo silêncio
                k -= 1
        return k * 0.01

    def fim_forte(t, inicio):  # fim da parte forte da palavra (até 0,15 s antes do fim da voz); sem parte forte: o fim
        k = int(round(fim(t, inicio) / 0.01))
        j = k
        while j - 1 > max(int(inicio / 0.01) + 1, k - 15) and not forte[j - 1]:
            j -= 1
        return (j if forte[j - 1] else k) * 0.01

    # intervalos colados (o seguinte começa na palavra logo depois) são a mesma fala: viram um só
    lista = []
    for item in ficam:
        a, b, junto = int(item[0]), int(item[1]), len(item) > 2 and item[2] == "junto"
        if lista and a == lista[-1][1] + 1:
            lista[-1][1] = b
        else:
            lista.append([a, b, junto])
    partes = []
    for a, b, junto in lista:
        corridas = []
        for w in palavras[a:b + 1]:
            if w["i"] in tirar:
                continue
            if corridas and w["i"] == corridas[-1][-1]["i"] + 1:
                corridas[-1].append(w)
            else:
                corridas.append([w])
        for k, c in enumerate(corridas):
            partes.append({"ini": comeco(c[0]["s"]) - ENTRA, "fim": fim(c[-1]["e"], c[-1]["s"]) + SAI,
                           "fim_forte": fim_forte(c[-1]["e"], c[-1]["s"]),
                           "p0": c[0]["i"], "p1": c[-1]["i"], "visivel": k == 0 and not junto})
    # não invadir a voz de palavra que saiu (a vizinha pode estar colada)
    fins, inicios = {x["p1"] for x in partes}, {x["p0"] for x in partes}
    for s in partes:
        if s["p0"] > 0 and s["p0"] - 1 not in fins:
            w = palavras[s["p0"] - 1]
            s["ini"] = max(s["ini"], fim(w["e"], w["s"]) + 0.01)
        if s["p1"] + 1 < len(palavras) and s["p1"] + 1 not in inicios:
            s["fim"] = min(s["fim"], comeco(palavras[s["p1"] + 1]["s"]) - 0.01)
    # silêncio longo dentro do que fica (medido pelo som): encurta com corte escondido
    picados = []

    def sem_palavra(r0, r1, s):  # o som de r0 a r1 (passos de 10 ms) não é de palavra nenhuma do trecho
        return not any(w["s"] - 0.1 < r1 * 0.01 and w["e"] + 0.1 > r0 * 0.01 for w in palavras[s["p0"]:s["p1"] + 1])

    def pausa_de_verdade(j0, j1, lo, hi, s):
        """14/12: estalo, respiração ou barulho sem palavra colado na pausa longa é parte dela: a pausa vai da voz da
        última palavra à voz da próxima (na v01 sobrava "A... [estalo]" antes do corte)."""
        while True:
            r0 = j0
            while r0 - 1 > lo and voz[r0 - 1]:
                r0 -= 1
            if r0 == j0 or r0 <= lo + 1 or not sem_palavra(r0, j0, s):
                break
            s0 = r0
            while s0 - 1 > lo and not voz[s0 - 1]:
                s0 -= 1
            if s0 <= lo + 1:
                break
            j0 = s0
        while True:
            r1 = j1
            while r1 < hi and voz[r1]:
                r1 += 1
            if r1 == j1 or r1 >= hi or not sem_palavra(j1, r1, s):
                break
            e1 = r1
            while e1 < hi and not voz[e1]:
                e1 += 1
            if e1 >= hi:
                break
            j1 = e1
        return j0, j1

    for s in partes:
        a, b = int(s["ini"] / 0.01), int(s["fim"] / 0.01)
        baixo = np.concatenate([[False], ~voz[a:b], [False]])
        bordas = np.flatnonzero(np.diff(baixo.astype(np.int8)))
        ini, vis = s["ini"], s["visivel"]
        for k0, k1 in zip(bordas[::2], bordas[1::2]):
            if (a + k0) * 0.01 < ini + PAUSA_FICA[1]:   # já faz parte de uma pausa cortada
                continue
            if k0 > 0 and a + k1 < b and (k1 - k0) * 0.01 > pausa_max:
                j0, j1 = pausa_de_verdade(a + k0, a + k1, int(ini / 0.01), b, s)
                t0, t1 = j0 * 0.01, j1 * 0.01
                # Em uma enumeração mantenha o respiro entre itens. Só dentro da mesma tomada.
                cauda, entrada = PAUSA_FICA
                anterior = next((p for p in reversed(palavras[s["p0"]:s["p1"]+1]) if p["s"] < t0), None)
                if anterior and anterior["w"].endswith((",", ";", ":")) and t1-t0 > .55:
                    cauda, entrada = .15, .24
                picados.append(dict(s, ini=ini, fim=t0 + cauda, fim_forte=t0 + cauda, visivel=vis))
                ini, vis = t1 - entrada, False
        picados.append(dict(s, ini=ini, visivel=vis))
    # 14/12: pedaço entre duas pausas longas sem palavra nenhuma (estalo, respiração, barulho, conversa que o
    # transcritor não pegou) sai: na v01 um estalo no meio da pausa de 3 s deixou 0,3 s dela pensando entre dois cortes.
    # O corte que ele tinha passa para o pedaço seguinte.
    limpos, passa = [], False
    for x in picados:
        tem = any(w["e"] > x["ini"] + 0.05 and w["s"] < x["fim"] - 0.05 for w in palavras[x["p0"]:x["p1"] + 1])
        if not tem:
            passa = passa or x["visivel"]
            continue
        limpos.append(dict(x, visivel=x["visivel"] or passa))
        passa = False
    segs = [x for x in limpos if x["fim"] - x["ini"] > 0.15]
    for s in segs:  # na grade de quadros: vídeo e som com a mesma duração (a entrada nunca depois da margem)
        s["ini"] = math.floor(max(s["ini"], 0.0) * FPS + 1e-6) / FPS
        s["fim"] = round(s["fim"] * FPS) / FPS
    for a, b in zip(segs, segs[1:]):
        b["ini"] = max(b["ini"], a["fim"])
    segs = [s for s in segs if s["fim"] - s["ini"] >= 2 / FPS]
    t0 = 0.0
    for s in segs:
        s["t0"] = round(t0, 4)
        t0 += s["fim"] - s["ini"]
    return segs, t0


def medir_fala(clip, passo=2.0, maximo=16):
    """Onde fica o rosto de quem fala: mediana de até 16 quadros. Testa-queixo em px, nariz e queixo."""
    import rosto as R
    cap = cv2.VideoCapture(str(clip))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    medidas = []
    for i in np.linspace(0, n - 1, min(maximo, max(2, int(n / FPS / passo))), dtype=int):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok, f = cap.read()
        if not ok:
            continue
        P, _ = R.achar(f)
        if P is not None:
            medidas.append([float(np.hypot(*(P[10, :2] - P[152, :2]))), P[1, 0], P[152, 1]])
    largura, altura = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    if not medidas:
        return {"largura": largura, "altura": altura, "rosto": None}
    F, nx, qy = np.median(np.array(medidas), axis=0)
    return {"largura": largura, "altura": altura, "rosto": round(float(F), 1), "nariz_x": round(float(nx), 1),
            "queixo_y": round(float(qy), 1), "quadros_com_rosto": len(medidas)}


def preparar_clip(trab, narr, filtro, inicio):
    """Pula a codificação concluída se a sessão parar antes da medição do rosto."""
    from fidelidade import chave
    entrada = narr.stat()
    fonte = chave([str(narr), entrada.st_mtime_ns, entrada.st_size, filtro, FPS])
    ficha = trab / "clip_corte.json"
    alvo = trab / "fala.mp4"
    if alvo.is_file() and ler_json(ficha) == dict(fonte=fonte, tamanho=alvo.stat().st_size, data=alvo.stat().st_mtime_ns):
        return
    tmp = trab / "fala_cortando.mp4"
    rodar([ffmpeg(), "-v", "error", "-y", "-i", str(narr), "-an", "-vf", filtro, "-r", str(FPS), "-c:v", "libx264",
           "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(tmp)])
    tmp.replace(alvo)
    gravar_json(ficha, dict(fonte=fonte, tamanho=alvo.stat().st_size, data=alvo.stat().st_mtime_ns))
    limite = float(os.environ.get("CN_TEMPO") or 0)
    if limite and time.monotonic()-inicio >= limite * .55:
        print("CONTINUA. Vídeo cortado. Repita o comando para medir o rosto e conferir as emendas.", flush=True)
        sys.exit(0)


def main():
    inicio_corte = time.monotonic()
    utf8()
    if len(sys.argv) < 2:
        sys.exit("Uso: cortar.py <pasta>")
    pasta = Path(sys.argv[1]).resolve()
    trab = trabalho(pasta)
    bruto = trab / "palavras_bruto.json"
    if not bruto.exists():
        if not (trab / "palavras.json").exists():
            sys.exit("Rode a etapa preparar antes.")
        shutil.copy(trab / "palavras.json", bruto)
    dados = ler_json(bruto)
    palavras = dados["palavras"]
    for i, w in enumerate(palavras):
        w["i"] = i
    # a lista do bruto fica guardada: é dela que saem os números do cortes.json, também na 2ª rodada
    (trab / "frases_bruto.txt").write_text(texto_frases(palavras, frases(palavras), pistas=True), encoding="utf-8")
    from comum import EXT_AUDIO
    narr = achar_narracao(pasta)
    so_audio = narr.suffix.lower() in EXT_AUDIO
    # Nenhuma etapa de vídeo pode usar o corte anterior enquanto esta não concluir.
    (trab / "segmentos.json").unlink(missing_ok=True)
    (trab / "previa.json").unlink(missing_ok=True)
    cortes = ler_json(trab / "cortes.json", {})
    integral = cortes.get("manter_integral", False)
    if integral and ("ficam" in cortes or cortes.get("tirar_palavras")):
        sys.exit("Use manter_integral sem cortes.")
    ficam = sorted((list(x) for x in cortes.get("ficam", [[0, len(palavras) - 1]])), key=lambda x: int(x[0]))
    for x in ficam:
        if not (0 <= int(x[0]) <= int(x[1]) < len(palavras)):
            sys.exit("Intervalo de palavras que não existe: [%s, %s] (o bruto tem %d palavras)." % (x[0], x[1], len(palavras)))
    tirar = {i for a, b in cortes.get("tirar_palavras", []) for i in range(int(a), int(b) + 1)}
    vel = float(cortes.get("velocidade", VELOCIDADE))
    if not math.isfinite(vel) or vel <= 0:
        sys.exit("Velocidade inválida. Use 1.1 como padrão.")

    wav = trab / "audio48k.wav"
    rodar([ffmpeg(), "-v", "error", "-y", "-i", str(narr), "-vn", "-ac", "1", "-ar", str(SR), str(wav)])
    x = ler_wav(wav)
    if integral:
        total = round(float(dados["duracao"]) * FPS) / FPS
        x = np.pad(x, (0, max(0, round(total*SR)-len(x))))
        segs = [dict(ini=0., fim=total, fim_forte=total, p0=0, p1=len(palavras)-1, visivel=True, t0=0.)]
    else:
        segs, total = segmentos(palavras, ficam, tirar, energia(x), float(cortes.get("pausa_max", PAUSA_MAX)))
        if not segs:
            sys.exit("Nenhum trecho ficou. Confira _cn/cortes.json.")
        if not so_audio:
            total = ajustar_bordas(segs, narr, energia(x), palavras)

    rampa = int(0.006 * SR)
    env = np.linspace(0, 1, rampa)
    partes = []
    for s in segs:
        p = x[int(round(s["ini"] * SR)):int(round(s["fim"] * SR))].copy()
        if not integral and len(p) > 2 * rampa:
            p[:rampa] *= env
            p[-rampa:] *= env[::-1]
        partes.append(p)
    if abs(vel - 1) < 1e-3:
        gravar_wav(trab / "narracao_corte.wav", np.concatenate(partes))
    else:  # acelera sem mudar o tom da voz, como no modelo: CADA TRECHO SOZINHO. De uma vez (11/12), o acelerador
        # misturava os dois lados da emenda, apertava o silêncio dela e cortava seco o fim da palavra ("engasgo")
        gravar_wav(trab / "narracao_corte_1x.wav", np.concatenate(partes))
        rapidos, feito = [], 0
        ent, sai_ = trab / "_trecho.wav", trab / "_trecho_rapido.wav"
        for s, p in zip(segs, partes):
            gravar_wav(ent, p)
            rodar([ffmpeg(), "-v", "error", "-y", "-i", str(ent), "-af", "atempo=%.4f" % vel, "-ar", str(SR), "-ac", "1",
                   str(sai_)])
            q = ler_wav(sai_)
            n = int(round((s["t0"] + s["fim"] - s["ini"]) / vel * SR)) - feito  # tamanho exato: som e imagem juntos
            q = q[:n].copy() if len(q) >= n else np.concatenate([q, np.zeros(n - len(q), np.float32)])
            if len(q) > 2 * rampa:
                q[:rampa] *= env
                q[-rampa:] *= env[::-1]
            rapidos.append(q)
            feito += n
        gravar_wav(trab / "narracao_corte.wav", np.concatenate(rapidos))
        for f in (ent, sai_):
            f.unlink(missing_ok=True)

    # vídeo: um passe só com select; 30 fps antes de escolher; em pé fica com 1920 de altura (o enquadramento da
    # metade de baixo sai do rosto, na montagem); cor normal se veio em HDR do celular. Fica na velocidade normal: a
    # montagem acelera escolhendo o quadro, e assim o corte e a troca de aproximação caem sempre no mesmo quadro
    if not so_audio:
        cor = ""
        if hdr(narr) and tem_filtro("zscale") and tem_filtro("tonemap"):
            cor = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,"
                   "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,")
        expr = "+".join("between(t,%.4f,%.4f)" % (s["ini"] - 0.25 / FPS, s["fim"] - 0.5 / FPS) for s in segs)
        filtro = f"{cor}fps={FPS},select='{expr}',setpts=N/({FPS}*TB),scale=-2:'if(gt(ih,iw),{H},{W})',setsar=1"
        print("Cortando o vídeo de quem fala (%d trechos, velocidade %.2fx)..." % (len(segs), vel), flush=True)
        preparar_clip(trab, narr, filtro, inicio_corte)

    def mapear(t, para_frente):
        for k, s in enumerate(segs):
            if s["ini"] <= t <= s["fim"]:
                return (s["t0"] + t - s["ini"]) / vel
            if t < s["ini"]:
                if para_frente or k == 0:
                    return s["t0"] / vel
                return (segs[k - 1]["t0"] + segs[k - 1]["fim"] - segs[k - 1]["ini"]) / vel
        return total / vel

    dentro = {i for x in ficam for i in range(int(x[0]), int(x[1]) + 1)} - tirar
    novas = []
    for w in palavras:
        if w["i"] not in dentro:
            continue
        a, b = mapear(w["s"], True), mapear(w["e"], False)
        if integral or b - a >= 0.03:
            novas.append(dict(w, s=round(a, 3), e=round(max(a, b), 3), bruto=w["i"]))
    for i, w in enumerate(novas):
        w["i"] = i
    duracao = total / vel
    for s in segs:
        s["t"] = round(s["t0"] / vel, 4)  # onde o trecho começa no vídeo (t0 = em fala.mp4, velocidade normal)
    # corte escondido com pulo de cabeça grande não se esconde: vira visível (troca a aproximação)
    for k in range(1, len(segs)):
        if not so_audio and not segs[k]["visivel"]:
            pulo = pulo_da_cabeca(trab / "fala.mp4", segs[k]["t0"])
            segs[k]["pulo"] = pulo
            if pulo is None or pulo[0] > PULO_MAX or pulo[1] > ESCALA_MAX:
                segs[k]["visivel"] = True
                print("  corte em %s: a cabeça pula demais para esconder; vira corte visível." % tc(segs[k]["t"]))
    pontos = [s["t"] for s in segs[1:]]
    trocas = [s["t"] for s in segs[1:] if s["visivel"]]
    gravar_json(trab / "palavras.json", dict(dados, narracao="_cn/narracao_corte.wav", duracao=round(duracao, 3),
                                              palavras=novas, cortado=True, velocidade=vel))
    from fidelidade import chave
    registro = {"fala_sha256": chave(ler_json(trab / "palavras.json")),
                "segmentos": segs, "duracao": round(duracao, 3), "velocidade": vel,
                "cortes": pontos, "trocas": trocas}
    (trab / "frases.txt").write_text(texto_frases(novas, frases(novas)), encoding="utf-8")
    if so_audio:
        gravar_json(trab / "segmentos.json", registro)
        print(f"Áudio pronto em {duracao:.2f} s a {vel:.2f}x. Confira frases.txt.")
        return
    ficha = medir_fala(trab / "fala.mp4")
    if ficha.get("rosto"):  # 14/12: a testa dela ao longo do vídeo (o enquadramento acompanha quando ela se mexe)
        import rosto as R
        ficha["testas"] = R.testas(trab / "fala.mp4")
    ficha.update({"clip": "fala.mp4", "cortes": pontos, "trocas": trocas, "velocidade": vel,
                  "inicios_1x": [round(s["t0"], 4) for s in segs]})
    gravar_json(trab / "fala.json", ficha)
    folha_dos_cortes(trab / "fala.mp4", segs, trab / "cortes_conferir.jpg")
    gravar_json(trab / "segmentos.json", registro)
    print("Corte: %s → %s (%d trechos; %d cortes visíveis, %d escondidos; velocidade %.2fx). Rosto de quem fala: %s."
          % (tc(palavras[-1]["e"]), tc(duracao), len(segs), len(trocas), len(pontos) - len(trocas), vel,
             "achado" if ficha.get("rosto") else "NÃO achado (enquadra pelo meio)"))
    rms = energia(x)
    for a, b in zip(segs, segs[1:]):
        antes = [w["w"] for w in palavras if w["i"] in dentro and w["s"] < a["fim"]][-3:]
        depois = [w["w"] for w in palavras if w["i"] in dentro and w["e"] > b["ini"]][:3]
        print("  %s %s  ...%s | %s...  (silêncio na emenda %.2f s)" % (tc(b["t"]), "visível  " if b["visivel"] else "escondido",
              " ".join(antes), " ".join(depois), corte_silencio(rms, a, b) / vel))
    print("Abra %s (quadros de cada corte) e leia %s (os números das palavras mudaram)."
          % (trab / "cortes_conferir.jpg", trab / "frases.txt"))


def movimento(cap, t0, t1, fps_src):
    """Quanto a imagem muda de um quadro para o seguinte, de t0 a t1: {quadro: mudança}. Imagem inteira, pequena e
    cinza (cabeça, mão e cabelo contam juntos)."""
    i0, i1 = max(int(round(t0 * fps_src)) - 1, 0), int(round(t1 * fps_src))
    cap.set(cv2.CAP_PROP_POS_FRAMES, i0)
    m, ant = {}, None
    for i in range(i0, i1 + 1):
        ok, f = cap.read()
        if not ok:
            break
        g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (96, 96), interpolation=cv2.INTER_AREA).astype(np.float32)
        if ant is not None:
            m[i] = float(np.abs(g - ant).mean())
        ant = g
    return m


def ajustar_bordas(segs, narr, rms, palavras=None):
    """O porquê micro de cada borda, medido nos 8 cortes do modelo (11/12), quadro a quadro:
    - SAÍDA: quem fala termina a frase e logo sai da pose (vira a cabeça, mexe a mão, relaxa). O editor corta no fim
      da voz OU no começo desse movimento, o que vier primeiro: nos 3 cortes em que ela já se mexia, o modelo cortou a
      cauda fraca da última sílaba em vez de mostrar o movimento. Só puxa até 0,15 s (a palavra nunca perde mais).
    - ENTRADA: 2 quadros antes da voz, depois da respiração. Exceção: se a mão começa um gesto grande antes de falar
      ("Olhe nesse resultado"), entra com a mão ainda parada, para o gesto aparecer inteiro (entrar no meio do gesto é
      um pulo). Mexer a cabeça ao respirar não conta como gesto.
    - Corte ESCONDIDO: as duas regras juntas dão o "corte na ação": sai quando o movimento começa e volta no outro
      trecho também com movimento, ou com ela parada nos dois lados. Devolve a duração total (os t0 são refeitos)."""
    forte = rms > limiar_voz(rms, VOZ_FORTE)

    def fala_entre(t0, t1, ate):
        """Há palavra dita entre t0 e t1 (de uma que acabou antes de `ate`)? A respiração pode; palavra não. Sem a lista
        de palavras: qualquer som forte conta (14/12: o iPhone grava a respiração tão forte quanto a fala)."""
        if palavras is None:
            return forte[int(t0 / 0.01):int(t1 / 0.01)].any()
        for w in palavras:
            if w["e"] > ate + 0.02:
                break
            a_, b_ = max(w["s"] - 0.1, t0), min(w["e"] + 0.1, t1)
            if b_ > a_ and forte[int(a_ / 0.01):int(np.ceil(b_ / 0.01))].any():
                return True
        return False

    cap = cv2.VideoCapture(str(narr))
    fps_src = cap.get(cv2.CAP_PROP_FPS) or FPS
    sobe, janela, folga = GESTO
    for k, s in enumerate(segs):
        m = movimento(cap, s["ini"] - janela - 0.1, s["fim"] + 0.12, fps_src)
        if not m:
            continue
        q_ini, q_fim = int(round(s["ini"] * FPS)), int(round(s["fim"] * FPS))  # primeiro quadro / primeiro que sai
        fala = [v for q, v in m.items() if q_ini + 3 <= q < q_fim - 5]
        if len(fala) < 8:
            continue
        normal = float(np.median(fala))
        maiores = float(np.percentile(fala, 90))
        # saída: ela começa a se mexer na cauda fraca da voz → corta no começo do movimento (nunca antes da parte forte)
        q_forte = int(round(min(s.get("fim_forte", s["fim"]), s["fim"]) * FPS))
        base = float(np.median([m[q] for q in range(q_forte - 10, q_forte - 2) if q in m] or [normal]))
        for q in range(q_forte - 2, q_fim + 1):
            v = [m.get(q + j) for j in range(3)]
            if None in v:
                break
            if v[0] >= MEXE * base and v[1] >= v[0] and v[2] >= v[0]:
                novo = max(q, q_forte) / FPS  # fica até o quadro antes do movimento aparecer
                if novo < s["fim"] - 1e-6 and novo - s["ini"] > 0.3:
                    print("  sai %d quadro(s) antes em %.2f s do bruto: ela começa a se mexer no fim da voz."
                          % (round((s["fim"] - novo) * FPS), s["fim"]))
                    s["fim"] = novo
                break
        # entrada: gesto grande feito antes de falar → entra com ela ainda parada (o gesto aparece inteiro)
        q_voz = int(round((s["ini"] + ENTRA) * FPS))
        q_gesto = q_voz - 3
        q_jan = q_voz - int(round(janela * FPS))
        antes = [m[q] for q in range(q_jan, q_gesto) if q in m]
        grande = q_gesto in m and m[q_gesto] >= sobe * normal
        parado = min(antes) if antes else None
        saiu_parada = (not grande and q_gesto in m and parado is not None and parado <= PARADA * normal
                       and m[q_gesto] >= max(2 * normal, maiores))
        if grande or saiu_parada:
            g = q_gesto
            if grande:
                while g - 1 in m and g - 1 >= q_jan and m[g - 1] <= m[g]:
                    g -= 1
            else:  # volta até o quadro em que ela ainda estava parada (o vale da curva tem tremido: não para nele)
                while g - 1 in m and g - 1 >= q_jan and m[g] > 2 * parado:
                    g -= 1
            ini_novo = g / FPS
            limite = segs[k - 1]["fim"] if k else 0.0
            sem_fala = not fala_entre(ini_novo, s["ini"], s["ini"])
            if q_ini - g >= folga and ini_novo >= limite and sem_fala:
                print("  entra %d quadros antes em %.2f s do bruto: gesto antes da fala (aparece inteiro)."
                      % (q_ini - g, s["ini"]))
                s["ini"] = ini_novo
    cap.release()
    t0 = 0.0
    for s in segs:
        s["t0"] = round(t0, 4)
        t0 += s["fim"] - s["ini"]
    return t0


def corte_silencio(rms, a, b):
    """Quanto silêncio sobra na emenda (fim da voz do trecho a + começo da voz do trecho b), em segundos do bruto."""
    v = rms > limiar_voz(rms)
    k = int(a["fim"] / 0.01) - 1
    s1 = 0
    while k > 0 and not v[k]:
        s1, k = s1 + 1, k - 1
    k = int(b["ini"] / 0.01)
    s2 = 0
    while k < len(v) and not v[k]:
        s2, k = s2 + 1, k + 1
    return (s1 + s2) * 0.01


def quadro(clip, t):
    cap = cv2.VideoCapture(str(clip))
    cap.set(cv2.CAP_PROP_POS_FRAMES, max(int(round(t * FPS)), 0))
    ok, f = cap.read()
    cap.release()
    return f if ok else None


def pulo_da_cabeca(clip, t):
    """(quanto o nariz anda / largura, quanto o rosto muda de tamanho) entre o último quadro antes do corte e o
    primeiro depois (t em fala.mp4); None se o rosto não aparece."""
    import rosto as R
    med = []
    for tt in (t - 1 / FPS, t):
        f = quadro(clip, tt)
        P = R.achar(f)[0] if f is not None else None
        if P is None:
            return None
        med.append((P[1, :2], float(np.hypot(*(P[10, :2] - P[152, :2]))), f.shape[1]))
    (n1, f1, w), (n2, f2, _) = med
    return round(float(np.hypot(*(n2 - n1)) / w), 3), round(abs(f2 / f1 - 1), 3)


def folha_dos_cortes(clip, segs, destino):
    """Uma linha por corte: 3 quadros antes e 3 depois, com o tempo e se é visível ou escondido."""
    linhas = []
    for k in range(1, len(segs)):
        t = segs[k]["t0"]  # em fala.mp4 (velocidade normal); o rótulo mostra o tempo no vídeo
        cel = []
        for d in (-3, -2, -1, 0, 1, 2):
            f = quadro(clip, t + d / FPS)
            if f is None:
                f = np.zeros((1920, 1080, 3), np.uint8)
            h, w = f.shape[:2]
            f = cv2.resize(f[int(h * 0.12):int(h * 0.62)], (200, int(200 * h * 0.5 / w)), interpolation=cv2.INTER_AREA)
            if d == 0:
                cv2.rectangle(f, (0, 0), (f.shape[1] - 1, f.shape[0] - 1), (0, 0, 255), 3)
            cel.append(f)
        linha = np.hstack(cel)
        txt = "%s  %s" % (tc(segs[k]["t"]), "VISIVEL (troca o zoom)" if segs[k]["visivel"] else "escondido")
        cv2.putText(linha, txt, (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 4)
        cv2.putText(linha, txt, (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 1)
        linhas.append(linha)
    if linhas:
        salvar_imagem(str(destino), np.vstack(linhas), [cv2.IMWRITE_JPEG_QUALITY, 85])


if __name__ == "__main__":
    main()
