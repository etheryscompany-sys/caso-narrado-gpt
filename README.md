# Análise de Caso GPT

Versão 13.0.0 da skill Caso Narrado para criar vídeos verticais com legendas e marcações sincronizadas à fala. A velocidade padrão é 1,1×.

[Baixar a skill em ZIP](https://raw.githubusercontent.com/etheryscompany-sys/caso-narrado-gpt/main/caso-narrado-gpt.zip)

## Uso no celular

Baixe o ZIP e anexe o arquivo inteiro pelo botão **+** de uma conversa do ChatGPT que aceite arquivos e execute Python. A disponibilidade depende da conversa. Envie esta mensagem junto com o arquivo.

> Quero usar a skill Análise de Caso nesta conversa. Extraia o ZIP que anexei, leia caso-narrado-gpt/SKILL.md e execute python scripts/cn.py diagnostico dentro da pasta caso-narrado-gpt. Confirme a versão 13.0.0 e diga se a montagem e a transcrição automática funcionam aqui antes de pedir minha gravação e as fotos.

## O que muda na versão 13.0.0

- Confira o áudio, o detector facial e o recorte da profissional antes da montagem. Em Linux x86-64 compatível, o pacote inclui componentes para quando faltar MediaPipe.
- Os sete estilos têm conferência de foto, palavra, tempo de desenho e saída de cada marca. O comando `cn.py conferir` cria o relatório na pasta de trabalho do caso.
- A Tela Verde abre com a profissional já presente. A Narração oferece o triângulo compacto da biblioteca. A montagem preserva a duração dos desenhos e pode antecipar a entrada dentro da expressão falada.
- Em uma conversa com limite de execução, repita a etapa de montagem quando aparecer CONTINUA. A leitura de arquivos com acentos e a retomada após mudanças na fala foram revisadas.

## Estilos

Resultado 1, Narração, Tela Dividida, Antes e Depois, Narração com Atendimento, Resultado 2 e Tela Verde.

## Requisitos

Consulte [as instruções](skills/caso-narrado-gpt/SKILL.md) para preparar o ambiente com Python, FFmpeg e as dependências de montagem. O ambiente precisa de NumPy, OpenCV, Pillow e FFmpeg. A transcrição automática requer faster-whisper e um modelo de fala separado. A alternativa é fornecer tempos reais por palavra.

Use apenas material autorizado. Nunca publique fotos, vídeos, áudios ou dados de pacientes neste repositório ou nas issues.
