"""Traços pontilhados desenhados "com caneta" por cima das fotos, em DUAS fases, como no vídeo de referência
(medido quadro a quadro em 11/12; references/conceito.md):

FASE 1 – diagnóstico, na foto de PERFIL puro (pontos de perfil.py, pela silhueta; tudo em D = subnasal até mento):
  linha    vertical solta, do pé do nariz até abaixo do queixo, um pouco à frente do subnasal: mostra que lábio e
           queixo ficam atrás dela. Desenha de cima para baixo.
  queixo   contorno colado na pele: da frente do queixo desce, contorna o fundo e volta por baixo dele.
  labios   contorno dos lábios: da borda de cima do lábio superior até o canto da boca e de volta à borda de baixo do
           lábio inferior (um ">" deitado sobre os lábios).

FASE 2 – tratamento, numa FOTO de frente ou de 3/4 da paciente, calma (pontos de rosto.py, MediaPipe). Cada área é
desenhada com a anatomia do estilo contorno da antes-depois (alvo.py, copiado de lá; pedido do dono em 11/12: "lá a
marcação era muito melhor"), linha tracejada fina que se desenha como caneta. De frente, nos dois lados ao mesmo tempo:
  queixo     a borda do queixo, por fora do rosto
  labios     o contorno da boca
  malar      o triângulo da maçã do rosto (do lado do nariz até perto da têmpora)
  mandibula  da orelha, desce, faz o ângulo e segue reta até perto do queixo

Tipo "lousa" (segunda referência): os desenhos vêm de lousa.py, com linha cheia em vez de tracejada.
Tipo "dividido" (terceira referência): os desenhos vêm de dividido.py, tracejado miúdo, só no antes de perfil.

Opção `forma: "seta"`: as setas do modelo (assets/marcas_3q.json, levadas ao rosto por afim). Sem foto de frente
nem de 3/4, a fase 2 cai na foto de perfil (setas na frente do queixo e dos lábios, malar e mandíbula por proporção).
"""
import json
from pathlib import Path

import cv2
import numpy as np

import alvo
from comum import PONTO_RAIO, TRACO_ESPESSURA, TRACO_RISCO, TRACO_RISCO_3Q, TRACO_VAO, TRACO_VAO_3Q

MOLDE = Path(__file__).resolve().parent.parent / "assets" / "marcas_3q.json"
_molde = None

# tipo do traço -> duração padrão em segundos e curva de entrada (medidas no modelo: a seta surge num quadro só)
PADRAO = {
    "linha": (1.07, "suave"), "contorno_queixo": (0.80, "suave"), "contorno_labios": (0.85, "suave"),
    "seta": (0.0, "linear"), "arco": (0.90, "suave"), "mandibula": (1.05, "suave"),
    "area_queixo": (0.70, "suave"), "area_labios": (0.70, "suave"),  # 0,7 s: o tempo de traço da antes-depois
    "area_malar": (0.90, "suave"), "area_mandibula": (1.05, "suave"),
}


def tipo_do_traco(area, forma, pontos):
    """Qual desenho sai para a área pedida, conforme a foto (perfil ou 3/4)."""
    malha = pontos.get("tipo") == "malha"
    if area == "linha":
        return "linha"
    if malha and area in ("queixo", "labios", "malar", "mandibula") and forma != "seta":
        return "area_" + area
    if area in ("queixo", "labios"):
        f = forma or ("seta" if malha else "contorno")
        return "seta" if f == "seta" else "contorno_" + area
    if area == "malar":
        return "arco"
    if area == "mandibula":
        return "mandibula"
    raise SystemExit("Área de traço desconhecida: %s" % area)


def curva(nome, u):
    u = float(np.clip(u, 0.0, 1.0))
    if nome == "entra":      # começa devagar e acelera
        return u ** 2.2
    if nome == "suave":      # smoothstep
        return u * u * (3 - 2 * u)
    if nome == "seno":       # sai devagar, acelera e pousa (medido no modelo do simetria, 13/12)
        return 0.5 - 0.5 * np.cos(np.pi * u)
    return u


def _v(p):
    return np.array(p, dtype=float)


def _gira(v, graus):
    a = np.radians(graus)
    return _v([v[0] * np.cos(a) - v[1] * np.sin(a), v[0] * np.sin(a) + v[1] * np.cos(a)])


def ponta_de_seta(ponta, direcao, braco, abertura=38.0):
    """O V que fecha a seta: duas hastes abertas para trás da ponta (medido no modelo: ±38 graus)."""
    atras = -direcao / (np.linalg.norm(direcao) + 1e-9)
    return np.array([ponta + _gira(atras, abertura) * braco, ponta, ponta + _gira(atras, -abertura) * braco])


def bezier(p0, p1, p2, p3, n=36):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


