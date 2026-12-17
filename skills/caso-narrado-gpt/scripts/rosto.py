"""Pontos do rosto (478, MediaPipe Face Landmarker) para fotos e quadros de FRENTE ou de 3/4.

É o mesmo detector da skill irmã antes-depois, copiado para cá (assets/face_landmarker.task, Apache-2.0). Ele acha o
rosto até uns 60 graus de giro; no perfil puro (90 graus) não acha, e aí quem trabalha é perfil.py (pela silhueta).

  rosto.py <foto ou vídeo> [--t segundos]   imprime o giro e grava <arquivo>.rosto.png com os pontos, para conferir
"""
import os
import sys
import types
from contextlib import contextmanager
from pathlib import Path

import cv2
from comum import salvar_imagem
import numpy as np

MODELO = Path(__file__).resolve().parent.parent / "assets" / "face_landmarker.task"
_det = None

# lados do rosto na numeração do MediaPipe ("R" = lado direito DA PESSOA)
OVAL = {"R": [234, 93, 132, 58, 172, 136, 150, 149, 176, 148, 152],
        "L": [454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152]}
OLHO = {"R": (33, 133), "L": (263, 362)}          # canto de fora, canto de dentro
SOB_OLHO = {"R": [117, 118, 101], "L": [346, 347, 330]}
TEMPORA = {"R": [127, 162, 21], "L": [356, 389, 251]}
SOBRANCELHA = {"R": [46, 70], "L": [276, 300]}   # cauda da sobrancelha
BOCA = {"R": 61, "L": 291}


@contextmanager
def calado():
    """O MediaPipe escreve avisos no stderr do sistema; aqui eles somem (a pessoa não precisa ver)."""
    try:
        nulo = os.open(os.devnull, os.O_WRONLY)
        copia = os.dup(2)
        os.dup2(nulo, 2)
    except Exception:
        yield
        return
    try:
        yield
    finally:
        os.dup2(copia, 2)
        os.close(copia)
        os.close(nulo)



def achar(bgr):
    """(pontos 478x3 em px da imagem, giro em graus) ou (None, None). Giro: 0 = de frente; o sinal diz para que lado
    da tela o nariz aponta (negativo = esquerda)."""
    global _det
    for n in ("matplotlib", "matplotlib.pyplot"):  # o mediapipe importa o matplotlib só para desenhar
        sys.modules.setdefault(n, types.ModuleType(n))
    with calado():
        import mediapipe as mp
        from mediapipe.tasks import python as mpt
        from mediapipe.tasks.python import vision
        if _det is None:
            # o modelo entra como bytes: no Windows, caminhos com acento não abrem pelo mediapipe
            op = vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_buffer=MODELO.read_bytes()),
                                              num_faces=1, min_face_detection_confidence=0.3,
                                              min_face_presence_confidence=0.3, output_facial_transformation_matrixes=True)
            _det = vision.FaceLandmarker.create_from_options(op)
        h, w = bgr.shape[:2]
        rgb = np.ascontiguousarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
        res = _det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
    if not res.face_landmarks:
        return None, None
    R = np.array(res.facial_transformation_matrixes[0])[:3, :3]
    P = np.array([[p.x * w, p.y * h, p.z * w] for p in res.face_landmarks[0]], dtype=np.float64)
    giro = float(np.degrees(np.arctan2(R[0, 2], R[2, 2])))
    # o sinal pelo próprio desenho: o nariz fica do lado para onde o rosto vira
    meio = (P[234, 0] + P[454, 0]) / 2
    giro = abs(giro) * (-1.0 if P[1, 0] < meio else 1.0)
    return P, giro


def lado_visivel(P):
    """O lado do rosto que fica mais perto da câmera ('R' ou 'L', da pessoa) e para onde o nariz aponta na tela."""
    nariz_esq = P[1, 0] < (P[234, 0] + P[454, 0]) / 2
    # nariz para a esquerda da tela: a pessoa vira para a direita dela; o lado que aparece é o esquerdo dela (L)
    return ("L" if nariz_esq else "R"), ("esquerda" if nariz_esq else "direita")


def ficha(P, giro):
    """O que vai para pontos.json: os 478 pontos (x, y, e a profundidade em "z") e um resumo para o ChatGPT ler."""
    lado, olhando = lado_visivel(P)
    u = float(np.linalg.norm(P[OLHO[lado][0], :2] - P[OLHO[lado][1], :2]))  # largura do olho visível
    return {"tipo": "malha", "giro": round(giro, 1), "lado": lado, "olhando": olhando, "u": round(u, 1),
            "D": round(float(np.hypot(*(P[152, :2] - P[2, :2]))), 1),  # do pé do nariz ao fundo do queixo
            "malha": [[round(float(x), 1), round(float(y), 1)] for x, y in P[:, :2]],
            "z": [round(float(z), 1) for z in P[:, 2]]}  # profundidade: diz o lado e o quanto o rosto está virado


