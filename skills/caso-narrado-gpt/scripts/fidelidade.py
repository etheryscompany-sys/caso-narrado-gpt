"""Vincula as legendas, os desenhos e a prévia ao corte desta gravação."""
from hashlib import sha256
import json
import re
import unicodedata

from comum import ler_json, gravar_json


def chave(obj):
    return sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def termos(txt):
    sem_acentos = "".join(c for c in unicodedata.normalize("NFD", txt.casefold())
                          if not unicodedata.combining(c))
    return re.findall(r"\w+", sem_acentos)


def registrar_escuta(trab, dados, inicio, itens):
    """Guarda apenas o texto e os tempos reouvidos para este corte."""
    path = trab / "escutas.json"
    atual = ler_json(path)
    if atual.get("corte") != chave(dados):
        atual = {"corte": chave(dados), "trechos": []}
    atual["trechos"].append([dict(w=i["w"], s=inicio+i["s"], e=inicio+i["e"]) for i in itens])
    gravar_json(path, atual)


def ouvido(trechos, de, ate, novo):
    for trecho in trechos:
        tokens = [(t, p["s"], p["e"]) for p in trecho for t in termos(p["w"])]
        for k in range(len(tokens)-len(novo)+1):
            parte = tokens[k:k+len(novo)]
            if ([t[0] for t in parte] == novo and abs(parte[0][1]-de) <= .40
                    and abs(parte[-1][2]-ate) <= .50):
                return True
    return False


def verificar(trab, dados, mapa):
    pal = dados["palavras"]
    corte = chave(dados)
    if not dados.get("cortado") or ler_json(trab / "segmentos.json").get("fala_sha256") != corte:
        raise SystemExit("Use cortar com a gravação original e releia frases.txt. Não edite palavras.json.")
    escutas = ler_json(trab / "escutas.json")
    trechos = escutas.get("trechos", []) if escutas.get("corte") == corte else []
    vistos = set()
    textos = [p["w"] for p in pal]
    for c in mapa.get("corrige", []):
        a = c.get("de")
        b = c.get("ate", a)
        if type(a) is not int or type(b) is not int or not 0 <= a <= b < len(pal):
            raise SystemExit("Correção fora da fala atual. Confira de e ate em frases.txt.")
        if vistos.intersection(range(a,b+1)):
            raise SystemExit("Há duas correções na mesma palavra.")
        vistos.update(range(a, b+1))
        txt = c.get("texto")
        if not isinstance(txt, str) or not termos(txt):
            raise SystemExit("A legenda não pode apagar a fala.")
        antes, novo = termos(" ".join(textos[a:b+1])), termos(txt)
        if antes != novo and c.get("solicitado") is not True:
            if not ouvido(trechos, pal[a]["s"], pal[b]["e"], novo):
                raise SystemExit(f"Legenda [{a}–{b}] diferente da fala. Preserve o original ou confirme o erro com "
                                 f"cn.py ouvir <pasta> {pal[a]['s']} {pal[b]['e']}.")
        textos[a:b+1] = [txt] + [""] * (b-a)
    tit = mapa.get("titulo") or {}
    if tit:
        i, j = tit.get("em"), tit.get("em2")
        if type(i) is not int or not 0 <= i < len(pal) or (j is not None and
                (type(j) is not int or not i < j < len(pal))) or (tit.get("texto2") and j is None):
            raise SystemExit("Confira os índices das linhas do título na fala cortada.")
        if tit.get("solicitado") is not True:
            fim = j if j is not None else min(i+3,len(pal))
            linhas = [("texto", i, fim)]
            if j is not None:
                fim2 = j + 1
                while fim2 < len(pal) and fim2-j < 4 and pal[fim2-1]["w"].strip()[-1:] not in ".,!?;:":
                    fim2 += 1
                linhas.append(("texto2", j, fim2))
            for campo, a, b in linhas:
                frase = " ".join(textos[a:b]).strip()
                if campo in tit and (not isinstance(tit[campo], str) or termos(tit[campo]) != termos(frase)):
                    raise SystemExit("Título diferente da narração. Omita texto e texto2 para usar a fala.")
                if vistos.intersection(range(a,b)) and campo not in tit and frase:
                    tit[campo] = frase
    for tr in mapa.get("tracos", []):
        if "t" in tr or "em" not in tr or not str(tr.get("palavra") or "").strip():
            raise SystemExit("Vincule cada traço por em e palavra na fala cortada. Não use segundos fixos.")
        if tr.get("fase") not in ("queixa", "tratamento"):
            raise SystemExit("Indique fase queixa ou tratamento conforme a frase de cada marca.")
        if not -.20 <= float(tr.get("antes_s", 0)) <= .40:
            raise SystemExit("O deslocamento do traço se afasta da palavra. Confira a expressão e use desde.")


def previa(trab, mapa, identidade, salvar=False):
    path = trab / "previa.json"
    folha = trab / "previa.jpg"
    if not folha.is_file():
        raise SystemExit("Gere e confira a prévia inteira com cn.py previa <pasta> antes do vídeo.")
    atual = dict(montagem=chave([mapa, identidade]), imagem=sha256(folha.read_bytes()).hexdigest())
    if salvar:
        gravar_json(path, atual)
    elif ler_json(path) != atual:
        raise SystemExit("A montagem mudou ou a prévia está incompleta. Gere e confira a prévia inteira novamente.")
