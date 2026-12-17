"""Tipo "dividido" (terceira referência, medida quadro a quadro em 11/12; references/dividido.md).

As marcas vão no antes de PERFIL puro (pontos de perfil.py, pela silhueta), tracejado miúdo e fino, cada uma desenhada
como caneta. Tudo em D = subnasal até o fundo do queixo:
  queixo  da frente do queixo (logo abaixo do lábio de baixo), por fora da pele, contorna o fundo e segue pela borda
          de baixo da mandíbula até 0,8 D atrás do fundo do queixo (1,0 s)
  nariz   do alto do nariz, 0,1 D à frente da pele, desce pelo dorso, contorna a ponta e volta por baixo dela (1,6 s)
  labios  duas linhas: borda de cima do lábio até o canto da boca, e por baixo do lábio inferior (0,9 s)
  maca    seta: começa 0,5 D abaixo do olho, vai para trás quase reta e sobe em curva até a têmpora (0,95 s)
Reaproveita as peças do tipo perfil (tracos.py): silhueta, deslocar, alisar, chaikin, bezier, ponta de seta.
"""
import numpy as np

from tracos import (_v, alisar, bezier, chaikin, deslocar, labios_perfil, ponta_de_seta, pontos_do_rosto, silhueta_x,
                    vetores)

AREAS = ("queixo", "nariz", "labios", "maca")
DURACAO = {"queixo": 1.0, "nariz": 1.6, "labios": 0.9, "maca": 0.95}


def olho(P, D, ajustes, tras, cima):
    """Canto de fora do olho. A silhueta não mostra o olho: vai por proporção (medido no modelo: 0,80 D atrás e 0,31 D
    acima da ponta do nariz). `ajustes` pode trazer "olho": [x, y] em px da foto."""
    if ajustes and "olho" in ajustes:
        return _v(ajustes["olho"])
    if "olho" in P:   # 13/12: o canto do olho da malha do rosto (perfil.refinar), quando a foto tem malha
        return _v(P["olho"])
    return P["ponta_nariz"] + tras * 0.80 * D + cima * 0.31 * D


def nariz(d, P, D, tras, baixo):
    """14/12 (dono, desenho): perto do contorno. Sai da raiz do nariz (altura da sobrancelha) quase encostada na pele,
    desce pelo dorso se afastando aos poucos (0,075 D na ponta), contorna a ponta e volta por baixo do nariz, terminando
    deitada na metade do caminho entre a ponta e o subnasal (antes ficava solta no ar e parava depois da ponta)."""
    c = np.array(d["contorno"], float)
    c = c[np.argsort(c[:, 1])]
    frente = -tras
    sub, ponta = P["subnasal"], P["ponta_nariz"]
    x_meio = 0.5 * ((ponta - sub) @ frente)   # o fim: metade do caminho da ponta ao subnasal, por baixo do nariz
    sel = c[(c[:, 1] >= P["nasio"][1]) & (c[:, 1] <= sub[1])]
    if len(sel) < 5:
        raise SystemExit("Não achei a silhueta do nariz nesta foto de perfil (confira _cn/pontos_*.png).")
    na_frente = (sel - sub) @ frente
    k_ponta = int(np.argmax(na_frente))
    depois = np.nonzero(na_frente[k_ponta:] < x_meio)[0]
    sel = sel[: k_ponta + (int(depois[0]) if len(depois) else len(sel) - k_ponta)]
    sel = alisar(sel, 2)
    dentro = P["nasio"] + tras * 0.8 * D + baixo * 0.3 * D
    normal = deslocar(sel, 1.0, dentro) - sel
    # quanto se afasta da pele, medido no desenho (em D, pela altura entre o násio e a ponta, e depois dela)
    y = (sel[:, 1] - P["nasio"][1]) / max(ponta[1] - P["nasio"][1], 1e-6)
    longe = np.interp(y, [0.0, 0.48, 0.75, 1.0], [0.005, 0.005, 0.055, 0.075])
    apos = np.arange(len(sel)) > k_ponta
    longe[apos] = np.interp(np.arange(len(sel))[apos], [k_ponta, len(sel) - 1], [0.075, 0.015])
    return chaikin(sel + normal * (longe * D)[:, None], 2)


