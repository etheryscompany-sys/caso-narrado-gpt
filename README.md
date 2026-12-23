# Análise de Caso GPT

Versão 13.1.0 da skill Caso Narrado para criar vídeos verticais com legendas e marcações sincronizadas à fala. A velocidade padrão é 1,1×.

**[Baixar Análise de Caso GPT 13.1.0 completa, 224 MB](https://github.com/etheryscompany-sys/caso-narrado-gpt/releases/download/v13.1.0/caso-narrado-gpt.zip)**

Este é o pacote usado na biblioteca. Ele inclui o Whisper Small para transcrever a gravação em português mesmo quando a sessão do ChatGPT está sem acesso à internet.

## Uso no celular

1. Toque no link acima e aguarde o download terminar.
2. Abra uma conversa do ChatGPT que permita anexos e execução de Python.
3. Toque em **+**, escolha **Arquivos** e anexe o ZIP inteiro da pasta **Downloads**. Envie a mensagem abaixo.
4. Aguarde a confirmação antes de enviar a narração e as fotos autorizadas.

> Quero usar a skill Análise de Caso nesta conversa. Extraia o ZIP completo, leia caso-narrado-gpt/SKILL.md e execute `python scripts/cn.py diagnostico` dentro da pasta caso-narrado-gpt. Use o modelo de voz incluído. Só peça meus arquivos quando aparecer PRONTO com a versão 13.1.0 e a transcrição automática ativa. Se aparecer CONTINUA, repita a mesma etapa até concluir.

Se o navegador descompactar o arquivo, baixe novamente e selecione o ZIP pelo botão **+**, sem abri-lo. Não é preciso instalar programas no celular.

## O que muda na versão 13.1.0

- O ZIP inclui a transcrição automática em português com horários por palavra, mesmo em sessões compatíveis sem internet. O diagnóstico executa o motor. Se a transcrição imprimir CONTINUA, a skill retoma o trabalho ao repetir o comando.
- Confira o áudio, o detector facial e o recorte da profissional antes da montagem. Em Linux x86-64 compatível, o pacote inclui componentes para quando faltar MediaPipe.
- Os sete estilos têm conferência de foto, palavra, tempo de desenho e saída de cada marca. O comando `cn.py conferir` cria o relatório na pasta de trabalho do caso.
- A Tela Verde abre com a profissional já presente. A Narração oferece o triângulo compacto da biblioteca. A montagem preserva a duração dos desenhos e pode antecipar a entrada dentro da expressão falada.
- Em uma conversa com limite de execução, repita a etapa de montagem quando aparecer CONTINUA. A leitura de arquivos com acentos e a retomada após mudanças na fala foram revisadas.

## Estilos

Resultado 1, Narração, Tela Dividida, Antes e Depois, Narração com Atendimento, Resultado 2 e Tela Verde.

## Requisitos

Consulte [as instruções](skills/caso-narrado-gpt/SKILL.md) para preparar o ambiente com Python, FFmpeg e as dependências de montagem. O ambiente precisa de NumPy, OpenCV, Pillow e FFmpeg. A transcrição incluída requer Linux x86-64 compatível com AVX2, FMA, F16C, BMI2, SSE4.2 e permissão para executar o motor temporário. Essa exigência vale para o ambiente da conversa. A aluna só anexa o ZIP e, após a confirmação, os arquivos do caso. Se a sessão já possui um modelo compatível de faster-whisper, a skill pode usá-lo. Confira as palavras da gravação antes de finalizar as legendas.

Para distribuição, use o [ZIP completo do lançamento 13.1.0](https://github.com/etheryscompany-sys/caso-narrado-gpt/releases/download/v13.1.0/caso-narrado-gpt.zip). O arquivo menor da raiz do repositório é a edição compacta com Whisper Base e pode cometer mais erros. Para gerar o ZIP completo com Whisper Small, o responsável pela distribuição usa `python tools/empacotar.py DESTINO.zip`. Cada versão funciona sozinha. Veja [os componentes](skills/caso-narrado-gpt/offline/LEIA-ME.md).

Use apenas material autorizado. Nunca publique fotos, vídeos, áudios ou dados de pacientes neste repositório ou nas issues.