def alisar(pts, k=4):
    pts = np.asarray(pts, float)
    if len(pts) < 3:
        return pts
    out = np.array([pts[max(0, i - k):i + k + 1].mean(0) for i in range(len(pts))])
    out[0], out[-1] = pts[0], pts[-1]
    return out


def chaikin(pts, vezes=2):
    pts = np.asarray(pts, float)
    for _ in range(vezes):
        q = [pts[0]]
        for a, b in zip(pts[:-1], pts[1:]):
            q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        q.append(pts[-1])
        pts = np.array(q)
    return pts


def deslocar(pts, dist, dentro):
    """Desloca a curva para FORA (longe do ponto `dentro`) por `dist`."""
    pts = np.asarray(pts, float)
    tg = np.gradient(pts, axis=0)
    tg /= (np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9)
    n = np.stack([-tg[:, 1], tg[:, 0]], 1)
    sinal = np.sign(np.sum(n * (pts - dentro), 1))
    sinal[sinal == 0] = 1
    return pts + n * sinal[:, None] * dist


# ---------------------------------------------------------------- fase 1: perfil
def vetores(d):
    """frente (para onde o nariz aponta), trás, baixo, cima."""
    frente = _v([-1.0, 0.0]) if d["olhando"] == "esquerda" else _v([1.0, 0.0])
    baixo = _v([0.0, 1.0])
    return frente, -frente, baixo, -baixo


def pontos_do_rosto(d, ajustes=None):
    P = {k: _v(v) for k, v in d["pontos"].items()}
    for k, v in (ajustes or {}).items():
        if k in P:
            P[k] = _v(v)
    return P, float(d["D"])


def silhueta_x(d, y):
    c = np.array(d["contorno"], float)
    c = c[np.argsort(c[:, 1])]
    return float(np.interp(y, c[:, 1], c[:, 0]))


def labios_perfil(d, P, D):
    """Os lábios no perfil como o dono desenhou (14/12), um pouco por fora da pele e nunca no buço:
    o arco de cima sai da frente do lábio de cima (onde ele mais sai) e desce pela borda de cima dele até o canto da
    boca (0,22 D atrás e 0,08 D abaixo da boca); o de baixo vai pela borda de baixo do lábio inferior, da frente
    (0,055 D atrás e abaixo da ponta dele) para trás, e sobe no fim até perto do canto (0,28 D atrás e 0,17 D abaixo
    da boca). Medido no desenho dele, em D (subnasal até o fundo do queixo)."""
    frente, tras, baixo, cima = vetores(d)
    sup, est, inf = P["labio_sup"], P["estomio"], P["labio_inf"]
    ys = np.linspace(sup[1], est[1], 24)
    xs = np.array([silhueta_x(d, y) for y in ys])
    k = int(np.argmax(xs * frente[0]))   # onde o lábio de cima mais sai para a frente
    a0 = _v([xs[k], ys[k]]) + frente * 0.008 * D
    a1 = est + tras * 0.22 * D + baixo * 0.08 * D
    cima_ = chaikin(np.array([a0, 0.5 * (a0 + a1) + cima * 0.01 * D, a1]), 3)
    b0 = inf + tras * 0.055 * D + baixo * 0.055 * D
    b1 = est + tras * 0.28 * D + baixo * 0.17 * D
    baixo_ = chaikin(np.array([b0, 0.5 * (b0 + b1) + baixo * 0.054 * D, b1]), 3)
    return cima_, baixo_


