"""Padrões de montagem da biblioteca, aplicados antes do cálculo das câmeras."""
from copy import deepcopy
from pathlib import Path
import re

def virada(palavras, fim):
    """Primeiro contraste ou começo de oração após uma pausa, dentro do gancho."""
    candidatos = []
    for i, item in enumerate(palavras[:fim]):
        if not i or item["s"] < 0.9:
            continue
        if item["s"] > palavras[fim-1]["e"] - 0.45:
            break
        w = item["w"].lower().strip(".,!?…: ")
        if w in {"mas", "porém", "só", "entretanto", "apesar", "agora"}:
            return i
        anterior = palavras[i-1]
        if anterior["w"].endswith((",", "?", "!", ".", "…")) or item["s"]-anterior["e"] >= .25:
            candidatos.append(i)
    return candidatos[0] if candidatos else None

def troca_perfil(mapa, pal, midias):
    """Na abertura foto/perfil/foto sem desenho, acompanhe a fala da própria gravação."""
    cenas = mapa["cenas"]
    tipo = mapa.get("tipo")
    if tipo not in ("perfil", "lousa") or len(cenas) < 3:
        return
    a, b, c = cenas[:3]
    if any("em" not in x or {"t","antes_s","palavra","fala","cartao"} & x.keys() for x in (a,b,c)):
        return
    if not (a["em"] == 0 < b["em"] < c["em"]) or a.get("midia") != c.get("midia"):
        return
    foto, lado = (midias.get(x.get("midia"), {}) for x in (a,b))
    if (foto.get("tipo") != "foto" or foto.get("perfil") or lado.get("tipo") != "foto"
            or not lado.get("perfil")):
        return
    marcas = mapa.get("tracos", [])
    if any("em" not in m or "t" in m or m["em"] < c["em"] for m in marcas):
        return
    if tipo == "perfil" and marcas and len(cenas) == 3:
        marca = min(marcas, key=lambda m: m["em"])
        if marca.get("fase") != "queixa" or "antes_s" in marca:
            return
        i = marca.get("desde", marca["em"]) - 1
        if i > c["em"] and pal[i]["w"].casefold() in {"o","a","os","as","uma","um","umas","uns"}:
            c["em"] = i
    if tipo == "lousa":
        fim = next((i+1 for i in range(c["em"]) if pal[i]["w"].endswith((".", "!", "?"))), None)
        if fim is None or b["em"] >= fim or pal[fim-1]["e"] - pal[0]["s"] < 4:
            return
        meio = (pal[fim-1]["e"] + pal[0]["s"]) / 2
        opcoes = [i for i in range(1, fim)
                  if (pal[i-1]["w"].endswith((",", "…", ";")) or pal[i]["s"] - pal[i-1]["e"] >= .2)
                  and pal[0]["s"] + 2 <= pal[i]["s"] <= pal[fim-1]["e"] - 1]
        if opcoes:
            i = min(opcoes, key=lambda i: abs(pal[i]["s"]-meio))
            # Em "percebe que...", não cortar o ataque curto do verbo.
            if (i+1 < fim and pal[i+1]["w"].casefold()=="que"
                    and pal[i+1]["s"]-pal[i]["s"] <= .35):
                i += 1
                b["antes_s"] = -min(.12, (pal[i]["e"]-pal[i]["s"])*.6)
            b["em"] = i
        if not c.get("entra"):
            c["antes_s"] = .03


def passagem_analise(mapa, pal):
    """Acerta a passagem de apresentação para análise, respeitando tempos manuais."""
    tipo = mapa.get("tipo")
    cenas = mapa["cenas"]
    if tipo == "canto":
        for it in mapa.get("profissional", []):
            k = it.get("em")
            if (it.get("modo") == "sai" and "t" not in it and isinstance(k,int) and 1 < k < len(pal)
                    and pal[k-1]["w"].casefold() in {"e","mas"} and pal[k-1]["s"] - pal[k-2]["e"] >= .18):
                it["t"] = max(pal[k-2]["e"], pal[k-1]["s"]-.03)
    if tipo not in ("par","cartao","simetria"):
        return
    for a,b in zip(cenas, cenas[1:]):
        if (a.get("fala")=="fechado" and b.get("fala") in ("aberto","meio")
                and "em" in b and not ({"t","antes_s","entra"} & b.keys())):
            b["antes_s"] = .03
    if tipo == "simetria":
        marcas = [m for m in mapa.get("tracos",[]) if "em" in m]
        if not marcas:
            return
        primeira = min(marcas,key=lambda m:m["em"])
        if primeira.get("fase") != "queixa":
            return
        for a,b in zip(cenas,cenas[1:]):
            if (a.get("fala") and b.get("midia") and b.get("entra")=="clarao"
                    and "em" in b and b["em"] <= primeira["em"]
                    and not any("em" in c and b["em"]<c["em"]<=primeira["em"] for c in cenas)):
                b.pop("entra")


def aplicar(mapa, palavras, midias):
    cenas = mapa.get("cenas", [])
    if not cenas or not palavras or mapa.get("padrao_biblioteca") is False:
        return mapa
    mapa = deepcopy(mapa)
    troca_perfil(mapa, palavras, midias)
    passagem_analise(mapa, palavras)
    cenas = mapa["cenas"]
    g = cenas[0]
    tipo = mapa.get("tipo", "perfil")
    if tipo == "canto" and mapa.get("profissional"):
        abertura = mapa["profissional"][0]
        if abertura.get("em") == 0 and abertura.get("modo") == "grande" and "t" not in abertura:
            # Uma pausa antes da primeira palavra não deve revelar a foto sozinha por alguns quadros.
            abertura["t"] = 0.0
    if tipo == "cartao" and g.get("cartao") and "zoom" not in g:
        prox = cenas[1] if len(cenas)>1 else {}
        fim = int(prox.get("em",len(palavras)))
        if "t" in prox:
            fim = next((i for i,p in enumerate(palavras) if p["s"] >= prox["t"]),len(palavras))
        i = virada(palavras, min(fim,len(palavras)))
        if i is not None:
            g["zoom"] = i
    if tipo == "lousa" and len(cenas)>1 and "camera" not in g:
        foto = g.get("midia","")
        nome = Path(foto).stem.lower()
        prox = cenas[1].get("em")
        fim = palavras[prox]["s"] if isinstance(prox,int) and 0<=prox<len(palavras) else cenas[1].get("t",0)
        sem_marcas = all(("t" in tr and tr["t"]>=fim) or ("em" in tr and 0<=tr["em"]<len(palavras) and palavras[tr["em"]]["s"]-tr.get("antes_s",0)>=fim) for tr in mapa.get("tracos",[]))
        if nome in {"antes_frente","antes_34"} and fim>=2 and sem_marcas:
            opcoes = [k for k,v in midias.items() if Path(k).stem.lower()=="antes_34" and v.get("tipo")=="foto"]
            if len(opcoes)==1 and cenas[1].get("midia")!=opcoes[0]:
                g["midia"]=opcoes[0]
                g["camera"]={"zoom":[1.0,1.15]}
    return mapa
