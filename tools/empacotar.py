"""Gera a edição completa em um único ZIP. Esta etapa é só para distribuição."""
import argparse
import hashlib
from pathlib import Path
import shutil
import tempfile
import urllib.request
import zipfile

BASE = Path(__file__).resolve().parents[1] / "caso-narrado-gpt.zip"
PREFIXO = "caso-narrado-gpt/offline/"
MODELO = "ggml-small-q5_1.bin"
SHA256 = "ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb"
URL = ("https://huggingface.co/ggerganov/whisper.cpp/resolve/"
       "5359861c739e955e79d9a303bcbc70fb988958b1/" + MODELO)


def gerar(destino, pesos=None, compacto=BASE):
    if destino.resolve() == compacto.resolve() or destino.exists():
        raise FileExistsError("Escolha um ZIP de destino novo.")
    with tempfile.TemporaryDirectory(dir=destino.parent) as pasta:
        if pesos is None:
            pesos = Path(pasta) / MODELO
            with urllib.request.urlopen(URL, timeout=90) as src, pesos.open("wb") as out:
                shutil.copyfileobj(src, out, 1024 * 1024)
        with pesos.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != SHA256:
                raise ValueError("Modelo Small inválido ou incompleto.")
        pacote = Path(pasta) / "pacote.zip"
        with zipfile.ZipFile(compacto) as src, zipfile.ZipFile(pacote, "w") as dst:
            base = PREFIXO + "ggml-base-q5_1.bin"
            if base not in src.namelist() or PREFIXO + MODELO in src.namelist():
                raise ValueError("A origem precisa ser o ZIP compacto.")
            for item in src.infolist():
                if item.filename != base:
                    dst.writestr(item, src.read(item), compresslevel=5)
            dst.write(pesos, PREFIXO + MODELO, compress_type=zipfile.ZIP_STORED)
        with zipfile.ZipFile(pacote) as teste:
            if teste.testzip():
                raise ValueError("O ZIP não passou na conferência.")
        pacote.rename(destino)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("destino", type=Path)
    cli.add_argument("--modelo", type=Path, help="Cópia local verificada do Whisper Small Q5_1")
    args = cli.parse_args()
    gerar(args.destino, args.modelo)
    print(args.destino)
