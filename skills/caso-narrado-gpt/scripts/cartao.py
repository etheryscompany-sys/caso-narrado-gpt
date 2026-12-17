"""Tipo "cartao" (quinta referência, medida quadro a quadro em 11/12/2026; references/cartao.md).

A profissional fala para a câmera. No gancho, um CARTÃO de cantos redondos com o rosto da paciente sobe por trás dela
(ela fica recortada na frente), com a frase escrita dentro, e a imagem inteira aproxima rápido numa palavra forte. Os
planos dela trocam no começo de cada frase; quando ela cita a área, corta para a paciente em close, com os risquinhos
brancos (cada um some sozinho); o antes DERRETE no depois no verbo do resultado; no fim um título desliza da esquerda.
Legenda pequena, de 1 a 3 palavras, um pouco abaixo do meio; palavras-chave em itálico serifado.

Aqui ficam as peças novas: o cartão, os textos (legenda, texto do cartão, título) e o derreter. A montagem é de
render.py, como nos outros tipos; o recorte de quem fala é o do tipo canto (canto.Recortador).
"""
import re
from pathlib import Path

import cv2
import numpy as np

from comum import FPS, H, LEGENDA_PX, SERIFA, W

ASSETS = Path(__file__).resolve().parent.parent / "assets"
SANS = ASSETS / "OpenSans.ttf"            # SIL OFL. Medida contra o modelo: largura e altura das letras batem (a Inter
#                                           Tight, mais estreita, precisava de letra 10–20% mais alta para a mesma largura)
SERIFA_IT = ASSETS / "Newsreader-Italic.ttf"   # SIL OFL, a mesma itálica de livro da video-falado
TITULO_SANS = ASSETS / "InterTight.ttf"   # SIL OFL. Só no título: lá o modelo usa letra pesada, fechada e com as letras
#                                           quase encostando (comparado lado a lado em 11/12); no resto a Open Sans bate
SERIFA_TITULO = ASSETS / "CasoSerif-Italic.ttf"   # SIL OFL: a Newsreader Italic fixada no corte de título (tamanho
#                                           óptico 72, peso 500) e estreitada para 80% da largura; só no tipo simetria

# ---------------------------------------------------------------- medidas do modelo (a 720 levadas a 1080x1920)
# Cartão do gancho (q29, 1,2 s): x de 168 a 555, topo em 155, cantos de ~18 px; a parte de baixo fica atrás dela.
CARTAO_X, CARTAO_Y, CARTAO_W, CARTAO_H = 0.233, 0.121, 0.538, 0.363
CARTAO_RAIO = 27
# No modelo a profissional senta baixo: o alto da cabeça fica a 0,36 da altura e o rosto da paciente aparece acima
# dela. Quem gravou com a cabeça mais alta é descida no gancho até essa altura (render.py, _baixar_gancho): a imagem
# desce inteira e a parede de cima se estica devagar para cobrir o vão (a pessoa não deforma). O cartão fica no meio e
# do tamanho do modelo; se mesmo assim quem fala cobre mais que COBRE_MAX do rosto do caso (dos olhos ao queixo), o
# cartão vai para o lado e fica maior, com o rosto inteiro (pedido do dono em 11/12: "mostrar o caso" vem primeiro).
CABECA_MODELO, BAIXA_MAX, COBRE_MAX = 0.36, 0.16, 0.12
LUGARES = {"centro": (CARTAO_X, CARTAO_Y, CARTAO_W, CARTAO_H),
           "direita": (0.535, 0.085, 0.42, 0.30), "esquerda": (0.045, 0.085, 0.42, 0.30),
           # o cartão do gancho ao lado de quem fala (ela cobriria o rosto do caso no meio): maior que o do meio
           "lado_dir": (0.44, 0.05, 0.53, 0.42), "lado_esq": (0.03, 0.05, 0.53, 0.42),
           # o caso ao lado dela durante o vídeo (o modelo mostra o caso na tela do computador, ao lado da profissional)
           "caso_esq": (0.03, 0.07, 0.45, 0.36), "caso_dir": (0.52, 0.07, 0.45, 0.36),
           # tipo simetria (modelo 7): o cartão do meio é maior, x de 0,136 a 0,825 e topo a 0,117
           "centro_sim": (0.155, 0.117, 0.69, 0.42),
           # tipo par (modelo 8): o cartão com o par antes|depois, x de 0,13 a 0,87, topo 0,14 (par.CARTAO_PAR)
           "par": (0.13, 0.14, 0.74, 0.42)}
