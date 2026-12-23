"""Tipo "canto" (quarta referência, medida quadro a quadro em 11/12/2026; references/canto.md).

A profissional aparece RECORTADA (sem o fundo) na frente da foto do antes: grande no gancho, depois pequena no canto de
baixo à esquerda, e some numa pausa; daí em diante só a voz. Na foto entram marcas PRETAS (círculo, setas, riscos,
pontinhos, linhas), cada uma na palavra; todas somem juntas na frase da virada e o depois entra por fusão. Legenda de
duas linhas brancas com um marca-texto rosa que vai pintando as palavras conforme ela fala (14/12 noite, dono: a
faixa rosa não se usa mais; o canto usa a legenda dos outros tipos e a classe Legenda abaixo ficou sem uso).
Mudanças do dono sobre o modelo (11/12): foto da paciente no centro do começo ao fim,
risquinhos brancos como nos outros tipos e legenda centralizada.

Aqui ficam as três peças novas: o recorte da profissional (Recortador), as marcas pretas (caminhos) e a legenda com
marca-texto (Legenda). A montagem é de render.py, como nos outros tipos.
"""
import re
from pathlib import Path

import cv2
from comum import salvar_imagem, ler_pixels
import numpy as np

from comum import OLHEIRA_RAIO, W
from tracos import lado_frente, malha3, ponta_de_seta, suavizar

ASSETS = Path(__file__).resolve().parent.parent / "assets"
# O recortador (MediaPipe Selfie Multiclass, Apache 2.0, CREDITOS.md) saiu do pacote em 14/12 (era 75% do tamanho dele):
# vem de assets/ nas instalações antigas ou é baixado do endereço oficial na primeira vez (baixar.recorte).
FONTE = ASSETS / "OpenSans.ttf"   # SIL OFL (a mesma da video-falado); peso 800 a 46 px: a mais parecida com a do modelo
#                                   em largura, altura e miolo das letras entre as fontes liberadas que a skill tem

# ---------------------------------------------------------------- medidas do modelo (a 720 levadas a 1080x1920)
# A profissional: testa-queixo em fração da altura da tela, onde fica o queixo e o nariz.
#   grande (gancho): 0,26 da altura, queixo a 0,55, nariz a 0,45 da largura (aproxima x1,17 no corte da fala)
#   canto: 0,155 da altura, queixo a 0,737, nariz a 0,26 da largura; o corpo vai até a borda de baixo
PROF = {"grande": {"rosto": 0.26, "queixo": 0.55, "x": 0.45},
        "canto": {"rosto": 0.155, "queixo": 0.737, "x": 0.26}}
SAI_DEPOIS = 0.23      # ela some 0,23 s depois do fim da última palavra, no meio da pausa (modelo: q686)
GRUDA_CORTE = 0.15     # a troca grande -> canto -> sai cai no corte da fala se houver um a menos disto
# A foto do antes, enquadrada pelo rosto (testa-queixo, queixo, meio do rosto na largura). O enquadramento muda SECO
# junto com os acontecimentos: quando ela some (aproxima) e quando as marcas somem. No modelo o rosto ficava à direita
# (0,63–0,66); o dono pediu no centro desde o começo, com ela grande na frente também (11/12).
FOTO = {"grande": (0.424, 0.577, 0.5), "canto": (0.424, 0.577, 0.5), "sem_prof": (0.45, 0.545, 0.5),
        "somem": (0.453, 0.585, 0.5), "depois": (0.38, 0.47, 0.5)}
FUSAO_DUR = 12 / 30    # fusão para o depois: 12 quadros, sem alinhar (outra roupa, outro fundo)
CURVA_FUSAO = [0, .06, .12, .19, .30, .36, .42, .48, .60, .68, .76, .92, 1.0]   # medida no modelo, quadro a quadro

# Marcas: os mesmos risquinhos brancos tracejados dos outros tipos (pedido do dono, 11/12: "manter os risquinhos no
# branco e com o mesmo tipo que já fazemos"). Queixo, lábios, maçã e mandíbula saem com o desenho do tipo perfil na
# foto de frente/3/4; as outras áreas (nariz, têmpora, olheira...) usam as formas daqui, no mesmo tracejado branco.
AREA_BRANCA = {"queixo": "queixo", "labios": "labios", "maca": "malar", "malar": "malar", "mandibula": "mandibula"}

