"""Câmera na mão do tipo simetria (aprovada pelo dono em 12/12/2026, a partir da prévia de 11/12).

Desde a v11 (14/12 noite, "eu tinha pedido para tirar o movimento do simetria") nenhum tipo usa o movimento: daqui só se
aproveita a divisão em planos (`_plano`). O que segue é o histórico.

O modelo 7 não aproxima e afasta: a câmera está na mão. Medido no FUNDO, quadro a quadro (fluxo óptico com a pessoa e a
legenda tapadas): desliza devagar (até ~130 px a 1080), gira até ~2 graus, treme 1 a 4 px a 2-3 vezes por segundo e só o
plano em pé tem zoom de verdade. O rosto crescer no gancho e no fim era ELA andando até a câmera.

Cada plano dela (os cortes da gravação dentro da cena também trocam o plano) recebe um trecho desse movimento real
(assets/camera_mao.json, só números). Um zoom fixo por plano, o mínimo, dá a margem para a imagem andar sem mostrar
borda. O cartão ao lado dela segue o fundo bem suave: só o deslize lento, sem a tremida e sem girar (dono, 12/12).
"""
import json
from pathlib import Path

import numpy as np

from comum import H, W

DADOS = Path(__file__).resolve().parent.parent / "assets" / "camera_mao.json"
# que trecho da mão do modelo vai em cada plano, na ordem: (trilha, começa em s, usa a escala do fundo); o último plano
# do vídeo usa sempre o último plano do modelo (ela chega perto e a câmera para)
ESCOLHA = [("gancho", 0.0, True), ("empe", 0.0, False), ("gancho", 0.5, True), ("final", 1.8, True),
           ("monitor", 0.0, True), ("empe", 1.8, False)]
ULTIMO = ("final", 0.0, True)
ZOOM_MAX = 1.45


def matriz_mao(x, y, r, s):
    """Deslize (x, y), giro r (graus) e escala s em volta do meio da tela."""
    c, sn = np.cos(np.radians(r)) * s, np.sin(np.radians(r)) * s
    cx, cy = W / 2, H / 2
    return np.array([[c, -sn, cx - c * cx + sn * cy + x], [sn, c, cy - sn * cx - c * cy + y], [0, 0, 1.0]])


def _cobre(M, fw, fh):
    inv = np.linalg.inv(M)
    for px, py in ((0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1)):
        sx, sy, _ = inv @ np.array([px, py, 1.0])
        if not (0 <= sx <= fw - 1 and 0 <= sy <= fh - 1):
            return False
    return True


