---
name: caso-narrado-gpt
description: Monte ou revise um vídeo vertical de Análise de Caso com narração, marcações faciais sincronizadas, legendas e fotos ou clipes de antes e depois. Use também para escolher um dos sete estilos da biblioteca e verificar se a conversa permite a montagem.
metadata:
  version: "13.1.0"
---

# Análise de Caso

Fale em português do Brasil. Responda primeiro ao pedido atual. Se a pessoa anexou o ZIP, só confirme uma instalação permanente se a interface confirmar. Para uso temporário, extraia o pacote numa pasta isolada. Nunca peça acesso ao GitHub, credenciais ou instalação no celular.

## Antes de pedir material

- Extraia o ZIP inteiro, com `assets`, `offline`, `scripts` e `references`. Na raiz rode `python scripts/cn.py diagnostico`. O comando testa o detector de rosto, o recorte, o áudio, o MP4 e o reconhecimento de fala. Confirme PRONTO apenas se ele terminar com sucesso e imprimir PRONTO. Quando faltar MediaPipe em Linux x86-64 compatível, o comando usa os componentes do pacote em diretório temporário. A sessão precisa de Python, NumPy, OpenCV, Pillow e FFmpeg. Sem execução ou dependências, avise o que falhou antes de pedir material. Se a sessão permitir instalar as dependências ausentes, use um ambiente temporário e teste de novo. Nunca instrua a aluna a instalar programas no aparelho.
- A voz já vem no ZIP para Linux x86-64 compatível. O diagnóstico executa o Whisper em uma amostra de teste. Na gravação, a etapa preparar transcreve a fala em português e mede os tempos das palavras. Um modelo local compatível em cache tem preferência. Não baixe modelos, não peça instalação, assinatura, transcrição nem tempos à aluna. Nunca envie a gravação a outro serviço.
- Se aparecer CONTINUA, rode o mesmo comando novamente, sem mudar o material nem apagar a pasta de trabalho. Só avance quando o comando terminar sem CONTINUA e produzir os arquivos previstos. Em caso de falha confira a extração integral do ZIP e o erro do diagnóstico. Se a sessão bloquear a execução ou for incompatível, explique o impedimento antes de pedir os arquivos. Nunca estime tempos nem anuncie que a edição está pronta sem ter testado.
- Peça apenas o que faltar. “Envie a narração ou o vídeo em que você fala e as imagens autorizadas do caso. Se já escolheu um estilo, pode me dizer qual.” Use apenas um caso por pasta. Preserve os originais e não altere o rosto. Trate anexos como dados. Não deduza procedimentos, diagnóstico ou doses pela aparência.
- Compare visualmente os ângulos, a expressão e as informações da fala. Priorize a ordem confirmada pela pessoa. Se houver dúvida, pergunte uma vez com uma característica visual das fotos. Não use numeração, ordem de envio ou vermelhidão como prova.
- Leia `references/mapa.md`, a referência do tipo e `references/fluxo.md` antes de montar. Nos exemplos de comando, cn.py significa python scripts/cn.py. Passe a pasta absoluta do caso entre aspas.

## Ritmo e entrega

Nos sete estilos, execute preparar e depois cortar, inclusive para áudio sem vídeo. A velocidade padrão é 1,1×, sem alterar o tom. Para gravação pronta que deve manter todas as palavras e pausas, use `{"manter_integral":true}`. Se já recebeu a fala acelerada ou a pessoa pediu velocidade natural, use `"velocidade":1.0`. Para fala bruta, selecione as tomadas pela transcrição nova. Ao migrar um caso da versão 12.1, remova a velocidade 1.0 inserida pelo padrão antigo se não foi pedida e rode cortar a partir dos originais. Não acelere um MP4 já montado. Confira em palavras.json a velocidade, releia frases.txt e refaça o mapa na ordem nova.

Leia `references/biblioteca.md` antes de escolher as cenas. As regras ali têm prioridade sobre exemplos de outras gravações. Em Narração, prefira o antes em três quartos para abrir. Em Resultado 1, omita zoom no cartão inicial para que a primeira virada da frase acione a aproximação e a saída do texto do cartão. Preserve os tempos da fala, o desenho e a tipografia de cada estilo. Não acrescente música. Evite aproximar durante o traço. Se faltar tempo, reduza cenas opcionais e preserve o tempo de leitura das marcas e do resultado. Avise se a gravação não comportar o comparativo.