ROSTO_X = {"lado_dir": 0.62, "lado_esq": 0.38}   # onde fica o meio do rosto do caso, na largura do cartão
ZOOM_X = {"lado_dir": 0.62, "lado_esq": 0.38}    # centro da aproximação do gancho, na largura da tela
CASO_ANCORA = {"caso_esq": 0.68, "caso_dir": 0.32}   # com o caso ao lado, quem fala vai para o outro lado (plano fechado)
# Entrada (q2–q13): surge 2 quadros depois do começo, 0,18 da altura mais baixo, e sobe freando em 0,5 s; aparece
# (de transparente a inteiro) nos primeiros 0,15 s. Sem sombra e sem borda.
CARTAO_ENTRA, CARTAO_SUBIDA, CARTAO_SOBE, CARTAO_APARECE = 0.08, 0.50, 0.18, 0.15
CARTAO_OLHOS, CARTAO_OLHO_QUEIXO = 0.41, 0.60   # olhos a 41% da altura do cartão; dos olhos ao queixo, 60% dela
CARTAO_AMPLIA = 2.0   # a foto nunca é ampliada mais que isto no cartão (mais que isso fica mole)
# Texto dentro do cartão: alinhado à esquerda, 0,054 da largura depois da borda; linha de base 0,057 da altura abaixo
# do topo. Branco, negrito, altura das maiúsculas ~37 px a 1080.
TXT_CARTAO_X, TXT_CARTAO_Y = 0.054, 0.057
TXT_CARTAO_PX, TXT_CARTAO_PESO = 56, 700
# Aproximação do gancho (q72–q90, medida entre quadros): x1,37 em volta de (rosto dela, 0,48 da altura), rápida no
# começo e freando (o 1º quadro já leva ~25% do caminho), sem borrão; começa na palavra da aproximação, quando o texto
# do cartão some. O topo do cartão sai pela borda de cima.
ZOOM_GANCHO, ZOOM_ANTES, ZOOM_DUR, ZOOM_CY = 1.37, 0.0, 0.42, 0.48
ZOOM_DUR = 0.80   # 14/12 noite (dono): "precisa ter uma suavidade maior" (render.py: acelera e freia)
# Planos de quem fala: com uma gravação só, o "outro ângulo" do modelo vira o plano fechado (x1,30 no rosto).
FECHADO = 1.30
# A paciente (q430–q680 e q979–q1110): o antes fica PARADO (q430–q684: nenhum movimento em 10 s); o depois aproxima
# devagar (q1012–q1110: x1,064 em 4 s). Fotos no enquadramento padrão da skill (rosto 0,41 da altura, queixo a 0,65):
# o rosto inteiro fica acima da linha da legenda, que cai no pescoço.
ZOOM_DEPOIS = [1.0, 1.06]
# Close da paciente maior que o padrão da skill (o do modelo enche a tela), com o queixo logo acima da linha da legenda.
# A foto do caso limita: a skill nunca mostra menos que LARGURA_MIN_CLOSE px de largura da foto (testado em 11/12:
# 470 px ainda fica nítido no celular; o padrão das outras é 560).
ROSTO_CLOSE, QUEIXO_CLOSE, LARGURA_MIN_CLOSE = {"frente": 0.52, "perfil": 0.54, "lado": 0.50}, 0.66, 470
CAMERA_PERFIL_CLOSE = {"D": 273, "nariz": [0.22, 0.38]}
# Planos de quem fala (o modelo tem duas câmeras): o fechado fica parado; o aberto anda devagar, alternando aproximar
# e afastar (q121–q248: x1,28 em 5,3 s; q873–q978: x0,76 em 4,4 s) — ~5% por segundo, até MOV_MAX.
MOV_ABERTO, MOV_MAX = 0.05, 1.22
MARCA_FICA = 3.0            # cada risquinho some sozinho uns segundos depois de pronto (modelo: 2,2 a 8 s)
# Derreter (q1008–q1015): o depois aparece em manchas que se abrem sobre o antes, com a beirada escura; os dois rostos
# no mesmo lugar e nenhum deformado; 0,30 s.
DERRETE_DUR = 0.30
# Legenda: branca, peso médio, sombra leve, 1 a 3 palavras (modelo: "estruturação" com 248 px de largura a 1080).
# Posição: o dono pediu embaixo, como nos outros tipos, e SEMPRE no mesmo lugar (11/12): linha de base a 0,706 da
# altura em todas as cenas, igual a perfil e lousa (o modelo usa 0,5875). No gancho, depois da aproximação, as palavras
# são maiores, em negrito, e chegam de lugares espalhados até formar a linha (q83–q90), na mesma linha.
LEG_PX, LEG_PESO, LEG_BASE = 40, 500, 0.706
PEITO_PX, PEITO_PESO, PEITO_BASE = 56, 700, 0.706
# 14/12 noite (dono): "por que em um momento é uma fonte e em outro momento é outra? Não faz sentido" e "a legenda
# sempre a mesma fonte do vídeo anterior, palavra por palavra". Vale para todos os tipos: uma letra só no vídeo
# inteiro, a EB Garamond da legenda do perfil, lousa e dividido (comum.SERIFA), no mesmo tamanho, uma palavra por vez.
# Texto do cartão, palavra que chega no gancho e título do fim também nela; o itálico do mapa não troca de letra.
LEG_PX, LEG_PESO = LEGENDA_PX, 400
PEITO_PX, PEITO_PESO = LEGENDA_PX, 400
LEG_SOMBRA, LEG_SOMBRA_CLARO = 0.42, 0.75   # fundo claro embaixo da legenda: sombra mais forte para dar leitura
LEG_MAX_PAL, LEG_MAX_LETRAS, LEG_PAUSA, LEG_JUNTA, LEG_FICA = 1, 16, 0.30, 0.60, 0.25   # palavra por palavra (14/12)
LEG_ATRASO = 0.045
LEG_LARGURA = 0.86          # nada passa disso da largura da tela (a letra diminui)
ITALICO_ESCALA = 1.12       # a itálica tem o "x" mais baixo: um pouco maior para casar com a sans
ENTRADA_LETRAS = 0.30       # no cartão e no título: as letras chegam espalhadas e se juntam
ESPALHA = 0.18              # quanto as letras chegam afastadas (fração do tamanho da letra, por letra)
ENTRA_MIN = 0.55            # a palavra nasce a 55% do tamanho, no lugar dela e um pouco acima (q36: "e como ᵉˡᵃ"), e cresce
ENTRADA_PEITO = 0.25
# Título final (q1318–q1380): 1ª linha negrito ~80 px, centrada; entra deslizando da esquerda em 0,4 s. 2ª linha em
# itálico serifado, alinhada pela direita com a 1ª (modelo: bases 0,666 e 0,705). Fica logo ACIMA da linha da
# legenda; enquanto as palavras do título são faladas a legenda some, e volta depois, no lugar dela (q1384).
# Medido lado a lado (11/12): a 1ª linha do modelo é ~15% maior que a nossa era e tem as letras quase encostando.
TIT_PX, TIT_PESO, TIT_BASE1, TIT_BASE2, TIT_DESLIZA, TIT_JUNTA = 92, 800, 0.617, 0.662, 0.40, -0.03

# Letras de cada tipo. Cartão: como aprovado (v04). Simetria: o dono achou que as fontes, as bordas e o jeito de usar as
# duas juntas não ornavam (11/12); medido lado a lado com o modelo 7 e aprovado em 12/12: uma família reta só em tudo
# (eram duas, Open Sans e Inter Tight, uma redonda e larga, a outra fechada), com o espaço normal entre as letras; o
# itálico de título, alto e estreito, com o "x" 1,2 vez o da reta (modelo: 1,15 a 1,22); e a borda firme, uma sombra de
# 3 px para baixo e para a direita quase sem borrão (modelo: 58% mais escuro na diagonal de baixo, nada em cima), no
# lugar do borrão escuro em volta da letra toda. Título: peso 700 e as linhas só encostando.
LETRAS_CARTAO = {"sans": SANS, "serifa": SERIFA_IT, "it_escala": ITALICO_ESCALA, "espaco": 0.0, "borda": "borrao",
                 "leg_px": LEG_PX, "leg_peso": LEG_PESO, "txt_peso": TXT_CARTAO_PESO, "tit_peso": TIT_PESO,
                 "tit_junta": TIT_JUNTA, "tit_base2": TIT_BASE2}
LETRAS_SIM = {"sans": TITULO_SANS, "serifa": SERIFA_TITULO, "it_escala": 1.23, "espaco": 0.015, "borda": "firme",
              "leg_px": 44, "leg_peso": 450, "txt_peso": 650, "tit_peso": 700, "tit_junta": -0.005,
              "tit_base2": TIT_BASE2 + 0.012}
