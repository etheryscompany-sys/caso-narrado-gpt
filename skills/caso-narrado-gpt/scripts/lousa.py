"""Tipo "lousa": a segunda referência (11/12/2026), medida quadro a quadro a 30 fps em references/lousa.md.

Numa foto calma de frente ou 3/4 a paciente ganha linhas brancas finas e CONTÍNUAS, que se desenham como caneta
(cada risco em 0,17–0,33 s). Primeiro as QUEIXAS (olheiras, bigode chinês, lábios); depois elas são apagadas uma a
uma, de trás para frente; então entra o TRATAMENTO (triângulo da maçã, desenho do lábio com gotinhas de volume,
curva do queixo, gotinha na asa do nariz, pontinhos de Botox). A fase de cada traço vem do mapa: antes do "apaga" é
queixa, depois é tratamento.

Cada área devolve uma lista de (caminho Nx2 em px da foto ou None = pausa, segundos) e, nos pontos do Botox,
(pontos, segundos, "pontos"). As medidas estão em u (um décimo da testa-queixo) e nos eixos do rosto: `ex` vai do olho
direito para o esquerdo da paciente, `ey` desce. "fora" = para longe do nariz, do lado de cada caminho.
"""
import numpy as np

import alvo
from tracos import lado_frente, malha3, suavizar

PAPEBRA = {"R": [133, 155, 154, 153, 145, 144, 163, 7, 33], "L": [362, 382, 381, 380, 374, 373, 390, 249, 263]}
ASA = {"R": 129, "L": 358}          # base da asa do nariz (embaixo)
ASA_FORA = {"R": 64, "L": 294}      # a dobra da asa do nariz, por fora
OLHO_FORA = {"R": 33, "L": 263}     # canto de fora do olho
BORDA = {"R": 234, "L": 454}        # borda do rosto na altura dos olhos
CANTO = {"R": 61, "L": 291}         # canto da boca
LABIO_SUP = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291]
LABIO_INF = [146, 91, 181, 84, 17, 314, 405, 321, 375]
LABIOS = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291, 375, 321, 405, 314, 17, 84, 181, 91, 146]
GOTAS_LABIO = [(84, 87), (314, 317)]
SOBRANCELHAS = [105, 66, 107, 9, 336, 296, 334]   # da sobrancelha direita (meio) à esquerda (meio), pela glabela
QUEIXO = [149, 176, 148, 152, 377, 400, 378]
# pontinhos do Botox medidos no modelo: posição ao longo das sobrancelhas (0 = meio da do lado de lá, 1 = meio da do
# lado de cá) e altura acima delas, em u; em zigue-zague, um de cada vez
BOTOX_3Q = [(0.11, 0.85), (0.21, 2.05), (0.33, 0.65), (0.61, 2.05), (0.71, 0.65), (0.87, 2.35), (1.00, 1.25)]
BOTOX_FRENTE = [(0.06, 0.75), (0.20, 2.0), (0.34, 0.75), (0.50, 2.0), (0.66, 0.75), (0.80, 2.0), (0.94, 0.75)]

AREAS = ("olheira", "bigode", "labios", "malar", "queixo", "mandibula", "botox")


def _eixos(P):
    ex = P[263, :2] - P[33, :2]
    ex = ex / (np.linalg.norm(ex) + 1e-9)
    return ex, np.array([-ex[1], ex[0]])


def _lados(P):
    """(lado de cá, lado de lá ou None) e a unidade. Na foto de frente os dois lados entram; no 3/4 o de lá também,
    nas queixas (as olheiras e o bigode dos dois lados aparecem no modelo)."""
    lado, _, frontal, u = lado_frente(P)
    return lado, ("L" if lado == "R" else "R"), frontal, u


def olheira(P, ld, u):
    ex, ey = _eixos(P)
    lid = [P[i, :2] for i in PAPEBRA[ld][1:]]   # sem o canto de dentro: começa logo depois dele
    t = np.linspace(0, 1, len(lid))
    return suavizar([p + ey * (0.47 + 0.70 * k) * u for p, k in zip(lid, t)])   # medido: 0,47 u abaixo -> 1,18 u