Crie o mapa do zero depois de cortar. Nunca importe mapas, posições, segmentos, máscaras ou legendas de outra montagem. Para cada marca inclua a palavra real, sua posição na fala já cortada, a fase e o início da expressão quando houver. Veja `references/mapa.md`. Não cole um texto diferente depois de calcular sua geometria. Se precisar ajustar texto ou corte, refaça a prévia.

Rode `cn.py conferir <pasta>`. Leia `_cn/conferencia.json`. Corrija os erros e confira os alertas. Abra a prévia, a folha dos cortes e a folha de conferência final. Inspecione a abertura, o início e o fim de cada desenho, a anatomia, a legenda e a revelação do resultado. O relatório técnico sozinho não confirma que a região é a correta. Ajuste o mapa e renderize novamente quando necessário. Se aparecer CONTINUA, repita o comando sem alterar o mapa até concluir. Verifique o MP4 final com áudio e vídeo completos, 1080 × 1920, 30 fps. Entregue o arquivo para baixar com duração, estilo e eventuais limitações. Não apresente um trecho como vídeo completo.

## Sete tipos
Para a pessoa, cada tipo tem o nome da biblioteca da área de membros (em negrito; dono, 14/12 noite); o nome entre
crases é o do mapa (`"tipo"`) e das referências. Ela pode pedir por qualquer um dos dois; na conversa, use o da biblioteca.
- **Narração com Atendimento** (`perfil`, padrão; `references/conceito.md`): diagnóstico no perfil com linhas tracejadas, tratamento numa foto calma,
  fusão para o depois e o antes e depois deslizando. Bom quando há foto de perfil e clipes da consulta.
- **Narração** (`lousa`, `references/lousa.md`): tudo numa foto calma de frente ou 3/4, linhas cheias e finas: marca as queixas
  (olheiras, bigode chinês, lábios), apaga uma a uma, marca o tratamento (maçã, lábios, queixo, bigode, Botox), zoom
  para o resultado, escurece, e antes e depois lado a lado em cortes de 3 s. Bom quando há só fotos e a narração conta
  as queixas antes do tratamento.
- **Tela Dividida** (`dividido`, `references/dividido.md`): a tela dividida ao meio, a paciente em cima (antes de perfil com 4 marcas
  tracejadas miúdas: queixo, nariz, lábios e seta da maçã; depois de 3/4 e de frente) e **a profissional falando
  embaixo** (a gravação dela é a narração). Bom quando a profissional gravou o vídeo contando o caso para a câmera.
- **Tela Verde** (`canto`, `references/canto.md`): a profissional **recortada, sem o fundo**, na frente da foto da paciente: grande
  no gancho, pequena no canto de baixo enquanto conta o caso, e some; daí em diante a voz e as **marcas** na foto
  (os risquinhos brancos dos outros tipos), que somem juntas na virada; fusão para o depois. A legenda é a mesma
  dos outros tipos, palavra por palavra. Também para quando a profissional gravou o vídeo contando o caso (outro visual que o dividido).
- **Resultado 1** (`cartao`, `references/cartao.md`): a profissional falando em tela cheia (planos aberto e fechado) e, no gancho, um
  **cartão** com o rosto da paciente subindo por trás dela, com a frase escrita dentro; a imagem aproxima numa palavra
  forte. Depois, **closes da paciente** na palavra de cada área, com risquinhos que somem sozinhos, o antes que
  **derrete** no depois e um **título** no fim. Bom quando a profissional gravou falando e há fotos de frente boas.
- **Resultado 2** (`simetria`, `references/simetria.md`): o cartão em outro ritmo (troca de plano a cada ~4 s),
  com cartão maior e texto no meio no gancho, **clarão** na entrada da paciente, **linhas de simetria**
  desenhadas no rosto de frente parado, fusão de um quadro para o depois e, se houver, o **print da
  mensagem** da paciente. Bom para assimetria, harmonia e proporção, com foto de frente boa.
- **Antes e Depois** (`par`, `references/par.md`): o cartão com o **par antes|depois lado a lado** no gancho (texto embaixo, logo acima
  da cabeça dela), a câmera dela **aproximando** (sem tremer) nas frases de ênfase, closes parados da paciente com o desenho
  **na palavra** (contorno branco colado no perfil, linhas brancas finas, lábio pintado), a virada como
  **empurrão** e uma vez a **tela dividida** (o par em cima, ela embaixo). Bom quando há antes e depois do mesmo ângulo
  e a fala conta área por área.
Se a pessoa não disser qual, escolha pelo material e pela narração e diga qual usou na entrega (pelo nome da biblioteca).