def queixo(d, P, D, tras, cima):
    """Começa na dobra abaixo do lábio (frente do queixo), desce pela silhueta e segue pela borda de baixo da
    mandíbula até 0,8 D atrás do fundo do queixo, sempre um pouco por fora da pele."""
    mento = P["mento"]
    b = np.array(d.get("borda_queixo") or [], float)
    y0 = P["sulco"][1]
    dentro = mento + tras * 0.5 * D + cima * 0.6 * D
    frente = np.array([p for p in d["contorno"] if y0 <= p[1] <= mento[1]], float)
    frente = frente[np.argsort(frente[:, 1])] if len(frente) else np.zeros((0, 2))
    if len(b) < 5:
        c = np.array([p for p in d["contorno"] if y0 <= p[1] <= mento[1] + 0.1 * D], float)
        return chaikin(deslocar(alisar(c, 3), 0.08 * D, dentro), 2)
    atras = (b[:, 0] - mento[0]) * tras[0]
    ja = (frente[-1, 0] - mento[0]) * tras[0] if len(frente) else -1.0   # a borda só entra depois de onde a frente parou
    sel = (atras > ja + 0.01 * D) & (atras <= 0.80 * D) & (b[:, 1] >= mento[1] - 0.05 * D)
    baixo_ = b[sel][np.argsort(atras[sel])]
    c = np.vstack([frente, baixo_]) if len(frente) else baixo_
    return chaikin(deslocar(alisar(c, 2), 0.08 * D, dentro), 2)


def labios(d, P, D, frente, tras, baixo, cima):
    """Dois arcos, como o dono desenhou (14/12) e igual ao tipo perfil (tracos.labios_perfil): o de cima pela borda de
    cima do lábio superior, da frente até o canto da boca; o de baixo pela borda de baixo do lábio inferior. Antes o de
    cima começava no buço."""
    cima_, baixo_ = labios_perfil(d, P, D)
    return [(cima_, 0.6), (baixo_, 0.4)]


def maca(P, D, ajustes, tras, baixo, cima):
    o = olho(P, D, ajustes, tras, cima)
    p0 = o + baixo * 0.52 * D - tras * 0.05 * D      # abaixo do olho
    p1 = o + tras * 0.38 * D + baixo * 0.48 * D      # fim do trecho quase reto
    p3 = o + tras * 0.68 * D + baixo * 0.08 * D      # ponta, na têmpora, quase na altura do olho
    reta = np.linspace(p0, p1, 12)
    arco = bezier(p1, p1 + tras * 0.22 * D, p3 + baixo * 0.22 * D, p3, 24)
    corpo = np.vstack([reta, arco[1:]])
    return [(corpo, 0.82), (ponta_de_seta(p3, p3 - arco[-5], 0.12 * D, 40.0), 0.18)]


def caminhos(area, d, ajustes=None):
    if d.get("tipo") == "malha":
        raise SystemExit("No tipo dividido as marcas vão no antes de PERFIL (foto com \"perfil\" no nome).")
    P, D = pontos_do_rosto(d, ajustes)
    frente, tras, baixo, cima = vetores(d)
    if area == "nariz":
        return [(nariz(d, P, D, tras, baixo), 1.0)]
    if area == "queixo":
        return [(queixo(d, P, D, tras, cima), 1.0)]
    if area == "labios":
        return labios(d, P, D, frente, tras, baixo, cima)
    if area == "maca":
        return maca(P, D, ajustes, tras, baixo, cima)
    raise SystemExit("No tipo dividido as áreas são: %s." % ", ".join(AREAS))