def perfil(area, tipo, d, ajustes=None):
    P, D = pontos_do_rosto(d, ajustes)
    frente, tras, baixo, cima = vetores(d)
    nariz, sub, mento = P["ponta_nariz"], P["subnasal"], P["mento"]
    if tipo == "linha":  # medido: 0,064 D à frente do subnasal, do subnasal até 0,16 D abaixo do mento
        x = sub[0] + frente[0] * 0.064 * D
        return [(np.array([[x, sub[1]], [x, mento[1] + 0.16 * D]]), 1.0)]
    if tipo == "contorno_labios":  # 14/12 (dono, desenho): dois arcos, o de cima e o de baixo (antes: um ">")
        sup_, inf_ = labios_perfil(d, P, D)
        return [(sup_, 0.55), (inf_, 0.45)]
    if tipo == "contorno_queixo":  # colado na pele: da frente do queixo, por baixo, até 0,56 D atrás do mento
        b = np.array(d.get("borda_queixo") or [], float)
        y0 = sub[1] + 0.87 * D
        if len(b) < 5:  # foto antiga sem a borda: só a silhueta da frente
            c = np.array([p for p in d["contorno"] if y0 <= p[1] <= mento[1] + 0.1 * D], float)
            return [(deslocar(alisar(c, 6), 0.07 * D, mento + tras * 0.5 * D + cima * 0.6 * D), 1.0)]
        atras_do_mento = (b[:, 0] - mento[0]) * tras[0]
        sel = (b[:, 1] >= y0 - 0.02 * D) & (atras_do_mento <= 0.56 * D)
        c = b[sel] if sel.sum() >= 5 else b
        c = alisar(c, 3)
        return [(deslocar(c, 0.07 * D, mento + tras * 0.5 * D + cima * 0.6 * D), 1.0)]
    # fase 2 sem foto de 3/4: adaptação no próprio perfil
    if tipo == "seta":
        if area == "queixo":
            ponta = P["pogonio"] + frente * 0.12 * D + baixo * 0.10 * D
            s = (tras * 0.6 + cima * 0.8)
        else:
            ponta = P["estomio"] + frente * 0.13 * D
            s = (tras * 0.89 + cima * 0.45)
        s /= np.linalg.norm(s)
        L = 0.45 * D
        return [(np.array([ponta - s * L, ponta]), 0.7), (ponta_de_seta(ponta, s, 0.34 * L), 0.3)]
    if tipo == "arco":  # da bochecha (abaixo do olho) subindo para trás até a têmpora
        olho = nariz + tras * 0.75 * D + cima * 0.55 * D
        p0 = olho + baixo * 0.55 * D + tras * 0.15 * D
        p3 = olho + tras * 1.05 * D + cima * 0.35 * D
        arco = bezier(p0, p0 + tras * 0.45 * D, p3 + baixo * 0.35 * D, p3)
        fim = arco[-1] - arco[-4]
        return [(arco, 0.8), (ponta_de_seta(arco[-1], fim, 0.20 * np.linalg.norm(p3 - p0), 40), 0.2)]
    if tipo == "mandibula":  # do lóbulo da orelha pela borda da mandíbula, sem ponta
        orelha = mento + tras * 1.75 * D + cima * 0.85 * D
        angulo = orelha + baixo * 0.45 * D + frente * 0.05 * D
        fim = angulo + (mento + tras * 0.2 * D - angulo) * 0.55
        return [(chaikin(np.array([orelha, angulo, fim]), 3), 1.0)]
    raise SystemExit("Traço %s não existe na foto de perfil." % tipo)


# ---------------------------------------------------------------- fase 2: 3/4
def molde():
    global _molde
    if _molde is None:
        _molde = json.loads(MOLDE.read_text(encoding="utf-8"))
    return _molde


def afim(origem, destino):
    """Transformação afim (2x3) que leva os pontos de origem nos de destino (mínimos quadrados)."""
    o = np.hstack([origem, np.ones((len(origem), 1))])
    A, *_ = np.linalg.lstsq(o, destino, rcond=None)
    return A.T


def levar(marca, d, ajustes=None):
    """Os pontos de uma marca do modelo levados para o rosto da foto (malha de rosto.py)."""
    m = molde()
    mk = m["marcas"][marca]
    malha = np.array(d["malha"], float)
    for k, v in (ajustes or {}).items():  # ajuste por índice do MediaPipe: {"152": [x, y]}
        if str(k).isdigit() and int(k) < len(malha):
            malha[int(k)] = _v(v)
    esp = m["espelho"]
    mesmo_lado = d["lado"] == m["lado"]
    anc = mk["ancoras"]
    alvo = [a if mesmo_lado else esp[a] for a in anc]
    A = afim(np.array(m["malha"], float)[anc], malha[alvo])
    pts = np.array(mk["pontos"], float)
    return pts @ A[:, :2].T + A[:, 2]


def tres_quartos(area, tipo, d, ajustes=None):
    m = molde()
    if tipo == "seta":
        cauda, ponta = levar("seta_" + area, d, ajustes)
        s = ponta - cauda
        L = np.linalg.norm(s)
        return [(np.array([cauda, ponta]), 0.7), (ponta_de_seta(ponta, s, m["seta"]["braco"] * L, m["seta"]["abertura"]), 0.3)]
    if tipo == "arco":
        arco = chaikin(alisar(levar("malar", d, ajustes), 2), 2)
        corda = np.linalg.norm(arco[-1] - arco[0])
        fim = arco[-1] - arco[-6]
        return [(arco, 0.8), (ponta_de_seta(arco[-1], fim, m["arco"]["braco"] * corda, m["arco"]["abertura"]), 0.2)]
    if tipo == "mandibula":
        return [(chaikin(alisar(levar("mandibula", d, ajustes), 2), 2), 1.0)]
    raise SystemExit("Traço %s não existe na foto de 3/4 (o diagnóstico vai na foto de perfil)." % tipo)


# ---------------------------------------------------------------- fase 2 como na antes-depois
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152,
        148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
LABIOS = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291, 375, 321, 405, 314, 17, 84, 181, 91, 146]


