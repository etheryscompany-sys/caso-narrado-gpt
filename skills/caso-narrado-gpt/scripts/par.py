"""Tipo "par" (sétimo tipo; modelo 8 medido quadro a quadro em 12/12/2026; references/par.md).

A profissional fala com a câmera na mão (a mesma do tipo simetria) e, nas frases de ênfase, a câmera aproxima forte.
No começo um cartão com o PAR antes|depois lado a lado sobe por trás dela, com a frase escrita na parte de baixo; no
corte seguinte o cartão continua (maior, como se estivesse na sala) e apaga. A paciente aparece em closes PARADOS, e o
desenho entra na palavra de cada área: contorno branco colado no perfil, linhas brancas finas, lábio pintado de
vermelho. A virada é um EMPURRÃO (o depois entra pela direita empurrando o antes). Uma vez a tela se divide: o par em
cima, ela falando embaixo. No fim, o título do tipo simetria.

Aqui ficam as medidas e as peças novas (desenhos, empurrão, aproximações, foto do par). A montagem é de render.py.
"""
import cv2
import numpy as np

import alvo
import lousa as LO
import tracos as TR
from comum import PONTO_RAIO, H, W

FPS_MODELO = 23.976

# ---------------------------------------------------------------- cartão do começo com o par (q20–q100)
# x de 0,13 a 0,87, topo 0,14, altura 0,42; antes à esquerda, depois à direita, metade cada, sem borda entre as duas.
CARTAO_PAR = (0.13, 0.14, 0.74, 0.42)
# Texto: branco, ~72 px a 1080, centrado, linha de base a 0,80 da altura do cartão (q20 "Essa é a minha mãe", q90
# "harmonização facial"); troca em pedaços de até 4 palavras. No modelo a cabeça dela fica logo abaixo dessa linha
# (q20: alto da cabeça a 0,47 da altura) e às vezes cobre uma letra; aqui o cartão se ajusta para a linha do texto
# ficar logo ACIMA da cabeça (o texto tem de ser lido inteiro).
TXT_PAR_PX, TXT_PAR_Y, TXT_PAR_MAX_PAL = 72, 0.80, 4
CABECA_PAR = 0.40          # quem fala desce até o alto da cabeça ficar aqui (o modelo: 0,47; o tipo simetria: 0,36)
TEXTO_FOLGA = 0.018        # da linha do texto ao alto da cabeça
CARTAO_TOPO_MIN, CARTAO_ALTO_MIN = 0.05, 0.30   # o cartão encolhe (mesma largura) para não passar do alto da tela
# Cada metade: a cabeça inteira com folga e o rosto no meio (regra do dono para o cartão, 12/12).
METADE_CARTAO = {"rosto": 0.40, "larg": 0.80, "testa": 0.17, "perfil": 0.25, "margem": 0.06}
# Entrada (q3–q10): vidro fosco que sobe; o conteúdo nasce borrado e clareado e fica nítido em ~0,3 s.
FOSCO_DUR, FOSCO_BORRAO, FOSCO_VEU = 0.30, 14.0, 0.35
# Corte depois do começo (q103–q150): o cartão segue com a cena e apaga em 0,42 s, 1,55 s depois do corte. No corte ele
# fica x1,2 maior com a borda de baixo no mesmo lugar (q101: 0,46 da altura; q104: 0,46; ocupa a largura toda) e sobe
# com a aproximação da câmera (borda de baixo: 0,49 0,46 0,44 0,43 0,41 0,40 0,40 0,39 ... 0,37 em q133).
SEGUE_FICA, SEGUE_APAGA, SEGUE_SALTO = 1.55, 0.42, 1.18
# Plano do meio (o modelo tem aberto, meio corpo e perto): aproximação fixa entre o aberto (1,0) e o fechado (1,30).
MEIO = 1.12

