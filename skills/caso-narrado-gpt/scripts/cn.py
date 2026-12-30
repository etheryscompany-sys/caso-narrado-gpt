"""Entrada portátil da Análise de Caso."""
import os, sys, subprocess, importlib.util
from pathlib import Path
base = Path(__file__).resolve().parent
os.environ.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
casa = Path(os.environ.setdefault("CASO_NARRADO_CASA",str(Path.home()/".caso-narrado-gpt")))
cache = Path.home()/".cache"/"huggingface"
os.environ.setdefault("HF_HOME",str(cache if (cache/"hub").is_dir() else casa/"modelos"))
os.environ.setdefault("CN_LEVE","1")
if Path("/mnt/data").exists():
    os.environ.setdefault("CN_TEMPO","42")
def diagnostico():
    from comum import ffmpeg, ASSETS, info_video
    import cv2, numpy as np, tempfile
    import render, dividido, canto, cartao, lousa, perfil, par, simetria
    from rosto import achar
    from PIL import ImageFont
    for fonte in ASSETS.glob("*.ttf"):
        ImageFont.truetype(str(fonte), 32)
    quadro = np.zeros((200,200,3), np.uint8)
    achar(quadro)
    recortador = canto.Recortador()
    try:
        recorte = recortador._mascara(quadro)
    finally:
        canto.fechar_recortes()
    if recorte.shape != (200,200) or not np.isfinite(recorte).all():
        sys.exit("O recorte da profissional falhou.")
    with tempfile.TemporaryDirectory(prefix="cn-diagnostico-") as tmp:
        teste = str(Path(tmp)/"teste.mp4")
        subprocess.run([ffmpeg(),"-v","error","-f","lavfi","-i","color=s=32x32:d=0.32","-f","lavfi","-i",
                        "anullsrc=r=48000:cl=mono","-t","0.32","-c:v","libx264","-c:a","aac",teste], check=True)
        w,h,_,dur,audio = info_video(teste)
        if (w,h)!=(32,32) or not audio or dur<=0:
            sys.exit("Falha ao verificar vídeo e áudio.")
    from preparar import operar_voz
    from voz import VERSAO
    print(f"Análise de Caso GPT {VERSAO}. Detector, recorte e MP4 com áudio testados.", flush=True)
    motor = operar_voz()
    print(f"PRONTO. Transcrição automática testada com {motor}.")


def executar():
    import offline, tempfile
    if (base.parent / 'offline' / 'python.tar.gz').exists():
        import runtime
        if not offline.disponivel():
            sys.exit("O pacote completo requer Linux x86-64 e o detector offline.")
        if Path(sys.executable).resolve() != (runtime.CACHE/runtime.PY).resolve():
            py, env = runtime.ambiente()
            sys.exit(subprocess.call([py, str(base / "cn.py"), *sys.argv[1:]], env=env))
        return main()
    if (offline.disponivel() and not os.environ.get("CN_ISOLADO")
            and importlib.util.find_spec("mediapipe") is None):
        with tempfile.TemporaryDirectory(prefix="cn-detector-") as tmp:
            libs = offline.extrair(tmp)
            env = offline.ambiente(dict(os.environ),libs)
            env["PYTHONPATH"] = os.pathsep.join([libs]+([env["PYTHONPATH"]] if env.get("PYTHONPATH") else []))
            env["CN_ISOLADO"] = "1"
            sys.exit(subprocess.call([sys.executable,str(base / "cn.py"),*sys.argv[1:]],env=env))
    try:
        main()
    except ModuleNotFoundError as exc:
        sys.exit("Falta o módulo %s neste ambiente. Confira scripts/requirements.txt antes de pedir mídias." % exc.name)

def main():
    if len(sys.argv)<2: sys.exit("Use diagnostico, preparar, cortar, conferir, previa ou video.")
    etapa,*args=sys.argv[1:]
    if etapa in ("diagnostico","iniciar"):
        diagnostico()
        return
    if etapa=="transcricao":
        from preparar import operar_voz
        print("Transcrição automática testada com", operar_voz())
        return
    else:
        if not args: sys.exit("Indique a pasta do caso.")
        if etapa in ("preparar","cortar","perfil"): arquivo=etapa
        elif etapa in ("previa","video","conferir"):
            arquivo="render"
            if etapa=="previa": args.append("--previa")
            if etapa=="conferir": args.append("--conferir")
        elif etapa in ("parado","ouvir","nomear","grade","limpar"):
            arquivo="preparar"
            args.insert(1,"--"+etapa)
        else: sys.exit("Etapa desconhecida.")
    cmd = [sys.executable, str(base/(arquivo+".py")), *args]
    cache = base.parent / ".cn132"
    if etapa == "video" and sys.platform.startswith("linux") and cache.is_dir():
        # O filho conserva a trava mesmo se o processo pai for interrompido.
        import fcntl
        with (cache / "video.lock").open("a") as trava:
            try:
                fcntl.flock(trava, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                sys.exit("Já existe uma exportação em andamento. Aguarde o término e repita este comando.")
            sys.exit(subprocess.call(cmd, pass_fds=(trava.fileno(),)))
    sys.exit(subprocess.call(cmd))
if __name__=="__main__":
    executar()