def malha3(d, ajustes=None):
    """Os 478 pontos (x, y, z) da foto, com os ajustes do mapa ("152": [x, y])."""
    P = np.array(d["malha"], float)
    if "z" not in d:
        raise SystemExit("Pontos sem profundidade: rode `cn.py preparar <pasta>` de novo.")
    for k, v in (ajustes or {}).items():
        if str(k).isdigit():
            P[int(k)] = v
    return np.column_stack([P, np.array(d["z"], float)])


def lado_frente(P):
    """Lado visível, para onde o rosto olha, se está de frente e a unidade u (copiado de mapa.py da antes-depois)."""
    zR = P[[234, 93, 132, 116, 123, 147, 205], 2].mean()
    zL = P[[454, 323, 361, 345, 352, 376, 425], 2].mean()
    lado = "R" if zR < zL else "L"
    desvio = P[1, 0] - P[OVAL, 0].mean()
    u = np.linalg.norm(P[10, :2] - P[152, :2]) * 0.1
    frente = 1.0 if desvio >= 0 else -1.0
    frontal = abs(desvio) < 0.5 * u
    if frontal:
        lado = "R" if P[234, 0] < P[454, 0] else "L"
        borda = 234 if lado == "R" else 454
        frente = 1.0 if P[borda, 0] > P[1, 0] else -1.0
    return lado, frente, frontal, u


def suavizar(pts, fechado=False):
    """Curva que passa pelos pontos (Catmull-Rom), como a antes-depois desenha os contornos."""
    pts = [np.asarray(p, float) for p in pts]
    if fechado:
        pts = pts + [pts[0]]
    if len(pts) < 3:
        return np.array([pts[0] + (pts[-1] - pts[0]) * t for t in np.linspace(0, 1, 24)])
    ext = ([pts[-2]] if fechado else [2 * pts[0] - pts[1]]) + pts + ([pts[1]] if fechado else [2 * pts[-1] - pts[-2]])
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for t in np.linspace(0, 1, 10, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1])
    return np.array(out)


def reta_densa(pts):
    pts = np.array(pts, float)
    return np.vstack([np.linspace(a, b, 20) for a, b in zip(pts[:-1], pts[1:])])


def area_como_antes_depois(area, d, ajustes=None):
    """Caminhos da área no estilo contorno da antes-depois. De frente, o lado de lá entra junto (peso 0 = ao mesmo
    tempo que o caminho anterior)."""
    P = malha3(d, ajustes)
    lado, fx, frontal, u = lado_frente(P)
    lados = [(lado, fx)] + ([("L" if lado == "R" else "R", -fx)] if frontal else [])
    if area == "queixo":
        return [(suavizar(alvo.queixo(P, lado, fx, u, frontal)), 1.0)]
    if area == "labios":
        boca = [P[i, :2] for i in LABIOS]
        c = np.mean(boca, axis=0)
        return [(suavizar([c + (q - c) * 1.06 for q in boca], fechado=True), 1.0)]
    out = []
    for i, (ld, _) in enumerate(lados):
        if area == "malar":
            tri = alvo.malar(P, ld, u)
            # 11/12, pedido do dono: "o triângulo do malar precisa ficar menor, tá muito grande". Encolhe em volta
            # do próprio centro (fica no osso da maçã); alvo.py segue igual ao da antes-depois.
            meio = np.mean(tri, axis=0)
            tri = [meio + (q - meio) * MALAR_TAMANHO for q in tri]
            out.append((reta_densa(tri + [tri[0]]), 1.0 if i == 0 else 0.0))
        else:
            out.append((suavizar(alvo.mandibula(P, ld, u, frontal)), 1.0 if i == 0 else 0.0))
    return out


MALAR_TAMANHO = 0.6   # o triângulo da antes-depois ficou grande neste vídeo (11/12)


PERFIL_PROPRIAS = ("linha", "queixo", "labios", "malar", "mandibula")   # o que o tipo perfil desenha sozinho