# Legenda (medida a 720: linhas de base a 0,766 e 0,797 da altura, faixa rosa de 0,745 a 0,773 e de 0,775 a 0,803;
# letra alta ~24 px). Rosa #DA0065. No modelo o texto começava a 0,364 da largura; o dono pediu cada linha centralizada.
LEG_PX = 46
LEG_PESO = 800
LEG_BASES = (1471, 1530)
LEG_LARGURA = 520       # largura máxima de uma linha (o modelo quebra com ~20 letras)
FAIXA_CIMA, FAIXA_BAIXO = 41, 13   # a faixa vai de 41 px acima da linha de base a 13 px abaixo
FAIXA_ESQ, FAIXA_DIR = 18, 8       # sobra da faixa antes da 1ª letra e depois da última pintada
FAIXA_INCLINA = 0.14               # bordas da faixa inclinadas como "/" (tan ~8 graus)
ROSA = (101, 0, 218)               # BGR
LEG_PAUSA = 0.30        # pausa maior que isto entre dois blocos: a legenda some 0,13 s depois da última palavra
LEG_SOME = 0.13


# ---------------------------------------------------------------- recorte da profissional
def _guiado(I, p, r, eps):
    """Filtro guiado (He et al.): a máscara grosseira do modelo ganha a borda da imagem (fios de cabelo)."""
    I = I.astype(np.float32) / 255.0
    m = lambda x: cv2.boxFilter(x, -1, (r, r))
    mI, mp_ = m(I), m(p)
    a = (m(I * p) - mI * mp_) / (m(I * I) - mI * mI + eps)
    b = mp_ - a * mI
    return np.clip(m(a) * I + m(b), 0.0, 1.0)


RECORTE_VERSAO = 1   # mudou o jeito de recortar: o recorte guardado é refeito


from weakref import WeakSet
_segmentadores = WeakSet()


def fechar_recortes():
    """Libera os modelos antes do encerramento das threads de inferência."""
    for obj in list(_segmentadores):
        if obj.seg is not None:
            obj.seg.close()
            obj.seg = None
    _segmentadores.clear()