BORDA_FIRME, BORDA_FIRME_CLARO, BORDA_DESLOCA, BORDA_BORRAO = 0.58, 0.72, 3, 0.8
for _L in (LETRAS_CARTAO, LETRAS_SIM):   # 14/12 noite: a letra única (ver LEG_PX); as medidas de cada tipo ficam
    _L.update(sans=SERIFA, serifa=SERIFA, tit_sans=SERIFA, it_escala=1.0, espaco=0.0, leg_px=LEG_PX, leg_peso=LEG_PESO,
              txt_peso=500, tit_peso=500)

_FONTES, _GLIFOS = {}, {}


def fonte(italica, px, peso, arq=None):
    arq = arq or SERIFA   # 14/12 noite: uma letra só (ver LEG_PX)
    chave = (str(arq), int(round(px)), int(peso))
    if chave not in _FONTES:
        from PIL import ImageFont
        f = ImageFont.truetype(str(arq), int(round(px)))
        try:
            def valor(e):
                if b"Weight" in e["name"]:
                    return min(max(peso, e["minimum"]), e["maximum"])
                if b"Optical" in e["name"]:
                    return min(max(48, e["minimum"]), e["maximum"])
                return e.get("default", 100)
            f.set_variation_by_axes([valor(e) for e in f.get_variation_axes()])
        except Exception:
            pass
        _FONTES[chave] = f
    return _FONTES[chave]


def glifo(f, ch):
    """Máscara 0..1 de uma letra e o deslocamento dela em relação à pena (na linha de base)."""
    chave = (id(f), ch)
    if chave not in _GLIFOS:
        from PIL import Image, ImageDraw
        l, t, r, b = f.getbbox(ch, anchor="ls")
        if r <= l or b <= t:
            _GLIFOS[chave] = None
        else:
            pad = 2
            im = Image.new("L", (r - l + 2 * pad, b - t + 2 * pad), 0)
            ImageDraw.Draw(im).text((pad - l, pad - t), ch, font=f, fill=255, anchor="ls")
            _GLIFOS[chave] = (np.asarray(im, np.float32) / 255.0, l - pad, t - pad)
    return _GLIFOS[chave]


def sai_rapido(u):
    u = float(np.clip(u, 0.0, 1.0))
    return 1.0 - (1.0 - u) ** 3


class Tela:
    """As letras do quadro somadas numa máscara; entram de uma vez no quadro (branco com sombra leve)."""

    def __init__(self, h, w, borda="borrao"):
        self.m = np.zeros((h, w), np.float32)
        self.caixa = None
        self.borda = borda

    def letra(self, g, x, y, a=1.0):
        if g is None or a <= 0.003:
            return
        m, ox, oy = g
        x0, y0 = int(round(x + ox)), int(round(y + oy))
        hh, ww = self.m.shape
        xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + m.shape[1], ww), min(y0 + m.shape[0], hh)
        if xb <= xa or yb <= ya:
            return
        reg = self.m[ya:yb, xa:xb]
        np.maximum(reg, m[ya - y0:yb - y0, xa - x0:xb - x0] * a, out=reg)
        c = (xa, ya, xb, yb)
        self.caixa = c if self.caixa is None else (min(self.caixa[0], xa), min(self.caixa[1], ya),
                                                   max(self.caixa[2], xb), max(self.caixa[3], yb))

    def borrar(self, k):
        """Borrão de movimento na horizontal (o título deslizando)."""
        if self.caixa is None or k < 2:
            return
        x0, y0, x1, y1 = self.caixa
        x0, x1 = max(x0 - k, 0), min(x1 + k, self.m.shape[1])
        self.m[y0:y1, x0:x1] = cv2.blur(self.m[y0:y1, x0:x1], (int(k), 1))
        self.caixa = (x0, y0, x1, y1)

    def no_quadro(self, q, sombra=0.42):
        if self.caixa is None:
            return q
        x0, y0, x1, y1 = self.caixa
        hh, ww = q.shape[:2]
        x0, y0, x1, y1 = max(x0 - 12, 0), max(y0 - 12, 0), min(x1 + 12, ww), min(y1 + 12, hh)
        m = np.clip(self.m[y0:y1, x0:x1], 0.0, 1.0)
        if self.borda == "firme":   # tipo simetria: sombra firme para baixo e para a direita (modelo 7)
            sb = np.roll(np.roll(cv2.GaussianBlur(m, (0, 0), BORDA_BORRAO), BORDA_DESLOCA, axis=0), BORDA_DESLOCA, axis=1)
            sombra = BORDA_FIRME_CLARO if sombra > 0.6 else BORDA_FIRME
        else:
            sb = np.roll(cv2.GaussianBlur(m, (0, 0), 3.0), 2, axis=0)
        reg = q[y0:y1, x0:x1].astype(np.float32)
        reg *= (1.0 - sombra * sb)[..., None]
        reg = reg * (1.0 - m[..., None]) + 255.0 * m[..., None]
        q[y0:y1, x0:x1] = np.clip(reg, 0, 255).astype(np.uint8)
        return q