# ---------------------------------------------------------------- aproximações da câmera nela (medidas no fundo)
# Cada tabela é a escala a cada 3 quadros do modelo (0,125 s).
# Fim do começo (plano 0, q72–q102): sobe x1,185 no último 1,1 s, acelerando até o corte.
GANCHO_FIM = [1.0, 1.029, 1.049, 1.067, 1.093, 1.107, 1.121, 1.133, 1.136, 1.185]
GANCHO_FIM_DUR = (len(GANCHO_FIM) - 1) * 3 / FPS_MODELO
# Logo depois do corte (plano 1, q103–q150): continua rápido (x1,13 em 3 quadros) e depois quase para.
SEGUE = [(0, 1.0), (1, 1.045), (2, 1.090), (3, 1.128), (9, 1.135), (12, 1.147), (30, 1.152), (48, 1.157)]
# No meio de um plano, na palavra de ênfase (plano 5, q624–q690): x1,24 em 2,75 s, rápido no começo e freando.
APROXIMA = [1.0, 1.011, 1.031, 1.056, 1.084, 1.092, 1.115, 1.133, 1.144, 1.151, 1.160, 1.177, 1.186, 1.194, 1.199,
            1.203, 1.212, 1.218, 1.226, 1.229, 1.236, 1.239, 1.244]
# No fim (plano 14, q1654–q1714): x1,16 em 2,5 s, começando e terminando devagar.
APROXIMA_SUAVE = [1.0, 1.001, 1.002, 1.004, 1.008, 1.013, 1.018, 1.026, 1.036, 1.050, 1.064, 1.083, 1.100, 1.115,
                  1.128, 1.137, 1.144, 1.152, 1.158, 1.160, 1.162]
# Começo de plano afastando (plano 9, q1105–q1150): x0,82 em 1,75 s, quase tudo nos primeiros 0,75 s.
AFASTA = [1.0, 0.986, 0.975, 0.955, 0.929, 0.885, 0.865, 0.863, 0.864, 0.856, 0.852, 0.852, 0.843, 0.827, 0.817]


def _tabela(tab, dt):
    return float(np.interp(dt * FPS_MODELO / 3.0, np.arange(len(tab)), tab))


def zoom_gancho_fim(falta):
    """Escala no fim do começo: `falta` = segundos até o corte."""
    n = len(GANCHO_FIM) - 1
    return float(np.interp(n - falta * FPS_MODELO / 3.0, np.arange(n + 1), GANCHO_FIM))


def zoom_segue(dt):
    q, v = zip(*SEGUE)
    return float(np.interp(dt * FPS_MODELO, q, v))


def zoom_aproxima(dt, x=None, suave=False):
    tab = APROXIMA_SUAVE if suave else APROXIMA
    z = _tabela(tab, max(dt, 0.0))
    if x is None:
        return z
    return float(np.exp(np.log(z) * np.log(x) / np.log(tab[-1])))


def zoom_afasta(dt):
    """Como escala >= 1: começa perto (1/0,817) e chega ao plano normal (a imagem nunca mostra borda)."""
    return _tabela(AFASTA, max(dt, 0.0)) / AFASTA[-1]


# ---------------------------------------------------------------- empurrão (q1033–q1069)
# Quanto do depois já está na tela, a cada quadro do modelo: arranca em ~0,3 s, mais rápido em q1044–q1045 (47 px por
# quadro a 720) e freia devagar; os dois andam juntos, rígidos, sem fusão. Começa 0,24 s antes da palavra.
EMPURRA = [0.0, 0.010, 0.025, 0.047, 0.083, 0.113, 0.146, 0.185, 0.232, 0.285, 0.344, 0.407, 0.472, 0.535, 0.593,
           0.646, 0.694, 0.736, 0.774, 0.807, 0.836, 0.862, 0.885, 0.904, 0.922, 0.9375, 0.951, 0.958, 0.966, 0.972,
           0.978, 0.983, 0.989, 0.994, 0.996, 0.998, 1.0]
