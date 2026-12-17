"""Acha os pontos do rosto numa foto (ou quadro) de PERFIL puro, pelo contorno da silhueta.

Por quê: o detector de rosto da skill antes-depois (mediapipe) não acha rosto a 90 graus: nas fotos de perfil
ele devolve "nada". Aqui o rosto vem do contorno: separa a pessoa do fundo (GrabCut, só OpenCV), pega a
coluna mais à frente de cada linha (a silhueta do rosto) e tira dela:
  ponta do nariz  = o ponto mais à frente da parte de cima;
  subnasal        = onde a base do nariz encontra o lábio (a silhueta para de recuar);
  mento           = o fundo do queixo (a silhueta dá um salto para trás, onde começa o pescoço);
  lábios, sulco e pogônio = por proporção entre o subnasal e o mento (o contorno dos lábios varia só 1 a 4 px).
O resto (malar, ângulo da mandíbula) sai por proporção da altura do terço de baixo (D = subnasal até mento).
Tudo em pixels da foto original. Se o ChatGPT achar algum ponto fora do lugar na prévia, corrige em
mapa.json > "ajustes" (ver references/mapa.md); o cálculo aqui é o ponto de partida, não a palavra final.

  perfil.py <foto> [--olhando esquerda|direita]   imprime os pontos em JSON e grava <foto>.pontos.png de conferência
"""
import json
import sys
from pathlib import Path

import cv2
from comum import salvar_imagem
import numpy as np

MARGEM = 0.06          # o retângulo do GrabCut deixa 6% de cada lado
ALTURA_TRABALHO = 1000  # o GrabCut roda nesta altura (mais baixo perde os lábios, que variam poucos pixels)

# proporções do terço de baixo (subnasal = 0, mento = 1). Antropometria de rosto adulto: o estômio fica a
# 1/3 do caminho; o sulco entre o lábio e o queixo, a ~0,62; o pogônio, a ~0,80.
FRACAO = {"labio_sup": 0.15, "estomio": 0.33, "labio_inf": 0.50, "sulco": 0.62, "pogonio": 0.80}


def ler(caminho):
    dados = np.fromfile(str(caminho), dtype=np.uint8)
    img = cv2.imdecode(dados, cv2.IMREAD_COLOR)
    if img is None:
        sys.exit("Não consegui abrir %s" % caminho)
    return img


