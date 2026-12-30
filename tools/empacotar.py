from pathlib import Path
import argparse
import hashlib
import json
import shutil
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NOME = "caso-narrado-gpt"
FONTE = ROOT / "skills" / NOME
MODELO = "ggml-small-q5_1.bin"
PESOS = {
    "sha256": "ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb",
    "url": ("https://huggingface.co/ggerganov/whisper.cpp/resolve/"
            "5359861c739e955e79d9a303bcbc70fb988958b1/" + MODELO),
}


def adicionar(dst, nome, arq, externo=False):
    dados = arq.read_bytes()
    if arq.suffix in {".md", ".json", ".py", ".sh", ".txt"}:
        dados = dados.replace(b"\r\n", b"\n")
    info = zipfile.ZipInfo(nome)
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    info.compress_type = zipfile.ZIP_STORED if externo or arq.suffix in {".bin", ".zip"} else zipfile.ZIP_DEFLATED
    dst.writestr(info, dados)


def gerar(destino, pesos=None, componentes=None, compacto=False):
    if destino.exists():
        raise FileExistsError("Escolha um ZIP de destino novo.")
    deps = json.loads((FONTE/"offline/deps.json").read_bytes())
    deps[MODELO] = PESOS
    with tempfile.TemporaryDirectory(dir=destino.parent) as pasta:
        pacote = Path(pasta) / "pacote.zip"
        with zipfile.ZipFile(pacote, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=5) as dst:
            for arq in sorted(FONTE.rglob("*"), key=lambda p: p.relative_to(FONTE).as_posix()):
                nome = arq.relative_to(FONTE)
                if not arq.is_file() or "__pycache__" in nome.parts or arq.name.startswith("."):
                    continue
                if nome.parts[0] not in {"assets","scripts","references","offline","SKILL.md","CREDITOS.md"}:
                    continue
                if arq.suffix not in {".ttf",".json",".task",".tflite",".txt",".py",".md",".sh",".zip",".bin"} and arq.name != "whisper-cli":
                    continue
                if arq.name in deps or (not compacto and arq.name == "ggml-base-q5_1.bin"):
                    continue
                adicionar(dst, (Path(NOME) / nome).as_posix(), arq)
            if not compacto:
                for nome, info in deps.items():
                    path = (componentes or Path(pasta)) / nome
                    if nome == MODELO and pesos:
                        path = pesos
                    elif not componentes:
                        with urllib.request.urlopen(info["url"], timeout=120) as src, path.open("wb") as out:
                            shutil.copyfileobj(src, out, 1024 * 1024)
                    with path.open("rb") as f:
                        if hashlib.file_digest(f, "sha256").hexdigest() != info["sha256"]:
                            raise ValueError("Arquivo inválido ou incompleto: " + nome)
                    adicionar(dst, NOME + "/offline/" + nome, path, externo=True)
        with zipfile.ZipFile(pacote) as teste:
            if teste.testzip() or len(teste.namelist()) != len(set(teste.namelist())):
                raise ValueError("O ZIP não passou na conferência.")
        pacote.rename(destino)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="Gera o ZIP a partir dos arquivos da skill.")
    cli.add_argument("destino", type=Path)
    cli.add_argument("--modelo", type=Path)
    cli.add_argument("--componentes", type=Path, help="Pasta local dos componentes do pacote completo")
    cli.add_argument("--compacto", action="store_true", help="Edição para desenvolvimento com bibliotecas já instaladas")
    args = cli.parse_args()
    gerar(args.destino, args.modelo, args.componentes, args.compacto)
    print(args.destino)
