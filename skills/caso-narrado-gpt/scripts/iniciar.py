"""Início para a aluna. O diagnóstico detalhado continua disponível em cn.py."""
from pathlib import Path
import os
import subprocess
import sys

BASE = Path(__file__).resolve().parent


def iniciar():
    video = voz = False
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    with subprocess.Popen([sys.executable, str(BASE / "cn.py"), "diagnostico"],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
                          text=True, encoding="utf8", errors="replace") as proc:
        for linha in proc.stdout:
            if not video and "Detector, recorte e MP4 com áudio testados." in linha:
                video = True
                print("O vídeo de teste funcionou. Vou conferir a transcrição.", flush=True)
            if linha.startswith("PRONTO. Transcrição automática testada com "):
                voz = True
        ok = proc.wait() == 0 and video and voz
    if ok:
        print("Tudo pronto!")
        return 0
    if video:
        print("Não consegui ativar a transcrição nesta conversa. Tente abrir o ZIP completo em uma nova conversa.")
    else:
        print("Não consegui preparar o vídeo. Confira se o ZIP foi enviado inteiro e tente novamente.")
    return 1


if __name__ == "__main__":
    sys.exit(iniciar())
