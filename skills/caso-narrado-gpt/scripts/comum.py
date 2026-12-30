"""Constantes e utilidades comuns da skill caso-narrado.

Tudo em 1080x1920 a 30 fps. Tamanhos e tempos medidos no vídeo de referência (10/12/2026) e explicados em
references/conceito.md. Legenda: EB Garamond regular (SIL OFL, a mesma da skill antes-depois), uma palavra por vez.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
ASSETS = SKILL / "assets"
CASA = Path(os.environ.get("CASO_NARRADO_CASA", Path.home() / ".caso-narrado-gpt"))
CASA_VF = CASA  # a skill irmã: o ambiente e o modelo de fala dela servem aqui também

W, H, FPS = 1080, 1920, 30

SERIFA = ASSETS / "EBGaramond.ttf"
LEGENDA_PX = 72          # medido: ~48 px a 720 de largura = 3,75% da altura
LEGENDA_Y = 0.706        # linha do texto a 70,6% da altura, igual em todo o vídeo (inclusive no comparativo)
LEGENDA_ATRASO = 0.045   # a troca cai, em média, 0,05 s depois do começo da palavra (Whisper tem ±0,1 s)

EXT_VIDEO = {".mp4", ".mov", ".m4v", ".mkv", ".webm"}
EXT_FOTO = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".heic", ".heif"}
EXT_AUDIO = {".mp3", ".m4a", ".wav", ".aac", ".ogg", ".flac", ".opus"}

# Vocabulário que ajuda a transcrição a acertar os nomes do rosto (o Whisper ouviu "preencheu a malar" como
# "preencheu uma larga"). O termos.txt da pessoa vem junto.
TERMOS_ROSTO = ("harmonização facial, harmonização orofacial, queixo, mento, projeção de queixo, lábios, malar, "
                "zigomático, mandíbula, contorno, preenchimento, perfil, bigode chinês, olheiras, ácido hialurônico, "
                # 13/12: "trabalhamos a maçã do rosto" saiu "amassando o rosto" com 96% de certeza
                "maçã do rosto, nariz, rinomodelação, Botox, bioestimulador, papada, têmpora, sulco")

# Palavras do rosto que o transcritor troca por outras parecidas ("a maçã do" -> "amassando o"). Um trecho de 1 a 3
# palavras que soa quase igual a uma delas, sem ser ela, ganha "⚠ ouvir" no frases.txt (preparar.texto_frases).
SOAM_PARECIDO = ("maçã do rosto", "maçã", "malar", "queixo", "lábios", "lábio", "mandíbula", "olheiras", "olheira",
                 "bigode chinês", "nariz", "botox", "preenchimento", "bioestimulador", "zigomático", "papada",
                 "têmpora", "rinomodelação", "harmonização", "hialurônico", "projeção")

# Traços: o desenho do estilo contorno da antes-depois (pedido do dono, 11/12: "lá era mais fino e melhor"), ponta
# redonda, desenhado em dobro e reduzido (borda suave). 12/12, pedido do dono ("marcações mais delicadas, estão um
# pouco grosseiras ainda"): de 3,4 para 2,4 px, risco de 12 e vão de 8 (antes 15 e 10), sombra mais leve. Vale para
# os dois tipos (no tipo lousa a linha é cheia, na mesma espessura). Pontinhos do Botox: raio de 2 px.
TRACO_ESPESSURA = 2.4
TRACO_RISCO, TRACO_VAO = 12.0, 8.0
TRACO_RISCO_3Q, TRACO_VAO_3Q = TRACO_RISCO, TRACO_VAO
PONTO_RAIO = 2.0
OLHEIRA_RAIO = 2.8   # 14/12 noite (dono): "engrosse um pouco" os pontos da olheira, em todos os tipos (era o PONTO_RAIO)
# tipo dividido (terceira referência): tracejado miúdo, medido a 720 (risco 4,5, vão 2,3, espessura 1,7) e levado a 1080
TRACO_DIVIDIDO = (6.5, 3.5, 2.4)
CABELO = 0.25           # 14/12: quem fala: o cabelo ~1/4 da testa-queixo acima do ponto 10, na altura mais alta dela
CABELO_FOTO = 0.40      # foto parada: o alto da cabeça medido de 0,27 a 0,40 da testa-queixo acima do ponto 10 (6 rostos)
CABECA_FOLGA = 0.02     # 14/12 (dono): cabeça inteira na janela, o cabelo a 2% da altura dela da borda de cima
CABECA_PULO = 0.8       # quem fala: subir e voltar em menos que isto (s) não mexe no enquadramento do plano...
CABECA_TOLERA = 0.06    # ...se passar no máximo isto da testa-queixo (um pedacinho do cabelo, por um instante)


def utf8():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass


def trabalho(pasta) -> Path:
    p = Path(pasta) / "_cn"
    p.mkdir(parents=True, exist_ok=True)
    return p


def ler_json(caminho, padrao=None):
    caminho = Path(caminho)
    if not caminho.exists():
        return {} if padrao is None else padrao
    return json.loads(caminho.read_text(encoding="utf-8"))


def gravar_json(caminho, dados):
    caminho = Path(caminho)
    tmp = caminho.with_suffix(".tmp")
    tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, caminho)


def ffmpeg():
    """O FFmpeg que o cn.py escolheu; rodando um script direto, o do sistema ou o do pacote do Python."""
    exe = os.environ.get("CN_FFMPEG") or shutil.which("ffmpeg")
    if not exe:
        try:
            import imageio_ffmpeg
            exe = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            sys.exit("FFmpeg não encontrado. Use FFmpeg no ambiente ou imageio-ffmpeg.")
    return exe


def ffprobe():
    """O ffprobe ao lado do FFmpeg, ou None (o FFmpeg do pacote do Python vem sem ele: aí quem lê é o PyAV)."""
    p = shutil.which("ffprobe") or str(Path(ffmpeg()).with_name("ffprobe" + Path(ffmpeg()).suffix))
    return p if Path(p).exists() else None


def sondar(caminho):
    """O mesmo dicionário do `ffprobe -show_streams -show_format`, nos campos que a skill usa, lido pelo PyAV."""
    try:
        import av
    except ImportError:
        return sondar_ffmpeg(caminho)
    with av.open(str(caminho)) as c:
        streams = []
        for s in c.streams:
            d = {"codec_type": s.type}
            if s.type == "video":
                cc = s.codec_context
                d.update(width=cc.width, height=cc.height, avg_frame_rate="%d/%d" % (
                    (s.average_rate.numerator, s.average_rate.denominator) if s.average_rate else (30, 1)),
                    color_transfer={18: "arib-std-b67", 16: "smpte2084"}.get(getattr(cc, "color_trc", 0), ""))
                rot = 0
                try:
                    for f in c.decode(video=0):
                        rot = int(getattr(f, "rotation", 0) or 0)
                        break
                except Exception:
                    pass
                d["side_data_list"] = [{"rotation": rot}]
            streams.append(d)
        return {"streams": streams, "format": {"duration": (c.duration or 0) / 1e6}}


def rodar(cmd, **kw):
    r = subprocess.run([str(c) for c in cmd], stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kw)
    if r.returncode != 0:
        sys.exit("Falhou: %s\n%s" % (" ".join(map(str, cmd[:6])), r.stderr.decode("utf-8", "ignore")[-1500:]))
    return r.stdout.decode("utf-8", "ignore")


def info_video(caminho):
    """(largura, altura, fps, duração, tem_audio) já com a rotação aplicada."""
    fp = ffprobe()
    s = (json.loads(rodar([fp, "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(caminho)]))
         if fp else sondar(caminho))
    v = next((x for x in s["streams"] if x["codec_type"] == "video"), None)
    audio = any(x["codec_type"] == "audio" for x in s["streams"])
    dur = float(s["format"].get("duration", 0) or 0)
    if v is None:
        return 0, 0, 0.0, dur, audio
    w, h = int(v["width"]), int(v["height"])
    rot = 0
    for sd in v.get("side_data_list", []):
        rot = int(sd.get("rotation", 0) or 0)
    rot = int(v.get("tags", {}).get("rotate", rot) or rot)
    if abs(rot) % 180 == 90:
        w, h = h, w
    num, den = (v.get("avg_frame_rate") or "30/1").split("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 30.0
    return w, h, fps, dur, audio


def proxima_versao(pasta, prefixo, ext):
    import re
    nums = [int(m.group(1)) for p in Path(pasta).glob(f"{prefixo}_v*{ext}")
            if (m := re.fullmatch(rf"{re.escape(prefixo)}_v(\d+){re.escape(ext)}", p.name))]
    return Path(pasta) / f"{prefixo}_v{max(nums, default=0) + 1:02d}{ext}"


def tc(seg):
    seg = max(0.0, float(seg))
    return "%02d:%04.1f" % (int(seg // 60), seg % 60)


def fonte(tamanho=LEGENDA_PX, peso=400):
    from PIL import ImageFont
    f = ImageFont.truetype(str(SERIFA), int(round(tamanho)))
    try:
        eixos = f.get_variation_axes()
        f.set_variation_by_axes([peso if b"Weight" in e["name"] else e.get("default", 100) for e in eixos])
    except Exception:
        pass
    return f


def ler_pixels(caminho, modo):
    """Igual a imread, inclusive para máscaras e logos em caminhos acentuados."""
    import cv2, numpy as np
    try:
        dados = np.fromfile(str(caminho), dtype=np.uint8)
        return cv2.imdecode(dados, modo) if dados.size else None
    except (OSError, cv2.error):
        return None


def ler_imagem(caminho):
    """BGR; aceita caminhos com acento no Windows e HEIC (se a biblioteca estiver instalada)."""
    import cv2
    import numpy as np
    caminho = Path(caminho)
    if caminho.suffix.lower() in (".heic", ".heif"):
        try:
            import pillow_heif
            from PIL import Image, ImageOps
            pillow_heif.register_heif_opener()
            im = ImageOps.exif_transpose(Image.open(caminho)).convert("RGB")
            return cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)
        except ImportError:
            sys.exit("Foto HEIC sem a biblioteca para abrir (pillow-heif). Exporte a foto como JPG.")
    dados = np.fromfile(str(caminho), dtype=np.uint8)
    img = cv2.imdecode(dados, cv2.IMREAD_COLOR)
    if img is None:
        sys.exit("Não consegui abrir a imagem %s" % caminho)
    try:  # foto de celular vem "deitada" com a orientação gravada no arquivo
        from PIL import Image, ImageOps
        im = Image.open(caminho)
        if im.getexif().get(274, 1) != 1:
            img = cv2.cvtColor(np.array(ImageOps.exif_transpose(im).convert("RGB")), cv2.COLOR_RGB2BGR)
    except Exception:
        pass
    return img


def normalizar(texto):
    import unicodedata
    t = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in t if c.isalnum())


def salvar_imagem(arquivo, imagem, params=None):
    # imwrite pode falhar silenciosamente em caminhos com acentos no Windows.
    import cv2
    ok, data = cv2.imencode(Path(arquivo).suffix, imagem, params or [])
    if not ok:
        raise ValueError("Falha ao codificar prévia")
    Path(arquivo).write_bytes(data.tobytes())
    return True


def sondar_ffmpeg(caminho):
    """Leitura local para sessões com FFmpeg e sem ffprobe nem PyAV."""
    import re
    from fractions import Fraction
    proc = subprocess.run([ffmpeg(), "-nostdin", "-hide_banner", "-i", str(Path(caminho).resolve())],
                          stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    cab = proc.stderr.decode("utf-8", errors="replace")
    d = re.search(r"Duration:\s*(\d+):(\d+):([0-9.]+)", cab)
    if not d:
        sys.exit("Não consegui ler a duração. Confira o arquivo e se há ffprobe ou PyAV.")
    dur = int(d[1])*3600 + int(d[2])*60 + float(d[3])
    streams = []
    for parte in re.split(r"\n\s*Stream #",cab)[1:]:
        linha = parte.splitlines()[0]
        if "Audio:" in linha:
            streams.append({"codec_type":"audio"})
        if "Video:" not in linha or "(attached pic)" in linha:
            continue
        tam = re.search(r"\b(\d{2,6})x(\d{2,6})\b", linha)
        if not tam:
            sys.exit("Não consegui ler a resolução do vídeo com o FFmpeg da conversa.")
        hz = re.search(r"([\d.]+) fps",linha)
        fps = Fraction(hz[1] if hz else "30").limit_denominator(1001)
        rot = re.search(r"(?:rotation of|rotation|rotate)\s*:?\s*(-?[\d.]+)", parte)
        tr = next((x for x in ("arib-std-b67","smpte2084") if x in linha),"")
        streams.append(dict(codec_type="video", width=int(tam[1]),height=int(tam[2]),
            avg_frame_rate=f"{fps.numerator}/{fps.denominator}",color_transfer=tr,
            side_data_list=[{"rotation":int(round(float(rot[1]))) if rot else 0}]))
    if not streams:
        sys.exit("Não encontrei áudio nem vídeo para montar.")
    return {"streams":streams, "format":{"duration":dur}}
