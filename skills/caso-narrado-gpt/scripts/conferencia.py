"""Confere os tempos reais de cada desenho, incluindo trocas de foto e saídas por sobreposição."""
from math import ceil, isfinite
from comum import FPS, gravar_json

def validar(mapa, palavras, duracao, midias):
    if not palavras or not mapa.get("cenas"):
        raise SystemExit("A montagem precisa de fala cronometrada e ao menos uma cena.")
    if mapa.get("tipo", "perfil") not in ("perfil", "lousa", "dividido", "canto", "cartao", "simetria", "par"):
        raise SystemExit("Estilo desconhecido. Confira o tipo em references/biblioteca.md.")
    def indice(n, onde):
        if type(n) is not int or not 0 <= n < len(palavras):
            raise SystemExit(f"{onde}: índice {n} fora da fala. Releia frases.txt após o corte.")
    for grupo in ("cenas", "tracos", "profissional"):
        for item in mapa.get(grupo, []):
            texto = item.get("area", grupo)
            if "t" in item:
                t = float(item["t"])
                if not isfinite(t) or not 0 <= t < duracao:
                    raise SystemExit(f"{texto}: tempo fora do vídeo.")
            elif "em" in item:
                indice(item["em"], texto)
                if "palavra" in item:
                    import unicodedata
                    def normalizar(x):
                        return "".join(c for c in unicodedata.normalize("NFD", str(x).casefold()) if c.isalnum())
                    real = palavras[item["em"]]["w"]
                    if normalizar(real) != normalizar(item["palavra"]):
                        raise SystemExit(f"{texto}: a palavra [{item['em']}] agora é '{real}'. Releia frases.txt.")
            else:
                raise SystemExit(f"{texto}: indique a palavra em ou o segundo t.")
            if "desde" in item:
                indice(item["desde"], texto)
                if "em" not in item or "t" in item or item["desde"] > item["em"]:
                    raise SystemExit(f"{texto}: desde deve ser o começo da expressão, até a palavra em.")
            if grupo == "tracos" and "dur" in item and not (0 <= float(item["dur"]) < float('inf')):
                raise SystemExit(f"{texto}: duração inválida.")
            if grupo == "cenas":
                par = item.get("cartao")
                if isinstance(par, list) and (len(par) != 2 or par[0] == par[1] or any(v not in midias for v in par)):
                    raise SystemExit("Use duas fotos distintas disponíveis no cartão, primeiro o antes e depois o resultado.")
                if isinstance(par, list) and (str(par[0]).lower().startswith("depois") or str(par[1]).lower().startswith("antes")):
                    raise SystemExit("O cartão parece invertido. Confira as duas fotos e a ordem antes/depois.")
                for key in ("aproxima", "zoom"):
                    if item.get(key) is not None and item.get("fala"):
                        indice(item[key], key)

def limite(m, tr):
    fim = min(m.dur, max(m.cenas[i]["t1"] for i in tr["cenas"]), tr.get("fim",m.dur))
    if m.somem and not m.par:
        fim = min(fim, m.somem[0])
    reais = [i for i, c in enumerate(tr["caminhos"]) if c[0] is not None]
    return min([fim] + [tr["fora"][i] for i in reais if i in tr["fora"]])

def planejar(m, mapa):
    """Só antecipa dentro de expressão confirmada. Mantém as durações do modelo."""
    for tr in m.tracos:
        item = tr["origem"]
        foto = m.cenas[min(tr["cenas"])]["midia"]
        if tr["foto"] != foto:
            raise SystemExit(f"{tr['area']}: os pontos são de outra foto. Use a mesma da cena ({foto}).")
        if not isfinite(tr["dur"]) or tr["dur"] < 0 or not isfinite(tr["t0"]):
            raise SystemExit("Confira a duração e o início da marca.")
        if "desde" not in item or "antes_s" in item or mapa.get("padrao_biblioteca") is False:
            continue
        # Deixar pelo menos quatro quadros com o desenho inteiro, se a frase permitir.
        antigo = tr["t0"]
        saida = min(round(m.dur*FPS), ceil(limite(m, tr)*FPS - 1e-7))
        alvo = (saida - 4) / FPS - tr["dur"] - 1e-8
        if alvo >= antigo:
            continue
        piso = max(m.pal[item["desde"]]["s"], antigo - .40, m.cenas[min(tr["cenas"])]["t0"])
        novo = max(piso, alvo)
        if novo >= antigo:
            continue
        tr["t0"] = novo
        if m.cartao and not m.par and not item.get("some"):
            tr["fora"] = {i:v-(antigo-novo) for i,v in tr["fora"].items()}
        if m.par and tr["fim"] < 1e9:
            tr["fim"] -= antigo-novo