EMPURRA_DUR = (len(EMPURRA) - 1) / FPS_MODELO
EMPURRA_ANTES = 0.24


def empurra(dt):
    return float(np.interp(dt * FPS_MODELO, np.arange(len(EMPURRA)), EMPURRA))


def empurrar(ant, nov, b):
    """O antes sai pela esquerda e o depois entra pela direita, juntos (b = fração do depois na tela)."""
    hh, ww = ant.shape[:2]
    if b <= 0:
        return ant
    if b >= 1:
        return nov
    x = b * ww   # com fração de pixel: anda liso
    sa = cv2.warpAffine(ant, np.array([[1.0, 0, -x], [0, 1.0, 0]]), (ww, hh), flags=cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_REPLICATE)
    sn = cv2.warpAffine(nov, np.array([[1.0, 0, ww - x], [0, 1.0, 0]]), (ww, hh), flags=cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_REPLICATE)
    a = np.clip(np.arange(ww, dtype=np.float32) + 1.0 - (ww - x), 0.0, 1.0)[None, :, None]   # emenda sem degrau
    return np.clip(sa * (1 - a) + sn * a, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- tela dividida (q1306–q1423)
# Em cima, de 0 a 0,44 da altura, o par (antes | depois, metade da largura cada, sem borda); embaixo ela falando,
# parada. Os rostos do par grandes, com a cabeça inteira.
DIV_TOPO = 0.44
METADE_DIV = {"rosto": 0.58, "larg": 0.86, "testa": 0.10, "perfil": 0.36, "margem": 0.04}
ROSTO_BAIXO, QUEIXO_BAIXO = 0.24, 0.37   # embaixo: rosto 0,24 da faixa; queixo a 0,37 dela (a legenda passa no peito)

# ---------------------------------------------------------------- desenhos (closes do antes)
# Contorno vermelho pontilhado no perfil (q538–q589: do nariz ao queixo e por baixo dele, em 2,13 s, de cima para
# baixo): risquinhos de 6 px com vão de 3 px e ~3,5 px de grossura a 720; vermelho (q600: o mais forte (40, 0, 207)
# BGR). Passa por fora da pele, sem entrar nas curvas (do nariz desce reto até o lábio).
VERMELHO = (38, 20, 205)
PONTO_RISCO, PONTO_VAO, PONTO_ESP = 9.0, 4.5, 5.0
CONTORNO_DUR, CONTORNO_FORA = 2.13, 0.075   # 14/12 (dono, desenho): 0,075 D por fora da pele (antes 0,035)
# Linhas brancas finas e cheias (q761–q780: as três juntas em 0,8 s; ~2 px a 720).
BRANCO_ESP, BRANCO_ALFA, BRANCO_DUR = 3.0, 0.92, 0.80
# Lábio pintado (q772–q885): entra de uma vez logo depois da palavra e sai sozinho ~4,7 s depois.
LABIO_FICA, LABIO_ALFA, LABIO_COR = 4.7, 0.85, (70, 48, 152)   # q800: média (81, 66, 157) BGR, com a textura

AREAS_PERFIL = ("contorno", "linha", "nariz", "mandibula")
AREAS_FRENTE = ("labios", "malar", "maca", "bigode", "queixo", "mandibula")


def _envelope(pts):
    """A curva por fora: liga só os pontos mais salientes (o fecho convexo), como a régua passando na pele."""
    idx = np.sort(cv2.convexHull(pts.astype(np.float32), returnPoints=False)[:, 0])
    env = pts[idx]
    return np.vstack([np.linspace(a, b, max(int(np.hypot(*(b - a)) / 3), 2), endpoint=False) for a, b in
                      zip(env[:-1], env[1:])] + [env[-1:]])


def contorno(d):
    """14/12 (dono, desenho): linha lisa que acompanha o perfil um pouco por fora da pele (0,075 D): da ponta do nariz,
    por baixo dele até o subnasal, pelo lábio de cima, a boca, o lábio de baixo, a dobra do queixo, o queixo e por
    baixo dele até 0,52 D atrás do fundo do queixo, rumo ao pescoço. Antes passava reta na frente dos lábios (o fecho
    convexo) e fazia zigue-zague embaixo do nariz."""
    P, D = TR.pontos_do_rosto(d)
    frente, tras, baixo, cima = TR.vetores(d)
    c = np.array(d["contorno"], float)
    c = c[np.argsort(c[:, 1])]
    mento = P["mento"]
    pts = c[(c[:, 1] >= P["ponta_nariz"][1] - 0.07 * D) & (c[:, 1] <= mento[1])]
    b = np.array(d.get("borda_queixo") or [], float)
    if len(b) and len(pts):
        atras = (b[:, 0] - mento[0]) * tras[0]
        ja = (pts[-1, 0] - mento[0]) * tras[0]   # a borda de baixo só entra depois de onde a frente parou
        sel = (atras > ja + 0.01 * D) & (atras <= 0.52 * D) & (b[:, 1] >= mento[1] - 0.05 * D)
        pts = np.vstack([pts, b[sel][np.argsort(atras[sel])]])
    base = TR.alisar(pts, 2)
    dentro = mento + tras * 0.5 * D + cima * 0.6 * D
    fora = TR.deslocar(base, CONTORNO_FORA * D, dentro)
    # embaixo do nariz o deslocamento cruza a si mesmo: sai o que ficou perto demais da pele
    perto = np.min(np.hypot(*(fora[:, None, :] - base[None, :, :]).transpose(2, 0, 1)), axis=1)
    fora = fora[perto >= 0.85 * CONTORNO_FORA * D]
    return TR.chaikin(TR.alisar(fora, 3), 2)


def _fora(v, frente):
    n = np.array([-v[1], v[0]])
    return n if n @ frente > 0 else -n


def linha_perfil(d):
    """14/12 (dono, desenho): reta vertical que desce de logo abaixo do nariz (subnasal) até passar do queixo, a
    mesma linha do tipo perfil (0,064 D à frente do subnasal até 0,16 D abaixo do fundo do queixo). Antes: diagonal da
    ponta do nariz ao queixo."""
    return TR.perfil("linha", "linha", d)[0][0]


def nariz_perfil(d):
    """Reta branca ao longo do dorso do nariz, por fora (q900, "rebitar")."""
    P, D = TR.pontos_do_rosto(d)
    frente, tras, baixo, cima = TR.vetores(d)
    a, b = P["ponta_nariz"], P["nasio"]
    v = (b - a) / (np.linalg.norm(b - a) + 1e-9)
    n = _fora(v, frente + cima * 0.3) * 0.10 * D
    return np.array([a - v * 0.10 * D + n, a + (b - a) * 0.80 + n])


def mandibula_perfil(d):
    """Curva branca por baixo do queixo seguindo a mandíbula até perto da orelha (q768–q776)."""
    P, D = TR.pontos_do_rosto(d)
    frente, tras, baixo, cima = TR.vetores(d)
    pts = [P["pogonio"] + frente * 0.06 * D + baixo * 0.10 * D, P["mento"] + baixo * 0.08 * D,
           P["mento"] + tras * 0.75 * D + baixo * 0.02 * D, P["mento"] + tras * 1.45 * D + cima * 0.30 * D,
           P["mento"] + tras * 1.70 * D + cima * 0.80 * D]
    return TR.suavizar(pts)


def construir(area, d, ajustes=None):
    """(caminhos, jeito, duração, quanto fica) da área nesta foto. Caminho = (Nx2 px da foto, peso de tempo); peso 0 =
    junto com o anterior (o outro lado do rosto). Jeito: "vermelho" (pontilhado), "branco" (linha cheia) ou "pinta"
    (o lábio). Quanto fica: None = até o corte."""
    malha = d.get("tipo") == "malha"
    if not malha:
        if area == "contorno":
            # 14/12 (dono): branco e cheio, como ele desenhou (antes vermelho pontilhado); o tempo de desenho segue
            return [(contorno(d), 1.0)], "branco", CONTORNO_DUR, None
        if area == "linha":
            return [(linha_perfil(d), 1.0)], "branco", BRANCO_DUR, None
        if area == "nariz":
            return [(nariz_perfil(d), 1.0)], "branco", BRANCO_DUR, None
        if area == "mandibula":
            return [(mandibula_perfil(d), 1.0)], "branco", BRANCO_DUR, None
        return da_reserva(area, d, ajustes)
    P = TR.malha3(d, ajustes)
    ca, la, frontal, u = LO._lados(P)
    lados = [ca] + ([la] if frontal else [])
    if area == "labios":
        boca = [P[i, :2] for i in LO.LABIOS]
        return [(TR.suavizar(boca, fechado=True), 1.0)], "pinta", 0.0, LABIO_FICA
    if area in ("malar", "maca"):
        return [(LO.triangulo(P, ld, u), 1.0 if k == 0 else 0.0) for k, ld in enumerate(lados)], "branco", BRANCO_DUR, None
    if area == "bigode":
        return [(LO.bigode(P, ld, u), 1.0 if k == 0 else 0.0) for k, ld in enumerate(lados)], "branco", BRANCO_DUR, None
    if area == "queixo":
        return [(LO.queixo(P, u, d.get("giro", 0.0)), 1.0)], "branco", BRANCO_DUR, None
    if area == "mandibula":
        return [(TR.suavizar(alvo.mandibula(P, ld, u, frontal)), 1.0 if k == 0 else 0.0)
                for k, ld in enumerate(lados)], "branco", BRANCO_DUR, None
    return da_reserva(area, d, ajustes)


def _pontos(jeito):
    """0 = linha; senão o tamanho dos pontinhos em relação ao padrão (a olheira vem mais grossa: canto.py, 14/12 noite)."""
    if jeito == "pontos":
        return 1.0
    if isinstance(jeito, dict) and jeito.get("jeito") == "pontos":
        return float(jeito.get("raio") or PONTO_RAIO) / PONTO_RAIO
    return 0.0


def da_reserva(area, d, ajustes=None):
    """14/12 (dono: todo tipo desenha todas as áreas): a área que o par não tem vem da forma aprovada em outro tipo
    (TR.reserva), desenhada como as linhas brancas cheias do par. Pausa (None) só conta tempo; "pontos" = pontinhos."""
    caminhos, origem = TR.reserva(area, d, ajustes, tipo_video="par")
    if origem in ("canto", "lousa"):   # o peso já é o tempo em segundos
        dur = sum(max(c[1], 0.0) for c in caminhos) or BRANCO_DUR
    elif origem == "dividido":
        import dividido
        dur = dividido.DURACAO.get(area, BRANCO_DUR)
    else:
        dur = TR.PADRAO.get(origem, (BRANCO_DUR,))[0] or BRANCO_DUR
    out = [(c[0], c[1], c[2]) if len(c) > 2 and _pontos(c[2]) else (c[0], c[1]) for c in caminhos]
    return out, "branco", dur, None


def _caixa(telas, hh, ww, m=14):
    tudo = np.vstack(telas)
    x0, y0 = max(int(tudo[:, 0].min()) - m, 0), max(int(tudo[:, 1].min()) - m, 0)
    x1, y1 = min(int(tudo[:, 0].max()) + m, ww), min(int(tudo[:, 1].max()) + m, hh)
    return x0, y0, x1, y1


def desenhar(q, tr, u, M):
    """Desenha o traço tr (de construir) no progresso u (0..1) por cima de q, com a foto levada à tela por M."""
    hh, ww = q.shape[:2]
    total = sum(c[1] for c in tr["caminhos"] if c[1] > 0) or 1.0
    ini, loc, partes = 0.0, 0.0, []
    for c in tr["caminhos"]:
        pts, peso = c[0], c[1]
        if peso > 0:
            fim = ini + peso / total
            loc = (u - ini) / (fim - ini) if fim > ini else 1.0
            ini = fim
        if loc <= 0 or pts is None:   # pausa: só conta o tempo (forma vinda de outro tipo, da_reserva)
            continue
        partes.append((np.asarray(pts, float).reshape(-1, 2) @ M[:, :2].T + M[:, 2], min(loc, 1.0),
                       _pontos(c[2]) if len(c) > 2 else 0.0))
    if not partes:
        return q
    x0, y0, x1, y1 = _caixa([p for p, _, _ in partes], hh, ww)
    if x1 <= x0 or y1 <= y0:
        return q
    k = 2
    dobro = np.zeros(((y1 - y0) * k, (x1 - x0) * k), np.uint8)
    jeito = tr["jeito"]
    for tela, frac, so_pontos in partes:
        local = (tela - [x0, y0]) * k
        if so_pontos:   # os pontinhos aparecem um a um, do tamanho da linha branca
            for pt in local[:max(int(np.ceil(frac * len(local))), 1)]:
                cv2.circle(dobro, (int(round(pt[0] * 16)), int(round(pt[1] * 16))),
                           int(round(BRANCO_ESP * k * 0.9 * so_pontos * 16)),
                           255, -1, cv2.LINE_AA, 4)
        elif jeito == "pinta":
            cv2.fillPoly(dobro, [np.round(local * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        elif jeito == "vermelho":
            TR.pontilhar(dobro, local, frac, PONTO_RISCO * k, PONTO_VAO * k, PONTO_ESP * k)
        else:
            TR.pontilhar(dobro, local, frac, 1e9, 0.0, BRANCO_ESP * k)
    a = cv2.resize(dobro, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    rec = q[y0:y1, x0:x1].astype(np.float32)
    if jeito == "pinta":   # batom: o vermelho por cima, mas a textura do lábio continua (a luz de cada ponto fica)
        a = cv2.GaussianBlur(a, (0, 0), 1.2) * LABIO_ALFA
        luz = cv2.cvtColor(q[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY).astype(np.float32)
        media = float(luz[a > 0.3].mean()) if (a > 0.3).any() else 128.0
        cor = np.array(LABIO_COR, np.float32)[None, None, :] * np.clip(luz / max(media, 1.0), 0.55, 1.35)[..., None]
        rec = rec * (1 - a[..., None]) + np.clip(cor, 0, 255) * a[..., None]
    elif jeito == "vermelho":
        rec = rec * (1 - a[..., None]) + np.array(VERMELHO, np.float32) * a[..., None]
    else:
        sb = np.roll(cv2.GaussianBlur(a, (0, 0), 2.0), 1, axis=0)
        rec *= (1 - 0.15 * sb)[..., None]
        a = a * BRANCO_ALFA
        rec = rec * (1 - a[..., None]) + 255.0 * a[..., None]
    q[y0:y1, x0:x1] = np.clip(rec, 0, 255).astype(np.uint8)
    return q


# ---------------------------------------------------------------- foto do par
def fosco(img, dt):
    """Entrada do cartão como vidro fosco: borrado e clareado, fica nítido em FOSCO_DUR."""
    if dt >= FOSCO_DUR:
        return img
    e = 1.0 - max(dt, 0.0) / FOSCO_DUR
    s = FOSCO_BORRAO * e
    out = cv2.GaussianBlur(img, (0, 0), s) if s > 0.3 else img
    return np.clip(out.astype(np.float32) * (1 - FOSCO_VEU * e) + 255.0 * FOSCO_VEU * e, 0, 255).astype(np.uint8)