# 14/12 (dono, desenho): começo (a partir da asa, 129/358) e fim (a partir do canto da boca) da curva do bigode, em u
# nos eixos (fora, baixo); de frente, no lado de cá do 3/4 e no lado de lá do 3/4 (que aparece encurtado)
BIGODE_CURVA = {"frente": ((0.22, 0.28), (0.48, -0.20)), "ca": ((0.03, 0.10), (-0.01, -0.34)),
                "la": ((0.01, 0.17), (0.43, -0.55))}


def bigode(P, ld, u, caso="frente"):
    """14/12 (dono, desenho): curva cheia como um parêntese "( )" pela dobra, da asa do nariz até perto do canto da
    boca, com a barriga para fora (0,1 do comprimento). Antes: reta solta."""
    ex, ey = _eixos(P)
    fora = ex if ld == "L" else -ex
    (a, b), (c, e) = BIGODE_CURVA[caso]
    topo = P[ASA[ld], :2] + fora * a * u + ey * b * u
    fim = P[CANTO[ld], :2] + fora * c * u + ey * e * u
    corda = fim - topo
    n = np.array([-corda[1], corda[0]]) / (np.linalg.norm(corda) + 1e-9)
    n = n if n @ fora > 0 else -n
    meio = 0.5 * (topo + fim) + n * 0.20 * np.linalg.norm(corda)
    t = np.linspace(0, 1, 24)[:, None]
    return (1 - t) ** 2 * topo + 2 * (1 - t) * t * meio + t ** 2 * fim


def _boca(P, idx, escala):
    pts = P[LABIOS, :2]
    c = pts.mean(0)
    return [c + (P[i, :2] - c) * escala for i in idx]


def gota_labio(P, a, b, u):
    ex, ey = _eixos(P)
    c = (P[a, :2] + P[b, :2]) / 2
    ang = np.radians(np.linspace(180, 0, 16))
    curva = [c + ex * 0.14 * u * np.cos(x) + ey * 0.15 * u * np.sin(x) for x in ang]
    return np.array([c - ex * 0.14 * u - ey * 0.15 * u] + curva + [c + ex * 0.14 * u - ey * 0.15 * u])


def triangulo(P, ld, u):
    """Medido no modelo (3/4) em fração do caminho do canto do olho até a borda do rosto, que encurta de frente."""
    ex, ey = _eixos(P)
    fora = ex if ld == "L" else -ex
    c = P[OLHO_FORA[ld], :2]
    # 13/12: no 3/4 o lado de cá mostra a bochecha inteira e a borda do rosto (234/454) fica na orelha (2,9 a 3,6 u
    # contra 1,2 a 1,6 u de frente): o triângulo ia parar na orelha e no cabelo. Limitado a 2 u, ele fica no osso
    # ao lado do olho; de frente (sempre abaixo de 2 u) nada muda.
    lat = min(max(float((P[BORDA[ld], :2] - c) @ fora), 0.6 * u), 2.0 * u)
    alto = c + fora * 0.61 * lat + ey * 0.28 * u    # no osso, ao lado do olho
    baixo = c + fora * 0.76 * lat + ey * 1.18 * u   # para a orelha
    ponta = c + fora * 0.08 * lat + ey * 1.84 * u   # aponta para o meio da bochecha, abaixo do olho
    pts = [ponta, alto, baixo, ponta]
    return np.vstack([np.linspace(a, b, 16) for a, b in zip(pts[:-1], pts[1:])])


def triangulo_bigode(P, ld, u):
    """Triângulo ao lado da asa do nariz, com a ponta para cima. O modelo usava uma gotinha aqui; o dono pediu um
    triangulozinho (11/12) e desenhou como quer (14/12): maior, ao lado da asa e não embaixo dela, ponta para cima.
    Vértices medidos no desenho dele, em u a partir da dobra da asa (64/294): ponta, canto de fora e canto de dentro."""
    ex, ey = _eixos(P)
    fora = ex if ld == "L" else -ex
    a = P[ASA_FORA[ld], :2]
    v = [a + fora * x * u + ey * y * u for x, y in ((0.16, -0.57), (0.75, 0.55), (-0.04, 0.18))]
    c = sum(v) / 3
    v = [c + (q - c) * 0.93 for q in v]   # o desenho foi medido por fora do traço: um pouco menor
    pts = [v[0], v[1], v[2], v[0]]
    return np.vstack([np.linspace(p, q, 14) for p, q in zip(pts[:-1], pts[1:])])


