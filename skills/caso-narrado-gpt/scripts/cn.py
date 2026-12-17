"""Entrada portátil da Análise de Caso."""
import os, sys, subprocess, importlib.util
from pathlib import Path
base = Path(__file__).resolve().parent
os.environ.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
casa = Path(os.environ.setdefault("CASO_NARRADO_CASA",str(Path.home()/".caso-narrado-gpt")))
os.environ.setdefault("HF_HOME",str(casa/"modelos"))
os.environ.setdefault("CN_LEVE","1")
if Path("/mnt/data").exists():
    os.environ.setdefault("CN_TEMPO","42")
def diagnostico():
    from comum import ffmpeg, ASSETS
    import cv2,numpy as np
    from rosto import achar
    achar(np.zeros((200,200,3),np.uint8))
    import render,dividido,canto,cartao,lousa,perfil,par,simetria
    from PIL import ImageFont
    for fonte in ASSETS.glob("*.ttf"):
        ImageFont.truetype(str(fonte),32)
    assert (ASSETS/"selfie_multiclass_256x256.tflite").is_file()
    subprocess.run([ffmpeg(),"-v","error","-f","lavfi","-i","color=s=32x32:d=0.1","-c:v","libx264","-f","null","-"],check=True)
    from preparar import escolher_modelo,baixado
    print("Montagem disponível. Transcrição local com",escolher_modelo() if importlib.util.find_spec("faster_whisper") and baixado(escolher_modelo()) else "tempos.json.")
def main():
    if len(sys.argv)<2: sys.exit("Use diagnostico, preparar, cortar, previa ou video.")
    etapa,*args=sys.argv[1:]
    if etapa in ("diagnostico","iniciar"):
        diagnostico()
        return
    if etapa=="transcricao":
        arquivo,args="preparar",["--baixar-modelo"]
    else:
        if not args: sys.exit("Indique a pasta do caso.")
        if etapa in ("preparar","cortar","perfil"): arquivo=etapa
        elif etapa in ("previa","video"):
            arquivo="render"
            if etapa=="previa": args.append("--previa")
        elif etapa in ("parado","ouvir","nomear","grade","limpar"):
            arquivo="preparar"
            args.insert(1,"--"+etapa)
        else: sys.exit("Etapa desconhecida.")
    sys.exit(subprocess.call([sys.executable,str(base/(arquivo+".py")),*args]))
if __name__=="__main__":
    main()