class Recortador:
    """Separa a pessoa do fundo, quadro a quadro, com o segmentador de várias classes do MediaPipe (cabelo, pele do
    rosto, pele do corpo, roupa). Só o pedaço do quadro que vai aparecer na tela é processado. Entre quadros seguidos
    a máscara é suavizada no tempo (sem tremer); num corte da fala ela recomeça.

    O recorte pronto de cada quadro fica guardado em `pasta` (a primeira montagem é a única que recorta; os ajustes
    seguintes só leem). Se a fala ou o jeito de recortar mudar, o guardado é apagado e refeito."""

    def __init__(self, pasta=None, chave=None):
        import json
        self.modelo = ASSETS / "selfie_multiclass_256x256.tflite"
        if not self.modelo.is_file():
            raise SystemExit("O pacote não contém o modelo de recorte da apresentadora.")
        self.seg = None
        self.ant = None
        self.pasta = None
        if pasta is not None:
            pasta = Path(pasta)
            pasta.mkdir(parents=True, exist_ok=True)
            chave = dict(chave or {}, versao=RECORTE_VERSAO)
            arq = pasta / "chave.json"
            try:
                velha = json.loads(arq.read_text(encoding="utf-8"))
            except Exception:
                velha = None
            if velha != chave:
                for f in pasta.glob("*.png"):
                    f.unlink()
                arq.write_text(json.dumps(chave), encoding="utf-8")
            self.pasta = pasta

    def _segmentador(self):
        if self.seg is None:
            import importlib.util, sys as _s, types   # o mediapipe abre o matplotlib sem usar; no servidor ele não existe
            # 14/12: se o detector de rosto já pôs o substituto, find_spec falha (ValueError): basta o que já está
            if "matplotlib" not in _s.modules and importlib.util.find_spec("matplotlib") is None:
                for _n in ("matplotlib", "matplotlib.pyplot"):
                    _s.modules.setdefault(_n, types.ModuleType(_n))
            import mediapipe as mp
            from mediapipe.tasks import python as mpt
            from mediapipe.tasks.python import vision
            op = vision.ImageSegmenterOptions(
                base_options=mpt.BaseOptions(model_asset_buffer=self.modelo.read_bytes()),
                output_confidence_masks=True, output_category_mask=False)
            self.seg = vision.ImageSegmenter.create_from_options(op)
            _segmentadores.add(self)
            self.mp = mp
        return self.seg

    def _mascara(self, rec):
        """Máscara 0..1 da pessoa no recorte `rec` (BGR). O modelo trabalha em quadrado: o recorte vai centrado num
        quadrado com a própria imagem em volta espelhada, e volta ao tamanho dele."""
        seg = self._segmentador()
        h, w = rec.shape[:2]
        lado = max(h, w)
        py, px = (lado - h) // 2, (lado - w) // 2
        quad = cv2.copyMakeBorder(rec, py, lado - h - py, px, lado - w - px, cv2.BORDER_REFLECT)
        peq = cv2.resize(quad, (512, 512), interpolation=cv2.INTER_AREA)
        r = seg.segment(self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=cv2.cvtColor(peq, cv2.COLOR_BGR2RGB)))
        fundo = r.confidence_masks[0].numpy_view().astype(np.float32)
        pessoa = np.clip(1.0 - fundo, 0.0, 1.0)
        pessoa = cv2.resize(pessoa, (lado, lado), interpolation=cv2.INTER_LINEAR)[py:py + h, px:px + w]
        return pessoa

    def _alfa(self, rec, n, caixa, novo, guardar):
        """Recorte (0..255) do pedaço `rec` do quadro n da fala: do guardado ou calculado agora."""
        arq = (self.pasta / ("%05d_%d_%d_%d_%d.png" % ((n,) + caixa))) if self.pasta is not None else None
        if arq is not None and arq.exists():
            a8 = ler_pixels(arq, cv2.IMREAD_GRAYSCALE)
            if a8 is not None and a8.shape == rec.shape[:2]:
                self.ant = None   # o próximo calculado recomeça a suavização
                return a8
        m = self._mascara(rec)
        if not novo and self.ant is not None and self.ant.shape == m.shape:
            m = 0.6 * m + 0.4 * self.ant   # suaviza no tempo (a máscara do modelo treme de um quadro para o outro)
        self.ant = m
        g = cv2.cvtColor(rec, cv2.COLOR_BGR2GRAY)
        r = max(5, int(round(0.012 * max(rec.shape[:2]))) | 1)
        a = _guiado(g, m, r, 1e-3)
        a = np.clip((a - 0.25) / 0.55, 0.0, 1.0) ** 1.2   # borda firme e sem halo claro em volta
        a8 = np.round(a * 255).astype(np.uint8)
        if arq is not None and guardar:
            salvar_imagem(str(arq), a8, [cv2.IMWRITE_PNG_COMPRESSION, 1])
        return a8

    def compor(self, q, f, M, n=0, novo=True, guardar=False):
        """Põe a pessoa do quadro bruto `f` (quadro n da fala, levado à tela pela matriz M) em cima de `q`. Só a
        área em volta dela é levada à tela e misturada (o resto da foto não muda)."""
        H_, W_ = q.shape[:2]
        fh, fw = f.shape[:2]
        s, tx, ty = M[0, 0], M[0, 2], M[1, 2]
        x0, x1 = int(max(np.floor(-tx / s) - 8, 0)), int(min(np.ceil((W_ - tx) / s) + 8, fw))
        y0, y1 = int(max(np.floor(-ty / s) - 8, 0)), int(min(np.ceil((H_ - ty) / s) + 8, fh))
        if x1 - x0 < 16 or y1 - y0 < 16:
            return q
        rec = f[y0:y1, x0:x1]
        a8 = self._alfa(rec, n, (x0, y0, x1, y1), novo, guardar)
        bx, by, bw, bh = cv2.boundingRect(a8)
        if bw == 0 or bh == 0:
            return q
        bx, by = max(bx - 2, 0), max(by - 2, 0)
        bw, bh = min(bw + 4, a8.shape[1] - bx), min(bh + 4, a8.shape[0] - by)
        X0, Y0 = max(int(np.floor(tx + s * (x0 + bx))), 0), max(int(np.floor(ty + s * (y0 + by))), 0)
        X1, Y1 = min(int(np.ceil(tx + s * (x0 + bx + bw))) + 1, W_), min(int(np.ceil(ty + s * (y0 + by + bh))) + 1, H_)
        if X1 <= X0 or Y1 <= Y0:
            return q
        Mr = np.array([[s, 0, tx + s * (x0 + bx) - X0], [0, s, ty + s * (y0 + by) - Y0]], np.float64)
        tam = (X1 - X0, Y1 - Y0)
        pt = cv2.warpAffine(rec[by:by + bh, bx:bx + bw], Mr, tam, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        at = cv2.warpAffine(a8[by:by + bh, bx:bx + bw], Mr, tam, flags=cv2.INTER_LINEAR, borderValue=0)
        at = (at.astype(np.float32) / 255.0)[..., None]
        q = q.copy()
        reg = q[Y0:Y1, X0:X1].astype(np.float32)
        q[Y0:Y1, X0:X1] = np.clip(reg + (pt.astype(np.float32) - reg) * at, 0, 255).astype(np.uint8)
        return q


# ---------------------------------------------------------------- marcas pretas
OLHO_FORA = {"R": 33, "L": 263}
BORDA = {"R": 234, "L": 454}
CANTO = {"R": 61, "L": 291}
ASA_FORA = {"R": 64, "L": 294}
QUEIXADA = {"R": 172, "L": 397}       # ângulo de baixo da bochecha (papada)
PALPEBRA = {"R": [155, 154, 153, 145, 144, 163, 7, 33], "L": [382, 381, 380, 374, 373, 390, 249, 263]}
LABIO_SUP = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291]
LABIO_INF = [291, 375, 321, 405, 314, 17, 84, 181, 91, 146, 61]
LABIOS = LABIO_SUP + LABIO_INF[1:-1]
QUEIXO = [149, 176, 148, 152, 377, 400, 378]
# 14/12 (dono, desenho): medidas tiradas do desenho dele sobre as fotos de frente e de 3/4, em u e nos eixos do rosto
# (fora = para longe do nariz, do lado de cá; baixo = ey). Cada par é (fora, baixo) a partir do ponto dito.
TEMPORA_ARCO = [(1.40, -1.98), (1.35, -1.58), (1.33, -1.18), (1.34, -0.80), (1.44, -0.42), (1.66, -0.02)]   # olho
TEMPORA_LEQUE = ((1.32, -0.42), ((-52, 1.73), (-23, 1.99), (9, 1.77)))   # ponto de encontro (olho); ângulo, tamanho
PAPADA_34 = {"R": [172, 136, 150, 149, 176], "L": [397, 365, 379, 378, 400]}
PAPADA_34_DESCE = [0.44, 0.93, 0.92, 0.73, 0.50]
PAPADA_FRENTE = [136, 150, 149, 176, 148, 152, 377, 400, 378, 379, 365]
PAPADA_FRENTE_DESCE = [1.29, 1.36, 1.40, 1.44, 1.45, 1.47, 1.45, 1.44, 1.40, 1.36, 1.29]