def quadro_de(video, t):
    cap = cv2.VideoCapture(str(video))
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000.0)
    ok, f = cap.read()
    cap.release()
    return f if ok else None


def melhor_quadro(video, giro_min=12.0, giro_max=62.0, passo=0.2):
    """O quadro mais parado, com o rosto achado e virado (3/4), de um vídeo. Devolve (t, bgr, P, giro) ou None.
    Parado = pouca diferença para os vizinhos (sem fala, sem mão passando); prefere o rosto mais virado dentro da faixa,
    porque é o 3/4 que mostra malar e mandíbula."""
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    pulo = max(1, int(round(passo * fps)))
    cands, ant, i = [], None, 0
    while i < n:
        cap.set(cv2.CAP_PROP_POS_FRAMES, i)
        ok, f = cap.read()
        if not ok:
            break
        ok2, f2 = cap.read()
        mov = float(np.mean(cv2.absdiff(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), cv2.cvtColor(f2, cv2.COLOR_BGR2GRAY)))) if ok2 else 9.0
        cands.append((i / fps, f, mov))
        i += pulo
    cap.release()
    melhores = []
    for t, f, mov in cands:
        P, g = achar(f)
        if P is None or not (giro_min <= abs(g) <= giro_max):
            continue
        boca = np.linalg.norm(P[13, :2] - P[14, :2]) / (np.linalg.norm(P[61, :2] - P[291, :2]) + 1e-9)  # boca aberta = falando
        olhos = min(np.linalg.norm(P[159, :2] - P[145, :2]), np.linalg.norm(P[386, :2] - P[374, :2]))
        u = np.linalg.norm(P[33, :2] - P[133, :2]) + 1e-9
        nota = mov * 1.0 + boca * 25.0 + (6.0 if olhos / u < 0.18 else 0.0) - abs(g) * 0.04
        melhores.append((nota, t, f, P, g))
    if not melhores:
        return None
    nota, t, f, P, g = min(melhores, key=lambda x: x[0])
    return t, f, P, g


def testas(video, passo=0.2):
    """14/12: onde está a testa (ponto 10) de quem fala ao longo do vídeo: [segundo, y em px] a cada 0,2 s. É com
    isto que o enquadramento de baixo "assiste" o vídeo e acompanha quando ela se mexe (ver render._topos_por_plano)."""
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    pulo = max(1, int(round(passo * fps)))
    out, i = [], 0
    while cap.grab():
        if i % pulo == 0:
            ok, f = cap.retrieve()
            P = achar(f)[0] if ok else None
            if P is not None:
                out.append([round(i / fps, 3), round(float(P[10, 1]), 1)])
        i += 1
    cap.release()
    return out


def conferir(bgr, P, destino):
    im = bgr.copy()
    lado, _ = lado_visivel(P)
    for i, (x, y, _) in enumerate(P):
        cv2.circle(im, (int(x), int(y)), 1, (0, 255, 0), -1)
    for nome, idx in (("oval", OVAL[lado]), ("olho", OLHO[lado]), ("sob", SOB_OLHO[lado]), ("tempora", TEMPORA[lado])):
        for i in idx:
            cv2.circle(im, (int(P[i, 0]), int(P[i, 1])), 5, (0, 200, 255), -1)
    x0, y0 = P[:, :2].min(0) - 80
    x1, y1 = P[:, :2].max(0) + 80
    corte = im[max(int(y0), 0):int(y1), max(int(x0), 0):int(x1)]
    salvar_imagem(str(destino), cv2.resize(corte, None, fx=900 / corte.shape[0], fy=900 / corte.shape[0]))


if __name__ == "__main__":
    for fl in (sys.stdout, sys.stderr):
        try:
            fl.reconfigure(encoding="utf-8")
        except Exception:
            pass
    arq = Path(sys.argv[1])
    if arq.suffix.lower() in {".mp4", ".mov", ".m4v", ".mkv", ".webm"}:
        if "--t" in sys.argv:
            t = float(sys.argv[sys.argv.index("--t") + 1])
            f = quadro_de(arq, t)
            P, g = achar(f)
        else:
            r = melhor_quadro(arq)
            if r is None:
                sys.exit("Nenhum quadro com o rosto de 3/4 neste vídeo.")
            t, f, P, g = r
        print("quadro em %.2f s" % t)
    else:
        f = cv2.imdecode(np.fromfile(str(arq), np.uint8), cv2.IMREAD_COLOR)
        P, g = achar(f)
    if P is None:
        sys.exit("Rosto não achado (perfil puro? use perfil.py).")
    print("giro %.0f graus, lado visível %s" % (g, lado_visivel(P)[0]))
    conferir(f, P, arq.with_suffix(".rosto.png"))
