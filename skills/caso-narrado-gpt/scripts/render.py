"""Etapa video (e previa): monta o vídeo a partir de _cn/mapa.json, quadro a quadro a 30 fps em 1080x1920.

  render.py <pasta> [--ate N] [--previa]

  --ate N   só os N primeiros segundos (teste rápido)
  --previa  não monta o vídeo: grava _cn/previa.jpg com quadros dos momentos que importam (traços prontos,
            cortes, fusão, final) para o ChatGPT conferir antes

Camadas, de baixo para cima: cena (foto com câmera lenta, vídeo ou o comparativo) -> traços pontilhados presos à foto
-> logotipo (só no comparativo) -> legenda de uma palavra. Formato do mapa em references/mapa.md.
Tipo dividido: as cenas e os traços vão na metade de cima; embaixo, o vídeo de quem fala (a narração).
Tipo canto: quem fala aparece recortada na frente da foto (grande, depois no canto, depois some); marcas pretas e
a mesma legenda dos outros tipos (desde 14/12 sem a faixa rosa do modelo; canto.py).
Tipo cartao: quem fala em planos que trocam por frase; no gancho, o cartão com a paciente sobe por trás dela e a imagem
aproxima rápido; a paciente em close com risquinhos que somem sozinhos; o antes derrete no depois; título no fim
(cartao.py).
"""
import bisect
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

import cv2
from comum import salvar_imagem, ler_pixels
import conferencia
import fidelidade
import numpy as np

import canto as CA
import cartao as CT
import mao as MAO
import par as PA
import simetria as SI
import tracos as TR
from comum import (CABECA_FOLGA, CABECA_PULO, CABECA_TOLERA, CABELO, CABELO_FOTO, EXT_VIDEO, FPS, H, LEGENDA_PX, LEGENDA_Y,
                   LEGENDA_ATRASO, TRACO_DIVIDIDO, W, ffmpeg, fonte, gravar_json,
                   ler_imagem, ler_json, proxima_versao, tc, trabalho, utf8)

BARRA = 120                    # faixa preta de cima e de baixo no comparativo (6,25% da altura; medido no modelo)
PAINEL_W, PAINEL_H = 945, H - 2 * BARRA   # cada lado do comparativo: um 9:16 do tamanho do miolo
CORTE_ATRASO = 0.08            # o corte cai de 0 a 0,13 s DEPOIS do começo da palavra (medido nos 5 cortes do modelo)
FUSAO_DUR = 0.30               # fusão antes -> depois (medido: ~8 quadros)
DESLIZE_PX_S = 91.0            # o comparativo desliza para a esquerda a ~61 px/s a 720 de largura = 91 a 1080
JUNTA_INI, JUNTA_FIM = 0.59 * W, 0.357 * W   # onde fica a emenda entre antes e depois, no começo e no fim do deslize
CAMERA_PERFIL = {"D": 215, "nariz": [0.22, 0.43]}
# quadro parado de 3/4 da fase 2 (medido no modelo: subnasal até o queixo = 196 px a 1080; ponta do nariz em 29% x 43%)
CAMERA_3Q = {"D": 196, "nariz": [0.293, 0.428]}
# pontos usados para pôr o depois em cima do antes na fusão (os mesmos da skill antes-depois, para o 3/4 e a frente)
# Foto de frente ou 3/4 sem câmera no mapa: enquadrada pelo rosto como na antes-depois (preparar.enquadrar):
# a testa-queixo ocupa esta fração da altura da tela e o queixo fica a 65% dela (cabeça perto do alto, sem sobra).
ROSTO_NA_TELA = {"frente": 0.41, "perfil": 0.43, "lado": 0.40}
QUEIXO_NA_TELA = 0.65
LARGURA_MINIMA = 560  # px da foto: abaixo disso a aproximação deixaria a imagem mole
ALINHAR_MALHA = [33, 133, 263, 362, 1, 4, 152, 61, 291, 10, 168, 234, 454]
ALINHAR_PERFIL = ["ponta_nariz", "subnasal", "labio_sup", "estomio", "pogonio", "mento", "nasio"]
# comparativo (medido no modelo, a 1080 de largura): nariz do ANTES 525 px à esquerda da emenda; nariz do DEPOIS 72 px à direita
CAMERA_ANTES = {"D": 215, "nariz": [0.444, 0.44]}
CAMERA_DEPOIS = {"D": 215, "nariz": [0.076, 0.44]}   # D = altura do terço de baixo do rosto, em px da tela (medido: ~215)
# rosto olhando para a direita (prévias de 13/12): com os valores acima o depois entrava pela nuca. O antes fica com
# o nariz na beira da emenda e o depois mais para dentro, para chegar inteiro no fim do deslize (medido na prévia)
CAMERA_ANTES_DIR = {"D": 215, "nariz": [0.93, 0.44]}
CAMERA_DEPOIS_DIR = {"D": 215, "nariz": [0.56, 0.44]}
# Tipo lousa (segunda referência, references/lousa.md; medidas a 720 de largura convertidas para 1080):
ROSTO_LOUSA, QUEIXO_LOUSA = 0.30, 0.61   # modelo: testa-queixo 0,25–0,29 da altura, queixo a 0,58–0,63 (cabeça um
#                                          pouco mais perto que o modelo, para o topo não sobrar: pedido de 11/12)
ROSTO_METADE = 0.25           # cada metade do comparativo lado a lado: testa-queixo 0,25 da altura, queixo a 0,61
ZOOM_SAI, ZOOM_ENTRA = 0.167, 0.10   # zoom com borrão: a cena que sai cresce 5 quadros; a que entra chega em 3
PRETO_DUR = 0.24              # escurecimento: 7 quadros até o preto e 7 de volta, a troca no começo da palavra
APAGA_PASSO = 0.33            # as queixas somem uma por vez, da última para a primeira (medido: 0,16–0,57 s, média 0,33)
# Tipo dividido (terceira referência, references/dividido.md; medidas a 720 levadas a 1080): em cima a paciente,
# embaixo quem fala. A emenda fica a 50,5% da altura, sem linha.
TOPO_H = 970
CAMERA_PERFIL_DIV = {"D": 198, "nariz": [0.14, 0.444]}   # perfil: D = 20% da metade; ponta do nariz a 14% da largura
NM_PARA_D = 132 / 232   # no modelo, pé do nariz-queixo / alto do nariz-queixo: o tamanho sai do rosto quase inteiro
ROSTO_DIV, QUEIXO_DIV = 0.45, 0.69   # 3/4 e frente na metade de cima: testa-queixo 0,42–0,52 dela, queixo 0,66–0,76
QUEIXO_MAX_DIV = 0.90   # foto de perto: o queixo nunca abaixo disto (a legenda começa em ~0,93; as marcas do queixo à mostra)
FALA_ROSTO, FALA_QUEIXO, FALA_FECHADO = 0.31, 0.485, 1.14   # embaixo: rosto 0,31 da metade (aberto) ou x1,14 (fechado; modelo 1,12–1,16)
FALA_TROCA_MIN, FALA_PAUSA = 7.0, 0.25   # troca de aproximação no começo de frase (modelo: 5 trocas em 51 s)
# 14/12 (dono: "a skill precisa saber tratar todos os casos, vídeo perto, vídeo longe"): as medidas de quem fala vieram
# de gravações de distância média (testa-queixo 0,153 da altura). De longe: aproxima até FALA_ESCALA_MAX (o canto
# fechado aprovado vai a 1,94; mais que isso amolece). De perto (rosto bem maior que o pedido e a imagem já no mínimo
# para cobrir): desce a imagem para a testa ficar onde o modelo a põe, e a cabeça cabe inteira (a v01 de 14/12 cortava).
FALA_ESCALA_MAX = 2.0
FALA_PERTO = 1.25            # rosto 25% maior que o pedido = gravação de perto
FALA_ROSTO_TELA_MIN = 0.14   # tela cheia: de longe, o plano aberto aproxima até o rosto ter ao menos isto da altura
# 14/12 noite (dono): "no corte você dá zoom em quem fala e não tem transição suave"; "a profissional gravou mais de
# perto, está dando muito zoom no rosto dela: dá um zoom menor; ainda mais perto, talvez nem ter". Em todos os tipos
# com o vídeo dela: a troca de aproximação (aberto <-> fechado, no corte ou na troca de cena) não pula; anda de
# TROCA_ANTES antes a TROCA_DEPOIS depois, acelerando e freando (o corte cai no meio do movimento e some). Quem gravou
# de perto aproxima menos: com o rosto até PERTO_CHEIO vezes o do modelo, a aproximação inteira; a partir de
# PERTO_NADA vezes, nenhuma (só corta); no meio, proporcional.
TROCA_ANTES, TROCA_DEPOIS = 0.20, 0.30
PERTO_CHEIO, PERTO_NADA = 1.2, 2.4
# 14/12 noite (dono): "o que deveria estar no centro era o rosto... ficou a orelha, mais cabelo do que rosto"; "tá
# cortando a cabeça dela e tem muita roupa aparecendo"; "a gente tem que focar naquilo que a gente quer mostrar". Foto
# estreita com o rosto perto da beirada: a regra de nunca mostrar a borda empurrava o rosto para a beirada da tela. Se o
# empurrão passa de EMPURRA_MAX da largura, a foto aproxima em volta do rosto até o limite que ela aguenta. Na tela
# cheia, a cabeça inteira (com o cabelo) cabe: a foto desce enquanto o queixo não passar de QUEIXO_TELA_MAX (a legenda
# fica logo abaixo). No cartão, o rosto inteiro dentro dele (MARGEM_CARTAO das bordas).
EMPURRA_MAX, QUEIXO_TELA_MAX, MARGEM_CARTAO, PERFIL_CARTAO_MAX = 0.03, 0.66, 0.02, 0.60
# 14/12 noite (dono, tipo lousa): "senti falta de ter um zoom também quando aparece a foto de perfil... como não estava
# fazendo nenhuma marcação nessa segunda foto, poderia ter dado um zoom, assim como deu na primeira. Isso para gerar
# movimento". Nos tipos lousa e perfil, foto sem marca e sem câmera no mapa aproxima devagar: até ZOOM_SEM_MARCA, à
# razão de ZOOM_SEM_MARCA_S por segundo (lousa: como as duas primeiras fotos do modelo, 1,00 -> 1,15 em ~2,5 s).
# Tipo perfil (dono, 14/12 noite: "ficou muito parado... o antes de perfil dando zoom por mais tempo, e o antes em 45
# graus também dando zoom; quando começa a fazer os desenhos, o zoom para"): toda foto sem câmera no mapa aproxima
# desde que entra até o primeiro desenho dela começar (a que não tem desenho, a cena toda) e chega parada nessa hora;
# até 1,15 como a lousa, mais devagar (3% por segundo, espalhado no tempo todo). Antes: 1,06 a 2%/s, quase não se via.
ZOOM_SEM_MARCA = {"lousa": 1.15, "perfil": 1.15}
ZOOM_SEM_MARCA_S = {"lousa": 0.06, "perfil": 0.03}
LOUSA_FOTOS_ATE_DESENHO = 3   # tipo lousa: fotos até os desenhos começarem (o modelo usa 3: 3/4, frente, 3/4)
# v11 (dono, 14/12 noite): "pedimos para ter o resultado mais centralizado dentro dos cards". Vale para todo cartão e
# toda foto de perfil: o ROSTO (de frente e 3/4, a malha inteira; de perfil, da ponta do nariz até a frente da orelha,
# PERFIL_FUNDO x násio-mento para trás) fica no meio, com ROSTO_MARGEM de folga. Perfil com o nariz perto da beirada da
# foto: o fundo continua espelhado um pouco além da borda, até BORDA_ESPELHA da distância entre o rosto e ela (nunca
# alcança o rosto), e a foto aproxima no máximo CENTRA_AMPLIA para o meio do rosto chegar a CENTRO_TOLERA do meio.
PERFIL_FUNDO, ROSTO_MARGEM, BORDA_ESPELHA, CENTRO_TOLERA, CENTRA_AMPLIA = 1.1, 0.06, 0.70, 0.05, 1.12
PERFIL_TOPO = 0.75   # de perfil, o alto da testa (com o cabelo) fica ~0,75 x násio-mento acima do násio
OLHO_QUEIXO_CARTAO = 0.48   # no cartão, dos olhos ao queixo: com os olhos a 0,41, o queixo cabe inteiro (era 0,60)
CARTAO_BORDA_TELA = 0.02    # o cartão que acompanha a cena (tipo par) nunca sai da tela: folga de 2% em cima e dos lados
# v11 (dono): a linha de referência do perfil só quando a frase fala do perfil ou das partes que ela compara
PERFIL_PALAVRAS = (r"perfil|queixo|\bmento\b|nariz|labi|\bboca|proje|alinha|retra|lateral|de lado|mandibul|maxil|terco|papada"
                   r"|equilibr|harmon|proporc|simetri")
PAR_ALIVIA = 0.5   # tipo par (dono, 14/12 noite): "aliviar nesse zoom" e sem a câmera na mão: metade de cada aproximação


def curva_troca(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3.0 - 2.0 * u)


def fracao_trocas(t, trocas):
    """0 = aberto, 1 = fechado: começa aberto e alterna a cada troca, andando suave em volta dela."""
    f = 0.0
    for j, x in enumerate(trocas):
        if t < x - TROCA_ANTES:
            break
        a, b = j % 2, (j + 1) % 2
        f = a + (b - a) * curva_troca((t - x + TROCA_ANTES) / (TROCA_ANTES + TROCA_DEPOIS))
    return f


def menos_de_perto(k, perto):
    """A aproximação k para quem gravou com o rosto `perto` vezes o do modelo."""
    u = min(max((PERTO_NADA - perto) / (PERTO_NADA - PERTO_CHEIO), 0.0), 1.0)
    z = float(k) ** u
    return 1.0 if z < 1.03 else z
ZOOM_PERTO = 1.06            # foto de perto (pelo queixo a cabeça não cabia): aproxima só o bastante para não ficar parada


def fala_na_janela(fala, s, af, at, fw, fh, cw, ch, alvo=None, topo=None):
    """(escala, deslocamento) da gravação de quem fala numa janela cw x ch. s: a escala pedida; af: o ponto da
    gravação (nariz, queixo) que cai em at. alvo: testa-queixo que o modelo pede na janela (com a aproximação do plano).
    Nunca menos que cobrir a janela, nunca mais que FALA_ESCALA_MAX; de perto, a testa no lugar do modelo.
    topo: o alto da cabeça (px da gravação) que tem de caber neste plano (dividido; o par aprovado fica como estava)."""
    cobre = max(cw / fw, ch / fh)
    s = max(min(s, max(FALA_ESCALA_MAX, cobre)), cobre)
    af, at = np.asarray(af, float), np.asarray(at, float)
    tt = at - s * af
    if alvo and fala.get("rosto") and s * fala["rosto"] > FALA_PERTO * alvo:
        testa_f = fala["queixo_y"] - fala["rosto"]   # alto da testa (ponto 10) na gravação
        testa_t = at[1] - alvo                         # onde o modelo põe a testa
        if tt[1] + s * testa_f < testa_t:
            tt[1] = testa_t - s * testa_f
    if topo is not None and tt[1] + s * topo < CABECA_FOLGA * ch:
        # 14/12 (dono): a cabeça inteira, com folga por cima; quem desce é o queixo. De longe (como no modelo) já cabe.
        tt[1] = CABECA_FOLGA * ch - s * topo
    tt = np.array([np.clip(tt[0], cw - s * fw, 0), np.clip(tt[1], ch - s * fh, 0)])
    return s, tt
FUSAO_DIV, FUSAO_CRESCE = 16 / 30, 0.12  # fusão do antes para o depois: 16 quadros (o 1º e o 17º puros); o antes cresce 12%
# Quanto do depois aparece em cada quadro da fusão (medido no modelo, quadro a quadro, 11/12): entra rápido nos 2
# primeiros quadros, segue reto e fecha rápido no fim. Não é uma mistura reta.
CURVA_FUSAO_DIV = [0, .17, .28, .34, .40, .46, .51, .55, .60, .64, .69, .73, .79, .84, .91, .99, 1.0]
PRETO_DIV = 0.25              # escurecimento do dividido: 7 quadros descendo, 1 quadro preto puro, 7 subindo (modelo)
LEGENDA_PAUSA_DIV = 0.12      # a palavra some quando a próxima demora mais que isto (medido: some no fim da palavra)


class Clip:
    """Vídeo padronizado (1080x1920, 30 fps): devolve o quadro de índice i, repetindo o último se acabar."""

    def __init__(self, caminho):
        self.cap = cv2.VideoCapture(str(caminho))
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.ult, self.quadro_ult = -10, None

    def frame(self, i):
        i = int(min(max(i, 0), self.n - 1))
        if i == self.ult:
            return self.quadro_ult
        if self.ult >= 0 and 1 < i - self.ult <= 8:
            # A 1,1x basta avançar o quadro saltado, sem decodificar o grupo inteiro outra vez.
            for _ in range(i - self.ult - 1):
                if not self.cap.grab():
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, i)
                    break
        elif i != self.ult + 1:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, i)
        ok, f = self.cap.read()
        if not ok:
            return self.quadro_ult if self.quadro_ult is not None else np.zeros((H, W, 3), np.uint8)
        self.ult, self.quadro_ult = i, f
        return f


