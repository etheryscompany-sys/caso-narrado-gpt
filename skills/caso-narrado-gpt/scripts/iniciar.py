"""Início para a aluna. O diagnóstico detalhado continua disponível em cn.py."""
from pathlib import Path
import os
import subprocess
import sys

BASE = Path(__file__).resolve().parent


def iniciar():
    video = voz = False
    erros = []
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    with subprocess.Popen([sys.executable, str(BASE / "cn.py"), "diagnostico"],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
                          text=True, encoding="utf8", errors="replace") as proc:
        for linha in proc.stdout:
            erros.append(linha)
            if not video and "Detector, recorte e MP4 com áudio testados." in linha:
                video = True
                print("O vídeo de teste funcionou. Vou conferir a transcrição.", flush=True)
            if linha.startswith("PRONTO. Transcrição automática testada com "):
                voz = True
        ok = proc.wait() == 0 and video and voz
    if ok:
        print("Tudo pronto!")
        return 0
    detalhe = "".join(erros)
    if "No space left" in detalhe:
        print("Faltou espaço nesta conversa para preparar o caso.")
    elif (any(x in detalhe for x in ("Arquivo incompleto:", "incompleto. Baixe", "Integridade de ", "Falta offline/", "Motor de voz ausente"))
          or ("FileNotFoundError" in detalhe and "offline/" in detalhe)):
        print("Faltou parte do pacote. Confira se a extração terminou antes de baixar uma nova cópia.")
    elif video:
        print("O vídeo funcionou, mas não consegui ativar a transcrição nesta conversa.")
    else:
        print("Não consegui preparar o vídeo nesta conversa. Vou conferir o motivo antes de pedir os arquivos.")
    return 1


if __name__ == "__main__":
    sys.exit(iniciar())