FORMA = {"queixo": "circulo", "nariz": "linha", "labios": "pontos", "maca": "hachura", "malar": "hachura",
         "tempora": "hachura", "olheira": "pontos", "bigode": "linha", "mandibula": "linha", "papada": "circulo",
         "marionete": "circulo", "queda": "seta"}
AREAS = tuple(FORMA)


def _eixos(P):
    ex = P[263, :2] - P[33, :2]
    ex = ex / (np.linalg.norm(ex) + 1e-9)
    return ex, np.array([-ex[1], ex[0]])


def _unit(v):
    return v / (np.linalg.norm(v) + 1e-9)


def circulo(c, rx, ry, ex, ey, inicio=-110.0):
    """Círculo à mão (modelo: 13 quadros): dá uma volta e passa um pouco do começo, sem fechar perfeito."""
    th = np.radians(np.linspace(inicio, inicio + 372, 90))
    r = 1 + 0.03 * np.sin(2 * th + 0.7) + np.linspace(0.0, 0.06, len(th))
    return c + (np.cos(th) * rx * r)[:, None] * ex + (np.sin(th) * ry * r)[:, None] * ey


def seta(p0, p1, u):
    """Seta reta: o corpo e depois a ponta, quase de uma vez (modelo: 3–5 quadros)."""
    d = p1 - p0
    braco = max(0.30 * np.linalg.norm(d), 0.32 * u)
    return [(np.linspace(p0, p1, 16), 0.10), (ponta_de_seta(p1, d, braco, 36.0), 0.06)]


