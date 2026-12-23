# Créditos

- **EB Garamond** (fonte da legenda): Georg Duffner, Octavio Pardo e colaboradores. Licença SIL Open Font License 1.1 (permite uso e venda). Texto da licença em `assets/OFL-EBGaramond.txt`.
- **Whisper** da OpenAI, **whisper.cpp** e musl para transcrição dentro da sessão. Licenças e origem em `offline/LEIA-ME.md`. O suporte opcional a faster-whisper preserva os modelos locais disponíveis.
- **OpenCV, NumPy, Pillow, pillow-heif**: Apache-2.0 / BSD / HPND / BSD.
- **FFmpeg**: usado como programa externo (a pessoa já o tem ou a skill o instala).
- O achador de perfil (`scripts/perfil.py`) e o desenho dos traços (`scripts/tracos.py`) são código próprio desta skill.
- O vídeo usado para estudar o ritmo e a lógica (modelo de outro criador) foi só estudado para entender a estrutura;
  nada dele (imagem, voz, texto, marca) está nesta skill.
- **MediaPipe Face Landmarker** (`assets/face_landmarker.task`, detector de pontos do rosto para fotos de frente e de ¾): Google, licença Apache-2.0.
- **MediaPipe Selfie Multiclass Segmentation** (`selfie_multiclass_256x256.tflite`, recorte da profissional nos tipos canto e cartão; incluído no pacote GPT): Google, licença Apache-2.0 (cartão do modelo do Google).
- **Open Sans** (legenda dos tipos canto e cartão): Steve Matteson. Licença SIL Open Font License 1.1. Texto em `assets/OFL-OpenSans.txt`.
- **Newsreader Italic** (`assets/Newsreader-Italic.ttf`, o itálico serifado do tipo cartão): Production Type. SIL OFL 1.1, texto em `assets/OFL-Newsreader.txt` (copiada da skill video-falado).
- **Inter Tight** (`assets/InterTight.ttf`, título dos tipos cartão e simetria e toda a letra reta do tipo simetria): Rasmus Andersson e colaboradores. SIL OFL 1.1, texto em `assets/OFL-InterTight.txt`.
- **Caso Serif Italic** (`assets/CasoSerif-Italic.ttf`, o itálico do tipo simetria): versão modificada da Newsreader Italic (Production Type), fixada no corte de título (tamanho óptico 72, peso 500) e estreitada para 80% da largura. Continua sob a SIL OFL 1.1 (`assets/OFL-Newsreader.txt`); a Newsreader não tem nome reservado, mas a versão modificada leva outro nome para não ser confundida com a original.
- `assets/camera_mao.json`: números do movimento de câmera (deslize, giro, escala) medidos no fundo do vídeo de estudo, quadro a quadro. Só números: nenhuma imagem, voz ou texto do vídeo.
- `scripts/alvo.py`, o enquadramento pelo rosto e o traço tracejado: copiados da skill antes-depois (mesmo autor).

## Componentes opcionais para Linux

Veja as versões, fontes e licenças em `offline/LEIA-ME.md`. O arquivo inclui os avisos de licença das bibliotecas de apoio ao detector e ao recorte.