class Linha:
    """Uma linha de palavras (cada uma em sans ou em itálico serifado) com a posição de cada letra."""

    def __init__(self, palavras, px, peso, largura_max=None, sans=None, junta=None, letras=None):
        # palavras: [{"txt", "it" (itálico), "s" (quando entra)}]; sans: outra fonte reta; junta: espaço extra entre
        # as letras (fração do tamanho; negativo = mais juntas; sem dizer, o das letras do tipo); letras: LETRAS_*
        self.L = letras or LETRAS_CARTAO
        self.sans, self.junta = sans or self.L["sans"], (self.L["espaco"] if junta is None else junta)
        for _ in range(8):
            self._montar(palavras, px, peso)
            if largura_max is None or self.largura <= largura_max or px < 20:
                break
            px *= max(largura_max / self.largura, 0.8)
        self.px = px

    def _montar(self, palavras, px, peso):
        esp = fonte(False, px, peso, self.sans).getlength(" ")
        self.letras, self.palavras, x = [], [], 0.0
        for j, w in enumerate(palavras):
            fa = (True, px * self.L["it_escala"], 450, self.L["serifa"]) if w.get("it") else (False, px, w.get("peso", peso), self.sans)
            f = fonte(*fa)
            tr = 0.0 if w.get("it") else self.junta * px
            n = len(w["txt"])
            for k, ch in enumerate(w["txt"]):
                self.letras.append({"g": glifo(f, ch), "x": x + f.getlength(w["txt"][:k]) + tr * k, "j": j, "k": k,
                                    "n": n, "ch": ch, "fa": fa})
            larg = f.getlength(w["txt"]) + tr * max(n - 1, 0)
            self.palavras.append({"x0": x, "x1": x + larg, "s": w.get("s", 0.0)})
            x += larg + esp
        self.largura = x - esp if palavras else 0.0

    def desenhar(self, tela, x0, base, t, modo="fixo", dur=ENTRADA_LETRAS, desloca=0.0):
        """modo "fixo": tudo inteiro; "letras": cada palavra entra no seu tempo com as letras espalhadas que se juntam;
        "chega": cada palavra chega de um lugar espalhado (gancho, depois da aproximação)."""
        npal = len(self.palavras)
        for L in self.letras:
            pw = self.palavras[L["j"]]
            x, y, a, g = x0 + L["x"] + desloca, base, 1.0, L["g"]
            if modo == "aparece":   # legenda de 2 linhas do tipo simetria: cada palavra surge inteira na sua vez
                if t < pw["s"]:
                    continue
            elif modo != "fixo":
                u = (t - pw["s"]) / dur
                if u <= 0:
                    continue
                e = sai_rapido(u)
                if modo == "letras":   # nasce pequena e espaçada DENTRO do lugar dela (não invade o espaço) e cresce
                    ks = round((ENTRA_MIN + (1.0 - ENTRA_MIN) * e) / 0.05) * 0.05
                    if ks < 0.999:
                        it, fpx, fpeso, farq = L["fa"]
                        g = glifo(fonte(it, fpx * ks, fpeso, farq), L["ch"])
                    meio = (pw["x0"] + pw["x1"]) / 2
                    x = x0 + desloca + meio + ks * (L["x"] - meio) + (L["k"] - (L["n"] - 1) / 2.0) * ESPALHA * self.px * (1.0 - e)
                    y = base - (1.0 - ks) * 0.27 * self.px
                    a = min(1.0, u * 1.6)
                else:
                    meio = L["j"] - (npal - 1) / 2.0
                    x += meio * 0.07 * W * (1.0 - e)
                    y += (meio * 0.035 * H + (0.02 * H if npal == 1 else 0.0)) * (1.0 - e)
                    a = min(1.0, u * 2.5)
            tela.letra(g, x, y, a)


def _palavras(pal, corrige):
    troca = {int(c["de"]): c for c in corrige}
    pula = {i for c in corrige for i in range(int(c["de"]) + 1, int(c.get("ate", c["de"])) + 1)}
    ws = []
    for k, w in enumerate(pal):
        if k in pula:
            continue
        txt = (troca[k]["texto"] if k in troca else w["w"]).strip()
        if not re.sub(r"[^\w]", "", txt):
            continue
        e = pal[int(troca[k].get("ate", k))]["e"] if k in troca else w["e"]
        ws.append({"i": k, "txt": txt, "s": float(w["s"]), "e": float(e)})
    return ws


