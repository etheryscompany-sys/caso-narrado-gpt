# Componentes para uso sem rede

O arquivo linux-x86_64.zip é opcional. Em Linux x86-64 compatível, o script pode extraí-lo para a sessão se faltar o detector. Não inclui o Python, NumPy, OpenCV, Pillow nem FFmpeg. O módulo não usa serviços externos.

- MediaPipe 0.10.33 (Google), absl-py 2.3.1 e FlatBuffers 25.12.19 (Google). Distribuições do PyPI, licença Apache 2.0, sem testes e sem os índices RECORD das rodas. Licença incluída em mediapipe-0.10.33.dist-info/licenses/LICENSE.
- libGLdispatch, libEGL e libGLESv2 de libglvnd 1.7.0-1+b2, Debian trixie amd64. Avisos e licenças em LICENSE-libglvnd.

A seleção de bibliotecas só vale nos processos da skill. Nenhuma foto de teste é distribuída.