def separar_pessoa(bgr):
    """Máscara da pessoa (True = pessoa) na altura de trabalho."""
    k = ALTURA_TRABALHO / bgr.shape[0]
    sm = cv2.resize(bgr, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    h, w = sm.shape[:2]
    m = np.zeros((h, w), np.uint8)
    ret = (int(w * MARGEM), int(h * .05), int(w * (1 - 2 * MARGEM)), int(h * .92))
    bg, fg = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.setRNGSeed(1234)  # o GrabCut sorteia o começo: sem travar, o mesmo rosto dava resultados um pouco diferentes
    cv2.grabCut(sm, m, ret, bg, fg, 6, cv2.GC_INIT_WITH_RECT)
    p = np.where((m == 1) | (m == 3), 255, 0).astype(np.uint8)
    p = cv2.morphologyEx(p, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    # só a pessoa: o maior pedaço conectado. Cadeira, maçaneta e espelho atrás entram na máscara como pedaços soltos
    # (a cadeira atrás da foto "depois" virava o ponto mais à frente e levava o nariz para o lugar errado)
    n, rot, est, _ = cv2.connectedComponentsWithStats(p, connectivity=8)
    if n > 2:
        p = np.where(rot == 1 + int(np.argmax(est[1:, cv2.CC_STAT_AREA])), 255, 0).astype(np.uint8)
    return p > 0, k


def _frente(p, lado):
    """Para cada linha, a coluna da borda do lado pedido (NaN onde não há pessoa ou onde a pessoa encosta na borda
    do retângulo do GrabCut: ali a borda é o corte da foto, não o contorno dela)."""
    h, w = p.shape
    x = np.full(h, np.nan)
    for y in range(h):
        c = np.where(p[y])[0]
        if len(c):
            x[y] = c[0] if lado == "esquerda" else c[-1]
    corte = (x <= w * MARGEM + 3) | (x >= w * (1 - MARGEM) - 4)
    x[corte] = np.nan
    if lado == "direita":
        x = (w - 1) - x
    return np.array([np.nanmedian(x[max(0, y - 2):y + 3]) if np.isfinite(x[max(0, y - 2):y + 3]).any() else np.nan
                     for y in range(h)])


def _pico(sx, y0, lm):
    """A linha da ponta do nariz: o ponto mais à frente na faixa do rosto (14% a 40% da altura da pessoa). Se esse
    ponto cair na borda da faixa ainda descendo (foto cortada nos ombros: o rosto fica mais embaixo; 11/12, quadro do
    modelo), segue a descida até a ponta. Não alarga a faixa de vez porque, na foto de meio corpo, o peito e as mãos
    ficam mais à frente que o nariz. Devolve (linha, quanto a ponta se destaca dos vizinhos)."""
    a, b = y0 + int(.14 * lm), y0 + int(.40 * lm)
    trecho = sx[a:b]
    if not np.isfinite(trecho).any():
        return None, 0.0
    y = a + int(np.nanargmin(trecho))
    limite = (y0 + int(.08 * lm), min(y0 + int(.70 * lm), len(sx) - 2))
    for passo in (1, -1):  # segue a descida para baixo ou para cima enquanto o contorno ainda avança
        while limite[0] < y < limite[1] and np.isfinite(sx[y + passo]) and sx[y + passo] <= sx[y]:
            y += passo
    w = max(4, int(.04 * lm))
    viz = [v for v in (sx[max(y - w, 0)], sx[min(y + w, len(sx) - 1)]) if np.isfinite(v)]
    return y, (min(viz) - sx[y]) if viz else 0.0


def lado_do_rosto(bgr_s, p):
    """'esquerda' ou 'direita': para onde o nariz aponta. Primeiro pelo nariz: do lado do rosto há uma ponta bem
    marcada, que se destaca dos vizinhos; do lado da nuca, o contorno é uma massa lisa. Se as duas pontas forem
    parecidas (cabelo solto e picado atrás), decide pela irregularidade do contorno na faixa da cabeça (nariz, lábios e
    queixo fazem curvas; o cabelo, não), sem as linhas em que a pessoa encosta na borda da foto (11/12: o corte reto e o
    cabelo solto ali enganavam no quadro do modelo)."""
    ys = np.where(p.any(1))[0]
    y0, lm = int(ys[0]), int(ys[-1] - ys[0])
    a, b = y0 + int(.10 * lm), y0 + int(.45 * lm)
    irregular, ponta = {}, {}
    for nome in ("esquerda", "direita"):
        s = _frente(p, nome)
        t = s[a:b]
        d2 = np.abs(t[12:] - 2 * t[6:-6] + t[:-12])
        irregular[nome] = float(np.nansum(d2)) / max(1, int(np.isfinite(d2).sum())) * 100
        ponta[nome] = _pico(s, y0, lm)[1]
    placar = {"irregular": irregular, "ponta": ponta}
    pe, pd = max(ponta["esquerda"], 0.0) + 1.0, max(ponta["direita"], 0.0) + 1.0
    if max(pe, pd) >= 1.4 * min(pe, pd):
        return ("esquerda" if pe > pd else "direita"), placar
    return max(irregular, key=irregular.get), placar


def borda_do_queixo(p, pontos, D):
    """A pele em volta do queixo, de verdade: da frente do queixo (pogônio) desce, contorna o fundo e volta por baixo
    dele em direção ao pescoço, até ~0,8 D atrás do mento. A silhueta por linha (contorno) não tem a parte de baixo,
    que é quase horizontal; o contorno do queixo do modelo passa justamente por ela (11/12)."""
    m = (p * 255).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cs:
        return []
    c = max(cs, key=cv2.contourArea)[:, 0, :].astype(float)
    pog, mento = np.array(pontos["pogonio"], float), np.array(pontos["mento"], float)
    i0 = int(np.argmin(np.hypot(*(c - pog).T)))
    n = len(c)
    # anda para o lado em que o contorno desce
    passo = 1 if c[(i0 + 8) % n, 1] > c[(i0 - 8) % n, 1] else -1
    out, i = [], i0
    for _ in range(n):
        q = c[i % n]
        if q[0] > mento[0] + 0.8 * D or q[1] > mento[1] + 0.6 * D:
            break
        out.append((float(q[0]), float(q[1])))
        i += passo
    return out[::2]


def analisar(bgr, olhando="auto"):
    p, k = separar_pessoa(bgr)
    h, w = p.shape
    sm = cv2.resize(bgr, (w, h), interpolation=cv2.INTER_AREA)
    info = {}
    if olhando == "auto":
        olhando, placar = lado_do_rosto(sm, p)
        info["placar_lado"] = placar
    esq = olhando == "esquerda"
    if not esq:  # espelha: o resto do código só conhece o rosto olhando para a esquerda
        p = p[:, ::-1]
    ys = np.where(p.any(1))[0]
    y0, lm = int(ys[0]), int(ys[-1] - ys[0])
    xmin = np.array([float(np.argmax(p[y])) if p[y].any() else np.nan for y in range(h)])
    sx = np.copy(xmin)
    for y in range(h):  # alisa 5 linhas (tira o serrilhado da máscara)
        a = xmin[max(0, y - 2):y + 3]
        sx[y] = np.nanmedian(a) if np.isfinite(a).any() else np.nan

    # ponta do nariz: o ponto mais à frente na faixa do rosto (até o meio da pessoa: o corpo e as mãos ficam de fora;
    # a faixa antiga, de 14% a 40%, perdia o nariz quando a foto corta nos ombros e o rosto fica mais embaixo)
    topo = _pico(sx, y0, lm)[0]
    # menor x numa janela de ±5 linhas: a ponta é um pico achatado; fica no meio dele
    jan = np.where(sx[topo - 6:topo + 7] <= sx[topo] + 0.5)[0]
    ponta_y = int(topo - 6 + np.mean(jan))
    ponta_x = float(sx[ponta_y])

    # subnasal: depois da ponta a base do nariz volta rápido para trás; a silhueta se acalma onde encontra o lábio
    passo = max(2, int(h * .004))
    sub_y = None
    for y in range(ponta_y + passo, ponta_y + int(.12 * lm)):
        sobe = (sx[y] - ponta_x)
        resto = sx[y + 3 * passo] - sx[y]
        if sobe > 0.35 * (sx[y + 6 * passo] - ponta_x) and abs(resto) < 1.5 * passo * 0.5 + 2.0:
            sub_y = y
            break
    if sub_y is None:
        sub_y = ponta_y + int(.035 * lm)
    # mento: o fundo do queixo = onde a silhueta salta para trás (começa o pescoço)
    mento_y = None
    for y in range(sub_y + int(.04 * lm), sub_y + int(.20 * lm)):
        if sx[y + 3 * passo] - sx[y] > 0.022 * h:
            mento_y = y + passo
            break
    if mento_y is None:
        mento_y = sub_y + int(.09 * lm)
    D = float(mento_y - sub_y)
    pontos = {"ponta_nariz": (ponta_x, ponta_y), "subnasal": (float(sx[sub_y]), sub_y), "mento": (float(sx[mento_y - passo]), mento_y)}
    for nome, f in FRACAO.items():
        yy = int(round(sub_y + f * D))
        pontos[nome] = (float(sx[yy]), yy)
    # násio (raiz do nariz): ~0,95 D acima do subnasal; a silhueta ali é a testa/raiz do nariz
    ny = int(round(sub_y - 0.95 * D))
    pontos["nasio"] = (float(sx[ny]), ny)
    contorno = [(float(sx[y]), y) for y in range(ny - int(.4 * D), mento_y + int(.2 * D)) if np.isfinite(sx[y])]
    borda = borda_do_queixo(p, pontos, D)

    def volta(pt):  # de volta para a foto original (e desfaz o espelho)
        x, y = pt
        if not esq:
            x = (w - 1) - x
        return [round(x / k, 1), round(y / k, 1)]

    saida = {"olhando": olhando, "D": round(D / k, 1), "pontos": {n: volta(v) for n, v in pontos.items()},
             "contorno": [volta(c) for c in contorno[::2]], "borda_queixo": [volta(c) for c in borda],
             "escala_trabalho": round(k, 4)}
    saida.update(info)
    return saida



# ------------------------------------------------- foto a ~45–80 graus: pela malha do MediaPipe (13/12)
# A silhueta é feita para o perfil puro com fundo limpo. Em foto virada uns 70° com janela escura atrás (prévias de
# 13/12) ela pegou o rabo de cavalo e a testa. Nesses casos o detector de rosto (rosto.py) vê o rosto, e a linha do
# meio da malha é o próprio perfil; depois ela é encostada na borda real da pele.
MEIO = [10, 151, 9, 8, 168, 6, 197, 195, 5, 4, 1, 19, 94, 2, 164, 0, 17, 18, 200, 199, 175, 152]   # de cima para baixo
QUEIXO_A = [152, 148, 176, 149, 150, 136, 172, 58, 132]
QUEIXO_B = [152, 377, 400, 378, 379, 365, 397, 288, 361]
LONGE = 0.5   # nariz da silhueta a mais de 0,5 D do nariz da malha = a silhueta pegou outra coisa


def _encostar(bgr, d):
    """Em cada altura, anda para a frente até a cor deixar de ser a da pele logo atrás."""
    lab = cv2.cvtColor(cv2.GaussianBlur(bgr, (5, 5), 0), cv2.COLOR_BGR2LAB).astype(float)
    D, f = d["D"], (1 if d["olhando"] == "direita" else -1)
    h, w = lab.shape[:2]

    def borda(x, y):
        y = int(np.clip(round(y), 0, h - 1))
        ref = np.median([lab[y, int(np.clip(x - f * k, 0, w - 1))] for k in np.linspace(0.04 * D, 0.10 * D, 6)], axis=0)
        for k in np.arange(0, 0.35 * D, 1.0):
            if np.linalg.norm(lab[y, int(np.clip(x + f * k, 0, w - 1))] - ref) > 22:
                return float(x + f * (k - 1))
        return float(x)
    d["contorno"] = [[round(borda(x, y), 1), y] for x, y in d["contorno"]]
    c = np.array(d["contorno"])
    for k in ("ponta_nariz", "subnasal", "labio_sup", "labio_inf", "sulco", "pogonio"):
        d["pontos"][k][0] = round(float(np.interp(d["pontos"][k][1], c[:, 1], c[:, 0])), 1)
    return d


def pela_malha(bgr, L, giro):
    """Os pontos de perfil (mesmo formato de analisar) tirados da malha de 478 pontos."""
    p = lambda i: [round(float(L[i][0]), 1), round(float(L[i][1]), 1)]  # noqa: E731
    olhando = "direita" if L[4][0] > L[234][0] and L[4][0] > L[454][0] else "esquerda"
    pts = {"ponta_nariz": p(4), "subnasal": p(2), "labio_sup": p(0),
           "estomio": [round(float((L[13][0] + L[14][0]) / 2), 1), round(float((L[13][1] + L[14][1]) / 2), 1)],
           "labio_inf": p(17), "sulco": p(18), "pogonio": p(175), "mento": p(152), "nasio": p(168)}
    D = float(np.hypot(*np.subtract(pts["mento"], pts["subnasal"])))
    meio = np.array([L[i][:2] for i in MEIO], float)
    ys = np.arange(meio[:, 1].min(), meio[:, 1].max(), 2.0)
    contorno = [[float(np.interp(y, meio[:, 1], meio[:, 0])), float(y)] for y in ys]
    tras = -1 if olhando == "direita" else 1
    cad = max((np.array([L[i][:2] for i in c], float) for c in (QUEIXO_A, QUEIXO_B)),
              key=lambda c: tras * (c[:, 0].mean() - L[152][0]))   # a borda que vai para a orelha (a que aparece)
    d = {"olhando": olhando, "D": round(D, 1), "pontos": pts, "contorno": contorno,
         "borda_queixo": [[round(float(x), 1), round(float(y), 1)] for x, y in cad], "escala_trabalho": 1.0,
         "origem": "malha", "giro": round(float(giro), 1)}
    return _encostar(bgr, d)


def _olho(L):
    """Canto de fora do olho que aparece: o dos dois (33, 263) mais longe da ponta do nariz."""
    i = max((33, 263), key=lambda k: abs(L[k][0] - L[4][0]))
    return [round(float(L[i][0]), 1), round(float(L[i][1]), 1)]


def refinar(d, L):
    """13/12 (dono: as marcas do lábio e a seta da maçã saíam fora do lugar num rosto de outro formato): lábios, sulco
    e olho vinham por proporção do terço de baixo, medida num rosto só. Quando a malha do rosto existe (foto de perfil
    que não é 90° puro), a ALTURA de cada um vem dela e a frente vem da silhueta, que é a borda real da pele; o olho
    vem inteiro da malha. Perfil puro (a malha não acha rosto): fica a proporção, como antes."""
    if L is None:
        return d
    P = d["pontos"]
    if d.get("origem") == "malha":
        P["olho"] = _olho(L)
        return d
    ys = {"labio_sup": float(L[0][1]), "estomio": float((L[13][1] + L[14][1]) / 2), "labio_inf": float(L[17][1]),
          "sulco": float(L[18][1])}
    seq = [P["subnasal"][1], ys["labio_sup"], ys["estomio"], ys["labio_inf"], ys["sulco"], P["mento"][1]]
    if all(a < b for a, b in zip(seq, seq[1:])):   # a malha concorda com a silhueta na ordem: vale
        c = np.array(d["contorno"], float)
        c = c[np.argsort(c[:, 1])]
        for k, y in ys.items():
            P[k] = [round(float(np.interp(y, c[:, 1], c[:, 0])), 1), round(y, 1)]
        d["labios_por"] = "malha"
    P["olho"] = _olho(L)
    return d


def escolher(bgr, silhueta, L, giro):
    """Fica com a silhueta quando ela concorda com a malha (ou quando não há malha: perfil puro). Senão, a malha."""
    if L is None:
        return silhueta
    m = pela_malha(bgr, L, giro)
    longe = np.hypot(*np.subtract(silhueta["pontos"]["ponta_nariz"], m["pontos"]["ponta_nariz"])) > LONGE * m["D"]
    if longe or silhueta["olhando"] != m["olhando"]:
        return m
    return silhueta


def conferir(bgr, dados, destino):
    im = bgr.copy()
    cores = {"ponta_nariz": (0, 255, 255), "subnasal": (0, 200, 255), "labio_sup": (255, 120, 0), "estomio": (255, 0, 255),
             "labio_inf": (255, 120, 0), "sulco": (0, 255, 0), "pogonio": (0, 160, 255), "mento": (0, 0, 255), "nasio": (255, 255, 0)}
    for a, b in zip(dados["contorno"], dados["contorno"][1:]):
        cv2.line(im, tuple(int(v) for v in a), tuple(int(v) for v in b), (0, 255, 0), 2, cv2.LINE_AA)
    for n, (x, y) in dados["pontos"].items():
        cv2.circle(im, (int(x), int(y)), 7, cores.get(n, (255, 255, 255)), -1, cv2.LINE_AA)
    xs = [p[0] for p in dados["pontos"].values()]
    ys = [p[1] for p in dados["pontos"].values()]
    D = dados["D"]
    x0, x1 = int(min(xs) - 2.2 * D), int(max(xs) + 3.2 * D)
    y0, y1 = int(min(ys) - 1.2 * D), int(max(ys) + 1.4 * D)
    corte = im[max(y0, 0):y1, max(x0, 0):x1]
    salvar_imagem(str(destino), cv2.resize(corte, None, fx=900 / corte.shape[0], fy=900 / corte.shape[0]))


if __name__ == "__main__":
    for f in (sys.stdout, sys.stderr):
        try:
            f.reconfigure(encoding="utf-8")
        except Exception:
            pass
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    olh = sys.argv[sys.argv.index("--olhando") + 1] if "--olhando" in sys.argv else "auto"
    if "--olhando" in sys.argv:
        args = [a for a in args if a != olh]
    foto = Path(args[0])
    bgr = ler(foto)
    d = analisar(bgr, olh)
    conferir(bgr, d, foto.with_suffix(".pontos.png"))
    print(json.dumps({k: v for k, v in d.items() if k != "contorno"}, indent=1, ensure_ascii=False))
