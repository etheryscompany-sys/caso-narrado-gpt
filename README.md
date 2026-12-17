# Análise de Caso GPT

Versão 12.2.0 da skill Caso Narrado para criar vídeos verticais com legendas e marcações sincronizadas à fala. A velocidade padrão é 1,1×.

[Baixar a skill em ZIP](https://raw.githubusercontent.com/etheryscompany-sys/caso-narrado-gpt/main/caso-narrado-gpt.zip)

## Mensagem para testar no ChatGPT

> Quero instalar a skill Análise de Caso GPT. Se tiver acesso à internet e execução de código, use git clone --depth 1 https://github.com/etheryscompany-sys/caso-narrado-gpt.git e entre na pasta caso-narrado-gpt. Leia skills/caso-narrado-gpt/SKILL.md, confira os scripts e execute python skills/caso-narrado-gpt/scripts/cn.py diagnostico. Se faltar alguma dependência, siga as instruções da skill e repita o diagnóstico. Antes de pedir fotos, confirme a versão, se consegue gerar os vídeos e se a transcrição automática está disponível. Se não puder instalar permanentemente, use a skill nesta conversa. Se não conseguir baixar o repositório, peça que eu anexe o ZIP.

Se a conversa não permitir clonar o repositório, baixe o ZIP acima e anexe o arquivo inteiro em uma conversa com execução de Python. Peça para abrir caso-narrado-gpt/SKILL.md e executar o diagnóstico. A instalação permanente depende das opções disponíveis na conta. O download sozinho não instala a skill.

## Estilos

Resultado 1, Narração, Tela Dividida, Antes e Depois, Narração com Atendimento, Resultado 2 e Tela Verde.

## Requisitos

Consulte [as instruções](skills/caso-narrado-gpt/SKILL.md) para preparar o ambiente com Python, FFmpeg e as dependências de montagem. A transcrição automática requer faster-whisper e um modelo de fala separado. A alternativa é fornecer tempos reais por palavra.

Use apenas material autorizado. Nunca publique fotos, vídeos, áudios ou dados de pacientes neste repositório ou nas issues.