def hachura(c, d_risco, d_grupo, u, n=6, comp=0.9, passo=0.18):
    """Riscos curtos e paralelos lado a lado, um de cada vez (modelo: têmpora e queixo)."""
    out = []
    for k in range(n):
        m = c + d_grupo * (k - (n - 1) / 2) * passo * u
        # à mão, como no modelo: cada risco levemente curvo e de tamanho um pouco diferente
        L = comp * u / 2 * (1.0 + 0.12 * np.sin(2.3 * k + 0.5))
        lado = np.array([-d_risco[1], d_risco[0]])
        s = np.linspace(-1, 1, 12)[:, None]
        out.append((m + d_risco * L * s + lado * 0.03 * u * (1 - s ** 2), 0.055))
        if k < n - 1:
            out.append((None, 0.012))
    return out


def pontos(curva, u, passo=0.28):
    """Pontinhos ao longo de uma curva, surgindo em ordem (modelo: olheira e queixo)."""
    c = np.asarray(curva, float)
    cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
    n = max(int(cum[-1] / (passo * u)), 3)
    s = np.linspace(0, cum[-1], n + 1)
    return np.column_stack([np.interp(s, cum, c[:, 0]), np.interp(s, cum, c[:, 1])])


def oval(topo, meio, larg, n=80):
    """Oval à mão em pé, do alto (`topo`) ao fundo, com o meio em `meio` e meia largura `larg`; começa no alto e
    passa um pouco do começo ao fechar (o dono desenhou o alto redondo, 14/12)."""
    e = _unit(meio - topo)
    L = float(np.linalg.norm(meio - topo))
    lado = np.array([-e[1], e[0]])
    s = np.linspace(0.0, 2 * np.pi * 1.03, n)
    return topo + np.outer(L * (1 - np.cos(s)), e) + np.outer(larg * np.sin(s), lado)