class Legenda:
    """Legenda do tipo cartão: blocos de 1 a 3 palavras (quebra em pontuação, pausa ou ~16 letras).
    No gancho os primeiros blocos vão DENTRO do cartão (até a palavra da aproximação) e os seguintes, maiores, chegam
    espalhados no meio da tela; daí em diante a legenda pequena, inteira de uma vez. Some do título final em diante."""

    def __init__(self, pal, corrige=(), italico=(), cartao_ate=None, gancho_ate=None, titulo_t=None, titulo_fim=None,
                 cartao_larg=(CARTAO_W - 2 * TXT_CARTAO_X) * W, sim=False, destaques=(), txt_px=None, txt_max_pal=None,
                 txt_y=None):
        """txt_px, txt_max_pal, txt_y (tipo par): tamanho e palavras do texto do cartão e a linha de base dele, em
        fração da altura do cartão (o tipo simetria escreve no alto)."""
        self.sim, self.cala, self.txt_y = sim, [], txt_y
        self.L = L = LETRAS_SIM if sim else LETRAS_CARTAO
        txt_px = txt_px or (TXT_SIM_PX if sim else TXT_CARTAO_PX)
        ws = _palavras(pal, corrige)
        it = {int(i) for i in italico}
        for w in ws:
            w["it"] = w["i"] in it
        quebras = {i for i in (cartao_ate, gancho_ate) if i is not None}
        dest = {}   # destaque (tipo simetria): o trecho vira um bloco só, em 2 linhas, com palavras em negrito
        for d in destaques:
            for i in range(int(d["de"]), int(d["ate"]) + 1):
                dest[i] = d
            quebras |= {int(d["de"]), int(d["ate"]) + 1}
        # no cartão cabem menos letras (num cartão menor, ao lado dela, ainda menos): o bloco fica mais curto em vez de
        # a letra encolher
        no_cartao = max(8, int(cartao_larg / (0.50 * txt_px)))   # modelo: "Essa é a Andrea", "e como ela fez"
        blocos, atual = [], []
        for j, w in enumerate(ws):
            atual.append(w)
            prox = ws[j + 1] if j + 1 < len(ws) else None
            letras = len(" ".join(x["txt"] for x in atual))
            dentro = cartao_ate is not None and w["i"] < cartao_ate
            limite, pal_max = ((no_cartao, txt_max_pal or (SIM_MAX_PAL if sim else 4)) if dentro
                               else (LEG_MAX_LETRAS, LEG_MAX_PAL))
            if w["i"] in dest:
                fecha = prox is None or prox["i"] in quebras
            else:
                fecha = (prox is None or w["txt"][-1:] in ",.?!:;" or prox["s"] - w["e"] > LEG_PAUSA
                         or len(atual) >= pal_max or letras + 1 + len(prox["txt"]) > limite
                         or prox["i"] in quebras)
            if fecha:
                blocos.append(atual)
                atual = []
        self.blocos = []
        for b in blocos:
            i0 = b[0]["i"]
            if i0 in dest:   # 2 linhas, equilibradas pelo número de letras; o negrito vem do mapa
                neg = {int(i) for i in dest[i0].get("negrito", [])}
                pw = [{"txt": w["txt"], "it": w["it"], "s": w["s"] + LEG_ATRASO,
                       "peso": DESTAQUE_PESO if w["i"] in neg else L["leg_peso"]} for w in b]
                tam = [len(w["txt"]) + 1 for w in b]
                k = min(range(1, max(len(b), 2)), key=lambda j: abs(sum(tam[:j]) - sum(tam[j:])))
                linhas = [Linha(pw[:k], L["leg_px"], L["leg_peso"], LEG_LARGURA * W, letras=L),
                          Linha(pw[k:], L["leg_px"], L["leg_peso"], LEG_LARGURA * W, letras=L)]
                self.blocos.append({"modo": "duas", "linhas": linhas, "linha": linhas[1], "s": b[0]["s"] + LEG_ATRASO,
                                    "e": b[-1]["e"]})
                continue
            if cartao_ate is not None and i0 < cartao_ate:
                modo, px, peso, larg = "cartao", txt_px, L["txt_peso"], cartao_larg
            elif gancho_ate is not None and cartao_ate is not None and i0 < gancho_ate:
                modo, px, peso, larg = "peito", PEITO_PX, PEITO_PESO, LEG_LARGURA * W
            else:
                modo, px, peso, larg = "normal", L["leg_px"], L["leg_peso"], LEG_LARGURA * W
            linha = Linha([{"txt": w["txt"], "it": w["it"], "s": w["s"] + LEG_ATRASO} for w in b], px, peso, larg, letras=L)
            self.blocos.append({"modo": modo, "linha": linha, "s": b[0]["s"] + LEG_ATRASO, "e": b[-1]["e"]})
        for k, b in enumerate(self.blocos):
            prox = self.blocos[k + 1]["s"] if k + 1 < len(self.blocos) else b["e"] + 1.0
            b["fim"] = prox if prox - b["e"] <= LEG_JUNTA else b["e"] + LEG_FICA
            if sim and b["modo"] == "cartao":   # modelo 7: o texto do cartão não some nas pausas; fica até o seguinte
                b["fim"] = prox
            if titulo_t is not None:
                if titulo_t - 0.05 <= b["s"] < (titulo_fim or 1e9):   # as palavras do título não repetem embaixo
                    b["fim"] = b["s"]
                elif b["s"] < titulo_t:
                    b["fim"] = min(b["fim"], titulo_t)
        self.inicios = [b["s"] for b in self.blocos]

    def _bloco(self, t):
        import bisect
        k = bisect.bisect_right(self.inicios, t) - 1
        if k < 0 or t >= self.blocos[k]["fim"]:
            return None
        return self.blocos[k]

    def no_cartao(self, img, t):
        """Texto do gancho dentro do cartão (img = o cartão, BGR, no tamanho dele)."""
        b = self._bloco(t)
        if b is None or b["modo"] != "cartao":
            return img
        tela = Tela(*img.shape[:2], borda=self.L["borda"])
        if self.sim:   # modelo 7: o pedaço entra inteiro, no meio do cartão (modelo 8: na parte de baixo dele)
            y = TXT_CARTAO_Y * H if self.txt_y is None else self.txt_y * img.shape[0]
            b["linha"].desenhar(tela, (img.shape[1] - b["linha"].largura) / 2, y, t, "fixo")
        else:
            b["linha"].desenhar(tela, TXT_CARTAO_X * W, TXT_CARTAO_Y * H, t, "letras")
        return tela.no_quadro(img, 0.35)

    def desenhar(self, q, t):
        b = self._bloco(t)
        if b is None or b["modo"] == "cartao" or any(a <= t < z for a, z in self.cala):
            return q
        tela = Tela(*q.shape[:2], borda=self.L["borda"])
        lin = b["linha"]
        if b["modo"] == "duas":   # a 1ª linha no lugar de sempre; a 2ª logo abaixo (a legenda nunca sobe para o rosto)
            l1, l2 = b["linhas"]
            l1.desenhar(tela, (W - l1.largura) / 2, LEG_BASE * H, t, "aparece")
            l2.desenhar(tela, (W - l2.largura) / 2, LEG_BASE * H + DESTAQUE_ENTRE * self.L["leg_px"], t, "aparece")
        elif b["modo"] == "peito":
            lin.desenhar(tela, (W - lin.largura) / 2, PEITO_BASE * H, t, "chega", ENTRADA_PEITO)
        else:
            lin.desenhar(tela, (W - lin.largura) / 2, LEG_BASE * H, t, "fixo")
        if tela.caixa is None:
            return q
        x0, y0, x1, y1 = tela.caixa
        claro = float(cv2.cvtColor(q[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY).mean())
        return tela.no_quadro(q, LEG_SOMBRA_CLARO if claro > 150 else LEG_SOMBRA)


class Titulo:
    """Título do fim: 1ª linha em negrito deslizando da esquerda (com borrão), 2ª em itálico serifado, letras
    espalhadas que se juntam, alinhada pela direita com a 1ª. Os dois ficam até o fim."""

    def __init__(self, cfg, pal, sim=False):
        self.L = L = LETRAS_SIM if sim else LETRAS_CARTAO

        def texto(i0, i1):
            return " ".join(re.sub(r"[.,!?;:]+$", "", pal[i]["w"].strip()) for i in range(i0, i1)).strip()
        em1 = int(cfg["em"])
        em2 = int(cfg["em2"]) if cfg.get("em2") is not None else None
        fim1 = em2 if em2 is not None else min(em1 + 3, len(pal))
        self.t1 = float(pal[em1]["s"])
        self.l1 = Linha([{"txt": cfg.get("texto") or texto(em1, fim1), "s": self.t1}], TIT_PX, L["tit_peso"], 0.9 * W,
                        sans=L["tit_sans"], junta=L["tit_junta"], letras=L)
        self.l2, self.t2, self.sobe_t = None, None, None
        self.t_fim = float(pal[fim1 - 1]["e"])
        if em2 is not None:
            fim2 = em2 + 1
            while fim2 < len(pal) and fim2 - em2 < 4 and not pal[fim2 - 1]["w"].strip()[-1:] in ".,!?;:":
                fim2 += 1
            self.t2 = float(pal[em2]["s"])
            self.l2 = Linha([{"txt": cfg.get("texto2") or texto(em2, fim2), "it": True, "s": self.t2}],
                            TIT_PX * 1.05, L["tit_peso"], 0.9 * W, letras=L)
            self.t_fim = float(pal[fim2 - 1]["e"])

    def _dy(self, t):
        """Tipo simetria: quando a fala continua depois do título, ele sobe TIT_SOBE da altura (o modelo desce o título
        para a legenda caber acima; aqui a legenda fica sempre no mesmo lugar, embaixo, e o título abre o espaço)."""
        if self.sobe_t is None or t < self.sobe_t:
            return 0.0
        return -TIT_SOBE * H * sai_rapido((t - self.sobe_t) / TIT_SOBE_DUR)

    def desenhar(self, q, t):
        if t < self.t1:
            return q
        x1 = (W - self.l1.largura) / 2
        if getattr(self, "l2_direita", False) and self.l2 is not None and t >= self.t2:
            q = self._l1(q, t, x1)
            x2 = x1 + self.l1.largura - self.l2.largura if self.l2.largura <= self.l1.largura else (W - self.l2.largura) / 2
            u = (t - self.t2) / TIT_DESLIZA
            caminho = W - x2 + 40
            tela = Tela(*q.shape[:2], borda=self.L["borda"])
            self.l2.desenhar(tela, x2 + caminho * (1 - sai_rapido(u)), self.L["tit_base2"] * H + self._dy(t), t)
            if u < 1:
                tela.borrar(int(min(caminho * 3 * (1 - min(u, 1)) ** 2 / TIT_DESLIZA / FPS * 0.7, 120)))
            return tela.no_quadro(q)
        return self._resto(q, t, x1)

    def _l1(self, q, t, x1):
        u = (t - self.t1) / TIT_DESLIZA
        caminho = x1 + self.l1.largura + 40
        tela = Tela(*q.shape[:2], borda=self.L["borda"])
        self.l1.desenhar(tela, x1 - caminho * (1 - sai_rapido(u)), TIT_BASE1 * H + self._dy(t), t)
        if u < 1:
            tela.borrar(int(min(caminho * 3 * (1 - min(u, 1)) ** 2 / TIT_DESLIZA / FPS * 0.7, 120)))
        return tela.no_quadro(q)

    def _resto(self, q, t, x1):
        u = (t - self.t1) / TIT_DESLIZA
        e = sai_rapido(u)
        caminho = x1 + self.l1.largura + 40
        tela = Tela(*q.shape[:2], borda=self.L["borda"])
        self.l1.desenhar(tela, x1 - caminho * (1 - e), TIT_BASE1 * H + self._dy(t), t)
        if u < 1:  # velocidade em px por quadro: o borrão acompanha
            v = caminho * 3 * (1 - min(u, 1)) ** 2 / TIT_DESLIZA / FPS
            tela.borrar(int(min(v * 0.7, 120)))
        q = tela.no_quadro(q)
        if self.l2 is not None and t >= self.t2:
            x2 = x1 + self.l1.largura - self.l2.largura if self.l2.largura <= self.l1.largura else (W - self.l2.largura) / 2
            tela = Tela(*q.shape[:2], borda=self.L["borda"])
            self.l2.desenhar(tela, x2, self.L["tit_base2"] * H + self._dy(t), t, "letras")
            q = tela.no_quadro(q)
        return q


class Cartao:
    """O cartão de cantos redondos do gancho: posição na entrada e colagem no quadro."""

    def __init__(self, lugar="centro", geo=None):
        """geo (x, y, largura, altura em fração da tela): no lugar da medida do lugar (tipo par: o cartão se ajusta à
        altura da cabeça de quem fala)."""
        self.lugar = lugar
        self.x, self.y, w, h = geo or LUGARES[lugar]
        self.cw, self.ch = int(round(w * W)), int(round(h * H))
        k, r = 4, CARTAO_RAIO * 4
        big = np.zeros((self.ch * k, self.cw * k), np.uint8)
        cw, ch = self.cw * k - 1, self.ch * k - 1
        cv2.rectangle(big, (r, 0), (cw - r, ch), 255, -1)
        cv2.rectangle(big, (0, r), (cw, ch - r), 255, -1)
        for cx, cy in ((r, r), (cw - r, r), (r, ch - r), (cw - r, ch - r)):
            cv2.circle(big, (cx, cy), r, 255, -1, cv2.LINE_AA)
        self.alfa = cv2.resize(big, (self.cw, self.ch), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0

    def posicao(self, t, t0, entra=True):
        if not entra:   # o caso ao lado dela durante o vídeo já está lá no corte (como a tela do computador)
            return int(round(self.x * W)), int(round(self.y * H)), 1.0
        u = t - t0 - CARTAO_ENTRA
        if u <= 0:
            return None
        e = sai_rapido(u / CARTAO_SUBIDA)
        return int(round(self.x * W)), int(round(self.y * H + CARTAO_SOBE * H * (1 - e))), min(u / CARTAO_APARECE, 1.0)

    def colar(self, q, img, x, y, opac=1.0, mao=None):
        """mao (3x3): o movimento da câmera na mão (tipo simetria); o cartão anda junto com o fundo."""
        hh, ww = q.shape[:2]
        if mao is not None:
            A = mao @ np.array([[1.0, 0, x], [0, 1.0, y], [0, 0, 1.0]])
            cantos = A @ np.array([[0, self.cw, 0, self.cw], [0, 0, self.ch, self.ch], [1, 1, 1, 1.0]])
            xa, ya = max(int(np.floor(cantos[0].min())) - 1, 0), max(int(np.floor(cantos[1].min())) - 1, 0)
            xb, yb = min(int(np.ceil(cantos[0].max())) + 2, ww), min(int(np.ceil(cantos[1].max())) + 2, hh)
            if xb <= xa or yb <= ya:
                return q
            A2 = (np.array([[1.0, 0, -xa], [0, 1.0, -ya], [0, 0, 1.0]]) @ A)[:2]
            im = cv2.warpAffine(img, A2, (xb - xa, yb - ya), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            a = cv2.warpAffine(self.alfa, A2, (xb - xa, yb - ya), flags=cv2.INTER_LINEAR, borderValue=0)
            a = (a * opac)[..., None]
            reg = q[ya:yb, xa:xb].astype(np.float32)
            q[ya:yb, xa:xb] = np.clip(reg + (im.astype(np.float32) - reg) * a, 0, 255).astype(np.uint8)
            return q
        xa, ya, xb, yb = max(x, 0), max(y, 0), min(x + self.cw, ww), min(y + self.ch, hh)
        if xb <= xa or yb <= ya:
            return q
        a = (self.alfa[ya - y:yb - y, xa - x:xb - x] * opac)[..., None]
        reg = q[ya:yb, xa:xb].astype(np.float32)
        q[ya:yb, xa:xb] = np.clip(reg + (img[ya - y:yb - y, xa - x:xb - x].astype(np.float32) - reg) * a, 0, 255).astype(np.uint8)
        return q


def aproximar(q, escala, cx, cy, borrao=0.0):
    """Aproxima o quadro em volta de (cx, cy); com borrão, várias cópias em escalas um pouco menores somadas."""
    hh, ww = q.shape[:2]
    n = 1 + int(round(5 * max(borrao, 0.0)))
    acc = np.zeros(q.shape, np.float32)
    for k in range(n):
        s = escala * (1.0 - 0.05 * borrao * k / max(n - 1, 1))
        M = np.array([[s, 0, (1 - s) * cx], [0, s, (1 - s) * cy]], np.float64)
        acc += cv2.warpAffine(q, M, (ww, hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return np.clip(acc / n, 0, 255).astype(np.uint8)


class Derrete:
    """O depois aparece em manchas que se abrem sobre o antes (q1008–q1015 do modelo): um ruído suave fixo e um limiar
    que corre de ponta a ponta; a beirada de cada mancha escurece um pouco. Nenhuma imagem é deformada: os dois rostos
    ficam no mesmo lugar (o depois já vem alinhado ao antes)."""

    def __init__(self, h=H, w=W, semente=7):
        rng = np.random.default_rng(semente)

        def ruido(gh, gw):
            return cv2.resize(rng.uniform(-1, 1, (gh, gw)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
        n = 0.75 * ruido(5, 3) + 0.25 * ruido(10, 6)   # manchas grandes, como no modelo
        self.n = (n - n.min()) / max(float(n.max() - n.min()), 1e-6)

    def __call__(self, ant, nov, a):
        a = float(np.clip(a, 0.0, 1.0))
        lim = -0.12 + 1.24 * a
        m = np.clip((lim - self.n) / 0.05 + 0.5, 0.0, 1.0)[..., None]
        borda = (np.exp(-((self.n - lim) / 0.03) ** 2) * np.sin(np.pi * a))[..., None]
        out = ant.astype(np.float32) * (1 - m) + nov.astype(np.float32) * m
        return np.clip(out * (1.0 - 0.22 * borda), 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- tipo "simetria" (sexta referência, 11/12/2026)
# Modelo 7 (mesma série e mesmas letras do modelo 6), medido quadro a quadro:
# references/simetria.md. Reaproveita tudo do tipo cartão e muda só isto:
# - o cartão do meio é maior e o texto dele fica centralizado, trocando em pedaços inteiros (sem aproximação no gancho);
TXT_SIM_PX = 66              # "no próprio rosto," ocupa 0,52 da largura; "Essa é a paciente", 0,47 (com a Open Sans 700 eram
#                              67 px; na Inter Tight 650, 66 dão a mesma altura das letras)
SIM_MAX_PAL = 3              # pedaços de 1 a 3 palavras ("e como ela" / "voltou" / "a ter esperança")
# - a legenda de uma frase forte vai em 2 linhas, palavra por palavra, com as palavras-chave em negrito (q630–q636);
DESTAQUE_PESO, DESTAQUE_ENTRE = 700, 1.28   # negrito da Inter Tight (era 760 na Open Sans)
# - TODO plano de quem fala anda, com a câmera na mão medida no fundo do modelo (scripts/mao.py; aprovado em 12/12). As
#   fotos da paciente NÃO deslizam de lado (o dono, 12/12: "fica difícil de ver, melhor parar"). E só o antes da virada
#   aproxima (chega parado na fusão): desenho (linhas, risquinhos) e resultado ficam PARADOS para olhar (o dono, 12/12:
#   "por que está sempre usando zoom nos resultados? no desenho é mais fácil manter sem zoom"). O cartão ao lado dela
#   segue o fundo bem suave: só o deslize lento (média de CARTAO_SUAVE s para cada lado), sem a tremida e sem girar.
CARTAO_SUAVE = 0.5
# - a foto no cartão mostra a cabeça inteira, com folga (o dono, 12/12: no começo aparecia cortada, testa e orelhas fora),
#   com o rosto no meio da largura (o dono, 12/12: "dentro dele estava descentralizado")
ROSTO_CARTAO_SIM, ROSTO_LARG_SIM, TESTA_CARTAO_SIM = 0.46, 0.70, 0.20   # de frente: testa-queixo, largura, onde a testa fica
PERFIL_CARTAO_SIM, MARGEM_SIM = 0.28, 0.06                              # de perfil: násio-mento; folga do rosto na borda
ORELHA_PERFIL_SIM = 1.46   # de perfil, a orelha fica 1,46 x násio-mento atrás da ponta do nariz (medido na foto, 12/12)
# - a paciente que mostra o problema entra com um CLARÃO: brilho a mais no 1º quadro que cai em 6 quadros (q299–q305:
#   mediana 192 -> 116, sombras 64 -> 21). Por quadro do modelo (23,976 por segundo):
CLARAO = [1.0, 0.74, 0.47, 0.27, 0.11, 0.03, 0.0]
CLARAO_GANHO, CLARAO_SOMA = 0.30, 38.0
# - linhas de simetria no close de frente (q309–q327, medidas no q420 pelos pontos do rosto): linha pontilhada no meio,
#   de cima para baixo, e dois arcos finos em U, da esquerda para a direita; o rosto se afasta devagar (q302–q433:
#   x1,38 até x1,00 em 5,5 s). O = meio dos cantos dos olhos (33, 263); E = dos olhos ao queixo (152); L = largura do
#   rosto (234 a 454).
LINHAS_MEIO = (0.40, 0.50)                       # começa 0,40 s depois do corte e desce em 0,50 s
LINHAS_ARCOS = ((0.71, 0.42, 0.171, 0.51, -0.05),  # olhos: começa, dura, fundo (E), meia largura (L), pontas (E)
                (0.79, 0.45, 0.719, 0.40, 0.526))  # boca: o fundo passa no lábio de baixo
LINHA_MEIO_V = (-1.0, 1.03)                      # do alto (já no cabelo) até logo abaixo do queixo, em E
PONTO_PASSO, PONTO_RAIO, PONTO_ALFA = 13.5, 2, 0.80   # pontos de ~4,5 px a cada 13,5 px (a 1080)
ARCO_ESP, ARCO_ALFA = 2, 0.62
LINHAS_ROSTO_INI, LINHAS_AFASTA = 0.55, 1.38   # começa com testa-queixo 0,55 da altura (modelo 0,61, mas aqui o queixo
#                                                 fica acima da legenda) e se afasta x1,38 em linha reta
# Nitidez (testado em 11/12 com a foto da paciente e a gravação da profissional): no tipo simetria a foto pode mostrar até
# 350 px de largura na tela (353 px ficou nítido no celular); o tipo cartão continua com LARGURA_MIN_CLOSE.
LARGURA_MIN_SIM = 350
# A mesma foto em duas cenas seguidas: a 2ª entra no tamanho do antes da virada do modelo (rosto 0,45 da altura) e
# nunca a menos de x1,25 da anterior (corte na mesma foto com pulo pequeno parece erro).
VIRADA_ROSTO, PULO_MIN = 0.45, 1.25
# - o antes vira o depois numa fusão de 1 quadro, com os rostos alinhados (q701);
FUSAO_SIM = 2 / 30.0          # a 30 quadros por segundo: um quadro só de mistura (meio a meio)
# - o antes de frente aproxima mais que no cartão (q664-q700: x1,061 em 1,5 s); o depois, x1,04 (q701-q758)
ZOOM_ANTES_SIM, ZOOM_ANTES_MAX, ZOOM_DEPOIS_SIM = 0.04, 1.08, [1.0, 1.04]
# - o título abre espaço quando a fala continua (q1040-q1046: 0,04 da altura em ~0,17 s)
TIT_SOBE, TIT_SOBE_DUR = 0.04, 0.17
# - a mensagem da paciente (print): entra no alto enquanto a imagem dela aproxima rápido (q810–q815: x1,34 em 5
#   quadros, 4-8-8-6-4%); a legenda some enquanto o print está na tela (ela lê a mensagem).
SOCO = [1.0, 1.043, 1.130, 1.217, 1.285, 1.341]
PRINT_LARG, PRINT_ALTO_MAX, PRINT_TOPO, PRINT_RAIO, PRINT_ENTRA = 0.80, 0.24, 0.095, 24, 0.17


def por_quadro_modelo(lista, dt):
    return float(np.interp(dt * 23.976, np.arange(len(lista)), lista))


def clarao(q, dt):
    k = por_quadro_modelo(CLARAO, dt)
    if k <= 0.0:
        return q
    return np.clip(q.astype(np.float32) * (1.0 + CLARAO_GANHO * k) + CLARAO_SOMA * k, 0, 255).astype(np.uint8)


def soco(dt):
    return por_quadro_modelo(SOCO, max(dt, 0.0))


def linhas_simetria(q, malha, M, dt):
    """Linhas de simetria presas ao rosto (M leva px da foto para a tela); dt = segundos desde o corte."""
    m = np.asarray(malha, float)
    o = (m[33] + m[263]) / 2
    ux = m[263] - m[33]
    ux = ux / max(float(np.hypot(*ux)), 1e-6)
    vy = np.array([-ux[1], ux[0]])
    if vy[1] < 0:
        vy = -vy
    E = float(np.dot(m[152] - o, vy))
    L = abs(float(np.dot(m[454] - m[234], ux)))

    def tela(u, v):
        p = o[None, :] + np.asarray(u, float)[:, None] * ux[None, :] + np.asarray(v, float)[:, None] * vy[None, :]
        return p @ M[:, :2].T + M[:, 2]
    pontos = np.zeros(q.shape[:2], np.uint8)
    arcos = np.zeros(q.shape[:2], np.uint8)
    pm = float(np.clip((dt - LINHAS_MEIO[0]) / LINHAS_MEIO[1], 0.0, 1.0))
    if pm > 0:
        v0, v1 = LINHA_MEIO_V[0] * E, LINHA_MEIO_V[1] * E
        a, b = tela([0.0, 0.0], [v0, v0 + (v1 - v0) * pm])
        n = int(np.hypot(*(b - a)) / PONTO_PASSO) + 1
        for k in range(n):
            x, y = a + (b - a) * (k * PONTO_PASSO / max(np.hypot(*(b - a)), 1e-6))
            cv2.circle(pontos, (int(round(x * 4)), int(round(y * 4))), PONTO_RAIO * 4, 255, -1, cv2.LINE_AA, 2)
    for ini, dur, fundo, meia, ponta in LINHAS_ARCOS:
        pa = float(np.clip((dt - ini) / dur, 0.0, 1.0))
        if pa <= 0:
            continue
        us = np.linspace(-meia * L, meia * L, 81)
        vs = fundo * E - (fundo - ponta) * E * (us / (meia * L)) ** 2
        k = max(2, int(np.ceil(81 * pa)))
        p = np.round(tela(us[:k], vs[:k]) * 4).astype(np.int32)
        cv2.polylines(arcos, [p], False, 255, ARCO_ESP, cv2.LINE_AA, 2)
    a = np.maximum(pontos.astype(np.float32) / 255.0 * PONTO_ALFA, arcos.astype(np.float32) / 255.0 * ARCO_ALFA)
    if not a.any():
        return q
    return np.clip(q.astype(np.float32) * (1 - a[..., None]) + 255.0 * a[..., None], 0, 255).astype(np.uint8)


class Print:
    """O print da mensagem da paciente, no alto, de cantos redondos; entra aparecendo e subindo um pouco."""

    def __init__(self, img):
        w = int(PRINT_LARG * W)
        h = int(round(img.shape[0] * w / img.shape[1]))
        if h > PRINT_ALTO_MAX * H:
            h = int(PRINT_ALTO_MAX * H)
            w = int(round(img.shape[1] * h / img.shape[0]))
        self.im = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
        k, r = 4, PRINT_RAIO * 4
        big = np.zeros((h * k, w * k), np.uint8)
        cv2.rectangle(big, (r, 0), (w * k - 1 - r, h * k - 1), 255, -1)
        cv2.rectangle(big, (0, r), (w * k - 1, h * k - 1 - r), 255, -1)
        for cx, cy in ((r, r), (w * k - 1 - r, r), (r, h * k - 1 - r), (w * k - 1 - r, h * k - 1 - r)):
            cv2.circle(big, (cx, cy), r, 255, -1, cv2.LINE_AA)
        self.alfa = cv2.resize(big, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0

    def colar(self, q, dt):
        e = sai_rapido(dt / PRINT_ENTRA)
        if e <= 0:
            return q
        s = 1.06 - 0.06 * e
        im = self.im if s == 1.0 else cv2.resize(self.im, None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR)
        al = self.alfa if s == 1.0 else cv2.resize(self.alfa, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_LINEAR)
        x = int(round((W - im.shape[1]) / 2))
        y = int(round(PRINT_TOPO * H + 0.03 * H * (1 - e) - (im.shape[0] - self.im.shape[0]) / 2))
        hh, ww = q.shape[:2]
        xa, ya, xb, yb = max(x, 0), max(y, 0), min(x + im.shape[1], ww), min(y + im.shape[0], hh)
        a = (al[ya - y:yb - y, xa - x:xb - x] * e)[..., None]
        reg = q[ya:yb, xa:xb].astype(np.float32)
        q[ya:yb, xa:xb] = np.clip(reg + (im[ya - y:yb - y, xa - x:xb - x].astype(np.float32) - reg) * a, 0, 255).astype(np.uint8)
        return q