def conferir(m, mapa, dados):
    alertas, erros, linhas = [], [], []
    if not dados.get("cortado"):
        alertas.append("A fala ainda não passou pela etapa cortar. Confira o ritmo antes da entrega.")
    if len(m.tracos) != len(mapa.get("tracos",[])):
        erros.append("Há marcações descartadas pelo motor. Confira a fala sobre o perfil.")
    for c in m.cenas:
        if c["t1"] <= c["t0"]:
            erros.append("Há cena de duração nula ou negativa. Confira as palavras de troca.")
    for tr in m.tracos:
        a, b = tr["t0"], limite(m, tr)
        pronto = a + tr["dur"]
        # O quadro no instante da saída pertence à cena seguinte. O MP4 usa round(dur*FPS).
        fim = min(round(m.dur*FPS), ceil(b*FPS-1e-7))
        n = fim - ceil(pronto*FPS-1e-7)
        marca, item = tr["area"], tr["origem"]
        palavra = m.pal[item["em"]] if "em" in item and "t" not in item else None
        if abs(tr["dur"] - tr.get("dur_padrao", tr["dur"])) > .0001 and item.get("duracao_solicitada") is not True:
            erros.append(f"{marca}: remova dur para manter o tempo original do estilo.")
        if n < 1:
            erros.append(f"{marca}: o desenho sai antes de aparecer completo. Confira a troca em {b:.2f} s, a sobreposição e o início da expressão (desde).")
        elif n < 4:
            alertas.append(f"{marca}: somente {n} quadro(s) com o desenho completo. Confira a leitura.")
        if palavra and not -.401 <= a-palavra["s"] <= .151:
            alertas.append(f"{marca}: confira a distância até a palavra {palavra['w']}.")
        for i in tr["cenas"]:
            c = m.cenas[i]
            if c["t0"] >= pronto or c["t1"] <= a:
                continue
            cam = c.get("camera") or {}
            if any(isinstance(cam.get(k), (list, tuple)) and len(cam[k]) > 1
                   and cam[k][0] != cam[k][-1] for k in ("zoom", "D")):
                erros.append(f"{marca}: câmera em movimento durante o desenho. Retire a variação de zoom ou D nessa cena.")
        if not palavra:
            alertas.append(f"{marca}: tempo fixo. Confira a sincronia com a gravação atual.")
        linhas.append(dict(area=marca, foto=tr["foto"], palavra=palavra["w"] if palavra else None,
                           em=item.get("em"), fala_s=palavra["s"] if palavra else None,
                           inicio=round(a,4), pronto=round(pronto,4), saida=round(b,4),
                           duracao=round(tr["dur"],4), quadros_completos=max(n,0)))
    dados_qa = dict(tipo=m.tipo, duracao=m.dur, velocidade=dados.get("velocidade",1.0),
                    cenas=[dict(inicio=round(c["t0"],4), fim=round(c["t1"],4), tipo=c["tipo"],
                               midia=c.get("midia"), entrada=c.get("entra")) for c in m.cenas],
                    tracos=linhas, alertas=alertas, erros=erros)
    gravar_json(m.trab/"conferencia.json", dados_qa)
    for msg in alertas: print("REVISAR:", msg, flush=True)
    if erros:
        raise SystemExit("\n".join(erros))
    return dados_qa

def identidade(trab, pasta):
    """Evita retomar partes calculadas para outra foto, outro corte ou outra fala."""
    from pathlib import Path
    from hashlib import sha256
    import json
    h = sha256()
    for path in sorted(Path(__file__).resolve().parent.glob("*.py")):
        h.update(path.read_bytes())
    for nome in ("palavras.json", "cortes.json", "segmentos.json", "pontos.json", "midias.json", "fala.json"):
        arq = trab / nome
        if arq.is_file():
            h.update(arq.read_bytes())
    for raiz in (pasta, pasta/"midia", trab, trab/"clips", trab/"parados"):
        for arq in sorted(raiz.glob("*")):
            if not arq.is_file() or arq.name.startswith("caso-narrado_v"):
                continue
            if raiz == trab and arq.name not in ("fala.mp4","narracao_corte.wav"):
                continue
            info = arq.stat()
            h.update(json.dumps([str(arq.relative_to(pasta)),info.st_size,info.st_mtime_ns]).encode())
    return h.hexdigest()