def reserva(area, d, ajustes=None, forma=None, fase=None, tipo_video="canto"):
    """14/12 (dono: "todo estilo deveria saber desenhar tudo"): a área que o tipo do vídeo não tem, ou não tem neste
    ângulo de foto, vem da forma já aprovada em outro tipo. Só a forma vem de lá: a caneta (espessura, tracejado, cor)
    continua a do tipo do vídeo, porque a montagem desenha sempre com TR.caneta(tipo do vídeo). O 2º valor diz de onde
    veio a forma, para a montagem achar o tempo do desenho (render._tracos).
      frente ou 3/4: canto (as 12 áreas desenhadas pelo dono), depois lousa (Botox)
      perfil:        perfil (linha, queixo, lábios, malar, mandíbula; maçã = malar), depois dividido (nariz)"""
    if d.get("tipo") == "malha":
        import canto
        if forma is None and area in canto.AREA_BRANCA:   # como no canto: a área branca da antes-depois
            a = canto.AREA_BRANCA[area]
            return area_como_antes_depois(a, d, ajustes), "area_" + a
        if area in canto.FORMA:
            tv = tipo_video if tipo_video in ("canto", "cartao", "simetria") else "canto"
            return canto.caminhos(area, forma if forma in (None, canto.FORMA[area]) else None, d, ajustes, tv), "canto"
        import lousa
        if area in lousa.AREAS:
            return lousa.caminhos(area, fase or "tratamento", d, ajustes), "lousa"
        raise SystemExit("Área %s desconhecida. Na foto de frente ou de 3/4 as áreas são: %s."
                         % (area, ", ".join(sorted(set(canto.FORMA) | set(lousa.AREAS)))))
    a = "malar" if area == "maca" else area
    if a in PERFIL_PROPRIAS:
        tipo = tipo_do_traco(a, forma if forma in (None, "contorno", "seta") else None, d)
        return perfil(a, tipo, d, ajustes), tipo
    import dividido
    if area in dividido.AREAS:
        return dividido.caminhos(area, d, ajustes), "dividido"
    raise SystemExit("A área %s é da frente do rosto e não aparece no perfil: na palavra dela, ponha na tela a foto de "
                     "frente ou de 3/4 (cena de foto). No perfil as áreas são: %s, nariz."
                     % (area, ", ".join(PERFIL_PROPRIAS)))


def construir(area, d, ajustes=None, forma=None, estilo=None, fase=None):
    """Lista de (caminho Nx2 em px da foto, peso de tempo) para a área, e o tipo do traço. No estilo "lousa" os
    caminhos vêm de lousa.py (o peso já é o tempo em segundos) e o tipo é "lousa". Área que o tipo não tem: reserva()."""
    malha = d.get("tipo") == "malha"
    if estilo == "lousa":
        import lousa
        if malha and area == "bigode" and forma == "triangulo":
            # O exemplo de Narração da biblioteca usa o triângulo curto mesmo ao descrever a queixa.
            return lousa.caminhos(area, "triangulo", d, ajustes), "lousa"
        if malha and area in lousa.AREAS:
            return lousa.caminhos(area, fase or "tratamento", d, ajustes), "lousa"
        return reserva(area, d, ajustes, forma, fase, "lousa")
    if estilo == "dividido":
        import dividido
        if not malha and area in dividido.AREAS:
            return dividido.caminhos(area, d, ajustes), "dividido"
        return reserva(area, d, ajustes, forma, fase, "dividido")
    tipo_video = estilo
    if estilo in ("cartao", "simetria"):   # forma própria do tipo, se o módulo dele tiver; senão a do canto
        import importlib
        mod = importlib.import_module(estilo)
        if hasattr(mod, "caminhos"):
            return mod.caminhos(area, forma, d, ajustes), estilo
        estilo = "canto"
    if estilo == "canto":
        import canto
        if forma is not None or area not in canto.AREA_BRANCA:
            if malha and area in canto.FORMA:
                return canto.caminhos(area, forma, d, ajustes, tipo_video), "canto"
            return reserva(area, d, ajustes, forma, fase, tipo_video)
        area = canto.AREA_BRANCA[area]   # o mesmo desenho do tipo perfil na foto de frente/3/4
    if area not in PERFIL_PROPRIAS:
        return reserva(area, d, ajustes, forma, fase, tipo_video or "canto")
    tipo = tipo_do_traco(area, forma, d)
    if tipo.startswith("area_"):
        return area_como_antes_depois(area, d, ajustes), tipo
    if d.get("tipo") == "malha":
        return tres_quartos(area, tipo, d, ajustes), tipo
    return perfil(area, tipo, d, ajustes), tipo


# ---------------------------------------------------------------- desenho
def _comprimentos(pts):
    seg = np.hypot(*np.diff(pts, axis=0).T)
    return np.concatenate([[0.0], np.cumsum(seg)])


# Caneta: o jeito do traço de cada tipo (13/12: medido quadro a quadro em cada modelo). Cada tipo pode ter um CANETA no
# seu módulo (tracos.CANETA_PERFIL para o tipo perfil) com as chaves abaixo; o que faltar vem do padrão, que é o traço de
# antes de 13/12. Medidas em px da tela (1080 de largura).
#   risco, vao, esp: tamanho do risquinho, do vão e espessura; vao 0 = linha cheia
#   ponta: "redonda" (risquinho com as pontas redondas do OpenCV, que somam a espessura ao risco) ou "reta" (risquinho
#          retangular: o que se vê é o risco)
#   inteiro: cada risquinho surge inteiro quando a caneta chega nele (o "tic-tic" do modelo), em vez de crescer
#   encolhe: caminho curto encolhe o padrão para caber ao menos 5 riscos
#   afina: (começo, fim) em fração do caminho em que a espessura vai de zero ao cheio (ponta de caneta)
#   sombra: sombra escura embaixo do traço (nenhum modelo tem; o padrão antigo tinha 0,18)
#   cor: cor do traço (BGR); opac: opacidade; raio: raio dos pontinhos (Botox, olheira)
# Um caminho pode trazer no 3º item um dict com chaves da caneta só para ele (ex.: {"vao": 0, "opac": 0.6}) e, nele,
# "jeito": "pontos". Caminho de um ponto só = o pontinho da caneta pousada (aparece na fatia de tempo dele e fica).
CANETA_PADRAO = {"risco": TRACO_RISCO, "vao": TRACO_VAO, "esp": TRACO_ESPESSURA, "ponta": "redonda", "inteiro": False,
                 "encolhe": True, "afina": (0.0, 0.0), "sombra": 0.18, "cor": (255, 255, 255), "opac": 0.93,
                 "raio": None}