def caminhos(area, forma, d, ajustes=None, tipo="canto"):
    """Lista de (caminho em px da foto ou None = pausa, segundos[, "pontos"]) da área, no lado do rosto que aparece.
    `tipo` é o tipo do vídeo (canto, cartao ou simetria): a têmpora muda entre eles (14/12)."""
    if d.get("tipo") != "malha":
        raise SystemExit("No tipo canto as marcas vão numa foto de frente ou de 3/4, não no perfil.")
    P = malha3(d, ajustes)
    ld, frente, frontal, u = lado_frente(P)
    ex, ey = _eixos(P)
    fora = ex if ld == "L" else -ex
    p = lambda i: P[i, :2].astype(float)
    forma = forma or FORMA.get(area)
    if area not in FORMA:
        raise SystemExit("No tipo canto as áreas são: %s (pedido: %s)." % (", ".join(AREAS), area))

    if area == "queixo":
        c = 0.55 * p(152) + 0.45 * p(17) + ey * 0.10 * u
        if forma == "circulo":
            return [(circulo(c, 1.35 * u, 1.05 * u, ex, ey), 0.43)]
        if forma == "seta":   # projetar: para baixo e, no 3/4, um pouco para a frente
            dirc = _unit(ey + (np.array([frente, 0.0]) * 0.5 if not frontal else 0))
            return seta(p(152) + dirc * 0.45 * u, p(152) + dirc * 1.45 * u, u)
        if forma == "pontos":
            boca = P[[13, 14], :2].mean(0)
            curva = suavizar([p(i) + _unit(p(i) - boca) * 0.30 * u for i in QUEIXO[1:-1]])
            return [(pontos(curva, u), 0.25, "pontos")]
        if forma == "hachura":
            return hachura(c, _unit(ey * 0.8 + fora * 0.6), ex, u, n=5, comp=0.6, passo=0.16)
    if area == "nariz":   # a linha do nariz (modelos 4 e 8, "rebitar"): reta fina ao longo do dorso, por fora da pele
        if frontal:   # 14/12 (dono): de frente a linha vai EM CIMA do nariz, pelo dorso, como na antes-depois
            #           (mapa.DORSO de lá: do násio à ponta); antes corria ao lado do nariz
            return [(suavizar([p(i) for i in (168, 6, 197, 195, 5, 4, 1)]), 0.30)]
        # 14/12 (dono, desenho): no 3/4 também EM CIMA do dorso, do meio das sobrancelhas até perto da ponta, seguindo
        # a curva (antes começava no canto de dentro do olho de lá, fora do nariz)
        topo = p(168) + fora * 0.15 * u - ey * 0.97 * u
        return [(suavizar([topo, p(8) + fora * 0.14 * u, p(168), p(6), p(197), p(195), p(5)]), 0.30)]
    if area == "labios":
        c = P[LABIOS, :2].mean(0)
        sup = suavizar([c + (p(i) - c) * 1.12 for i in LABIO_SUP])
        inf = suavizar([c + (p(i) - c) * 1.14 for i in LABIO_INF[1:-1]])
        return [(pontos(sup, u, 0.24), 0.22, "pontos"), (None, 0.12), (pontos(inf, u, 0.24), 0.18, "pontos")]
    if area == "tempora" and tipo == "canto":   # 14/12 (dono, desenho): o canto tem forma própria na têmpora
        out = []
        if frontal:   # um arco tracejado ")" "(" em cada têmpora, ao lado do rabo da sobrancelha
            for lado in (ld, "L" if ld == "R" else "R"):
                fo = ex if lado == "L" else -ex
                ol = p(OLHO_FORA[lado])
                out += [(suavizar([ol + fo * a * u + ey * b * u for a, b in TEMPORA_ARCO]), 0.20), (None, 0.10)]
            return out[:-1]
        (a, b), riscos = TEMPORA_LEQUE   # no 3/4, um leque de 3 linhas que se encontram ao lado do olho
        junta = p(OLHO_FORA[ld]) + fora * a * u + ey * b * u
        for ang, comp in riscos:
            r = np.radians(ang)
            longe = junta + (fora * np.cos(r) + ey * np.sin(r)) * comp * u
            out += [(np.linspace(longe, junta, 14), 0.10), (None, 0.04)]
        return out[:-1]
    if area in ("maca", "malar", "tempora"):
        o = p(OLHO_FORA[ld])
        lat = max(float((p(BORDA[ld]) - o) @ fora), 0.6 * u)
        if area == "tempora" and frontal:   # 14/12 (dono): de frente mais baixa, ao lado do rabo da sobrancelha
            c = o + fora * 1.50 * u - ey * 0.85 * u
        elif area == "tempora":
            c = o + fora * 0.55 * lat - ey * 1.55 * u
        else:   # no osso da maçã, abaixo do canto de fora do olho
            c = o + fora * 0.25 * lat + ey * 1.35 * u
        d_risco = _unit(ey * np.cos(np.radians(30)) - fora * np.sin(np.radians(30)))
        if area == "tempora" and frontal:   # 14/12 (dono, desenho): 5 risquinhos curtos empilhados de cima para baixo
            return hachura(c, d_risco, ey, u, n=5, comp=0.55, passo=0.24)
        return hachura(c, d_risco, _unit(fora - ey * 0.25), u)
    if area == "olheira":   # 14/12 (dono): de frente nos dois olhos, como na antes-depois; no 3/4 só o de cá
        out = []
        for lado in ((ld, "L" if ld == "R" else "R") if frontal else (ld,)):
            lid = [p(i) for i in PALPEBRA[lado]]
            t = np.linspace(0, 1, len(lid))
            out.append((pontos(suavizar([q + ey * (0.45 + 0.35 * k) * u for q, k in zip(lid, t)]), u), 0.20,
                        {"jeito": "pontos", "raio": OLHEIRA_RAIO}))
        return out
    if area == "bigode":   # 14/12 noite (dono): "não é para ser uma seta, é para ser só um risco". A forma da antes-depois
        #   (mapa.geometria_regiao "bigode_chines"): da asa do nariz até o lado do canto da boca, abaulada para fora,
        #   seguindo o sulco; de frente nos dois lados, no 3/4 só o de cá. A seta das 13h foi leitura errada do desenho.
        import alvo
        out = []
        for k, lado in enumerate((ld, "L" if ld == "R" else "R") if frontal else (ld,)):
            fo = fora if lado == ld else -fora
            a_ = alvo.queixa("bigode_chines", P, lado, 0.0, u, frontal)
            b_ = p(CANTO[lado]) + fo * 0.3 * u + ey * 0.05 * u
            c_ = 0.5 * (a_ + b_) + fo * 0.35 * u
            t = np.linspace(0, 1, 12)[:, None]
            out.append(((1 - t) ** 2 * a_ + 2 * (1 - t) * t * c_ + t ** 2 * b_, 0.30 if k == 0 else 0.0))
        return out
    if area == "mandibula":
        import alvo
        return [(suavizar(alvo.mandibula(P, ld, u, frontal)), 1.0)]
    if area == "papada":   # 14/12 (dono, desenho): curva tracejada por baixo do queixo, onde ele encontra o pescoço
        if frontal:   # um U raso de baixo de uma mandíbula até a outra
            pts = [p(i) + ey * k * u for i, k in zip(PAPADA_FRENTE, PAPADA_FRENTE_DESCE)]
            pts[0], pts[-1] = 0.5 * (pts[0] + pts[1]), 0.5 * (pts[-1] + pts[-2])
        else:         # do ângulo da mandíbula para a frente, até embaixo do queixo
            pts = [p(i) + ey * k * u for i, k in zip(PAPADA_34[ld], PAPADA_34_DESCE)]
        return [(suavizar(pts), 0.43)]
    if area == "marionete":   # 14/12 (dono, desenho): oval tracejado pequeno logo abaixo do canto da boca, no rosto
        c0 = p(CANTO[ld])
        topo = c0 + fora * (0.08 if frontal else 0.38) * u + ey * (0.32 if frontal else 0.13) * u
        meio = c0 + fora * (0.27 if frontal else 0.77) * u + ey * (1.24 if frontal else 1.22) * u
        return [(oval(topo, meio, (0.77 if frontal else 0.87) * u), 0.43)]
    if area == "queda":   # 14/12 (dono, desenho): seta em diagonal que sai da lateral do olho e desce para dentro, até
        #                 abaixo do canto de fora do olho (antes: seta para baixo perto da orelha)
        o = p(OLHO_FORA[ld])
        if frontal:
            return seta(o + fora * 1.63 * u - ey * 0.23 * u, o + fora * 0.70 * u + ey * 1.55 * u, u)
        return seta(o + fora * 2.38 * u - ey * 0.43 * u, o + fora * 1.72 * u + ey * 1.16 * u, u)
    raise SystemExit("A forma %s não existe para %s no tipo canto." % (forma, area))


