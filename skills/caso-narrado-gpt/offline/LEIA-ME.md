# Componentes para uso sem rede

O ZIP da versão 13.2 traz um ambiente Linux x86-64 próprio. A extração exige uma pasta gravável, execução de binários e bibliotecas de sistema compatíveis. A distribuição inclui as licenças e avisos de cada componente nos respectivos arquivos originais. Consulte deps.json para as origens e os hashes.

- CPython 3.11.18, python-build-standalone da Astral, versão 20261215.
- NumPy 1.26.4, OpenCV Python Headless 4.11.0.86, Pillow 11.3.0, pillow-heif 1.1.1.
- imageio-ffmpeg 0.6.0 com o executável FFmpeg para Linux x86-64.
- MediaPipe 0.10.33 (Google), absl-py 2.3.1 e FlatBuffers 25.12.19 (Google). Distribuições do PyPI, licença Apache 2.0, sem testes e sem os índices RECORD das rodas. Licença incluída em mediapipe-0.10.33.dist-info/licenses/LICENSE.
- libGLdispatch, libEGL e libGLESv2 de libglvnd 1.7.0-1+b2, Debian trixie amd64. Avisos e licenças em LICENSE-libglvnd.

A seleção de bibliotecas só vale nos processos da skill. Nenhuma foto de teste é distribuída.

## Voz offline


Cada ZIP traz um motor Linux x86-64 e um modelo multilíngue. Este pacote inclui Whisper Small Q5_1. Os dados da gravação ficam na sessão. A transcrição usa português, alinhamento de tokens por DTW, pausas do áudio e retomada por bloco. A identificação automática tem margem de erro. Confira a fala antes de finalizar as legendas.

- [whisper.cpp](https://github.com/ggml-org/whisper.cpp/tree/96ec4d9823e9d0211944172da35f9f29134af990), CLI estática em Alpine 3.22, licença MIT em LICENSE-whisper.cpp.txt. CPU x86-64 com AVX2, FMA, F16C, BMI2 e SSE4.2. É necessário poder executar programas na pasta temporária. A licença de musl está em LICENSE-musl.txt.
- [Whisper da OpenAI](https://github.com/openai/whisper), MIT em LICENSE-Whisper.txt. [Pesos em formato GGML](https://huggingface.co/ggerganov/whisper.cpp/tree/5359861c739e955e79d9a303bcbc70fb988958b1). O módulo scripts/voz.py verifica os hashes SHA-256 do programa e dos pesos antes de executar.
- O motor é iniciado em diretório temporário. Não instala componentes globais nem faz downloads. O teste usa um segundo de silêncio, para validar carregamento e inferência. A exatidão de cada transcrição exige conferir o áudio daquele caso.