CANETA_PERFIL = {}
_MODULO_CANETA = {"lousa": "lousa", "dividido": "dividido", "canto": "canto", "cartao": "cartao",
                  "simetria": "simetria", "par": "par"}


def caneta(tipo):
    """A caneta do tipo: CANETA do módulo do tipo por cima do padrão."""
    c = dict(CANETA_PADRAO)
    if tipo == "dividido":   # o tracejado miúdo de antes de 13/12
        from comum import TRACO_DIVIDIDO
        c["risco"], c["vao"], c["esp"] = TRACO_DIVIDIDO
    if tipo == "perfil":
        c.update(CANETA_PERFIL)
    elif tipo in _MODULO_CANETA:
        import importlib
        c.update(getattr(importlib.import_module(_MODULO_CANETA[tipo]), "CANETA", {}))
    return c


def _fita(mascara, xs, ys, ws, valor):
    """Risquinho de ponta reta: a faixa em volta da polilinha (xs, ys) com a espessura ws em cada ponto."""
    p = np.stack([xs, ys], 1)
    if len(p) < 2:
        return
    d = np.gradient(p, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    w = (np.asarray(ws, float) / 2)[:, None]
    poli = np.vstack([p + n * w, (p - n * w)[::-1]])
    cv2.fillPoly(mascara, [(poli * 16).astype(np.int32).reshape(-1, 1, 2)], int(valor), cv2.LINE_AA, 4)


def pontilhar(mascara, pts, frac, risco=TRACO_RISCO, vao=TRACO_VAO, espessura=TRACO_ESPESSURA, ponta="redonda",
              inteiro=False, encolhe=True, afina=(0.0, 0.0), valor=255):
    """Desenha na máscara o pontilhado da polilinha `pts` (px da tela) até a fração `frac` do comprimento.
    Os risquinhos começam sempre no início do caminho, então ao crescer `frac` eles aparecem em ordem (efeito de caneta)."""
    pts = np.asarray(pts, dtype=float)
    if len(pts) < 2 or frac <= 0:
        return
    cum = _comprimentos(pts)
    total = cum[-1]
    if total < 1:
        return
    lim = frac * total
    if encolhe:
        k = float(np.clip(total / (5 * (risco + vao)), 0.5, 1.0))  # caminho curto (lábios de perfil): ao menos 5 riscos
        risco, vao = risco * k, vao * k
    passo = risco + vao
    novo = ponta != "redonda" or inteiro or any(afina) or valor != 255
    if not novo:
        esp = max(1, int(round(espessura)))
        a = 0.0
        while a < lim:
            b = min(a + risco, lim)
            if b - a >= 0.5:
                meio = [i for i in range(1, len(pts) - 1) if a < cum[i] < b]
                xs = np.interp([a] + [cum[i] for i in meio] + [b], cum, pts[:, 0])
                ys = np.interp([a] + [cum[i] for i in meio] + [b], cum, pts[:, 1])
                seg = (np.stack([xs, ys], 1) * 16).astype(np.int32).reshape(-1, 1, 2)
                cv2.polylines(mascara, [seg], False, 255, esp, cv2.LINE_AA, 4)
            a += passo
        return
    a0, a1 = float(afina[0]) * total, float(afina[1]) * total

    def largura(s):
        f = np.ones_like(s)
        if a0 > 0:
            f = np.minimum(f, s / a0)
        if a1 > 0:
            f = np.minimum(f, (total - s) / a1)
        return espessura * np.clip(f, 0.0, 1.0)

    a = 0.0
    while a < lim and a < total:
        b = min(a + (risco if vao > 0 else total), total)
        if inteiro and vao > 0:
            if a + 0.5 * (b - a) > lim:   # o risquinho só aparece, inteiro, quando a caneta passa do meio dele
                break
        else:
            b = min(b, lim)
        if b - a >= 0.5:
            ss = np.concatenate([[a], cum[(cum > a) & (cum < b)], [b]])
            if len(ss) < 6:
                ss = np.linspace(a, b, 6)
            xs, ys = np.interp(ss, cum, pts[:, 0]), np.interp(ss, cum, pts[:, 1])
            ws = largura(ss)
            if ponta == "redonda":
                for x, y, w in ((xs[0], ys[0], ws[0]), (xs[-1], ys[-1], ws[-1])):
                    if w > 0.3:
                        cv2.circle(mascara, (int(x * 16), int(y * 16)), int(w / 2 * 16), int(valor), -1, cv2.LINE_AA, 4)
            _fita(mascara, xs, ys, ws, valor)
        if vao <= 0:
            break
        a += passo


def desenhar(mascara, caminhos, u, matriz, tres_q=False, continuo=False, fora=(), traco=None, raio=None, caneta=None):
    """Desenha os caminhos de um traço no progresso u (0..1). Cada caminho ocupa a fatia de tempo do seu peso; peso 0
    = desenha junto com o anterior (os dois lados do rosto); caminho None = pausa da caneta. `fora`: índices dos
    caminhos já apagados (tipo lousa). `continuo`: linha cheia em vez de tracejada. `traco`: (risco, vão, espessura)
    no lugar do padrão (tipo dividido: tracejado miúdo). Caminho com "pontos" no fim: cada
    ponto surge na sua vez (Botox). `raio`: raio dos pontinhos (tipo canto). Como a antes-depois: desenhado em dobro
    e reduzido."""
    total = sum(c[1] for c in caminhos if c[1] > 0) or 1.0
    ini, loc, partes = 0.0, 0.0, []
    for k, c in enumerate(caminhos):
        pts, peso = c[0], c[1]
        if peso > 0:
            fim = ini + peso / total
            loc = (u - ini) / (fim - ini)
            ini = fim
        if pts is None or k in fora or loc <= 0:
            continue
        partes.append((np.asarray(pts, float) @ matriz[:, :2].T + matriz[:, 2], min(loc, 1.0), c[2] if len(c) > 2 else "linha"))
    if not partes:
        return
    tudo = np.vstack([p for p, _, _ in partes])
    m = 12
    hh, ww = mascara.shape[:2]
    x0, y0 = max(int(tudo[:, 0].min()) - m, 0), max(int(tudo[:, 1].min()) - m, 0)
    x1, y1 = min(int(tudo[:, 0].max()) + m, ww), min(int(tudo[:, 1].max()) + m, hh)
    if x1 <= x0 or y1 <= y0:
        return
    dobro = np.zeros(((y1 - y0) * 2, (x1 - x0) * 2), np.uint8)
    for tela, frac, jeito in partes:
        local = (tela - [x0, y0]) * 2
        cn = None
        if isinstance(jeito, dict):   # caneta só deste caminho, por cima da do tipo
            cn = dict(caneta or CANETA_PADRAO)
            cn.update({k: v for k, v in jeito.items() if k != "jeito"})
            jeito = jeito.get("jeito", "linha")
        elif caneta is not None:
            cn = caneta
        valor = int(round(255 * (cn["opac"] / caneta["opac"] if cn is not None and caneta and caneta.get("opac") else 1.0)))
        valor = int(np.clip(valor, 1, 255))
        if jeito == "pontos":
            n = int(np.ceil(frac * len(local) - 1e-6))
            rr = raio or (cn or {}).get("raio") or PONTO_RAIO
            for p in local[:n]:
                cv2.circle(dobro, tuple(int(v) for v in np.round(p * 16)), int(round(rr * 2 * 16)), valor, -1, cv2.LINE_AA, 4)
        elif len(local) == 1:   # a caneta pousada: um pontinho onde o traço vai começar
            e = (cn or CANETA_PADRAO)["esp"] * 2
            cv2.circle(dobro, tuple(int(v) for v in np.round(local[0] * 16)), int(round(e * 0.55 * 16)), valor, -1, cv2.LINE_AA, 4)
        elif cn is not None:
            r, v, e = traco or (cn["risco"], cn["vao"], cn["esp"])
            if continuo:
                r, v = 1e9, 0.0
            pontilhar(dobro, local, frac, r * 2, v * 2, e * 2, cn["ponta"], cn["inteiro"], cn["encolhe"], cn["afina"],
                      valor)
        elif continuo:
            pontilhar(dobro, local, frac, 1e9, 0.0, TRACO_ESPESSURA * 2)
        else:
            r, v, e = traco or (TRACO_RISCO, TRACO_VAO, TRACO_ESPESSURA)
            pontilhar(dobro, local, frac, r * 2, v * 2, e * 2)
    menor = cv2.resize(dobro, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    np.maximum(mascara[y0:y1, x0:x1], menor, out=mascara[y0:y1, x0:x1])


def compor(quadro, mascara, alfa=1.0, sombra=0.18, cor=(255, 255, 255), opac=0.93):
    """Branco com uma sombra bem leve, só para o traço continuar legível sobre parede clara (12/12: mais leve e mais
    curta, pedido do dono, "marcações mais delicadas")."""
    if alfa <= 0:
        return quadro
    x, y, w, h = cv2.boundingRect(mascara)
    if w == 0 or h == 0:
        return quadro
    m = 14
    x0, y0, x1, y1 = max(x - m, 0), max(y - m, 0), min(x + w + m, quadro.shape[1]), min(y + h + m, quadro.shape[0])
    rec = quadro[y0:y1, x0:x1].astype(np.float32)
    mk = mascara[y0:y1, x0:x1].astype(np.float32) / 255.0
    if sombra > 0:
        sb = cv2.GaussianBlur(mk, (0, 0), 2.0)
        sb = np.roll(sb, 1, axis=0)
        rec *= (1 - sombra * alfa * sb)[..., None]
    mk = (opac * alfa * mk)[..., None]
    rec = rec * (1 - mk) + np.array(cor, np.float32) * mk
    quadro[y0:y1, x0:x1] = np.clip(rec, 0, 255).astype(np.uint8)
    return quadro


# 14/12 noite (dono, todos os tipos): "quando mostrava a marionete, fazia o círculo, e em seguida ia fazer o desenho da
# mandíbula, o círculo da marionete sumia, para que um desenho não ficasse sobreposto ao outro". Antes isso dependia de
# quem escrevia o mapa lembrar do "some"; agora é sempre: quando um desenho começa por cima de outro que ainda está na
# tela (os traços se cruzam, ou um entra dentro do outro, como a linha da mandíbula no círculo), o de antes sai seco
# nessa hora. Só encostar perto não conta (medido: marionete x mandíbula cruzam; bigode x marionete ficam a 0,03 D sem
# cruzar; nos vídeos aprovados nenhum par se cruza, nem o contorno vermelho e o nariz do par, a 0,013 D).
def _segmentos(caminhos):
    out = []
    for c in caminhos:
        if c[0] is None or len(c[0]) < 2:
            continue
        a = np.asarray(c[0], float)[:, :2]
        out.append(np.stack([a[:-1], a[1:]], 1))
    return np.concatenate(out) if out else np.zeros((0, 2, 2))


def _cruzam(sa, sb):
    """Algum segmento de sa cruza algum de sb (cruzamento de verdade, não só encostar a ponta)."""
    if not len(sa) or not len(sb):
        return False
    p1, p2 = sa[:, None, 0], sa[:, None, 1]
    q1, q2 = sb[None, :, 0], sb[None, :, 1]

    def lado(a, b, c):
        return (b[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1]) - (b[..., 1] - a[..., 1]) * (c[..., 0] - a[..., 0])
    return bool(np.any((lado(q1, q2, p1) * lado(q1, q2, p2) < 0) & (lado(p1, p2, q1) * lado(p1, p2, q2) < 0)))


def _dentro(caminhos, pontos):
    """Algum ponto cai dentro de um caminho fechado (círculo, oval: as pontas quase se tocam)."""
    if not len(pontos):
        return False
    for c in caminhos:
        if c[0] is None or len(c[0]) < 8:
            continue
        a = np.asarray(c[0], np.float32)[:, :2]
        comp = float(np.linalg.norm(np.diff(a, axis=0), axis=1).sum())
        if comp <= 0 or np.linalg.norm(a[0] - a[-1]) > 0.15 * comp:
            continue
        if any(cv2.pointPolygonTest(a.reshape(-1, 1, 2), (float(x), float(y)), False) > 0 for x, y in pontos):
            return True
    return False


def sem_sobrepor(trs, par=False):
    """Tira o desenho de antes quando outro começa por cima dele, na mesma foto (ver o comentário acima). trs: os
    traços montados por render.py; no tipo par a saída é "fim", nos outros "fora" (por caminho)."""
    for b in sorted(trs, key=lambda t: t["t0"]):
        sb = _segmentos(b["caminhos"])
        pb = sb.reshape(-1, 2)
        for a in trs:
            if a is b or a["foto"] != b["foto"] or not (a["cenas"] & b["cenas"]) or a["t0"] >= b["t0"] - 1e-3:
                continue
            if par:
                vivos = list(range(len(a["caminhos"]))) if a["fim"] > b["t0"] else []
            else:
                vivos = [k for k in range(len(a["caminhos"])) if a["fora"].get(k, 1e9) > b["t0"]]
            if not vivos:
                continue
            ca = [a["caminhos"][k] for k in vivos]
            sa = _segmentos(ca)
            if _cruzam(sa, sb) or _dentro(ca, pb) or _dentro(b["caminhos"], sa.reshape(-1, 2)):
                if par:
                    a["fim"] = b["t0"]
                else:
                    for k in vivos:
                        a["fora"][k] = b["t0"]
