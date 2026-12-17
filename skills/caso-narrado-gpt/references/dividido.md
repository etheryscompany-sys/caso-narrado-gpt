# Tipo "dividido" (terceira referência, medida em 11/12/2026)

Vídeo de 51,4 s, 30 fps, 1.541 quadros, medido quadro a quadro nas duas metades. A tela é **dividida ao meio**: em
cima a paciente (fotos de antes e depois), embaixo **a profissional falando para a câmera** (o vídeo dela; o som dele é a
narração). Legenda de uma palavra, mesma serifa branca. O modelo é exemplo de lógica: texto e tempos vêm sempre da fala nova.

## A tela
- Emenda a 50,5% da altura (647 de 1280), sem linha nem borda: a foto de cima ocupa 1080×970, o vídeo de baixo 1080×950.
- **Legenda** centrada na largura, na foto de cima, logo acima da emenda (a perna do "g" a 4 px da linha; dono,
  14/12: mais baixa que no modelo, para não cobrir as marcas, e fora do corte, onde ficaria difícil de ler). Tamanho
  igual ao dos outros tipos (altura das letras altas: 33 px a 720 = 49 px a 1080). Cada palavra entra no começo dela
  (mediana 0,007 s) e **some nas pausas** (quando a palavra acaba e a próxima demora mais de ~0,1 s).
- **Música** baixinha por baixo da voz (nas pausas fica ~8 dB abaixo da fala). Só entra se a pessoa mandar a música.

## Embaixo: a profissional
- Aberto = o vídeo dela na largura toda (rosto testa-queixo ~0,31 da altura da metade, queixo a ~0,48); fechado =
  ×1,12–1,16 (1,14). Centro fixo no meio do quadro, sem seguir o rosto, sem movimento de câmera. Desde 14/12 a troca
  anda suave em volta do corte e quem gravou de perto aproxima menos (`references/cartao.md`, última seção).
- **7 cortes**: 5 **visíveis**, com troca de aproximação aberto ↔ fechado, entre uma ideia e outra, e 2
  **escondidos**, sem troca, dentro da mesma frase. A fala toda vai a **1,1×**. Quando e onde cortar: seção abaixo.

## Quando cortar e quando não cortar (a edição do modelo, medida no bruto)
O modelo 4 é a edição publicada de uma gravação bruta que temos inteira (4 min 18 s → 51 s). Alinhando o som dos dois,
saiu a lista exata do editor, quadro a quadro. Estas são as regras que ele seguiu; servem para qualquer gravação inteira.
Os exemplos abaixo contam o que aconteceu naquela gravação sem as frases dela: a sua é outra, decida pelo `frases.txt`.

**O que fica (leia `_cn/frases.txt` inteiro, do começo ao fim, antes de decidir):**
1. **De cada frase do roteiro, fica a última versão completa.** Na gravação do modelo, 4 frases foram repetidas, de 2 a
   8 vezes cada, às vezes com palavras um pouco diferentes; nas 4 ficou a última inteira. Vale até para a abertura:
   ela ensaiou duas perguntas de abertura diferentes e ficou a última gravada. Recomeço que para no meio (só o começo
   da frase e silêncio) não é versão completa. Pedaço que só existe numa versão antiga se perde junto com ela (o editor
   não remendou: um detalhe que ela só disse numa tomada velha saiu junto).
