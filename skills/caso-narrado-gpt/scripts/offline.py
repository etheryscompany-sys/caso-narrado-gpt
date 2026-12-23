"""Dependências opcionais para a sessão Linux. Sem rede nem alterações no Python global."""
import hashlib
import os
from pathlib import Path
import platform
import sys
import zipfile

ARQUIVO = Path(__file__).resolve().parents[1] / 'offline' / 'linux-x86_64.zip'
SHA256 = '6b57b18132a6e5073e32904beeeaced4c0681b60396ebd087a9321896e0d5c29'


def disponivel():
    return (sys.platform == 'linux' and platform.machine().lower() in ('amd64','x86_64')
            and sys.version_info >= (3, 9) and ARQUIVO.is_file())


def extrair(destino):
    """Só extrai o pacote da versão distribuída. O chamador controla a vida da pasta."""
    if hashlib.sha256(ARQUIVO.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Pacote opcional incompleto. Baixe o ZIP novamente.")
    with zipfile.ZipFile(ARQUIVO) as z:
        z.extractall(destino)
    return str(destino)


def ambiente(env, libs):
    if libs and (Path(libs)/'libGLdispatch.so.0').is_file():
        env['LD_LIBRARY_PATH'] = os.pathsep.join([str(libs)] + ([env['LD_LIBRARY_PATH']] if env.get('LD_LIBRARY_PATH') else []))
    return env
