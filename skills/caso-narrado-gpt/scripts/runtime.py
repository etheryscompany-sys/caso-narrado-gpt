"""Runtime offline do pacote completo. Não instala ou altera pacotes globais."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import tarfile
import tempfile
import zipfile

import offline

ROOT = Path(__file__).resolve().parents[1]
OFF = ROOT / 'offline'
LOCK = OFF / 'deps.json'
CACHE = ROOT / '.cn132'
PY = 'python/bin/python3.11'


def verificar(arq, esperado):
    digest = hashlib.sha256()
    with arq.open('rb') as origem:
        for bloco in iter(lambda: origem.read(1048576), b''):
            digest.update(bloco)
    if digest.hexdigest() != esperado:
        raise ValueError('Arquivo incompleto: ' + arq.name)


def preparar():
    # Uma extração interrompida nunca é considerada pronta.
    marcador = hashlib.sha256(LOCK.read_bytes()).hexdigest() + offline.SHA256
    if (CACHE/'pronto').is_file() and (CACHE/'pronto').read_text() == marcador:
        return CACHE
    if CACHE.exists():
        raise ValueError('Cache incompatível. Reextraia o ZIP em nova pasta.')
    deps = json.loads(LOCK.read_bytes())
    with tempfile.TemporaryDirectory(dir=ROOT, prefix='.cn-montagem-') as t:
        local = Path(t) / 'runtime'
        local.mkdir()
        libs = local / 'libs'
        libs.mkdir()
        offline.extrair(libs)
        for nome, obj in deps.items():
            arq = OFF / nome
            verificar(arq, obj['sha256'])
            if nome == 'python.tar.gz':
                with tarfile.open(arq, 'r:gz') as pacote:
                    for item in pacote:
                        if not item.isfile():
                            continue
                        if not item.name.startswith('python/') or '..' in Path(item.name).parts:
                            raise ValueError('Caminho inesperado no Python')
                        alvo = local / item.name
                        alvo.parent.mkdir(parents=True, exist_ok=True)
                        with pacote.extractfile(item) as entrada, alvo.open('wb') as saida:
                            shutil.copyfileobj(entrada, saida)
                (local / PY).chmod(0o700)
            elif nome.endswith('.whl'):
                with zipfile.ZipFile(arq) as pacote:
                    pacote.extractall(libs)
        ff = next((libs/'imageio_ffmpeg/binaries').glob('ffmpeg-linux*'))
        ff.chmod(0o700)
        (local/'pronto').write_text(marcador)
        local.rename(CACHE)
    return CACHE


def ambiente():
    local = preparar()
    libs = local / "libs"
    env = dict(os.environ)
    for key in ("PYTHONHOME", "PYTHONPATH", "PYTHONSTARTUP", "VIRTUAL_ENV", "PYTHONUSERBASE"):
        env.pop(key, None)
    env.update(PYTHONPATH=str(libs), PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1",
               PYTHONUTF8="1", PYTHONIOENCODING="utf-8", OPENBLAS_NUM_THREADS="1",
               OMP_NUM_THREADS="1", TF_CPP_MIN_LOG_LEVEL="3", GLOG_minloglevel="2")
    offline.ambiente(env, libs)
    env["CN_FFMPEG"] = str(next((libs/"imageio_ffmpeg/binaries").glob("ffmpeg-linux*")))
    return str(local/PY), env