def queixo(P, u, giro):
    """No 3/4 do modelo a curva fica 0,7 u abaixo do fundo do queixo (ali se vê a parte de baixo dele); de frente ela
    encosta mais e é mais curta."""
    boca = P[[13, 14], :2].mean(0)
    g = float(np.clip(abs(giro) / 20.0, 0.0, 1.0))
    idx = QUEIXO if g > 0.5 else QUEIXO[1:-1]
    pts = []
    for k, i in enumerate(idx):
        p = P[i, :2]
        d = (p - boca) / (np.linalg.norm(p - boca) + 1e-9)
        meio = 1 - abs(k / (len(idx) - 1) - 0.5) * 2
        pts.append(p + d * ((0.18 + 0.17 * g) + (0.12 + 0.25 * g) * meio) * u)
    return suavizar(pts)


def botox(P, ld, frontal, u):
    ex, ey = _eixos(P)
    linha = np.array([P[i, :2] for i in SOBRANCELHAS], float)
    cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(linha, axis=0).T))])
    molde = BOTOX_FRENTE if frontal else BOTOX_3Q
    if not frontal and ld == "R":   # o lado de cá é o direito: o desenho do modelo espelhado
        molde = [(1 - s, h) for s, h in molde][::-1]
    out = []
    for s, h in molde:
        x = np.interp(s * cum[-1], cum, linha[:, 0]) if s <= 1 else linha[-1, 0]
        y = np.interp(s * cum[-1], cum, linha[:, 1]) if s <= 1 else linha[-1, 1]
        out.append(np.array([x, y]) - ey * h * u)
    return np.array(out)


def caminhos(area, fase, d, ajustes=None):
    """Os caminhos da área nesta fase ("queixa" ou "tratamento"), com o tempo de cada um em segundos."""
    P = malha3(d, ajustes)
    ca, la, frontal, u = _lados(P)
    if area == "olheira":
        return [(olheira(P, ca, u), 0.20), (None, 1.10), (olheira(P, la, u), 0.20)]
    if area == "bigode" and fase == "queixa":
        c1, c2 = ("frente", "frente") if frontal else ("ca", "la")
        return [(bigode(P, ca, u, c1), 0.17), (None, 0.85), (bigode(P, la, u, c2), 0.17)]
    if area == "bigode":   # tratamento: o triangulozinho na dobra ao lado da asa do nariz
        out = [(triangulo_bigode(P, ca, u), 0.35)]
        return out + ([(None, 0.20), (triangulo_bigode(P, la, u), 0.35)] if frontal else [])
    if area == "labios" and fase == "queixa":   # borda de baixo e, depois, a de cima
        return [(suavizar(_boca(P, LABIO_INF, 1.10)), 0.33), (None, 0.50), (suavizar(_boca(P, LABIO_SUP, 1.05)), 0.35)]
    if area == "labios":   # gotinhas de volume no lábio de baixo, depois o desenho do arco do cupido
        g1, g2 = (gota_labio(P, a, b, u) for a, b in GOTAS_LABIO)
        return [(g1, 0.12), (None, 0.20), (g2, 0.12), (None, 0.40), (suavizar(_boca(P, LABIO_SUP[1:-1], 1.04)), 0.30)]
    if area == "malar":
        out = [(triangulo(P, ca, u), 1.20)]
        return out + ([(None, 0.20), (triangulo(P, la, u), 1.20)] if frontal else [])
    if area == "queixo":
        return [(queixo(P, u, d.get("giro", 0.0)), 0.30)]
    if area == "mandibula":
        out = [(suavizar(alvo.mandibula(P, ca, u, frontal)), 0.50)]
        return out + ([(None, 0.20), (suavizar(alvo.mandibula(P, la, u, frontal)), 0.50)] if frontal else [])
    if area == "botox":
        return [(botox(P, ca, frontal, u), 1.90, "pontos")]
    raise SystemExit("No tipo lousa as áreas são: %s (pedido: %s)." % (", ".join(AREAS), area))