2. **`↻ fNNN` é só pista**: marca frase com muitas palavras iguais a outra mais adiante. Confira se é mesmo a mesma frase
   do roteiro: uma frase que conta o que foi feito e outra que mostra o resultado podem repetir palavras ("maçã do
   rosto", "top model") e ser frases diferentes, e as duas ficam.
3. **Sai tudo o que não é roteiro**: conversa com quem filma ("tem alguma frase de início?", "vamos de novo", "ficou
   travado", "peraí", "legal?", "obrigada", "vou para a foto dela"), perguntas para ela, ajeitar a câmera, "um, dois…".
   O fechamento dito para quem assiste ou para a paciente ("amo ver suas fotos…", "fica a dica") é roteiro e fica.
4. **Uma frase pode juntar duas tomadas** quando só o fim foi refeito. No modelo: uma lista de resultados foi dita uma
   vez só até a metade; ela parou, refez o fim 3 vezes, e ficou a metade + a última versão do fim. Emenda no silêncio
   entre as duas partes, **escondida** (`"junto"` no cortes.json).
5. **A última versão fica inteira por dentro**: o editor não limpa o ritmo dela (pausas de até ~0,5 s entre itens da
   lista e entre frases ficam; um "já já vocês vão ver" no meio fica).
6. Palavras com duração quase zero, todas no mesmo instante, são transcrição fantasma (não estão no som): não entram na
   decisão e a etapa cortar não as usa para medir a emenda.

**Por que cada corte é visível ou escondido (o macro):** o roteiro tem passos — gancho (a pergunta), a queixa da
paciente, o protocolo, o resultado, os pontos do resultado, o fechamento. **Corte visível = troca de passo** (troca a
aproximação: o olho aceita o pulo porque a ideia mudou). **Corte escondido = dentro do mesmo passo**: no modelo, um
juntou duas tomadas da mesma lista ("…com o nariz. | Maçã do rosto…") e o outro tirou 0,4 s de hesitação no meio de
uma frase ("…com o resultado e | cada dia mais linda"). O que saiu em cada corte do modelo: tomadas incompletas e conversa
(antes do gancho e antes da queixa, 60 s), "vou pra foto dela… não, não" (antes do protocolo), "legal? obrigada" (antes
do resultado), uma tomada que parou em "peraí" (antes dos pontos), tomadas da maçã e conversa (escondido), conversa
(antes do fechamento).

**Onde e como cortar (o micro, medido quadro a quadro nos 8 trechos; a etapa cortar já faz):**
- **Escondido** só se a cabeça quase não mexe entre os dois quadros (modelo: 1,4% e 2,5% da largura); a etapa cortar
  mede e, acima de 4%, vira visível.
- **Silêncio dentro do que fica**: até 0,55 s fica inteiro (no modelo ficaram 11, de 0,15 a 0,53 s); maior vira ~0,2 s
  com corte escondido (um de 0,59 s virou 0,19 s).
- **Saída — no fim da voz, sem mostrar ela saindo da pose.** Quem fala termina a frase e logo relaxa: vira a cabeça,
  mexe a mão. Se ela fica parada, o modelo espera a voz acabar de vez (3 cortes). Se ela começa a se mexer durante o
  finalzinho da voz, o modelo corta ali, no último quadro antes do movimento, e sacrifica a cauda fraca da sílaba
  (3 cortes) — mas nunca antes de acabar a parte forte da palavra. Mostrar o começo de um movimento que é cortado
  é o pulo que se vê ("a mão sobe e some").
- **Entrada — ~0,06 s antes da primeira sílaba, depois da respiração** (a respiração fica de fora). Exceção: se ela faz
  um gesto grande antes de falar (no modelo, a mão subindo antes de "Olhe nesse resultado"), entra com ela ainda
  parada, para o gesto aparecer inteiro — entrar no meio do gesto também é pulo. Mexer a cabeça ao respirar não conta.
- **Corte escondido = corte na ação**: no "…nariz. | Maçã do rosto…" o modelo sai quando a mão começa a subir e volta
  quando a mão começa a subir na outra tomada; o movimento contínuo esconde o pulo. No outro escondido ela está parada
  nos dois lados, na mesma posição.
- **Piscada e boca aberta no corte não importam** (3 das 7 entradas do modelo são de olho fechando); movimento importa.
- **Velocidade 1,1×** (medido 1,099), tom da voz igual, **cada trecho acelerado sozinho** com o tamanho exato: acelerar
  a fala já emendada mistura os dois lados da emenda e engasga (v02, 11/12).
- O modelo não é perfeito: na entrada do protocolo ele comeu metade do "No" de "No protocolo"; a skill não copia isso
  (entra antes da sílaba).

**Conferir depois do corte:** abra `_cn/cortes_conferir.jpg` (3 quadros antes e 3 depois de cada corte: o escondido
não pode mostrar pulo de cabeça) e releia `_cn/frases.txt` cortado como se estivesse ouvindo: frase sem sentido,
repetida, sem começo ou cortada no meio? Ajuste o cortes.json e corte de novo. **Os números do cortes.json são sempre os
do bruto**: depois do primeiro corte eles estão em `_cn/frases_bruto.txt` (o `frases.txt` passa a ser o do corte).

## Em cima: a paciente
| Trecho | Foto | Câmera |
|---|---|---|
| 0–28,0 s | antes de **perfil puro**, olhando para a esquerda, nariz a 14% da largura | parada; D (pé do nariz ao fundo do queixo) = 20% da altura da metade (198 px a 1080) |
| 28,0 s | corte seco junto com o corte de baixo, ~0,3 s antes de "Olhe nesse resultado" | |
| 28,0–32,1 | depois de 3/4 | aproxima 1,00 → 1,13 |
| 32,1–35,1 | depois de frente; entra **3 quadros depois** do corte de baixo (31,97 → 32,07, já no "Como"). A virada do antes para o depois (28,0) vai junto com o corte de baixo; a troca entre duas fotos do depois vem logo atrás | aproxima 1,00 → 1,15 |
| 35,1–37,8 | depois de 3/4 do outro lado | aproxima 1,00 → 1,07 |
| 37,8–38,3 | **escurece até o preto e volta**, só em cima: 7 quadros descendo, **1 quadro preto puro**, 7 subindo (nunca 2 quadros quase pretos) | na frase "queixo alinhado com o lábio..." |
| 38,3–40,8 | antes de perfil de novo, outra foto, mais perto (rosto 0,51 da metade), **sem marcas** | parada |
| 40,8–41,3 | **fusão alinhada pelo olho** para o depois de 3/4: o antes cresce um pouco enquanto some (16 quadros; o depois entra rápido nos 2 primeiros, segue reto e fecha rápido no fim: curva em render.py) | na palavra "realçada" |
| 41,3–51,4 | depois de 3/4, rosto 0,51 da metade | parada até o fim |

Enquadramento das fotos de cima (fração da altura da metade): perfil 0,43 testa-queixo com queixo a 0,67; 3/4 e frente
0,42–0,52 com queixo a 0,66–0,76.

## As marcas (só no antes de perfil, de 13,0 a 28,0 s)
Tracejado **branco, bem fino e miúdo**: a 720, risco de ~4,5 px, vão de ~2,3 px, espessura ~1,7 px (a 1080: risco 6,5,
vão 3,5, espessura 2,4). Cada marca se desenha como caneta e fica até o corte para o depois. Medidas em D.

| Marca | Desenho | Quando (fala do modelo) | Duração |
|---|---|---|---|
| queixo | da frente do queixo (logo abaixo do lábio de baixo), ~0,1 D fora da pele, contorna o fundo do queixo e segue pela borda de baixo da mandíbula até ~0,8 D atrás do fundo do queixo | começa 0,6 s antes de "realçar o seu queixo" | 1,0 s |
| nariz | do alto do nariz (entre os olhos), ~0,1 D à frente da pele, desce pelo dorso, contorna a ponta e volta por baixo dela | começa 0,3 s antes de "empinar o seu nariz" | 1,6 s |
| labios | borda de cima do lábio superior, da frente até o canto da boca, e borda de baixo do lábio inferior | na palavra "lábios" | 0,9 s |
| maca | **seta**: começa abaixo do olho (~0,5 D abaixo do canto de fora), vai para trás quase reta e sobe em curva até a têmpora, na altura do olho; ponta de seta aberta no fim | na palavra "realçar a maçã" | 0,95 s |

Ordem do modelo: queixo → nariz → lábios → maçã, cada uma na sua palavra; nada é apagado (somem no corte).

**Além do modelo (dono, 14/12):** a queixa também ganha marca (no modelo só o protocolo marcava) e qualquer área dita
ganha a sua: as que não são de perfil vão na foto de frente ou de 3/4 na metade de cima (ver "Marcas em todos os
tipos", na SKILL.md). O traço continua o do modelo: tracejado branco, fino e miúdo.

**Cabeça inteira (dono, 14/12), sozinho, sem nada no mapa:**
- Foto de frente ou 3/4 de perto (pelo queixo do modelo a cabeça não cabia): o rosto inteiro com o queixo acima da
  legenda e, se couber, o cabelo inteiro com folga; não cabendo os dois, sai só o alto do cabelo. Nada de pescoço
  sobrando, e a aproximação lenta fica pequena (6%). Foto na distância do modelo: como o modelo.
- Quem fala embaixo: a skill assiste a gravação (a testa a cada 0,2 s) e, em cada plano, entre duas trocas de
  aproximação, desce a imagem o bastante para a cabeça caber onde ela sobe e fica. Pulo curto e pequeno passa. Dentro
  do plano nada aproxima, afasta ou anda; a mudança cai na troca, onde não aparece. Gravação na distância do modelo:
  nada muda.

## Fotos que o modelo usa
Antes de perfil puro (com as marcas) e, se houver, um segundo antes de perfil mais perto; depois de 3/4 dos dois
lados e de frente. Falta algum ângulo: adapte com o que houver (o que importa é o estilo).

## Como pedir
O vídeo da profissional na pasta como `fala.mov` (ou `narracao.mov`), bruto e inteiro. `cn.py preparar` (gravação bruta
é transcrita por pedaços: de uma vez, o transcritor deslocou uma tomada inteira 10–15 s), depois `_cn/cortes.json` com
as regras acima + `cn.py cortar`, conferência, depois o mapa com `"tipo": "dividido"` no tempo da fala cortada. Cenas
como nos outros tipos, só para a metade de cima. Exemplo e opções em `references/mapa.md` (seção "tipo dividido").

## Medidas que a montagem usa (render.py)
Emenda a 970 px (de 1920). Perfil: `CAMERA_PERFIL_DIV` (D 198, nariz 14% x 44%), tamanho pelo alto do nariz ao queixo
(no teste de 11/12 o terço de baixo sozinho deixou o rosto 30% maior que o do modelo). Embaixo: rosto 0,31 da metade,
queixo a 0,485, fechado x1,14, troca só nos cortes visíveis (`trocas` em fala.json). `fala.mp4` fica cortado na
velocidade normal e a montagem acelera escolhendo o quadro, presa ao trecho: o corte da imagem e a troca de
aproximação caem no mesmo quadro. Fusão de 16 quadros (curva do modelo) com o antes crescendo 12%; preto de 7 + 1 + 7. Legenda: base a 0,477 da altura, some em pausa
maior que 0,12 s. Tracejado: risco 6,5, vão 3,5, espessura 2,4 (a 1080).