def suave(u):
    u = float(np.clip(u, 0.0, 1.0))
    return u * u * (3 - 2 * u)


def meio(v, p):
    """Número ou [de, até]: o valor no progresso p (0..1), com entrada e saída suaves."""
    if isinstance(v, (list, tuple)):
        return v[0] + (v[1] - v[0]) * suave(p)
    return v


class Montador:
    def __init__(self, pasta, mapa):
        self.pasta = Path(pasta)
        self.trab = trabalho(pasta)
        d = ler_json(self.trab / "palavras.json")
        self.pal, self.dur = d["palavras"], float(d["duracao"])
        self.midias = ler_json(self.trab / "midias.json")
        self.pontos = ler_json(self.trab / "pontos.json")
        from biblioteca import aplicar
        conferencia.validar(mapa, self.pal, self.dur, self.midias)
        fidelidade.verificar(self.trab, d, mapa)
        mapa = aplicar(mapa, self.pal, self.midias)
        self.ajustes = mapa.get("ajustes", {})
        self.fotos, self.clips, self.paineis = {}, {}, {}
        self.tipo = mapa.get("tipo", "perfil")
        self.div = self.tipo == "dividido"
        self.canto = self.tipo == "canto"
        self.caneta = TR.caneta(self.tipo)   # o traço do tipo (13/12: medido em cada modelo)
        self.sim = self.tipo == "simetria"   # sexto tipo: o cartão com clarão, linhas de simetria e fusão rápida
        self.par = self.tipo == "par"   # sétimo tipo: o par no cartão, desenho na palavra, empurrão e tela dividida
        self.cartao = self.tipo in ("cartao", "simetria", "par")
        self.tela = (W, TOPO_H) if self.div else (W, H)
        self.fala = None
        self.derrete, self.titulo, self.msg = None, None, None
        if self.cartao:  # a gravação dela é opcional: sem ela (narração só em áudio) os planos vêm dos clipes dela
            f = ler_json(self.trab / "fala.json")
            if f and (self.trab / f.get("clip", "fala.mp4")).exists():
                self._fala(mapa.get("fala") or {})
        self.cenas = self._cenas(mapa)
        if self.div or self.canto:
            self._fala(mapa.get("fala") or {})
        if self.canto:
            self._profissional(mapa)
        a = mapa.get("apaga")
        self.apaga = (self._t(a), float(a.get("passo", APAGA_PASSO))) if a else None
        saida = mapa.get("somem") or {}
        self.somem = (self._t(saida), float(saida.get("dur", 0))) if saida else None
        self.tracos = self._tracos_par(mapa) if self.par else self._tracos(mapa)
        conferencia.planejar(self, mapa)
        TR.sem_sobrepor(self.tracos, self.par)   # desenho novo por cima de outro: o de antes sai (tracos.py)
        if self.tipo == "lousa" and self.tracos:
            # 14/12 noite (dono): "mostrou o antes de 45, depois o de perfil, voltou para o de 45, o de perfil, e a
            # quinta foto é onde começa a fazer os desenhos... ficou repetitivo. O ideal é que mexa no máximo 3 vezes."
            # Como o modelo (3/4, frente, 3/4 com as marcas): até os desenhos, no máximo LOUSA_FOTOS_ATE_DESENHO cenas.
            n = min(min(tr["cenas"]) for tr in self.tracos) + 1
            if n > LOUSA_FOTOS_ATE_DESENHO:
                sys.exit("Tipo lousa: %d fotos até os desenhos começarem; o máximo é %d (um ângulo, o outro e a volta "
                         "ao primeiro, onde os desenhos começam). Tire as trocas a mais do mapa (references/lousa.md)."
                         % (n, LOUSA_FOTOS_ATE_DESENHO))
        self.corrige = mapa.get("corrige", [])
        self.conferencia = conferencia.conferir(self, mapa, d)
        self.logo = self._logo(mapa.get("logo"))
        if self.cartao:
            self._cartao(mapa)
            if self.sim and mapa.get("mensagem"):
                self._mensagem(mapa["mensagem"])
        else:
            self._legendas()

    # ---------- leitura do mapa ----------
    def _t(self, item, antes=0.0):
        """Segundos em que o item começa: o começo da palavra `em`, menos `antes_s` (negativo = depois)."""
        if "t" in item:
            return float(item["t"])
        return max(0.0, self.pal[int(item["em"])]["s"] - float(item.get("antes_s", antes)))

    def gruda_no_corte(self, t, k):
        """A troca (de cena ou do tamanho dela) presa à palavra k vai para o corte da fala que estiver a menos de
        GRUDA_CORTE dela ou na pausa logo antes da palavra. 14/12 noite (dono, tipo canto): no corte a imagem
        aproximava e a troca vinha um instante depois ("não precisava ter dado esse zoom, podia só ter cortado"):
        a própria troca esconde o corte, e o plano novo começa no corte sem aproximação."""
        cortes = [float(x) for x in (self.fala.get("cortes") or [])] if self.fala else []
        pausa = self.pal[k - 1]["e"] - 0.05 if k > 0 else None
        perto = [x for x in cortes if abs(x - t) <= CA.GRUDA_CORTE or (pausa is not None and pausa <= x <= t)]
        return min(perto, key=lambda x: abs(x - t)) if perto else t

    def _cenas(self, mapa):
        atraso = {"zoom": ZOOM_SAI, "preto": 0.0, "empurra": -PA.EMPURRA_ANTES}
        def tc_(c):
            t = self._t(c, -atraso.get(c.get("entra"), CORTE_ATRASO))
            if (self.div or self.canto or self.cartao) and c.get("entra") in ("preto", "fusao", "derrete", "funde", "clarao",
                                                                                "empurra"):
                t = round(t * FPS) / FPS   # o preto puro e a fusão caem num quadro: sem isso sobram 2 quadros quase pretos
            if self.cartao and self.fala and "t" not in c and c.get("entra") != "empurra":  # perto de um corte da fala, a troca vai para o corte
                t = self.gruda_no_corte(t, int(c["em"]))
            return t
        cs = sorted(mapa["cenas"], key=tc_)
        for k, c in enumerate(cs):
            c["idx"], c["t0"] = k, 0.0 if k == 0 else tc_(c)
            c["t1"] = tc_(cs[k + 1]) if k + 1 < len(cs) else self.dur
            if "comparativo" in c:
                c["tipo"] = "comparativo"
            elif "dividida" in c:   # tipo par: o par em cima e quem fala embaixo
                if not self.par or not self.fala:
                    sys.exit("Tela dividida (\"dividida\") só no tipo par e quando a narração é o vídeo dela, já cortado.")
                if len(c["dividida"]) != 2 or any(n not in self.midias for n in c["dividida"]):
                    sys.exit("\"dividida\" leva duas fotos da pasta, o antes e o depois: %s" % c["dividida"])
                c["tipo"] = "dividida"
            elif "fala" in c:
                if not self.cartao or not self.fala:
                    sys.exit("Plano de quem fala (\"fala\") só no tipo cartao e quando a narração é o vídeo dela, já "
                             "cortado (etapa cortar). Sem esse vídeo, use os clipes dela que estão em midia/.")
                c["tipo"] = "fala"
                if c.get("caso"):   # o caso ao lado dela (o modelo mostra na tela do computador): ela vai para o outro lado
                    if c["caso"] not in self.midias:
                        sys.exit("Mídia do caso que não está na pasta: %s" % c["caso"])
                    c["cartao"], c["fala"] = c["caso"], "fechado"
                    # 14/12 noite (dono): "a parte que precisava mostrar era justamente a parte que estava tampada":
                    # de perfil, o cartão fica do lado para onde o nariz aponta (ela, do outro lado, cobre só a nuca)
                    olha = (self.pontos.get(c["caso"]) or {}).get("olhando")
                    c.setdefault("lugar", "caso_dir" if olha == "direita" else "caso_esq")
                    c["ancora_x"] = CT.CASO_ANCORA[c["lugar"]]
            else:
                nome = c["midia"]
                ficha = self.midias.get(nome)
                if ficha is None:
                    sys.exit("Mídia do mapa que não está na pasta: %s" % nome)
                c["tipo"] = ficha["tipo"]
        return cs

    def fala_do_perfil(self, k):
        """A frase da palavra k fala do perfil ou do alinhamento dele? (PERFIL_PALAVRAS)"""
        i = j = k
        while i > 0 and not self.pal[i - 1]["w"].rstrip().endswith((".", "?", "!")):
            i -= 1
        while j + 1 < len(self.pal) and not self.pal[j]["w"].rstrip().endswith((".", "?", "!")):
            j += 1
        txt = unicodedata.normalize("NFD", " ".join(w["w"] for w in self.pal[i:j + 1]).lower())
        return bool(re.search(PERFIL_PALAVRAS, "".join(ch for ch in txt if unicodedata.category(ch) != "Mn")))

    def linha_sem_fala(self, tr):
        """A linha do perfil presa a uma frase que não fala dele não é desenhada (v11; todos os tipos)."""
        if tr["area"] != "linha" or tr.get("em") is None or self.fala_do_perfil(int(tr["em"])):
            return False
        print("A linha do perfil em [%d] ficou de fora: a frase não fala do perfil (nem de queixo, nariz, lábios ou "
              "alinhamento). Prenda-a à frase que fala, ou tire do mapa." % int(tr["em"]), flush=True)
        return True

    def _tracos(self, mapa):
        out = []
        for tr in mapa.get("tracos", []):
            area, forma = tr["area"], tr.get("forma")
            if self.linha_sem_fala(tr):
                continue
            t0 = self._t(tr)
            cena = next((c for c in self.cenas if c["t0"] - 0.01 <= t0 < c["t1"] and c["tipo"] == "foto"), None)
            if cena is None:
                sys.exit("O traço %s em %.2fs não cai numa cena de foto." % (area, t0))
            foto = tr.get("foto", cena["midia"])
            cenas = {cena["idx"]}
            for c2 in self.cenas[cena["idx"] + 1:]:  # o traço é da foto: continua enquanto a mesma foto estiver na tela
                if c2["tipo"] == "foto" and c2["midia"] == foto:
                    cenas.add(c2["idx"])
                else:
                    break
            if foto not in self.pontos:
                sys.exit("A foto %s não tem pontos do rosto (rode a etapa preparar; veja _cn/pontos_*.png)." % foto)
            fase = tr.get("fase") or ("queixa" if self.apaga and t0 < self.apaga[0] else "tratamento")
            caminhos, tipo = TR.construir(area, self.pontos[foto], self.ajustes.get(foto), forma,
                                          self.tipo if self.tipo in ("cartao", "simetria") else
                                          ("canto" if self.cartao else self.tipo), fase)
            if tipo == "lousa":  # o peso de cada caminho já é o seu tempo; a caneta anda em velocidade constante
                dur_p, curva = sum(c[1] for c in caminhos), "linear"
            elif tipo == "dividido":  # medido no modelo: a caneta anda em velocidade constante
                import dividido
                dur_p, curva = dividido.DURACAO[area], "linear"
            elif tipo in ("canto", "cartao", "simetria"):  # o peso de cada caminho é o seu tempo, como no lousa
                dur_p, curva = sum(max(c[1], 0.0) for c in caminhos), "linear"
            else:
                dur_p, curva = TR.PADRAO[tipo]
            fora = {}
            if tr.get("some"):  # tipo canto: esta marca some sozinha, seca, nesta palavra (o círculo do modelo)
                fora = {k: self._t(tr["some"]) for k in range(len(caminhos))}
            elif self.cartao:   # tipo cartao: cada risquinho some sozinho uns segundos depois de pronto
                fim = t0 + float(tr.get("dur", dur_p)) + float(tr.get("fica", CT.MARCA_FICA))
                fora = {k: fim for k in range(len(caminhos))}
            out.append({"origem": tr, "t0": t0, "dur_padrao": dur_p, "dur": float(tr.get("dur", dur_p)), "curva": tr.get("curva", curva), "cenas": cenas,
                        "foto": foto, "caminhos": caminhos, "area": area, "tipo": tipo, "fase": fase, "fora": fora,
                        "tres_q": self.pontos[foto].get("tipo") == "malha"})
        if self.apaga:  # cada risco já desenhado some sozinho, do último para o primeiro (como desfazer)
            riscos = []
            for tr in out:
                if tr["t0"] >= self.apaga[0]:
                    continue
                total, ini = sum(c[1] for c in tr["caminhos"] if c[1] > 0) or 1.0, 0.0
                for k, c in enumerate(tr["caminhos"]):
                    if c[0] is not None:
                        riscos.append((tr["t0"] + tr["dur"] * ini / total, k, tr))
                    ini += max(c[1], 0.0)
            for n, (_, k, tr) in enumerate(sorted(riscos, key=lambda r: -r[0])):
                tr["fora"][k] = self.apaga[0] + n * self.apaga[1]
        return out

    def _logo(self, cfg):
        if not cfg:
            return None
        im = ler_pixels(self.pasta / cfg["arquivo"], cv2.IMREAD_UNCHANGED)
        if im is None:
            sys.exit("Não abri o logotipo %s" % cfg["arquivo"])
        if im.shape[2] == 3:
            im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
        larg = int(cfg.get("largura", 560))
        im = cv2.resize(im, (larg, int(im.shape[0] * larg / im.shape[1])), interpolation=cv2.INTER_AREA)
        return {"im": im, "y": float(cfg.get("y", 0.745)), "alfa": float(cfg.get("alfa", 0.88))}

    # ---------- legenda: uma palavra por vez, troca seca ----------
    def _legendas(self):
        """A legenda de todos os tipos menos o cartão/simetria/par (que têm o texto do cartão; cartao.Legenda usa a
        mesma letra): EB Garamond, uma palavra por vez, na mesma linha do vídeo inteiro. 14/12 noite (dono): o canto
        tinha legenda própria (Open Sans em 2 linhas com marca-texto rosa); agora é esta, como no dividido."""
        from PIL import Image, ImageDraw
        f = fonte(LEGENDA_PX, 400)
        self.leg_t, self.leg_txt, self.leg_fim, leg_e = [], [], [], []
        troca = {int(c["de"]): c for c in self.corrige}
        pula = {i for c in self.corrige for i in range(int(c["de"]) + 1, int(c.get("ate", c["de"])) + 1)}
        for k, w in enumerate(self.pal):
            if k in pula:
                continue
            # o "corrige" pode trocar por mais de uma palavra ("a maçã do"): os espaços ficam (13/12: saía "amaçãdo")
            txt = " ".join(re.sub(r"[^\w\- ]", "", (troca[k]["texto"] if k in troca else w["w"]).lower()).split())
            if not txt:
                continue
            self.leg_t.append(w["s"] + LEGENDA_ATRASO)
            self.leg_txt.append(txt)
            leg_e.append(self.pal[int(troca[k].get("ate", k))]["e"] if k in troca else w["e"])
        self.leg_fim = self.leg_t[1:] + [self.pal[-1]["e"] + 0.15]
        if self.div:  # no modelo a palavra some nas pausas (fica só enquanto é dita)
            self.leg_fim = [f if f - e <= LEGENDA_PAUSA_DIV else max(e, t + 0.15)
                            for t, f, e in zip(self.leg_t, self.leg_fim, leg_e)]
        self.patches = {}
        base = int(LEGENDA_Y * H + 0.30 * LEGENDA_PX)  # a linha de base é fixa: as palavras não pulam
        if self.div:   # 14/12 (dono): na foto de cima, logo acima da emenda (a perna do "g" a 4 px da linha): mais baixa
            base = TOPO_H - f.getbbox("gpqçj", anchor="ls")[3] - 4   # que antes, longe das marcas, e legível (não no corte)
        for txt in set(self.leg_txt):
            largura = int(f.getlength(txt)) + 80
            im = Image.new("L", (largura, 220), 0)
            ImageDraw.Draw(im).text((40, 150), txt, font=f, fill=255, anchor="ls")
            m = np.asarray(im, np.float32) / 255.0
            sb = np.roll(cv2.GaussianBlur(m, (0, 0), 4.0), 3, axis=0) * 0.30
            self.patches[txt] = (m, sb, largura)
        self.base_leg = base

    def legenda(self, q, t):
        if self.cartao:
            q = self.legct.desenhar(q, t)
            if not self.titulo:
                return q
            return self.titulo.desenhar(q, t)
        i = bisect.bisect_right(self.leg_t, t) - 1
        if i < 0 or t >= self.leg_fim[i]:
            return q
        m, sb, lw = self.patches[self.leg_txt[i]]
        x0, y0 = (W - lw) // 2, self.base_leg - 150
        reg = q[y0:y0 + 220, x0:x0 + lw].astype(np.float32)
        reg *= (1 - sb)[..., None]
        reg = reg * (1 - m[..., None]) + 255.0 * m[..., None]
        q[y0:y0 + 220, x0:x0 + lw] = np.clip(reg, 0, 255).astype(np.uint8)
        return q

    # ---------- câmera ----------
    def foto(self, nome):
        if nome not in self.fotos:
            arq = (self.midias.get(nome) or {}).get("arquivo")  # quadro parado de vídeo, guardado em _cn/parados
            if arq:
                cam = self.pasta / arq
            else:
                cam = self.pasta / "midia" / nome if (self.pasta / "midia" / nome).exists() else self.pasta / nome
            self.fotos[nome] = ler_imagem(cam)
        return self.fotos[nome]

    def linhas_aqui(self, c):
        """Linhas de simetria nesta cena? Só numa foto DE FRENTE (14/12, dono): elas comparam um lado do rosto com o
        outro, e no 3/4 isso não dá. Num 3/4 com "linhas" a cena segue como uma foto comum, sem as linhas."""
        if not (self.sim and c.get("linhas")):
            return False
        d = self.pontos.get(c.get("midia")) or {}
        return d.get("tipo") == "malha" and bool(TR.lado_frente(TR.malha3(d))[2])

    def rosto(self, nome):
        """(tamanho do rosto D em px da foto, ponta do nariz, câmera padrão) ou None se a foto não tem pontos."""
        pts = self.pontos.get(nome)
        if not pts:
            return None
        if pts.get("tipo") == "malha":
            m = np.array(pts["malha"], float)
            cam = dict(CAMERA_3Q)
            D, nariz = float(np.hypot(*(m[152] - m[2]))), m[1]
        else:
            cam = dict(CAMERA_PERFIL_DIV if self.div else CT.CAMERA_PERFIL_CLOSE if self.cartao else CAMERA_PERFIL)
            D, nariz = float(pts["D"]), np.array(pts["pontos"]["ponta_nariz"], float)
            if self.div:  # o terço de baixo varia muito de pessoa para pessoa (no teste, o rosto ficou 30% maior que
                #           no modelo); do alto do nariz ao queixo, convertido para a medida D do modelo
                pp = pts["pontos"]
                D = float(np.hypot(*np.subtract(pp["nasio"], pp["mento"]))) * NM_PARA_D
        if pts.get("olhando") == "direita":  # o nariz aponta para a direita: o rosto fica do outro lado da tela
            cam["nariz"] = [1.0 - cam["nariz"][0], cam["nariz"][1]]
        return D, nariz, cam

    def pontos_alinhar(self, nome):
        pts = self.pontos.get(nome)
        if not pts:
            return None, None
        if pts.get("tipo") == "malha":
            return "malha", np.array(pts["malha"], float)[ALINHAR_MALHA]
        return "perfil", np.array([pts["pontos"][k] for k in ALINHAR_PERFIL], float)

    def camera(self, c, p):
        """Matriz da cena c no progresso p. Na fusão de uma foto para outra do mesmo ângulo (antes -> depois), a nova
        é posta exatamente em cima da anterior: semelhança (escala, giro, posição) calculada nos pontos do rosto, como
        a skill antes-depois faz para alinhar o depois ao antes. Assim a fusão não tem fantasma."""
        if self.par and "camera" not in c and c.get("entra") not in ("fusao", "derrete", "funde"):
            # tipo par: a paciente fica parada (o desenho se vê melhor; dono, 12/12), no close do tipo cartão
            r = self.rosto(c["midia"])
            malha = (self.pontos.get(c["midia"]) or {}).get("tipo") == "malha"
            return self.matriz(c["midia"], {"D": r[2]["D"]} if r and not malha else {}, 0.0, *self.tela)
        if c.get("entra") in ("fusao", "derrete", "funde") and c["idx"] > 0 and "camera" not in c and c.get("alinhar", not self.canto):
            ant = self.cenas[c["idx"] - 1]
            if ant["tipo"] == "foto":
                ka, A = self.pontos_alinhar(ant["midia"])
                kn, B = self.pontos_alinhar(c["midia"])
                if ka and ka == kn:
                    S, _ = cv2.estimateAffinePartial2D(B.astype(np.float32), A.astype(np.float32))
                    if S is not None:
                        Ma = self.camera(ant, 1.0)
                        Mn = np.vstack([Ma, [0, 0, 1]])[:2] @ np.vstack([S, [0, 0, 1]])
                        if self.cartao and not self.sim:  # o depois também aproxima devagar, em volta do meio do rosto
                            zd = CT.ZOOM_DEPOIS_SIM if self.sim else CT.ZOOM_DEPOIS
                            z, cx, cy = meio(zd, min(max(p, 0.0), 1.0)), W / 2, 0.45 * H
                            Mn = np.array([[z, 0, (1 - z) * cx], [0, z, (1 - z) * cy]]) @ np.vstack([Mn, [0, 0, 1]])
                        return Mn
        if self.linhas_aqui(c) and "camera" not in c:
            return self.camera_linhas(c, min(max(p, 0.0), 1.0))
        r = self.rosto(c["midia"])
        malha = (self.pontos.get(c["midia"]) or {}).get("tipo") == "malha"
        if self.sim and malha and "camera" not in c and c["idx"] > 0 and self.cenas[c["idx"] - 1].get("midia") == c["midia"]:
            # a mesma foto de novo logo em seguida: entra no tamanho do antes da virada do modelo (q664-q700: rosto
            # 0,45 da altura); se ficar parecido com o fim da cena anterior (pulo pequeno parece erro), muda pelo menos
            # x1,25. Aproxima devagar como o antes, com o queixo parado logo acima da legenda.
            m = np.array(self.pontos[c["midia"]]["malha"], float)
            ph, pw = self.foto(c["midia"]).shape[:2]
            cobre = max(W / pw, H / ph)
            s_ant = float(self.camera(self.cenas[c["idx"] - 1], 1.0)[0, 0])
            s0 = max(CT.VIRADA_ROSTO * H / float(np.hypot(*(m[10] - m[152]))), cobre)
            if abs(np.log(s0 / s_ant)) < np.log(CT.PULO_MIN):
                s0 = s_ant / CT.PULO_MIN if s_ant / CT.PULO_MIN >= cobre else min(s_ant * CT.PULO_MIN, W / CT.LARGURA_MIN_SIM)
            z1 = min(1.0 + CT.ZOOM_ANTES_SIM * (c["t1"] - c["t0"]), CT.ZOOM_ANTES_MAX) if self.vira(c) else 1.0
            return self.close_sim(c["midia"], s0 * meio([1.0, z1], min(max(p, 0.0), 1.0)))
        spec = c.get("camera") or ({"D": r[2]["D"]} if r and not malha else {})  # frente/3/4: pelo rosto
        if self.sim:
            if "camera" not in c and self.vira(c):   # simetria: só o antes da virada aproxima (modelo: x1,06 em 1,5 s)
                z1 = min(1.0 + CT.ZOOM_ANTES_SIM * (c["t1"] - c["t0"]), CT.ZOOM_ANTES_MAX)
                spec = dict(spec, D=[spec["D"], spec["D"] * z1]) if "D" in spec else dict(spec, zoom=[1.0, z1])
        elif self.cartao and "camera" not in c and self.e_depois(c["midia"]):   # o depois aproxima devagar; o antes não
            spec = dict(spec, D=[spec["D"], spec["D"] * CT.ZOOM_DEPOIS[1]]) if "D" in spec else dict(spec, zoom=CT.ZOOM_DEPOIS)
        elif self.tipo in ZOOM_SEM_MARCA and "camera" not in c and self.ate_desenho(c) is not None:
            ate = self.ate_desenho(c)   # ver ZOOM_SEM_MARCA
            z1 = min(1.0 + ZOOM_SEM_MARCA_S[self.tipo] * (ate - c["t0"]), ZOOM_SEM_MARCA[self.tipo])
            spec = dict(spec, D=[spec["D"], spec["D"] * z1]) if "D" in spec else dict(spec, zoom=[1.0, z1])
            p = p * (c["t1"] - c["t0"]) / max(ate - c["t0"], 1e-6)   # chega parada no primeiro desenho e fica
        return self.matriz(c["midia"], spec, min(max(p, 0.0), 1.0), *self.tela)

    def ate_desenho(self, c):
        """Até quando a foto da cena c aproxima sozinha (ZOOM_SEM_MARCA), ou None se ela fica parada. Lousa: só a foto
        sem desenho, a cena toda. Perfil: desde que entra até o primeiro desenho começar; foto sem desenho, a cena toda."""
        t0s = [tr["t0"] for tr in self.tracos if c["idx"] in tr["cenas"]]
        if self.tipo == "lousa":
            return None if t0s else c["t1"]
        ate = min(t0s + [c["t1"]])
        return ate if ate > c["t0"] + 1.0 else None   # desenho logo na entrada: fica parada (sem um tranco curto)

    def vira(self, c):
        """Tipo simetria: a cena c é o antes da virada (a seguinte é o depois entrando pela fusão). Só ela anda: aproxima
        devagar e chega parada na fusão. Desenho (linhas, risquinhos) e resultado ficam parados para olhar (dono, 12/12:
        "por que está sempre usando zoom nos resultados? no desenho é mais fácil manter sem zoom")."""
        i = c["idx"] + 1
        if i >= len(self.cenas):
            return False
        d = self.cenas[i]
        return (d["tipo"] == "foto" and d.get("entra") in ("fusao", "derrete", "funde") and self.e_depois(d["midia"])
                and not self.e_depois(c["midia"]))

    def camera_linhas(self, c, p):
        """Close de frente com as linhas de simetria (tipo simetria). O modelo começa com testa-queixo em
        LINHAS_ROSTO_INI e se afasta x LINHAS_AFASTA (q299-q434); aqui a foto fica PARADA no meio desse caminho, porque
        o desenho se vê melhor sem zoom (dono, 12/12).
        O modelo se afasta em volta dos olhos e a legenda passa no queixo no começo; aqui o QUEIXO fica parado logo acima
        da linha da legenda (regra do dono: a legenda nunca cobre o rosto)."""
        nome = c["midia"]
        ph, pw = self.foto(nome).shape[:2]
        s0 = self.escala_close(nome)
        s1 = max(s0 / CT.LINHAS_AFASTA, max(W / pw, H / ph))
        return self.close_sim(nome, float(np.sqrt(s0 * s1)))   # parado no meio do caminho do modelo (dono, 12/12)

    def escala_close(self, nome):
        """Escala do close do tipo simetria: testa-queixo em LINHAS_ROSTO_INI da altura (a foto limita)."""
        m = np.array(self.pontos[nome]["malha"], float)
        ph, pw = self.foto(nome).shape[:2]
        F = float(np.hypot(*(m[10] - m[152])))
        return max(min(CT.LINHAS_ROSTO_INI * H / F, W / CT.LARGURA_MIN_SIM), max(W / pw, H / ph))

    def close_sim(self, nome, s):
        """Matriz do close na escala s: rosto no meio da largura, queixo em QUEIXO_CLOSE (logo acima da legenda)."""
        m = np.array(self.pontos[nome]["malha"], float)
        ph, pw = self.foto(nome).shape[:2]
        meio_x = (m[234, 0] + m[454, 0]) / 2
        tt = np.array([0.5 * W - s * meio_x, CT.QUEIXO_CLOSE * H - s * m[152, 1]])
        tt = np.array([np.clip(tt[0], W - s * pw, 0), np.clip(tt[1], H - s * ph, 0)])
        return np.array([[s, 0, tt[0]], [0, s, tt[1]]], np.float64)

    def faixa_rosto(self, nome):
        """(começo, fim) do rosto na largura da foto, em px; None sem os pontos. Ver ROSTO_MARGEM."""
        pts = self.pontos.get(nome) or {}
        if pts.get("tipo") == "malha":
            x = np.array(pts["malha"], float)[:, 0]
            return float(x.min()), float(x.max())
        if pts.get("pontos"):
            pp = pts["pontos"]
            nariz = float(pp["ponta_nariz"][0])
            fundo = PERFIL_FUNDO * float(np.hypot(*np.subtract(pp["nasio"], pp["mento"])))
            return (nariz - fundo, nariz) if pts.get("olhando") == "direita" else (nariz, nariz + fundo)
        return None

    def folga_borda(self, nome):
        """Px que a foto pode continuar espelhada além da borda (esquerda, direita): só no perfil, do lado do nariz."""
        pts = self.pontos.get(nome) or {}
        if pts.get("tipo") == "malha" or not pts.get("pontos"):
            return 0.0, 0.0
        xs = [float(v[0]) for v in pts["pontos"].values()]
        if pts.get("olhando") == "direita":
            return 0.0, BORDA_ESPELHA * max(self.foto(nome).shape[1] - max(xs), 0.0)
        return BORDA_ESPELHA * max(min(xs), 0.0), 0.0

    def centra_rosto(self, nome, s, cw, x=0.5, s_max=None):
        """(escala, deslocamento em x) para o meio do rosto ficar em x da largura cw sem mostrar o que não é foto."""
        a, b = self.faixa_rosto(nome)
        fe, fd = self.folga_borda(nome)
        pw = self.foto(nome).shape[1]
        s_max = max(s, s_max if s_max is not None else CENTRA_AMPLIA * s)
        while True:
            quer = x * cw - s * (a + b) / 2
            tx = float(np.clip(quer, cw - s * (pw + fd), s * fe))
            if abs(tx - quer) <= CENTRO_TOLERA * cw or s >= s_max:
                return s, tx
            s = min(s * 1.01, s_max)

    def lmin_close(self):
        return CT.LARGURA_MIN_SIM if (self.sim or self.par) else CT.LARGURA_MIN_CLOSE

    def enquadrar(self, nome, cw, ch, rosto=None, queixo=None, x=None):
        """Escala e âncoras de uma foto de frente/3/4 pelo rosto, como a antes-depois enquadra. `rosto`/`queixo`: fração
        da altura para a testa-queixo e para o queixo (tipo lousa e comparativo lado a lado)."""
        pts = self.pontos[nome]
        m = np.array(pts["malha"], float)
        giro = abs(float(pts.get("giro", 0.0)))
        ang = "frente" if giro < 15 else "perfil" if giro < 48 else "lado"
        F = float(np.hypot(*(m[10] - m[152]))) * (1 + 0.2 * np.clip((giro - 40) / 30, 0, 1))
        lmin = LARGURA_MINIMA
        if self.cartao and (cw, ch) == (W, H):   # tipo cartão: close maior, limitado pelo tamanho da foto
            rosto, queixo, lmin = rosto or CT.ROSTO_CLOSE[ang], queixo or CT.QUEIXO_CLOSE, self.lmin_close()
        alto = max(F / (rosto or ROSTO_NA_TELA[ang]), lmin * ch / cw)
        orelha = max((234, 454), key=lambda i: abs(m[i, 0] - m[1, 0]))
        if self.cartao and (cw, ch) == (W, H):   # v11 (dono): nos closes também, a cabeça e o rosto inteiros primeiro
            topo = m[10, 1] - CABELO_FOTO * float(np.hypot(*(m[10, :2] - m[152, :2])))
            a, b = self.faixa_rosto(nome)
            alto = max(alto, (m[152, 1] - topo) / (queixo - CABECA_FOLGA), (b - a) / (1 - 2 * ROSTO_MARGEM) * ch / cw)
            return ch / alto, np.array([(a + b) / 2, m[152, 1]]), np.array([(x or 0.5) * cw, queixo * ch])
        cx = (m[234, 0] + m[454, 0]) / 2 if ang == "frente" else (m[1, 0] + m[orelha, 0]) / 2
        return ch / alto, np.array([cx, m[152, 1]]), np.array([(x or 0.5) * cw, (queixo or QUEIXO_NA_TELA) * ch])

    def matriz(self, nome, spec, p, cw, ch, k_empurra=None):
        """Matriz 2x3 que leva px da foto para px da tela (cw x ch)."""
        ph, pw = self.foto(nome).shape[:2]
        cobre = max(cw / pw, ch / ph)
        r = self.rosto(nome)
        malha = (self.pontos.get(nome) or {}).get("tipo") == "malha"
        topo_f = None
        if "D" in spec and r:
            D, ancora_f, cam = r
            s = meio(spec["D"], p) / D
            if isinstance(spec["D"], (list, tuple)) and spec["D"][0] / D < cobre:
                # 14/12 noite: foto estreita (a que cobre a tela já é maior que a pedida): a aproximação pedida parte
                # da que cobre, em vez de sumir nela (como a foto de frente desde 13/12)
                s = cobre * meio(spec["D"], p) / spec["D"][0]
            if self.cartao and (cw, ch) == (W, H):   # nunca menos que LARGURA_MIN_CLOSE px da foto na largura
                d0 = spec["D"][0] if isinstance(spec["D"], (list, tuple)) else spec["D"]
                s *= min(1.0, (W / self.lmin_close()) / (d0 / D))
            fx, fy = spec.get("nariz", cam["nariz"])
            ancora_t = np.array([fx * cw, fy * ch])
        elif malha and "foco" not in spec:
            lousa = self.tipo == "lousa"
            r0, q0 = ((ROSTO_LOUSA, QUEIXO_LOUSA) if lousa else (ROSTO_DIV, QUEIXO_DIV) if self.div else (None, None))
            s, ancora_f, ancora_t = self.enquadrar(nome, cw, ch, spec.get("rosto", r0), spec.get("queixo", q0), spec.get("x"))
            z = meio(spec.get("zoom", 1.0), p)   # "zoom": [1, 1.03] = a aproximação lenta
            zf = max(spec["zoom"]) if isinstance(spec.get("zoom"), (list, tuple)) else float(spec.get("zoom", 1.0))
            perto = False
            if self.div:
                # 14/12 (dono): na metade de cima a cabeça inteira (o cabelo com folga). Foto de perto = pelo queixo a
                # cabeça não cabia: a cabeça manda e o queixo desce (some o pescoço), e a aproximação fica pequena.
                mm = np.array(self.pontos[nome]["malha"], float)
                topo_f = mm[10, 1] - CABELO_FOTO * float(np.hypot(*(mm[10, :2] - mm[152, :2])))
                s0 = max(s, cobre) * meio(spec.get("zoom", 1.0), 0.0)
                perto = ancora_t[1] - s0 * ancora_f[1] + s0 * topo_f < CABECA_FOLGA * ch
                if not perto:   # na distância do modelo, como o modelo (inclusive a aproximação)
                    topo_f = None
            if s < cobre and z != 1.0:
                # 13/12: foto pequena (WhatsApp, ~700 px) mal cobre a tela; o zoom sobre a escala do rosto ficava
                # abaixo da que cobre e a foto parava. Parte da que cobre e aproxima no máximo até mostrar
                # LARGURA_MINIMA px (ou 6%, para nunca ficar parada). Foto grande: igual a antes.
                zmax = max(1.06, (cw / LARGURA_MINIMA) / cobre)
                if zf > 1.0:
                    z = 1.0 + (z - 1.0) * min(1.0, (zmax - 1.0) / (zf - 1.0))
                    zf = min(zf, zmax)
                s = cobre
            if perto and zf > ZOOM_PERTO:
                z = 1.0 + (z - 1.0) * (ZOOM_PERTO - 1.0) / (zf - 1.0)
            s *= z
        else:
            s = cobre * meio(spec.get("zoom", 1.0), p)
            fo = spec.get("foco", [0.5, 0.5])
            ancora_f = np.array([fo[0] * pw, fo[1] * ph])
            et = spec.get("em_tela", fo)
            ancora_t = np.array([et[0] * cw, et[1] * ch])
        s = max(s, cobre)
        if self.div and not malha and r and "nariz" not in spec and "foco" not in spec and self.faixa_rosto(nome):
            k0 = max(meio(spec["D"], 0.0) / r[0], cobre) if "D" in spec else s   # medido no começo da cena
            k1, tx = self.centra_rosto(nome, k0, cw)
            s *= k1 / k0
            a, b = self.faixa_rosto(nome)
            pp = self.pontos[nome]["pontos"]   # e a cabeça desce, se sobrar lugar embaixo do queixo, para a testa aparecer
            topo_p = pp["nasio"][1] - PERFIL_TOPO * float(np.hypot(*np.subtract(pp["nasio"], pp["mento"])))
            sobe = max(CABECA_FOLGA * ch - (ancora_t[1] - k1 * (ancora_f[1] - topo_p)), 0.0)
            cabe = max((QUEIXO_MAX_DIV - 0.03) * ch - (ancora_t[1] + k1 * (pp["mento"][1] - ancora_f[1])), 0.0)
            ancora_f = np.array([(a + b) / 2, ancora_f[1]])
            ancora_t = np.array([tx + k1 * (a + b) / 2, ancora_t[1] + min(sobe, cabe)])
        cheia = (cw, ch) == (W, H) and not self.div
        if cheia:   # 14/12 noite: rosto primeiro (ver EMPURRA_MAX)
            s_ini = None
            if k_empurra is None:
                k_empurra, s_ini = self._aproxima_empurrado(nome, spec, cw, ch)
            self._ult = (s, ancora_f, ancora_t, pw, ph)
            s *= k_empurra
            if s_ini is not None and k_empurra > 1.0:   # já no limite da foto: a aproximação da cena segue, no
                s = min(s, max(s_ini * 1.06, cw / (self.lmin_close() if self.cartao else LARGURA_MINIMA)))   # máx. 6%
        t = ancora_t - s * ancora_f
        if cheia and malha:   # a cabeça inteira, se couber descendo a foto sem o queixo passar do limite
            mm = np.array(self.pontos[nome]["malha"], float)
            topo_c = mm[10, 1] - CABELO_FOTO * float(np.hypot(*(mm[10, :2] - mm[152, :2])))
            if t[1] + s * topo_c < CABECA_FOLGA * ch:
                lim = max(QUEIXO_TELA_MAX * ch, t[1] + s * mm[152, 1])
                t[1] = min(CABECA_FOLGA * ch - s * topo_c, lim - s * mm[152, 1])
        if topo_f is not None:   # foto de perto no dividido (ver acima): a cabeça inteira e o queixo acima da legenda;
            if t[1] + s * topo_f < CABECA_FOLGA * ch:            # se não couberem os dois, sai um pouco do alto do cabelo
                t[1] = CABECA_FOLGA * ch - s * topo_f
            queixo_f = float(self.pontos[nome]["malha"][152][1])
            if t[1] + s * queixo_f > QUEIXO_MAX_DIV * ch:
                t[1] = QUEIXO_MAX_DIV * ch - s * queixo_f
        fe, fd = self.folga_borda(nome)
        t = np.array([np.clip(t[0], cw - s * (pw + fd), s * fe), np.clip(t[1], ch - s * ph, 0)])  # nunca mostra borda
        return np.array([[s, 0, t[0]], [0, s, t[1]]], np.float64)

    def _aproxima_empurrado(self, nome, spec, cw, ch):
        """(Quanto aproximar a foto para a beirada não empurrar o rosto (EMPURRA_MAX), escala no começo da cena):
        medido no começo e valendo para a cena inteira. 1 = nada."""
        chave = (nome, json.dumps(spec, sort_keys=True, default=str), cw, ch)
        cache = self.__dict__.setdefault("_empurra", {})
        if chave not in cache:
            self.matriz(nome, spec, 0.0, cw, ch, k_empurra=1.0)
            s0, af, at, pw, ph = self._ult
            lmin = self.lmin_close() if self.cartao else LARGURA_MINIMA
            s_max = max(s0, cw / lmin)

            fe, fd = self.folga_borda(nome)

            def empurra(s):
                x = at[0] - s * af[0]
                return abs(float(np.clip(x, cw - s * (pw + fd), s * fe)) - x)

            s = s0
            if empurra(s0) > EMPURRA_MAX * cw:
                lo, s = s0, s_max
                if empurra(s_max) <= EMPURRA_MAX * cw:
                    for _ in range(30):
                        mid = (lo + s) / 2
                        lo, s = (mid, s) if empurra(mid) > EMPURRA_MAX * cw else (lo, mid)
            cache[chave] = (s / s0, s)
        return cache[chave]

    def cena_foto(self, c, t, tracos=True):
        p = (t - c["t0"]) / max(c["t1"] - c["t0"], 1e-6)
        if self.canto and "camera" not in c:
            M = self.matriz(c["midia"], self.foto_canto(c, t), 0.0, *self.tela)
        else:
            M = self.camera(c, p)
        q = cv2.warpAffine(self.foto(c["midia"]), M, self.tela, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        if not tracos:
            return q
        if self.par:   # contorno vermelho, linhas brancas e lábio pintado (par.py)
            for tr in self.tracos:
                if c["idx"] in tr["cenas"] and tr["t0"] <= t < tr["fim"]:
                    u = 1.0 if tr["dur"] <= 0 else TR.curva(tr["curva"], (t - tr["t0"]) / tr["dur"])
                    q = PA.desenhar(q, tr, u, M)
            return q
        mask = np.zeros(q.shape[:2], np.uint8)
        alfa = 1.0
        if self.somem and t >= self.somem[0]:
            alfa = 1.0 - (t - self.somem[0]) / max(self.somem[1], 1e-6)
        for tr in self.tracos:
            if c["idx"] in tr["cenas"] and t >= tr["t0"]:
                u = 1.0 if tr["dur"] <= 0 else TR.curva(tr["curva"], (t - tr["t0"]) / tr["dur"])  # seta: surge inteira
                fora = {k for k, tf in tr["fora"].items() if t >= tf}
                TR.desenhar(mask, tr["caminhos"], u, M, tr["tres_q"], self.tipo == "lousa", fora, None, None,
                            self.caneta)
        q = TR.compor(q, mask, max(alfa, 0.0), self.caneta["sombra"], self.caneta["cor"], self.caneta["opac"])
        if self.linhas_aqui(c):
            q = SI.linhas_simetria(q, self.pontos[c["midia"]]["malha"], M, t - c["t0"])
        return q

    def cena_video(self, c, t):
        nome = c["midia"]
        if nome not in self.clips:
            self.clips[nome] = Clip(self.trab / self.midias[nome]["clip"])
        i = round((t - c["t0"] + float(c.get("inicio", 0.0))) * FPS)
        f = self.clips[nome].frame(i)
        if self.div:  # o clipe é 9:16; na metade de cima entra a faixa em volta de 42% da altura (onde fica o rosto)
            y0 = int(np.clip(0.42 * H - TOPO_H / 2, 0, H - TOPO_H))
            return f[y0:y0 + TOPO_H].copy()
        if self.cartao and getattr(self, "baixa", None) is not None and c["idx"] == 0:
            return self._baixado(c, f)   # o remapeado já é uma cópia
        return f.copy()

    def painel(self, nome, spec, cw=PAINEL_W, ch=PAINEL_H):
        chave = (nome, str(spec), cw, ch)
        if chave not in self.paineis:
            M = self.matriz(nome, spec, 0.0, cw, ch)
            self.paineis[chave] = cv2.warpAffine(self.foto(nome), M, (cw, ch), flags=cv2.INTER_CUBIC,
                                                  borderMode=cv2.BORDER_REFLECT)
        return self.paineis[chave]

    def metades(self, cp):
        """Comparativo do tipo lousa: antes na metade esquerda, depois na direita, parados, a tela toda (medido no
        modelo: sem faixas, sem deslize, testa-queixo 0,25 da altura em cada metade)."""
        meia, q = W // 2, np.zeros((H, W, 3), np.uint8)
        for k, (nome, chave) in enumerate(((cp["antes"], "camera_antes"), (cp["depois"], "camera_depois"))):
            spec = cp.get(chave) or cp.get("camera")
            if spec is None:
                pts = self.pontos.get(nome) or {}
                if pts.get("tipo") == "malha":
                    spec = {"rosto": ROSTO_METADE, "queixo": QUEIXO_LOUSA}
                else:  # perfil: o nariz perto da borda para onde olha, o terço de baixo do rosto ~185 px
                    spec = {"D": 185, "nariz": [0.72 if pts.get("olhando") == "direita" else 0.28, 0.45]}
            q[:, k * meia:(k + 1) * meia] = self.painel(nome, spec, meia, H)
        return q

    def cena_comparativo(self, c, t):
        cp = c["comparativo"]
        if self.div:
            sys.exit("O tipo dividido não tem comparativo lado a lado: use cenas de foto na metade de cima.")
        if cp.get("modo") == "metades":
            return self.metades(cp)
        dir_ = lambda nome: (self.pontos.get(nome) or {}).get("olhando") == "direita"  # noqa: E731
        sa = cp.get("camera_antes", cp.get("camera", CAMERA_ANTES_DIR if dir_(cp["antes"]) else CAMERA_ANTES))
        sd = cp.get("camera_depois", cp.get("camera", CAMERA_DEPOIS_DIR if dir_(cp["depois"]) else CAMERA_DEPOIS))
        tira = np.hstack([self.painel(cp["antes"], sa), self.painel(cp["depois"], sd)])
        junta = max(JUNTA_INI - DESLIZE_PX_S * max(t - c["t0"], 0.0), JUNTA_FIM)
        x0 = PAINEL_W - junta
        janela = cv2.warpAffine(tira, np.array([[1, 0, -x0], [0, 1, 0]], np.float64), (W, PAINEL_H), flags=cv2.INTER_LINEAR)
        q = np.zeros((H, W, 3), np.uint8)
        q[BARRA:BARRA + PAINEL_H] = janela
        if self.logo:
            im, a = self.logo["im"], self.logo["alfa"]
            x, y = int(junta - im.shape[1] / 2), int(self.logo["y"] * H - im.shape[0] / 2)
            xa, ya = max(x, 0), max(y, 0)
            xb, yb = min(x + im.shape[1], W), min(y + im.shape[0], H)
            if xb > xa and yb > ya:
                rec = im[ya - y:yb - y, xa - x:xb - x]
                al = (rec[..., 3:4].astype(np.float32) / 255.0) * a
                q[ya:yb, xa:xb] = np.clip(q[ya:yb, xa:xb] * (1 - al) + rec[..., :3] * al, 0, 255).astype(np.uint8)
        return q

    def cena_frame(self, c, t):
        if c["tipo"] == "fala":
            q = self.cena_fala(c, t)
        elif c["tipo"] == "foto":
            q = self.cena_foto(c, t)
        elif c["tipo"] == "video":
            q = self.cena_video(c, t)
        elif c["tipo"] == "dividida":
            q = self.cena_dividida(c, t)
        else:
            q = self.cena_comparativo(c, t)
        if self.cartao and c.get("cartao"):
            q = self.gancho(c, t, q)
        elif self.par and self.segue(c):
            q = self.gancho_segue(c, t, q)
        return q

    def cena_em(self, t):
        i = bisect.bisect_right([c["t0"] for c in self.cenas], t + 1e-6) - 1
        return self.cenas[max(i, 0)]

    def quadro(self, t):
        c = self.cena_em(t)
        q = self.cena_frame(c, t)
        if c.get("entra") == "empurra" and c["idx"] > 0 and t < c["t0"] + PA.EMPURRA_DUR:   # tipo par: a virada
            q = PA.empurrar(self.cena_frame(self.cenas[c["idx"] - 1], t), q, PA.empurra(t - c["t0"]))
        if c.get("entra") == "clarao" and c["idx"] > 0:
            q = CT.clarao(q, t - c["t0"])
        if c.get("entra") == "derrete" and c["idx"] > 0 and t < c["t0"] + CT.DERRETE_DUR:
            if self.derrete is None:
                self.derrete = CT.Derrete()
            q = self.derrete(self.cena_frame(self.cenas[c["idx"] - 1], t), q, (t - c["t0"]) / CT.DERRETE_DUR)
        d = float(c.get("fusao_dur", FUSAO_DIV if self.div else CA.FUSAO_DUR if self.canto else FUSAO_DUR))
        if c.get("entra") == "funde":   # tipo simetria: um quadro só de mistura, com os rostos alinhados
            d = float(c.get("fusao_dur", CT.FUSAO_SIM))
        if c.get("entra") in ("fusao", "funde") and c["idx"] > 0 and t < c["t0"] + d:
            a = (t - c["t0"]) / d
            ant = self.cena_frame(self.cenas[c["idx"] - 1], t)
            if self.div:  # o antes cresce um pouco enquanto some; a mistura segue a curva medida no modelo
                ant = crescer(ant, 1.0 + FUSAO_CRESCE * suave(a))
                n = len(CURVA_FUSAO_DIV) - 1
                a = float(np.interp(a * n, np.arange(n + 1), CURVA_FUSAO_DIV))
            elif self.canto:
                n = len(CA.CURVA_FUSAO) - 1
                a = float(np.interp(a * n, np.arange(n + 1), CA.CURVA_FUSAO))
            q = cv2.addWeighted(ant, 1 - a, q, a, 0)
        prox = self.cenas[c["idx"] + 1] if c["idx"] + 1 < len(self.cenas) else None
        if prox and prox.get("entra") == "zoom" and t >= prox["t0"] - ZOOM_SAI:  # a cena que sai mergulha
            a = (t - (prox["t0"] - ZOOM_SAI)) / ZOOM_SAI
            q = zoom_borrado(q, 1.0 + 0.6 * a ** 3, a)
        if c.get("entra") == "zoom" and c["idx"] > 0 and t < c["t0"] + ZOOM_ENTRA:  # a nova chega de longe
            a = (t - c["t0"]) / ZOOM_ENTRA
            q = zoom_borrado(q, 0.77 + 0.23 * (1 - (1 - a) ** 2), 1 - a)
        pd = PRETO_DIV if self.div else PRETO_DUR
        if prox and prox.get("entra") == "preto" and t >= prox["t0"] - pd:
            q = (q * (1 - (t - (prox["t0"] - pd)) / pd)).astype(np.uint8)
        if c.get("entra") == "preto" and c["idx"] > 0 and t < c["t0"] + pd:
            q = (q * ((t - c["t0"]) / pd)).astype(np.uint8)
        if self.div:  # só a metade de cima passa pelas transições; embaixo quem fala segue sem parar
            q = np.vstack([q, self.fala_quadro(t)])
        if self.canto:
            q = self.prof_sobre(q, t)
        if self.msg and self.msg["t0"] <= t < self.msg["t1"]:
            q = self.mensagem(c, t, q)
        return self.legenda(q, t)

    # ---------- tipo cartao: planos de quem fala, cartão do gancho, título ----------
    def _cartao(self, mapa):
        """Legenda, título e o que o gancho precisa. O gancho é a primeira cena; com "cartao", os blocos de legenda até
        a palavra de "zoom" vão dentro do cartão e os seguintes (até o fim da cena) chegam espalhados no meio da tela."""
        g = self.cenas[0]
        fim = self.cenas[1]["t0"] if len(self.cenas) > 1 else self.dur
        gancho_ate = next((k for k, w in enumerate(self.pal) if w["s"] >= fim - 0.05), len(self.pal))
        cartao_ate = None
        if g.get("cartao"):
            for nome in (g["cartao"] if isinstance(g["cartao"], list) else [g["cartao"]]):
                if nome not in self.midias:
                    sys.exit("Mídia do cartão que não está na pasta: %s" % nome)
            if isinstance(g["cartao"], list) and (not self.par or len(g["cartao"]) != 2):
                sys.exit("Cartão com duas fotos (o antes e o depois lado a lado) só no tipo par.")
            cartao_ate = int(g["zoom"]) if g.get("zoom") is not None else gancho_ate
        self.cartao_fotos, self.recortes, self.rc_estado = {}, {}, {}
        lugar = g.get("lugar") or ("par" if self.par else "centro_sim" if self.sim else "centro")
        self.cartao_vis = CT.Cartao(lugar)
        self.baixas = {}
        if g.get("cartao") and lugar in ("centro", "centro_sim", "par"):
            self._baixar_gancho(g)
            if lugar == "par" and getattr(self, "topo_gancho", None) is not None:
                self.cartao_vis = CT.Cartao("par", self._geo_par())
            if not g.get("lugar") and not self.par:
                cob, cx = self._cobre_caso(g)
                if cob > CT.COBRE_MAX:
                    # 14/12 noite (dono): "não dá para ver muito bem a pessoa lá atrás": o lado em que ela cobre menos o
                    # rosto do caso (medido nos dois); empate: o lado oposto ao meio dela
                    lados = sorted(["lado_dir", "lado_esq"], key=lambda lg: (
                        round(self._cobre_caso(g, CT.Cartao(lg))[0], 2), (lg == "lado_esq") == (cx <= W / 2)))
                    lado = lados[0]
                    print("Gancho: no cartão do meio quem fala cobre %d%% do rosto do caso; o cartão vai para o lado, maior"
                          % round(100 * cob), flush=True)
                    self.cartao_vis = CT.Cartao(lado)
        for c in self.cenas[1:]:   # v11 (dono): o caso ao lado dela, e o par que continua depois do corte, à mostra
            if c.get("caso") and c["tipo"] == "fala":
                self._mostrar_caso(c)
            elif self.segue(c):
                self._baixar_gancho(c)
        tit = mapa.get("titulo")
        self.titulo = CT.Titulo(tit, self.pal, self.sim or self.par) if tit else None
        extra = dict(txt_px=PA.TXT_PAR_PX, txt_max_pal=PA.TXT_PAR_MAX_PAL, txt_y=PA.TXT_PAR_Y) if self.par else {}
        self.legct = CT.Legenda(self.pal, self.corrige, mapa.get("italico", []), cartao_ate, gancho_ate,
                                self.titulo.t1 if self.titulo else None, self.titulo.t_fim if self.titulo else None,
                                self.cartao_vis.cw - 2 * CT.TXT_CARTAO_X * W, self.sim or self.par,
                                mapa.get("destaques", []), **extra)
        if (self.sim or self.par) and self.titulo:   # 2ª linha vem da direita; se a fala continua, o título abre espaço e a legenda segue
            self.titulo.l2_direita = True
            seg = [b["s"] for b in self.legct.blocos if b["s"] >= self.titulo.t_fim - 0.02 and b["fim"] > b["s"]]
            if seg:
                self.titulo.sobe_t = seg[0] - CT.TIT_SOBE_DUR

    def _mensagem(self, cfg):
        """Print da mensagem da paciente (tipo simetria): entra no alto junto com a aproximação rápida em quem fala;
        a legenda some enquanto ele está na tela."""
        arq = self.pasta / cfg["arquivo"]
        if not arq.exists():
            arq = self.pasta / "midia" / cfg["arquivo"]
        im = ler_imagem(arq)
        t0 = self._t(cfg)
        t1 = self._t({"em": cfg["ate"]}) if cfg.get("ate") is not None else self.cena_em(t0)["t1"]
        self.msg = {"t0": t0, "t1": t1, "print": CT.Print(im)}
        self.legct.cala.append((t0, t1))

    def mensagem(self, c, t, q):
        dt = t - self.msg["t0"]
        cx, cy = W / 2, 0.30 * H
        if c["tipo"] == "fala" and self.fala and self.fala.get("rosto"):
            f = self.fala_clip.frame(self.fala_n(t))
            M = self.m_fala(c, t, f.shape)
            cx, cy = M @ np.array([self.fala["nariz_x"], self.fala["queixo_y"], 1.0])
            cy -= 0.08 * H
        q = CT.aproximar(q, CT.soco(dt), cx, cy)
        return self.msg["print"].colar(q, dt)

    def _mostrar_caso(self, c):
        """v11 (dono): "a parte que precisava mostrar era justamente a parte que estava tampada". Quem gravou de perto
        cobre o caso ao lado dela: aí ela fica no plano aberto e desce, como no começo, e o cartão aparece inteiro
        acima dela. Quem cobre pouco fica como sempre (plano fechado, do outro lado)."""
        self._medir_cabeca(c)
        cv = self._cv(c)
        cob, _ = self._cobre_caso(c, cv)
        if cob <= CT.COBRE_MAX:
            return
        c["desce"], c["ancora_x"] = True, None
        self._baixar_gancho(c)
        print("Caso em %.1f s: quem fala cobria %d%% do rosto do caso; desce e fica com %d%%"
              % (c["t0"], round(100 * cob), round(100 * self._cobre_caso(c, cv)[0])), flush=True)

    def _medir_cabeca(self, g):
        """Onde está quem aparece na cena g, em 3 momentos: guarda as máscaras dela e devolve o alto da cabeça (px)."""
        topo, mks = H, []
        for u in (0.15, 0.5, 0.85):
            t = g["t0"] + (g["t1"] - g["t0"]) * u
            if g["tipo"] == "fala":
                f = self.fala_clip.frame(self.fala_n(t))
                M = self.plano_matriz(self.plano(g, t), f.shape, g.get("ancora_x"))
                q = cv2.warpAffine(f, M, (W, H), borderMode=cv2.BORDER_REFLECT)
                rc = self._recortador("fala", self.trab / self.fala.get("clip", "fala.mp4"))
            else:
                q = self.cena_video(g, t)
                rc = self._recortador(g["midia"], self.trab / self.midias[g["midia"]]["clip"])
            mk = rc._mascara(q) > 0.5
            mks.append(mk)
            ys = np.nonzero(mk.any(axis=1))[0]
            if len(ys):
                topo = min(topo, int(ys[0]))
        self.__dict__.setdefault("_mascs", {})[g["idx"]] = mks
        return topo

    def _baixar_gancho(self, g):
        """Mede o alto da cabeça de quem aparece na cena g (3 momentos). Se fica acima da do modelo (0,36 da altura), a
        imagem desce até lá: tudo desce junto e só a parede de cima se estica, cada vez menos até a cabeça
        (y_fonte = a*y + b*y² acima de Y1; abaixo, y - d). Guarda (d, alto da cabeça) em self.baixas."""
        if g["tipo"] not in ("fala", "video"):
            return
        topo = self._medir_cabeca(g)
        if g["idx"] == 0:
            self.topo_gancho = topo / H
        d = min((PA.CABECA_PAR if self.par else CT.CABECA_MODELO) * H - topo, CT.BAIXA_MAX * H, (topo - 0.01 * H) / 1.2)
        print("%s: alto da cabeça a %.2f da altura (modelo 0,36)%s" % (
            "Gancho" if g["idx"] == 0 else "Cena em %.1f s" % g["t0"], topo / H, "; desce %.2f" % (d / H) if d > 4 else ""),
              flush=True)
        if d > 4:
            self.baixas[g["idx"]] = (float(d), float(topo))

    def _dy(self, c, t):
        """Quanto a imagem de quem fala está descida no instante t, em px. Entre a cena em que ela desce para mostrar o
        caso e a seguinte não há corte na fala: volta subindo suave, no mesmo tempo da troca de plano."""
        def de(x):
            return self.baixas.get(x["idx"], (0.0, 0.0))[0]
        for a in (c, self.cenas[c["idx"] - 1] if c["idx"] > 0 else None):
            if a is None or a["idx"] + 1 >= len(self.cenas) or a["idx"] == 0 or a["idx"] not in self.baixas:
                continue
            b, x = self.cenas[a["idx"] + 1], a["t1"]
            if b["tipo"] == "fala" and x - TROCA_ANTES <= t <= x + TROCA_DEPOIS:
                s = curva_troca((t - x + TROCA_ANTES) / (TROCA_ANTES + TROCA_DEPOIS))
                return (1 - s) * de(a) + s * de(b)
        return de(c)

    def _cobre_caso(self, g, cv=None):
        """Quanto de quem fala (medido no gancho) cobre o rosto do caso, dos olhos ao queixo, no cartão do meio já
        no lugar final, e onde ela está na largura. Sem os pontos do rosto ou sem a medida: (0, meio)."""
        mks = getattr(self, "_mascs", {}).get(g["idx"])
        pts = self.pontos.get(g["cartao"]) or {}
        if not mks or self.midias[g["cartao"]]["tipo"] == "video" or not self.faixa_rosto(g["cartao"]):
            return 0.0, W / 2
        cv = cv or self.cartao_vis
        sc, tt = self._rosto_no_cartao(g["cartao"], cv)
        if pts.get("tipo") == "malha":
            m = np.array(pts["malha"], float)
            (xa, xb), ya, yb = sorted((m[234, 0], m[454, 0])), min(m[33, 1], m[263, 1]), m[152, 1]
        else:   # de perfil: do nariz à frente da orelha, do alto do nariz ao queixo
            (xa, xb), ya, yb = self.faixa_rosto(g["cartao"]), pts["pontos"]["nasio"][1], pts["pontos"]["mento"][1]
        ox, oy = cv.x * W + tt[0], cv.y * H + tt[1]
        x0, x1 = int(max(ox + sc * xa, cv.x * W)), int(min(ox + sc * xb, cv.x * W + cv.cw))
        y0, y1 = int(oy + sc * ya), int(oy + sc * yb)
        d = int(self.baixas.get(g["idx"], (0, 0))[0])
        cob, cxs = 0.0, []
        for mk in mks:
            r = mk[max(y0 - d, 0):max(y1 - d, 0), max(x0, 0):min(x1, W)]
            if r.size:
                cob = max(cob, float(r.mean()))
            cols = np.nonzero(mk.any(axis=0))[0]
            if len(cols):
                cxs.append(float(cols.mean()))
        return cob, (float(np.mean(cxs)) if cxs else W / 2)

    def _baixado(self, c, t, q):
        d = self._dy(c, t)
        if d < 0.5:
            return q
        k = round(d, 1)
        cache = self.__dict__.setdefault("_mapas_y", {})
        if k not in cache:
            # o alto da cabeça nesta cena (ou na anterior, enquanto a imagem ainda volta dela)
            topo = (self.baixas.get(c["idx"]) or self.baixas[c["idx"] - 1])[1]
            Y1 = topo + d - 0.01 * H
            a, b = 1 - 2 * d / Y1, d / Y1 ** 2
            y = np.arange(H, dtype=np.float32)
            fonte = np.where(y < Y1, a * y + b * y * y, y - d).astype(np.float32)
            cache[k] = (np.repeat(np.arange(W, dtype=np.float32)[None, :], H, axis=0), np.repeat(fonte[:, None], W, axis=1))
        return cv2.remap(q, *cache[k], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    def _desce(self, M, c, t):
        d = self._dy(c, t)
        if not d:
            return M
        M = M.copy()
        M[1, 2] += d
        return M

    @staticmethod
    def e_depois(nome):
        """Foto do depois (pelo nome que a preparação dá: antes_*/depois_*)."""
        n = Path(nome).stem.lower()
        return any(k in n for k in ("depois", "apos", "após", "after", "resultado"))

    def mov_aberto(self, c, t, M):
        """Plano aberto de quem fala anda devagar, como a 2ª câmera do modelo: um aproxima, o seguinte afasta."""
        if not self.cartao or c["idx"] == 0:
            return M
        abertos = [x for x in self.cenas[1:c["idx"]] if x["tipo"] == "fala" and x.get("fala") == "aberto"]
        dur = max(c["t1"] - c["t0"], 1e-6)
        zmax = min(1.0 + CT.MOV_ABERTO * dur, CT.MOV_MAX)
        u = min(max((t - c["t0"]) / dur, 0.0), 1.0)
        z = 1.0 + (zmax - 1.0) * (u if len(abertos) % 2 == 0 else 1.0 - u)
        if self.fala.get("rosto"):
            cx, cy = M @ np.array([self.fala["nariz_x"], self.fala["queixo_y"], 1.0])
            cy -= 0.06 * H
        else:
            cx, cy = W / 2, 0.40 * H
        Z = np.array([[z, 0, (1 - z) * cx], [0, z, (1 - z) * cy], [0, 0, 1.0]])
        return (Z @ np.vstack([M, [0, 0, 1.0]]))[:2]

    def plano(self, c, t):
        """Aberto ou fechado. Cada corte visível da fala dentro da cena troca o plano (como trocar de câmera)."""
        p = c.get("fala")
        if c.get("caso"):   # com o caso ao lado ela fica no mesmo lugar a cena inteira
            return "aberto" if c.get("desce") else "fechado"
        if p not in (("aberto", "fechado", "meio") if self.par else ("aberto", "fechado")):  # sem dizer: alterna, começando aberto
            p = ("aberto", "fechado")[sum(1 for x in self.cenas[:c["idx"]] if x["tipo"] == "fala") % 2]
        trocas = sum(1 for x in self.fala_trocas if c["t0"] + 1e-3 < x <= t + 1e-4)
        if trocas % 2:
            p = "fechado" if p == "aberto" else "aberto"
        return p

    def plano_matriz(self, plano, forma, ancora_x=None):
        fh, fw = forma[:2]
        cobre = max(W / fw, H / fh)
        base = cobre
        if self.fala.get("rosto"):   # 14/12: de longe, o aberto aproxima (deixando espaço para o fechado)
            base = max(cobre, min(FALA_ROSTO_TELA_MIN * H / self.fala["rosto"], FALA_ESCALA_MAX / CT.FECHADO))
        k = CT.FECHADO if plano == "fechado" else PA.MEIO if plano == "meio" else 1.0
        if self.fala.get("rosto"):   # 14/12 noite: quem gravou de perto aproxima menos
            k = menos_de_perto(k, base * self.fala["rosto"] / (FALA_ROSTO_TELA_MIN * H))
        s = min(base * k, max(FALA_ESCALA_MAX, cobre))
        if self.fala.get("rosto"):
            af = np.array([self.fala["nariz_x"], self.fala["queixo_y"]], float)
        else:
            af = np.array([fw / 2, fh * 0.45])
        at = np.array([cobre * af[0] + (W - cobre * fw) / 2, cobre * af[1] + (H - cobre * fh) / 2])
        if plano in ("fechado", "meio"):
            at[0] = (ancora_x or 0.5) * W
        tt = at - s * af
        tt = np.array([np.clip(tt[0], W - s * fw, 0), np.clip(tt[1], H - s * fh, 0)])
        return np.array([[s, 0, tt[0]], [0, s, tt[1]]], np.float64)

    def _m_alvo(self, c, t, forma):
        """O plano dela (aberto/fechado/meio) e, no cartão, o andar lento do aberto."""
        plano = self.plano(c, t)
        M = self.plano_matriz(plano, forma, c.get("ancora_x"))
        if plano == "aberto" and not (self.sim or self.par or c.get("caso")):
            M = self.mov_aberto(c, t, M)
        return M

    def _trocas_plano(self):
        if not hasattr(self, "_tp"):
            self._tp = sorted(set(self.fala_trocas) | {c["t0"] for c in self.cenas if c["idx"] > 0 and c["tipo"] == "fala"})
        return self._tp

    def m_plano(self, c, t, forma):
        """14/12 noite (dono): a troca de plano dela (no corte ou na troca de cena, com ela na tela antes e depois)
        anda suave em volta da troca, em vez de pular de um quadro para o outro."""
        for x in self._trocas_plano():
            if x - TROCA_ANTES <= t <= x + TROCA_DEPOIS:
                ca, cb = self.cena_em(x - 1e-3), self.cena_em(x + 1e-3)
                if ca["tipo"] != "fala" or cb["tipo"] != "fala" or ca.get("ancora_x") != cb.get("ancora_x"):
                    break   # ela muda de lado (o caso entra ou sai ao lado dela): corte seco, a mudança esconde
                Ma = self._m_alvo(ca, min(t, x - 1e-3), forma)
                Mb = self._m_alvo(cb, max(t, x + 1e-3), forma)
                s = curva_troca((t - x + TROCA_ANTES) / (TROCA_ANTES + TROCA_DEPOIS))
                return (1 - s) * Ma + s * Mb
        return self._m_alvo(c, t, forma)

    def m_fala(self, c, t, forma):
        """Matriz do plano dela no instante t (plano aberto/fechado e o movimento de câmera)."""
        M = self.m_plano(c, t, forma)   # v11 (dono): a simetria também sem a câmera na mão
        if self.par:   # as aproximações do par (14/12 noite: sem a câmera na mão)
            return (self.zoom_par(c, t, M) @ np.vstack([M, [0, 0, 1.0]]))[:2]
        return M

    def mao(self):
        if not hasattr(self, "_mao"):
            self._mao = MAO.Mao(self.cenas, self.fala_trocas)
        return self._mao

    def mao_cartao(self, c, t, centro):
        """Tipo par: o cartão só acompanha as aproximações. Nos outros (a simetria também, desde a v11), parado."""
        return np.eye(3) if self.par and c["tipo"] == "fala" else None

    def cena_fala(self, c, t):
        f = self.fala_clip.frame(self.fala_n(t))
        M = self.m_fala(c, t, f.shape)
        return self._baixado(c, t, cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT))

    def _cv(self, c):
        """O cartão desta cena: o do gancho ou, no caso ao lado dela, o do lado."""
        lg = c.get("lugar") if c.get("caso") else None
        if not lg or lg == self.cartao_vis.lugar:
            return self.cartao_vis
        if not hasattr(self, "_cvs"):
            self._cvs = {}
        return self._cvs.setdefault(lg, CT.Cartao(lg))

    def _rosto_no_cartao(self, nome, cv):
        """Escala e deslocamento da foto dentro do cartão: de frente, olhos a 41% da altura e dos olhos ao queixo 60%
        (rosto grande como no modelo); de perfil, do alto do nariz ao queixo em 45% da altura; no meio da largura ou,
        no cartão ao lado, mais para fora (CT.ROSTO_X)."""
        cw, ch = cv.cw, cv.ch
        foto = self.foto(nome)
        ph, pw = foto.shape[:2]
        cobre = max(cw / pw, ch / ph)
        rx = CT.ROSTO_X.get(cv.lugar, 0.5)
        pts = self.pontos.get(nome) or {}
        if self.sim:
            return self._rosto_no_cartao_sim(nome, cw, ch, pw, ph, cobre, pts)
        fe, fd = self.folga_borda(nome)
        if pts.get("tipo") == "malha":
            m = np.array(pts["malha"], float)
            olhos = (m[33] + m[263]) / 2
            a, b = self.faixa_rosto(nome)
            # o rosto inteiro dentro do cartão, do queixo à testa e de um lado ao outro, e no meio dele (v11)
            sc = max(min(OLHO_QUEIXO_CARTAO * ch / max(m[152, 1] - olhos[1], 1.0), CT.CARTAO_AMPLIA,
                         (1 - 2 * ROSTO_MARGEM) * cw / max(b - a, 1.0)), cobre)
            sc, tx = self.centra_rosto(nome, sc, cw, rx, sc)
            tx = min(max(tx, ROSTO_MARGEM * cw - sc * a), (1 - ROSTO_MARGEM) * cw - sc * b)
            tt = np.array([tx, CT.CARTAO_OLHOS * ch - sc * olhos[1]])
        elif pts.get("pontos"):
            pp = pts["pontos"]
            a0, b0 = np.array(pp["nasio"], float), np.array(pp["mento"], float)
            nme = max(float(np.hypot(*(b0 - a0))), 1.0)
            a, b = self.faixa_rosto(nome)
            larg = (1 - 2 * ROSTO_MARGEM) * cw / (b - a)
            sc = max(min(0.45 * ch / nme, CT.CARTAO_AMPLIA, larg), cobre)
            # perto da beirada da foto, aproxima (até o rosto ocupar PERFIL_CARTAO_MAX da altura) em vez de empurrá-lo
            sc, tx = self.centra_rosto(nome, sc, cw, 0.5, min(PERFIL_CARTAO_MAX * ch / nme, CT.CARTAO_AMPLIA, larg))
            tt = np.array([tx, 0.55 * ch - sc * (a0[1] + b0[1]) / 2])
        else:
            sc = cobre
            tt = np.array([cw / 2, ch * 0.4]) - sc * np.array([pw / 2, ph * 0.4])
        tt = np.array([np.clip(tt[0], cw - sc * (pw + fd), sc * fe), np.clip(tt[1], ch - sc * ph, 0)])
        return sc, tt

    def _rosto_no_cartao_sim(self, nome, cw, ch, pw, ph, cobre, pts, prm=None):
        """Tipo simetria: a cabeça inteira cabe no cartão, com folga (dono, 12/12: a foto do começo aparecia cortada,
        testa e orelhas fora), e o rosto fica NO MEIO da largura (dono, 12/12: "o formato ficou bom, mas dentro dele
        estava descentralizado"). De frente: testa-queixo em ROSTO_CARTAO_SIM da altura, a largura do rosto até
        ROSTO_LARG_SIM, a testa a TESTA_CARTAO_SIM do alto, o meio do rosto no meio. De perfil: násio-mento em
        PERFIL_CARTAO_SIM da altura e, no meio, o ponto entre a ponta do nariz e a orelha (a orelha fica
        ORELHA_PERFIL_SIM x násio-mento atrás do nariz). O rosto nunca encosta na borda (MARGEM_SIM).
        prm (tipo par): as mesmas medidas para cada metade do par ("rosto", "larg", "testa", "perfil", "margem")."""
        rosto, larg, testa = ((prm["rosto"], prm["larg"], prm["testa"]) if prm else
                              (CT.ROSTO_CARTAO_SIM, CT.ROSTO_LARG_SIM, CT.TESTA_CARTAO_SIM))
        perf, margem = (prm["perfil"], prm["margem"]) if prm else (CT.PERFIL_CARTAO_SIM, CT.MARGEM_SIM)
        if pts.get("tipo") == "malha":
            m = np.array(pts["malha"], float)
            F = float(np.hypot(*(m[10] - m[152])))
            a, b = self.faixa_rosto(nome)   # v11: o meio do rosto que se vê (no 3/4, a malha passa dos pontos das orelhas)
            L = b - a
            sc = max(min(rosto * ch / max(F, 1.0), larg * cw / max(L, 1.0), CT.CARTAO_AMPLIA), cobre)
            meio = (a + b) / 2
            x = min(max(0.5 * cw, margem * cw + sc * L / 2), (1 - margem) * cw - sc * L / 2)
            tt = np.array([x - sc * meio, testa * ch - sc * m[10, 1]])
        elif pts.get("pontos"):
            pp = pts["pontos"]
            a0, b0 = np.array(pp["nasio"], float), np.array(pp["mento"], float)
            nariz = np.array(pp.get("ponta_nariz", a0), float)
            sc = max(min(perf * ch / max(float(np.hypot(*(b0 - a0))), 1.0), CT.CARTAO_AMPLIA), cobre)
            esq = pts.get("olhando", "esquerda") == "esquerda"
            nme = float(np.hypot(*(b0 - a0)))
            centro = nariz[0] + (0.5 if esq else -0.5) * CT.ORELHA_PERFIL_SIM * nme   # entre o nariz e a orelha
            fe, fd = self.folga_borda(nome)
            s0 = sc   # v11: nariz perto da beirada da foto: aproxima um pouco em vez de encostar o rosto na borda do cartão
            while True:
                quer = 0.5 * cw - sc * centro
                quer = max(quer, margem * cw - sc * nariz[0]) if esq else min(quer, (1 - margem) * cw - sc * nariz[0])
                tx = float(np.clip(quer, cw - sc * (pw + fd), sc * fe))
                if abs(tx - quer) <= CENTRO_TOLERA * cw or sc >= CENTRA_AMPLIA * s0:
                    break
                sc *= 1.01
            return sc, np.array([tx, float(np.clip(0.54 * ch - sc * (a0[1] + b0[1]) / 2, ch - sc * ph, 0))])
        else:
            sc = cobre
            tt = np.array([cw / 2, ch * 0.4]) - sc * np.array([pw / 2, ph * 0.4])
        tt = np.array([np.clip(tt[0], cw - sc * pw, 0), np.clip(tt[1], ch - sc * ph, 0)])
        return sc, tt

    def cartao_img(self, c, t):
        """O que vai dentro do cartão: a foto enquadrada pelo rosto (guardada) ou o clipe, cobrindo o cartão."""
        cv = self._cv(c)
        nome, cw, ch = c["cartao"], cv.cw, cv.ch
        if isinstance(nome, list):   # tipo par: o antes e o depois lado a lado
            return self.par_img(nome, cw, ch, PA.METADE_CARTAO).copy()
        if self.midias[nome]["tipo"] == "video":
            if nome not in self.clips:
                self.clips[nome] = Clip(self.trab / self.midias[nome]["clip"])
            f = self.clips[nome].frame(round((t - c["t0"]) * FPS))
            sc = max(cw / f.shape[1], ch / f.shape[0])
            M = np.array([[sc, 0, (cw - sc * f.shape[1]) / 2], [0, sc, min(0.0, ch * 0.4 - sc * f.shape[0] * 0.4)]])
            return cv2.warpAffine(f, M, (cw, ch), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        chave = (nome, cv.lugar)
        if chave not in self.cartao_fotos:
            sc, tt = self._rosto_no_cartao(nome, cv)
            M = np.array([[sc, 0, tt[0]], [0, sc, tt[1]]], np.float64)
            self.cartao_fotos[chave] = cv2.warpAffine(self.foto(nome), M, (cw, ch), flags=cv2.INTER_CUBIC,
                                                      borderMode=cv2.BORDER_REFLECT)
        return self.cartao_fotos[chave].copy()

    def _recortador_foto(self):
        if "foto" not in self.recortes:
            self.recortes["foto"] = CA.Recortador()
        return self.recortes["foto"]

    def _recortador(self, chave, clip):
        if chave not in self.recortes:
            pasta = self.trab / "recorte" if chave == "fala" else self.trab / "recorte" / ("clipe_" + Path(chave).stem)
            ficha = {"fala" if chave == "fala" else "clipe": [clip.stat().st_size, int(clip.stat().st_mtime)]}
            self.recortes[chave] = CA.Recortador(pasta, ficha)  # o recorte fica guardado entre as montagens
        return self.recortes[chave]

    def _por_cima(self, chave, clip, q, f, M, n, t, t0, cortes=()):
        """A pessoa do quadro f volta por cima de q (o cartão fica atrás dela)."""
        st = self.rc_estado.setdefault(chave, {"n": -10, "t": -1.0})
        salto = not 0 < n - st["n"] <= 3
        corte = any(st["t"] < x <= t + 1e-4 for x in cortes)
        guardar = not salto or corte or t - t0 < 1.5 / FPS
        st["n"], st["t"] = n, t
        return self._recortador(chave, clip).compor(q, f, M, n, salto or corte, guardar)

    def gancho(self, c, t, q):
        """Cena com cartão: o cartão sobe por trás de quem aparece, que volta recortada por cima; na palavra de "zoom"
        a imagem inteira aproxima rápido (a legenda não: ela entra depois, por cima)."""
        cv = self._cv(c)
        pos = cv.posicao(t, c["t0"], not c.get("caso"))
        zg = self._zoom_gancho(c, t)
        if (pos is not None and c.get("desce") and t > c["t1"] - TROCA_ANTES and c["idx"] + 1 < len(self.cenas)
                and self.cenas[c["idx"] + 1]["tipo"] == "fala"):   # ela já volta a subir: o cartão apaga
            pos = (pos[0], pos[1], pos[2] * max((c["t1"] - t) / TROCA_ANTES, 0.0))
        if pos is not None:
            base = q
            img = self.legct.no_cartao(self.cartao_img(c, t), t)
            mao = self.mao_cartao(c, t, (pos[0] + cv.cw / 2, pos[1] + cv.ch / 2))
            if self.par:   # entra como vidro fosco e aproxima junto com a câmera no fim do começo
                img = PA.fosco(img, t - c["t0"] - CT.CARTAO_ENTRA)
                if mao is not None:
                    L = np.array([[1.0, 0, pos[0]], [0, 1.0, pos[1]], [0, 0, 1.0]])
                    A = self.zoom_cartao_par(c, t) @ mao @ L
                    mao = self._dentro_da_tela(A, cv.cw, cv.ch) @ np.linalg.inv(L)
            elif zg is not None:   # v11: a imagem aproxima e o cartão cresce junto, mas continua inteiro na tela
                L = np.array([[1.0, 0, pos[0]], [0, 1.0, pos[1]], [0, 0, 1.0]])
                Z = np.array([[zg[0], 0, (1 - zg[0]) * zg[1]], [0, zg[0], (1 - zg[0]) * zg[2]], [0, 0, 1.0]])
                A = Z @ (np.eye(3) if mao is None else mao) @ L
                mao = np.linalg.inv(Z) @ self._cresce_na_tela(A, cv.cw, cv.ch) @ np.linalg.inv(L)
            q = cv.colar(q, img, *pos, mao=mao)
            if c["tipo"] == "foto":  # sem vídeo de ninguém: a própria paciente da foto fica na frente do cartão
                m = self._recortador_foto()._mascara(base)[..., None]
                q = np.clip(q.astype(np.float32) * (1 - m) + base.astype(np.float32) * m, 0, 255).astype(np.uint8)
            if c["tipo"] == "fala":
                n = self.fala_n(t)
                f = self.fala_clip.frame(n)
                q = self._por_cima("fala", self.trab / self.fala.get("clip", "fala.mp4"), q, f,
                                   self._desce(self.m_fala(c, t, f.shape), c, t), n, t, c["t0"],
                                   self.fala.get("cortes") or ())
            elif c["tipo"] == "video":
                nome = c["midia"]
                n = round((t - c["t0"] + float(c.get("inicio", 0.0))) * FPS)
                f = self.clips[nome].frame(n)
                q = self._por_cima(nome, self.trab / self.midias[nome]["clip"], q, f,
                                   self._desce(np.array([[1.0, 0, 0], [0, 1.0, 0]]), c, t), n, t, c["t0"])
        if zg is not None:
            q = CT.aproximar(q, *zg)
        return q

    def _zoom_gancho(self, c, t):
        """A aproximação da palavra de "zoom" neste instante: (quanto, centro x, centro y); None antes dela."""
        if c.get("zoom") is None:
            return None
        tz = self.pal[int(c["zoom"])]["s"] - CT.ZOOM_ANTES
        if t < tz:
            return None
        u = min((t - tz) / CT.ZOOM_DUR, 1.0)
        cx = self.fala["nariz_x"] if c["tipo"] == "fala" and self.fala.get("rosto") else W / 2
        if self.cartao_vis.lugar in CT.ZOOM_X:   # cartão ao lado: entre ela e o caso, os dois ficam na tela
            cx = CT.ZOOM_X[self.cartao_vis.lugar] * W
        # 14/12 noite (dono): "precisa ter uma suavidade maior": acelera e freia (era o 1º quadro já com ~25% do
        # caminho) e quem gravou de perto aproxima menos
        return (CT.ZOOM_GANCHO ** self._fator_perto()) ** curva_troca(u), cx, CT.ZOOM_CY * H

    # ---------- tipo par: o par, a câmera que aproxima, o cartão que segue, a tela dividida ----------
    def _tracos_par(self, mapa):
        """Desenhos do tipo par, cada um preso à palavra da área, na foto da cena (par.construir). Ficam até a foto
        sair (o lábio pintado sai sozinho antes, como no modelo)."""
        out = []
        for tr in mapa.get("tracos", []):
            if self.linha_sem_fala(tr):
                continue
            t0 = self._t(tr)
            cena = next((c for c in self.cenas if c["t0"] - 0.01 <= t0 < c["t1"] and c["tipo"] == "foto"), None)
            if cena is None:
                sys.exit("O traço %s em %.2fs não cai numa cena de foto." % (tr["area"], t0))
            foto = tr.get("foto", cena["midia"])
            cenas = {cena["idx"]}
            for c2 in self.cenas[cena["idx"] + 1:]:
                if c2["tipo"] == "foto" and c2["midia"] == foto and c2.get("entra") != "empurra":
                    cenas.add(c2["idx"])
                else:
                    break
            if foto not in self.pontos:
                sys.exit("A foto %s não tem pontos do rosto (rode a etapa preparar; veja _cn/pontos_*.png)." % foto)
            caminhos, jeito, dur, fica = PA.construir(tr["area"], self.pontos[foto], self.ajustes.get(foto))
            dur_padrao = dur
            dur = float(tr.get("dur", dur))
            fica = tr.get("fica", fica)
            out.append({"origem": tr, "t0": t0, "dur_padrao": dur_padrao, "dur": dur, "curva": tr.get("curva", "linear" if jeito == "vermelho" else "suave"),
                        "cenas": cenas, "foto": foto, "caminhos": caminhos, "jeito": jeito, "area": tr["area"],
                        "fim": t0 + dur + float(fica) if fica is not None else 1e9, "fora": {}})
        return out

    def _geo_par(self):
        """Onde fica o cartão do par: do tamanho do modelo, com a linha do texto logo acima da cabeça de quem fala
        (medida no começo, já descida). Se não couber até o alto da tela, encolhe na altura."""
        x, y, w, h = PA.CARTAO_PAR
        cabeca = self.topo_gancho + self.baixas.get(0, (0.0, 0.0))[0] / H
        y_txt = cabeca - PA.TEXTO_FOLGA
        topo = y_txt - PA.TXT_PAR_Y * h
        if topo < PA.CARTAO_TOPO_MIN:
            h = max((y_txt - PA.CARTAO_TOPO_MIN) / PA.TXT_PAR_Y, PA.CARTAO_ALTO_MIN)
            topo = max(y_txt - PA.TXT_PAR_Y * h, 0.01)
        print("Cartão do par: topo %.3f, altura %.3f (cabeça a %.3f)" % (topo, h, cabeca), flush=True)
        return x, topo, w, h

    def par_img(self, nomes, cw, ch, prm):
        """O antes à esquerda e o depois à direita, cada um com o rosto no meio da sua metade (guardado)."""
        chave = ("par", tuple(nomes), cw, ch, id(prm))
        if chave not in self.paineis:
            partes = []
            for nome, w in zip(nomes, (cw // 2, cw - cw // 2)):
                foto = self.foto(nome)
                ph, pw = foto.shape[:2]
                sc, tt = self._rosto_no_cartao_sim(nome, w, ch, pw, ph, max(w / pw, ch / ph),
                                                   self.pontos.get(nome) or {}, prm)
                M = np.array([[sc, 0, tt[0]], [0, sc, tt[1]]], np.float64)
                partes.append(cv2.warpAffine(foto, M, (w, ch), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT))
            self.paineis[chave] = np.hstack(partes)
        return self.paineis[chave]

    def fala_forma(self):
        if not hasattr(self, "_fala_forma"):
            self._fala_forma = self.fala_clip.frame(0).shape
        return self._fala_forma

    def segue(self, c):
        """A cena logo depois do começo com cartão, com ela falando: o cartão continua nela."""
        g = self.cenas[0]
        return (self.par and c["idx"] == 1 and c["tipo"] == "fala" and bool(g.get("cartao")) and g["tipo"] == "fala"
                and self.fala is not None)

    def zoom_par(self, c, t, M):
        """Aproximação da câmera nela no instante t (3x3, em volta do rosto). Vale só dentro do plano em que começou
        (cada corte é outra câmera): o fim do começo, logo depois do corte do começo, "aproxima" (palavra) e "afasta"
        (no começo da cena). Medidas em par.py."""
        if c["tipo"] != "fala":
            return np.eye(3)
        mao = self.mao()
        pl = mao._plano(t)
        z = 1.0
        if c["idx"] == 0 and c.get("cartao") and c["t1"] - t <= PA.GANCHO_FIM_DUR and mao._plano(c["t1"] - 1e-3) == pl:
            z *= PA.zoom_gancho_fim(c["t1"] - t)
        if self.segue(c) and mao._plano(c["t0"] + 1e-3) == pl:
            z *= PA.zoom_segue(t - c["t0"])
        if c.get("afasta") and mao._plano(c["t0"] + 1e-3) == pl:
            z *= PA.zoom_afasta(t - c["t0"])
        if c.get("aproxima") is not None:
            ta = self.pal[int(c["aproxima"])]["s"] - 0.05
            if t >= ta and mao._plano(ta) == pl:
                z *= PA.zoom_aproxima(t - ta, c.get("aproxima_x"), bool(c.get("aproxima_suave")))
        z = z ** (PAR_ALIVIA * self._fator_perto())   # 14/12 noite (dono): "aliviar nesse zoom"
        if abs(z - 1.0) < 1e-6:
            return np.eye(3)
        if self.fala.get("rosto"):
            cx, cy = M @ np.array([self.fala["nariz_x"], self.fala["queixo_y"], 1.0])
            cy -= 0.06 * H
        else:
            cx, cy = W / 2, 0.40 * H
        return np.array([[z, 0, (1 - z) * cx], [0, z, (1 - z) * cy], [0, 0, 1.0]])

    def _fator_perto(self):
        """Quanto de cada aproximação fica para quem gravou de perto (1 = inteira; ver menos_de_perto)."""
        if not self.fala or not self.fala.get("rosto"):
            return 1.0
        fh, fw = self.fala_forma()[:2]
        cobre = max(W / fw, H / fh)
        base = max(cobre, min(FALA_ROSTO_TELA_MIN * H / self.fala["rosto"], FALA_ESCALA_MAX / CT.FECHADO))
        z = menos_de_perto(2.0, base * self.fala["rosto"] / (FALA_ROSTO_TELA_MIN * H))
        return float(np.log(z) / np.log(2.0))

    def zoom_cartao_par(self, c, t):
        """A aproximação de quem fala, para o cartão atrás dela (no começo, com a imagem descida, em volta do rosto
        já descido)."""
        forma = self.fala_forma()
        Mm = self.m_plano(c, t, forma)
        Z = self.zoom_par(c, t, Mm)
        d = self._dy(c, t)
        if d:
            S = np.array([[1.0, 0, 0], [0, 1.0, d], [0, 0, 1.0]])
            Z = S @ Z @ np.linalg.inv(S)
        return Z

    @staticmethod
    def _dentro_da_tela(A, cw, ch):
        """O cartão (A leva px dele para a tela) sempre inteiro na tela, com CARTAO_BORDA_TELA de folga em cima e dos
        lados: diminui se for largo demais e desliza para dentro (v11; dono: saía cortado em cima)."""
        z = min(1.0, (1 - 2 * CARTAO_BORDA_TELA) * W / (A[0, 0] * cw))
        x0, y0, x1 = A[0, 2], A[1, 2], A[0, 2] + A[0, 0] * cw
        x = (x0 + x1) / 2 - z * A[0, 0] * cw / 2
        x = min(max(x, CARTAO_BORDA_TELA * W), (1 - CARTAO_BORDA_TELA) * W - z * A[0, 0] * cw)
        return np.array([[z * A[0, 0], 0, x], [0, z * A[1, 1], max(y0, CARTAO_BORDA_TELA * H)], [0, 0, 1.0]])

    @staticmethod
    def _cresce_na_tela(A, cw, ch):
        """O cartão na aproximação do gancho: inteiro na tela e sem passar, para baixo ou para o lado dela, de onde a
        aproximação já o levaria (senão a cabeça de quem fala cobriria o caso); cresce só o que cabe (v11)."""
        m, w, h = CARTAO_BORDA_TELA, A[0, 0] * cw, A[1, 1] * ch
        x0, y0, x1, y1 = A[0, 2], A[1, 2], A[0, 2] + w, A[1, 2] + h
        z = min(1.0, (y1 - max(y0, m * H)) / h, (min(x1, (1 - m) * W) - max(x0, m * W)) / w)
        x = min(max((x0 + x1 - z * w) / 2, m * W), (1 - m) * W - z * w)
        return np.array([[z * A[0, 0], 0, x], [0, z * A[1, 1], y1 - z * h], [0, 0, 1.0]])

    def _m_suave(self, c, t, forma, centro):
        """O plano dela com a aproximação e só o deslize suave da mão (sem tremer): o que o cartão segue."""
        M0 = self.m_plano(c, t, forma)
        if self.par:   # 14/12 noite: sem a câmera na mão
            M = self.zoom_par(c, t, M0) @ np.vstack([M0, [0, 0, 1.0]])
        else:
            Z = self.zoom_par(c, t, self.mao().aplicar(t, M0, forma))
            M = Z @ np.vstack([self.mao().aplicar_suave(t, M0, forma, centro), [0, 0, 1.0]])
        M[1, 2] += self._dy(c, t)
        return M

    def gancho_segue(self, c, t, q):
        """No corte depois do começo o cartão continua, maior, como se estivesse na sala (segue a cena sem a tremida),
        e apaga (modelo 8, q103–q150). Quem fala continua na frente."""
        dt = t - c["t0"]
        op = 1.0 - min(max((dt - PA.SEGUE_FICA) / PA.SEGUE_APAGA, 0.0), 1.0)
        if op <= 0:
            return q
        g, forma, centro = self.cenas[0], self.fala_forma(), (W / 2, 0.30 * H)
        cv = self._cv(g)
        if not hasattr(self, "_segue"):
            te = c["t0"] - 1e-3
            x, y, _ = cv.posicao(te, g["t0"], True)
            A = (self.zoom_cartao_par(g, te) @ self.mao_cartao(g, te, (x + cv.cw / 2, y + cv.ch / 2))
                 @ np.array([[1.0, 0, x], [0, 1.0, y], [0, 0, 1.0]]))
            yb = (A @ np.array([cv.cw / 2, cv.ch, 1.0]))[1]   # no corte: maior, com a borda de baixo no lugar
            s = PA.SEGUE_SALTO
            A = np.array([[s, 0, (1 - s) * W / 2], [0, s, (1 - s) * yb], [0, 0, 1.0]]) @ A
            self._segue = (np.linalg.inv(self._m_suave(c, c["t0"], forma, centro)) @ A,
                           self.cartao_img(g, te))   # v11: sem a frase (já foi dita, e a cabeça cobria as letras)
        R, img = self._segue
        q = cv.colar(q, img.copy(), 0, 0, op, mao=self._dentro_da_tela(self._m_suave(c, t, forma, centro) @ R, cv.cw, cv.ch))
        n = self.fala_n(t)
        f = self.fala_clip.frame(n)
        return self._por_cima("fala", self.trab / self.fala.get("clip", "fala.mp4"), q, f,
                              self._desce(self.m_fala(c, t, f.shape), c, t), n, t, c["t0"], self.fala.get("cortes") or ())

    def cena_dividida(self, c, t):
        """O par em cima (0 a DIV_TOPO da altura) e ela falando embaixo, parada (modelo 8, q1306–q1423)."""
        th = int(round(PA.DIV_TOPO * H))
        cima = self.par_img(c["dividida"], W, th, PA.METADE_DIV)
        f = self.fala_clip.frame(self.fala_n(t))
        fh, fw = f.shape[:2]
        ch = H - th
        cobre = max(W / fw, ch / fh)
        if self.fala.get("rosto"):
            s = max(PA.ROSTO_BAIXO * ch / self.fala["rosto"], cobre)
            af, at = np.array([self.fala["nariz_x"], self.fala["queixo_y"]]), np.array([W / 2, PA.QUEIXO_BAIXO * ch])
            s, tt = fala_na_janela(self.fala, s, af, at, fw, fh, W, ch, PA.ROSTO_BAIXO * ch)
        else:
            s, af, at = cobre, np.array([fw / 2, fh * 0.45]), np.array([W / 2, ch / 2])
            s, tt = fala_na_janela(self.fala, s, af, at, fw, fh, W, ch)
        baixo = cv2.warpAffine(f, np.array([[s, 0, tt[0]], [0, s, tt[1]]]), (W, ch), flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_REFLECT)
        return np.vstack([cima, baixo])

    # ---------- tipo canto: quem fala, recortada, na frente da foto ----------
    def _profissional(self, mapa):
        """Quando ela fica grande, vai para o canto e sai. "sai" cai no meio da pausa antes da palavra (0,23 s depois
        do fim da anterior); as outras trocas, logo no começo da palavra. Se houver corte da fala a menos de 0,15 s, a
        troca vai para o corte (a imagem dela muda de tomada no mesmo quadro)."""
        itens = mapa.get("profissional") or [{"t": 0, "modo": "grande"}]
        cortes = [float(x) for x in (self.fala.get("cortes") or [])]
        ev = []
        for it in itens:
            modo = it["modo"]
            if modo not in CA.PROF and modo != "sai":
                sys.exit("No tipo canto a profissional fica \"grande\", \"canto\" ou \"sai\" (pedido: %s)." % modo)
            if "t" in it:
                ev.append((float(it["t"]), modo))
                continue
            k = int(it["em"])
            ini = self.pal[k]["s"]
            if modo == "sai":
                te = min(self.pal[k - 1]["e"] + CA.SAI_DEPOIS, ini - 0.03) if k > 0 else ini
            else:
                te = ini + 0.03
            ev.append((self.gruda_no_corte(te, k), modo))
        self.prof_ev = sorted(ev)
        clip = self.trab / self.fala.get("clip", "fala.mp4")
        chave = {"fala": [clip.stat().st_size, int(clip.stat().st_mtime)]}
        self.recorte = CA.Recortador(self.trab / "recorte", chave)   # o recorte fica guardado entre as montagens
        self.prof_cortes = [float(x) for x in (self.fala.get("cortes") or [])]
        self._prof_n, self._prof_modo, self._prof_t = -10, None, -1.0

    def prof_modo(self, t):
        modo, t0 = "sai", 0.0
        for te, m in self.prof_ev:
            if t + 1e-4 >= te:
                modo, t0 = m, te
        return modo, t0

    def foto_canto(self, c, t):
        """Enquadramento da foto no tipo canto: muda seco quando ela sai e quando as marcas somem (modelo)."""
        pts = self.pontos.get(c["midia"]) or {}
        if pts.get("tipo") != "malha":
            r = self.rosto(c["midia"])
            return {"D": r[2]["D"]} if r else {}
        fus = next((x["idx"] for x in self.cenas if x.get("entra") == "fusao" and x["idx"] > 0), None)
        if fus is not None and c["idx"] >= fus:
            est = "depois"
        elif self.somem and t >= self.somem[0]:
            est = "somem"
        elif self.prof_modo(t)[0] in CA.PROF:
            est = self.prof_modo(t)[0]
        else:
            est = "sem_prof"
        r0, q0, x0 = CA.FOTO[est]
        return {"rosto": r0, "queixo": q0, "x": x0}

    def prof_sobre(self, q, t):
        modo, t0 = self.prof_modo(t)
        if modo not in CA.PROF or not self.fala.get("rosto"):
            return q
        n = self.fala_n(t)
        salto = not 0 < n - self._prof_n <= 3   # com a fala acelerada (1,1x) o quadro da fala às vezes pula um: segue
        corte = any(self._prof_t < c <= t + 1e-4 for c in self.prof_cortes)
        novo = salto or corte or modo != self._prof_modo   # a suavização recomeça (outra tomada ou outro tamanho)
        # um quadro avulso (conferência) não é guardado: na montagem inteira ele vem suavizado pelo anterior
        guardar = not salto or corte or t - t0 < 1.5 / FPS
        self._prof_n, self._prof_modo, self._prof_t = n, modo, t
        alvo = CA.PROF[modo]
        # cada modo começa aberto; 14/12 noite: troca suave, e só as de dentro do modo (a troca que cai junto com a
        # mudança de modo não aproxima: a própria mudança esconde o corte)
        fim = min([te for te, _ in self.prof_ev if te > t0 + 1e-3] or [1e9])
        tr = [x for x in self.fala_trocas if t0 + 1e-3 < x < fim - 1e-3]
        s = alvo["rosto"] * H / self.fala["rosto"] * self.fala_fechado ** fracao_trocas(t, tr)
        s = min(s, FALA_ESCALA_MAX)   # 14/12: gravação de longe aproxima até onde fica nítida
        fh, fw = self.fala_forma()[:2]
        # 14/12 noite (dono): "ali embaixo ficou uma bordinha que não deveria existir. A pessoa deveria estar bem
        # justinha com o tamanho do vídeo": grande, a gravação cobre a tela inteira (o recorte chega a toda beirada
        # que o corpo dela toca); no canto, a beirada de baixo da gravação nunca fica acima do fim da tela.
        if modo == "grande":
            s = max(s, W / fw, H / fh)
        tx, ty = alvo["x"] * W - s * self.fala["nariz_x"], alvo["queixo"] * H - s * self.fala["queixo_y"]
        if modo == "grande":
            tx = min(max(tx, W - s * fw), 0.0)
            ty = min(ty, 0.0)
        ty = max(ty, H - s * fh)
        M = np.array([[s, 0, tx], [0, s, ty]], np.float64)
        return self.recorte.compor(q, self.fala_clip.frame(n), M, n, novo, guardar)

    # ---------- tipo dividido: quem fala, na metade de baixo ----------
    def _fala(self, cfg):
        f = ler_json(self.trab / "fala.json")
        if not f or not (self.trab / f.get("clip", "fala.mp4")).exists():
            sys.exit("No tipo dividido a narração é o VÍDEO de quem fala (narracao.mov ou fala.mov na pasta). "
                     "Rode as etapas preparar e cortar antes de montar.")
        if f.get("rosto") and "testas" not in f:   # cortado antes de 14/12: mede agora
            import rosto as R
            f["testas"] = R.testas(self.trab / f.get("clip", "fala.mp4"))
        self.fala = f
        self.fala_clip = Clip(self.trab / f.get("clip", "fala.mp4"))
        if cfg.get("trocas") is not None:  # palavras em que a aproximação de baixo troca (o ChatGPT escolhe)
            ts = [self.pal[int(i)]["s"] - 0.05 for i in cfg["trocas"]]
        elif f.get("trocas") is not None:  # nos cortes visíveis (entre ideias); o corte escondido não troca
            ts = [x - 1e-4 for x in f["trocas"]]  # mesma folga de fala_n: troca e imagem no mesmo quadro
        elif f.get("cortes"):  # corte antigo, sem separar: troca em todos
            ts = list(f["cortes"])
        else:  # fala sem corte: no começo de frase (pausa antes), ao menos 7 s entre uma e outra
            ts, ult = [], 0.0
            for k in range(1, len(self.pal)):
                ini = self.pal[k]["s"]
                if ini - self.pal[k - 1]["e"] >= FALA_PAUSA and ini - ult >= FALA_TROCA_MIN and ini < self.dur - 3:
                    ts.append(ini - 0.05)
                    ult = ini
        self.fala_trocas = sorted(ts)
        self.fala_topos = self._topos_por_plano() if self.div else None
        self.fala_rosto = float(cfg.get("rosto", FALA_ROSTO))
        self.fala_fechado = float(cfg.get("fechado", FALA_FECHADO))

    def fala_n(self, t):
        """Quadro de fala.mp4 (cortado, velocidade normal) para o instante t do vídeo, já acelerado. Preso ao trecho:
        a imagem muda de trecho no mesmo quadro em que a aproximação troca."""
        v = float(self.fala.get("velocidade", 1.0))
        ini = self.fala.get("inicios_1x")
        if not ini:
            return int(round(t * v * FPS))
        k = max(bisect.bisect_right([x / v for x in ini], t + 1e-4) - 1, 0)
        n = int(round((ini[k] + (t - ini[k] / v) * v) * FPS))
        n0 = int(round(ini[k] * FPS))
        n1 = int(round(ini[k + 1] * FPS)) - 1 if k + 1 < len(ini) else n
        return min(max(n, n0), n1)

    def _topos_por_plano(self):
        """14/12 (dono): "é uma edição". O enquadramento de baixo assiste o vídeo: em cada plano (de uma troca de
        aproximação à outra, onde a mudança não aparece) acha até onde a cabeça sobe e fica. Se ela sobe e fica, o plano
        inteiro desce o bastante para a cabeça caber; o pulo curto (até CABECA_PULO s) e pequeno (até CABECA_TOLERA da
        testa-queixo) passa, para a imagem não ficar mexendo. Dentro do plano nada aproxima nem anda."""
        f = self.fala
        am = np.array(f.get("testas") or [], float).reshape(-1, 2)
        if not f.get("rosto") or len(am) < 2:
            return None
        F = float(f["rosto"])
        bordas = [0.0] + [x for x in self.fala_trocas if 0.0 < x < self.dur] + [self.dur]
        h = max(1, int(round(CABECA_PULO / 0.1 / 2)))
        planos = []
        for a, b in zip(bordas, bordas[1:]):
            ts = np.arange(a, b, 0.1)
            if len(ts) == 0:
                planos.append((a, None))
                continue
            n = np.array([self.fala_n(x) for x in ts], float) / FPS
            r = -(np.interp(n, am[:, 0], am[:, 1]) - CABELO * F)   # quanto mais alto o cabelo, maior
            ero = np.array([r[max(0, i - h): i + h + 1].min() for i in range(len(r))])
            sobe = np.array([ero[max(0, i - h): i + h + 1].max() for i in range(len(r))])   # só o que dura
            planos.append((a, float(-np.maximum(sobe, r - CABECA_TOLERA * F).max())))
        return planos

    def fala_topo(self, t):
        if not self.fala_topos:
            return None
        k = bisect.bisect_right([a for a, _ in self.fala_topos], t) - 1
        return self.fala_topos[max(k, 0)][1]

    def fala_quadro(self, t):
        f = self.fala_clip.frame(self.fala_n(t))
        fh, fw = f.shape[:2]
        ch = H - TOPO_H
        cobre = max(W / fw, ch / fh)
        k = self.fala_fechado   # começa aberto e alterna, como no modelo; 14/12 noite: suave e menor de perto
        if self.fala.get("rosto"):
            s0 = max(self.fala_rosto * ch / self.fala["rosto"], cobre)
            k = menos_de_perto(k, s0 * self.fala["rosto"] / (self.fala_rosto * ch))
        perto = k ** fracao_trocas(t, self.fala_trocas)
        if self.fala.get("rosto"):
            # 14/12: o fechado aproxima a partir do aberto (de perto, o aberto já é o mínimo e o fechado ainda aproxima)
            s = max(self.fala_rosto * ch / self.fala["rosto"], cobre) * perto
            ancora_f = np.array([self.fala["nariz_x"], self.fala["queixo_y"]])
            ancora_t = np.array([W / 2, FALA_QUEIXO * ch])
            s, tt = fala_na_janela(self.fala, s, ancora_f, ancora_t, fw, fh, W, ch, self.fala_rosto * ch * perto,
                                   topo=self.fala_topo(t))
        else:  # sem rosto achado: o meio do vídeo
            s = cobre * perto
            ancora_f, ancora_t = np.array([fw / 2, fh * 0.45]), np.array([W / 2, ch / 2])
            s, tt = fala_na_janela(self.fala, s, ancora_f, ancora_t, fw, fh, W, ch)
        M = np.array([[s, 0, tt[0]], [0, s, tt[1]]], np.float64)
        return cv2.warpAffine(f, M, (W, ch), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    # ---------- conferência ----------
    def momentos(self):
        ts = []
        for c in self.cenas:
            ts.append(c["t0"] + 0.15)
            if c.get("entra") == "fusao":
                ts.append(c["t0"] + FUSAO_DUR / 2)
            if c["tipo"] == "comparativo":
                ts.append(c["t1"] - 0.1)
            if c.get("entra") == "zoom":
                ts += [c["t0"] - 0.07, c["t0"] + 0.03]
            if c.get("entra") == "preto":
                ts.append(c["t0"] - 0.1)
        if self.div:
            ts += [x + 0.1 for x in self.fala_trocas]
        if self.canto:
            ts += [te + 0.1 for te, _ in self.prof_ev] + [s + 0.3 for s in self.leg_t[:3]]
        if self.cartao:
            g = self.cenas[0]
            ts += [0.2, 0.6, 1.3] + [b["s"] + 0.35 for b in self.legct.blocos[:5]]
            if g.get("zoom") is not None:
                tz = self.pal[int(g["zoom"])]["s"]
                ts += [tz - 0.02, tz + 0.15]
            ts += [c["t0"] + CT.DERRETE_DUR * k for c in self.cenas if c.get("entra") == "derrete" for k in (0.35, 0.65)]
            ts += [c["t0"] + k for c in self.cenas if c.get("entra") == "clarao" for k in (0.0, 0.1)]
            ts += [c["t0"] + k for c in self.cenas if c.get("linhas") for k in (0.7, 1.4, 3.0)]
            ts += [c["t0"] + 1.0 / FPS for c in self.cenas if c.get("entra") == "funde"]
            if self.msg:
                ts += [self.msg["t0"] + 0.1, self.msg["t0"] + 0.5]
            if self.titulo and getattr(self.titulo, "sobe_t", None):
                ts += [self.titulo.sobe_t + 0.3]
            if self.titulo:
                ts += [self.titulo.t1 + 0.15, self.titulo.t1 + 0.6] + ([self.titulo.t2 + 0.5] if self.titulo.t2 else [])
        if self.par:
            ts += [c["t0"] + k for c in self.cenas if c.get("entra") == "empurra" for k in (0.35, 0.6, 0.9)]
            ts += [c["t0"] + 0.3 for c in self.cenas if c["tipo"] == "dividida"]
            if len(self.cenas) > 1 and self.segue(self.cenas[1]):
                ts += [self.cenas[1]["t0"] + k for k in (0.05, 0.4, 1.7)]
            ts += [0.15, 0.25, self.cenas[0]["t1"] - 0.3]
        for tr in self.tracos:
            ts.append(tr["t0"] + min(0.10, tr["dur"] / 2))
            ts.append(min(tr["t0"] + tr["dur"] + 0.1, conferencia.limite(self,tr) - 1 / FPS))
            ts += [tf + 0.05 for tf in tr["fora"].values()]
        return sorted({round(min(max(t, 0.0), self.dur - 0.05), 2) for t in ts})


def zoom_borrado(q, escala, forca):
    """Zoom com borrão de movimento, como a virada para o depois no modelo: várias cópias do quadro em escalas um
    pouco diferentes, somadas (centro um pouco acima do meio, onde fica o rosto)."""
    hh, ww = q.shape[:2]
    cx, cy = ww / 2, 0.42 * hh
    n = 1 + int(round(6 * max(forca, 0.0)))
    acc = np.zeros(q.shape, np.float32)
    for k in range(n):
        s = escala * (1 + 0.10 * forca * k / max(n - 1, 1))
        M = np.array([[s, 0, (1 - s) * cx], [0, s, (1 - s) * cy]], np.float64)
        acc += cv2.warpAffine(q, M, (ww, hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return np.clip(acc / n, 0, 255).astype(np.uint8)


def crescer(q, escala):
    """Aproxima o quadro em volta de onde fica o rosto (meio da largura, 42% da altura)."""
    hh, ww = q.shape[:2]
    cx, cy = ww / 2, 0.42 * hh
    M = np.array([[escala, 0, (1 - escala) * cx], [0, escala, (1 - escala) * cy]], np.float64)
    return cv2.warpAffine(q, M, (ww, hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


T0 = time.time()
PARTE = 60   # quadros por parte na montagem em partes (2 s): cada parte pronta fica guardada


def montar_em_partes(m, mapa, trab, total, tempo):
    """Servidor com tempo limitado por comando: grava o vídeo em partes de 2 s guardadas em _cn/partes_*, para depois
    de `tempo` segundos e diz CONTINUA; a próxima chamada retoma da parte que falta. Devolve (pasta, marcas) quando
    todas estão prontas, senão None."""
    n = int(round(total * FPS))
    versao = conferencia.identidade(trab, m.pasta)
    chave = hashlib.sha1(json.dumps([mapa, round(total, 3), versao], sort_keys=True).encode()).hexdigest()[:10]
    pasta = trab / ("partes_" + chave)
    for velha in trab.glob("partes_*"):   # partes de outro mapa ou de outra versão da skill
        if velha != pasta:
            shutil.rmtree(velha, ignore_errors=True)
    pasta.mkdir(exist_ok=True)
    marcas = {int(round(t * FPS)): t for t in m.momentos() if t <= total}
    lotes = list(range(0, n, PARTE))
    fez = False
    for a in lotes:
        arq = pasta / ("p%05d.mp4" % a)
        if arq.exists():
            continue
        if fez and time.time() - T0 > tempo:   # ao menos uma parte por chamada: sempre anda
            prontas = sum(1 for x in lotes if (pasta / ("p%05d.mp4" % x)).exists())
            print("CONTINUA: %d de %d partes do vídeo prontas. Rode o mesmo comando de novo." % (prontas, len(lotes)))
            return None
        tmp = pasta / ("p%05d.tmp.mp4" % a)
        cmd = [ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "%dx%d" % (W, H), "-r", str(FPS),
               "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", str(tmp)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for k in range(a, min(a + PARTE, n)):
            q = m.quadro(k / FPS)
            proc.stdin.write(q.tobytes())
            if k in marcas:
                salvar_imagem(str(pasta / ("c%05d.jpg" % k)), q, [cv2.IMWRITE_JPEG_QUALITY, 90])
        proc.stdin.close()
        if proc.wait() != 0:
            sys.exit("O FFmpeg falhou ao gravar o vídeo.")
        tmp.replace(arq)
        fez = True
        print("  parte %d de %d pronta" % (lotes.index(a) + 1, len(lotes)), flush=True)
    return pasta, marcas


def folha(quadros, destino, colunas=5, larg=216):
    cel = []
    for t, q in quadros:
        im = cv2.resize(q, (larg, int(q.shape[0] * larg / q.shape[1])), interpolation=cv2.INTER_AREA)
        cv2.rectangle(im, (0, 0), (74, 20), (0, 0, 0), -1)
        cv2.putText(im, tc(t), (3, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        cel.append(im)
    while len(cel) % colunas:
        cel.append(np.zeros_like(cel[0]))
    linhas = [np.hstack(cel[i:i + colunas]) for i in range(0, len(cel), colunas)]
    salvar_imagem(str(destino), np.vstack(linhas), [cv2.IMWRITE_JPEG_QUALITY, 88])


def main():
    utf8()
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--ate" in sys.argv:
        ate = float(sys.argv[sys.argv.index("--ate") + 1])
        args = [a for a in args if a != str(sys.argv[sys.argv.index("--ate") + 1])]
    else:
        ate = None
    if not args:
        sys.exit("Uso: render.py <pasta> [--ate N] [--previa]")
    pasta = Path(args[0]).resolve()
    trab = trabalho(pasta)
    mapa = ler_json(trab / "mapa.json")
    if not mapa:
        sys.exit("Falta %s (o mapa que o ChatGPT escreve; formato em references/mapa.md)." % (trab / "mapa.json"))
    try:
        executar_montagem(pasta, trab, mapa, args, ate)
    finally:
        CA.fechar_recortes()


def executar_montagem(pasta, trab, mapa, args, ate):
    m = Montador(pasta, mapa)
    if "--conferir" in sys.argv:
        print(json.dumps(m.conferencia, ensure_ascii=False, indent=2))
        return
    if "--quadros" in sys.argv:  # quadros inteiros, para ver os traços de perto
        lista = sys.argv[sys.argv.index("--quadros") + 1]
        args = [a for a in args if a != lista]
        (trab / "quadros").mkdir(exist_ok=True)
        for t in [float(x) for x in lista.split(",")]:
            salvar_imagem(str(trab / "quadros" / ("q%05.2f.jpg" % t)), m.quadro(t), [cv2.IMWRITE_JPEG_QUALITY, 92])
        print("Quadros em", trab / "quadros")
        return
    if "--previa" in sys.argv:
        ts = [t for t in m.momentos() if ate is None or t <= ate]
        folha([(t, m.quadro(t)) for t in ts], trab / "previa.jpg")
        if ate is None:
            fidelidade.previa(trab, mapa, conferencia.identidade(trab, pasta), salvar=True)
        else:
            (trab / "previa.json").unlink(missing_ok=True)
        print("Prévia pronta: %s (%d quadros)" % (trab / "previa.jpg", len(ts)))
        return
    fidelidade.previa(trab, mapa, conferencia.identidade(trab, pasta))
    total = m.dur if ate is None else min(ate, m.dur)
    n = int(round(total * FPS))
    tempo = float(os.environ.get("CN_TEMPO") or 0)
    partes = None
    if tempo > 0:   # servidor do ChatGPT: em partes que retomam
        partes = montar_em_partes(m, mapa, trab, total, tempo)
        if partes is None:
            return
    saida = proxima_versao(pasta, "caso-narrado", ".mp4")
    if ler_json(trab / "palavras.json", {}).get("cortado"):  # tipos dividido, canto e cartao: a fala já cortada
        narr = trab / "narracao_corte.wav"
    else:  # a narração da pasta (várias gravações: a junta, feita na preparação)
        from preparar import achar_narracao
        narr = achar_narracao(pasta)
    if partes:
        dir_partes, marcas = partes
        lista = dir_partes / "lista.txt"
        lista.write_text("".join("file '%s'\n" % q.name for q in sorted(dir_partes.glob("p*.mp4"))
                                 if not q.name.endswith(".tmp.mp4")), encoding="utf-8")
        r = subprocess.run([ffmpeg(), "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lista), "-i", str(narr),
                            "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-t", "%.3f" % total, "-movflags", "+faststart", str(saida)])
        if r.returncode != 0:
            sys.exit("O FFmpeg falhou ao juntar as partes do vídeo.")
        guardados = [(marcas[k], ler_imagem(dir_partes / ("c%05d.jpg" % k))) for k in sorted(marcas)
                     if (dir_partes / ("c%05d.jpg" % k)).exists()]
        conf = saida.with_name("conferir_" + saida.stem.split("_")[-1] + ".jpg")
        folha(guardados, trab / conf.name)
        shutil.rmtree(dir_partes, ignore_errors=True)
        print("Vídeo: %s (%.1f s)\nConferência: %s" % (saida, total, trab / conf.name))
        return
    cmd = [ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-i", str(narr), "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000",
           "-t", "%.3f" % total, "-movflags", "+faststart", str(saida)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    marcas = {int(round(t * FPS)): t for t in m.momentos() if t <= total}
    guardados = []
    for k in range(n):
        q = m.quadro(k / FPS)
        proc.stdin.write(q.tobytes())
        if k in marcas:
            guardados.append((marcas[k], q.copy()))
        if k % 150 == 0:
            print("  %d/%d quadros" % (k, n), flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        sys.exit("O FFmpeg falhou ao gravar o vídeo.")
    conf = saida.with_name("conferir_" + saida.stem.split("_")[-1] + ".jpg")
    folha(guardados, trab / conf.name)
    print("Vídeo: %s (%.1f s)\nConferência: %s" % (saida, total, trab / conf.name))


if __name__ == "__main__":
    main()