class Mao:
    def __init__(self, cenas, fala_trocas):
        d = json.loads(DADOS.read_text(encoding="utf-8"))
        self.fps = float(d["fps"])
        self.trilhas = {k: np.array(v, float) for k, v in d["trilhas"].items()}
        planos = []
        for c in cenas:
            if c["tipo"] != "fala":
                continue
            cortes = [c["t0"]] + [x for x in fala_trocas if c["t0"] + 1e-3 < x < c["t1"] - 1e-3] + [c["t1"]]
            planos += list(zip(cortes, cortes[1:]))
        self.planos = planos
        self.escolha = {round(a, 3): ULTIMO if k == len(planos) - 1 else ESCOLHA[k % len(ESCOLHA)]
                        for k, (a, b) in enumerate(planos)}
        self.zb = {}

    def _plano(self, t):
        for a, b in self.planos:
            if a - 1e-4 <= t < b + 1e-4:
                return a, b
        return self.planos[-1]

    def _trilha(self, nome, ini, escala, u):
        """Deslize, giro e escala do trecho, u segundos depois do corte. Plano mais longo que o trecho medido: o
        movimento volta pelo mesmo caminho (nunca para)."""
        T = self.trilhas[nome]
        n = len(T)

        def em(f):
            f = max(f, 0.0)
            per = 2 * (n - 1)
            f = f % per
            if f > n - 1:
                f = per - f
            i = int(np.floor(f))
            j = min(i + 1, n - 1)
            w = f - i
            return T[i] * (1 - w) + T[j] * w
        a = ini * self.fps
        x, y, r, ls = em(a + u * self.fps) - em(a)
        return x, y, r, (float(np.exp(ls)) if escala else 1.0)

    def so_mao(self, t):
        """Só o movimento da mão no instante t (3x3), sem o zoom da margem: é o que o fundo anda na tela."""
        if not self.planos:
            return np.eye(3)
        a, b = self._plano(t)
        nome, ini, esc = self.escolha[round(a, 3)]
        return matriz_mao(*self._trilha(nome, ini, esc, t - a))

    def cartao(self, t, centro, suave=None):
        """Deslocamento (3x3, só deslize) do cartão no instante t: o que o ponto centro anda com a mão, em média de
        Gauss de 'suave' segundos dentro do plano. Sem a tremida e sem girar: o cartão segue o fundo devagar."""
        from cartao import CARTAO_SUAVE
        if not self.planos:
            return np.eye(3)
        s = CARTAO_SUAVE if suave is None else suave
        a, b = self._plano(t)
        p = np.array([centro[0], centro[1], 1.0])
        us = np.arange(max(a, t - 3 * s), min(b, t + 3 * s) + 1e-9, 1 / 30.0)
        if len(us) == 0:
            us = np.array([t])
        w = np.exp(-0.5 * ((us - t) / s) ** 2)
        d = sum(wi * (self.so_mao(u) @ p - p)[:2] for wi, u in zip(w, us)) / w.sum()
        return np.array([[1.0, 0, d[0]], [0, 1.0, d[1]], [0, 0, 1.0]])

    def aplicar(self, t, M, forma):
        """O plano M (2x3, gravação -> tela) com a mão e o zoom fixo do plano."""
        if not self.planos:
            return M
        a, b = self._plano(t)
        nome, ini, esc = self.escolha[round(a, 3)]
        Mf = np.vstack([M, [0, 0, 1.0]])
        fh, fw = forma[:2]
        if round(a, 3) not in self.zb:   # zoom fixo do plano: o mínimo para a imagem andar sem borda
            zb = 1.0
            amostras = np.arange(a, b, 0.05)
            while zb < ZOOM_MAX:
                Z = np.array([[zb, 0, (1 - zb) * W / 2], [0, zb, (1 - zb) * H / 2], [0, 0, 1.0]])
                if all(_cobre(matriz_mao(*self._trilha(nome, ini, esc, u - a)) @ Z @ Mf, fw, fh) for u in amostras):
                    break
                zb += 0.005
            self.zb[round(a, 3)] = zb
            print("  câmera na mão %.2f-%.2f s: trecho '%s' (+%.1f s), margem x%.3f" % (a, b, nome, ini, zb), flush=True)
        zb = self.zb[round(a, 3)]
        Z = np.array([[zb, 0, (1 - zb) * W / 2], [0, zb, (1 - zb) * H / 2], [0, 0, 1.0]])
        return (matriz_mao(*self._trilha(nome, ini, esc, t - a)) @ Z @ Mf)[:2]

    def aplicar_suave(self, t, M, forma, centro):
        """Como aplicar, mas só com o deslize suave do cartão (sem a tremida e sem girar): o que segue a cena sem
        tremer (tipo par: o cartão que continua depois do corte do começo)."""
        if not self.planos:
            return M
        self.aplicar(t, M, forma)   # garante a margem do plano
        a, b = self._plano(t)
        zb = self.zb[round(a, 3)]
        Z = np.array([[zb, 0, (1 - zb) * W / 2], [0, zb, (1 - zb) * H / 2], [0, 0, 1.0]])
        return (self.cartao(t, centro) @ Z @ np.vstack([M, [0, 0, 1.0]]))[:2]