# ---------------------------------------------------------------- legenda com marca-texto
def _fonte():
    from PIL import ImageFont
    f = ImageFont.truetype(str(FONTE), LEG_PX)
    try:
        f.set_variation_by_axes([LEG_PESO])
    except Exception:
        pass
    return f


class Legenda:
    """Blocos de até duas linhas; o rosa pinta letra a letra no tempo de cada palavra; troca de bloco no fim de frase
    ou quando não cabe mais (modelo: 41 blocos em 50 s); some nas pausas longas."""

    def __init__(self, palavras, corrige=()):
        from PIL import Image, ImageDraw
        self.f = _fonte()
        troca = {int(c["de"]): c for c in corrige}
        pula = {i for c in corrige for i in range(int(c["de"]) + 1, int(c.get("ate", c["de"])) + 1)}
        ws = []
        for k, w in enumerate(palavras):
            if k in pula:
                continue
            txt = (troca[k]["texto"] if k in troca else w["w"]).strip()
            if not re.sub(r"[^\w]", "", txt):
                continue
            e = palavras[int(troca[k].get("ate", k))]["e"] if k in troca else w["e"]
            ws.append({"txt": txt, "s": float(w["s"]), "e": float(e)})
        if ws and ws[0]["txt"][:1].islower():
            ws[0]["txt"] = ws[0]["txt"][:1].upper() + ws[0]["txt"][1:]
        esp = self.f.getlength(" ")
        blocos, atual, linhas = [], [], [[]]
        for i, w in enumerate(ws):
            larg = self.f.getlength(w["txt"])
            lin = linhas[-1]
            x = (sum(self.f.getlength(v["txt"]) for v in lin) + esp * len(lin)) if lin else 0.0
            if lin and x + larg > LEG_LARGURA:
                if len(linhas) == 2:
                    blocos.append(linhas)
                    linhas = [[]]
                else:
                    linhas.append([])
            linhas[-1].append(w)
            fim_frase = w["txt"][-1:] in ".?!"
            pausa = (ws[i + 1]["s"] - w["e"]) if i + 1 < len(ws) else 9.0
            if fim_frase or pausa > LEG_PAUSA:
                blocos.append(linhas)
                linhas = [[]]
        if linhas[0]:
            blocos.append(linhas)
        self.blocos = []
        for b in blocos:
            itens = []
            for li, lin in enumerate(b):
                x = 0.0
                for w in lin:
                    larg = self.f.getlength(w["txt"])
                    itens.append(dict(w, linha=li, x0=x, x1=x + larg))
                    x += larg + esp
            fim = {}
            for it in itens:
                fim[it["linha"]] = max(fim.get(it["linha"], 0.0), it["x1"])
            for it in itens:   # cada linha centralizada na tela
                desloca = round((W - fim[it["linha"]]) / 2)
                it["x0"] += desloca
                it["x1"] += desloca
            im = Image.new("L", (W, 160), 0)
            dr = ImageDraw.Draw(im)
            for it in itens:
                dr.text((it["x0"], 50 + 59 * it["linha"]), it["txt"], font=self.f, fill=255, anchor="ls")
            m = np.asarray(im, np.float32) / 255.0
            self.blocos.append({"itens": itens, "mask": m, "s": itens[0]["s"], "e": itens[-1]["e"]})
        for k, b in enumerate(self.blocos):
            prox = self.blocos[k + 1]["s"] if k + 1 < len(self.blocos) else b["e"] + 0.4
            b["fim"] = prox if prox - b["e"] <= LEG_PAUSA else b["e"] + LEG_SOME
        self.inicios = [b["s"] for b in self.blocos]

    def _frente(self, b, t):
        """Até onde o rosa já pintou: (linha, x) — o x anda por cada palavra do começo ao fim dela e pelo espaço
        até a próxima."""
        its = b["itens"]
        for k, it in enumerate(its):
            if t < it["s"]:
                if k == 0:
                    return None
                ant = its[k - 1]
                if ant["linha"] != it["linha"]:
                    return ant["linha"], ant["x1"]
                u = (t - ant["e"]) / max(it["s"] - ant["e"], 1e-6)
                return it["linha"], ant["x1"] + (it["x0"] - ant["x1"]) * float(np.clip(u, 0, 1))
            if t <= it["e"]:
                u = (t - it["s"]) / max(it["e"] - it["s"], 1e-6)
                return it["linha"], it["x0"] + (it["x1"] - it["x0"]) * u
        return its[-1]["linha"], its[-1]["x1"]

    def desenhar(self, q, t):
        import bisect
        k = bisect.bisect_right(self.inicios, t) - 1
        if k < 0 or t >= self.blocos[k]["fim"]:
            return q
        b = self.blocos[k]
        fr = self._frente(b, t)
        if fr is not None:
            lf, xf = fr
            for li in range(lf + 1):
                da_linha = [it for it in b["itens"] if it["linha"] == li]
                fim_x = xf if li == lf else max(it["x1"] for it in da_linha)
                base = LEG_BASES[li]
                y0, y1 = base - FAIXA_CIMA, base + FAIXA_BAIXO
                xl, xr = da_linha[0]["x0"] - FAIXA_ESQ, fim_x + FAIXA_DIR
                dx = (y1 - y0) * FAIXA_INCLINA
                pol = np.array([[xl + dx, y0], [xr + dx, y0], [xr, y1], [xl, y1]]) * 16
                cv2.fillPoly(q, [pol.astype(np.int32)], ROSA, cv2.LINE_AA, 4)
        m = b["mask"]
        y0, x0 = LEG_BASES[0] - 50, 0
        h, w = m.shape
        h, w = min(h, q.shape[0] - y0), min(w, q.shape[1] - x0)
        reg = q[y0:y0 + h, x0:x0 + w].astype(np.float32)
        a = m[:h, :w, None]
        q[y0:y0 + h, x0:x0 + w] = np.clip(reg * (1 - a) + 255.0 * a, 0, 255).astype(np.uint8)
        return q
