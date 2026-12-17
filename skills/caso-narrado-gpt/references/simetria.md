# Tipo simetria (sexta referência, medida em 11/12/2026)

Modelo: Reels de 45,5 s da mesma série do modelo do tipo cartão (mesma criadora, mesmas letras), caso de paralisia
facial. Medido quadro a quadro (23,976 por segundo, 1091 quadros). É o tipo **cartão com outro ritmo e três efeitos
novos**: o clarão na entrada da paciente, as linhas de simetria presas ao rosto e a mensagem da paciente. Tudo o que não
está aqui é igual ao `references/cartao.md` (planos dela, caso ao lado dela, risquinhos por área, legenda fixa).

## O vídeo, do começo ao fim

| Momento | O que acontece | Na skill |
|---|---|---|
| Gancho (0–6 s) | Ela de longe; um cartão **maior** sobe por trás dela (0,69 da largura, topo a 0,117) com o rosto da paciente; o texto fica **no meio** do cartão e troca em **pedaços inteiros** de 1 a 3 palavras ("Essa é a paciente" / "e como ela" / "voltou" / "a ter *esperança*"). Ela **anda até a câmera**: o rosto cresce x1,37 em 2 s e para. | primeira cena com `"cartao"`; câmera na mão sozinha (abaixo); a foto do cartão mostra a **cabeça inteira**, com folga e **o rosto no meio**, e o cartão segue o fundo bem suave |
| Ela fala | **Câmera na mão** (medida no FUNDO, quadro a quadro, com ela tapada): desliza devagar, gira até ~2°, treme 1 a 4 px 2 a 3 vezes por segundo; zoom de verdade só no plano em pé. O rosto crescer no gancho e no fim é ela **andando** até a câmera. Troca de plano a cada ~3,8 s (no cartão, 5,4 s). | **parada, sem a câmera na mão** (dono, 14/12 noite). Antes: cada plano recebe um trecho do movimento real do modelo e o zoom mínimo para não mostrar borda; cada troca de plano recomeça. Com o caso ao lado, o **cartão segue o fundo bem suave**: só o deslize lento (média de 0,5 s para cada lado), sem a tremida e sem girar (o modelo deixa o cartão parado; aqui ele aparece mais vezes e parado parecia colado; seguindo a tremida ficou ruim; dono, 12/12) |
| A paciente que mostra o problema | **Clarão**: o 1º quadro entra muito claro e volta ao normal em 6 quadros (0,25 s); corte seco, sem som | `"entra": "clarao"` |
| Close de frente | **Linhas de simetria**: uma linha pontilhada no meio do rosto desce da testa ao queixo (0,5 s), depois dois arcos finos em U (um sob os olhos, de têmpora a têmpora; outro passando no lábio de baixo), cada um da esquerda para a direita em ~0,4 s. O rosto **se afasta devagar** (x1,38 até x1,0). As linhas ficam até o corte, presas ao rosto. | `"linhas": true` na cena da foto de frente (com `"entra": "clarao"`); aqui a foto fica **parada** (o dono prefere o desenho sem zoom). **Só em foto de frente** (14/12, dono): as linhas comparam um lado do rosto com o outro, e no 3/4 isso não dá; num 3/4 a skill não desenha as linhas |
| Áreas tratadas | risquinhos por área, como no cartão; a foto **parada, sem zoom** (o modelo desliza de lado; o dono achou difícil de ver e prefere o desenho sem zoom) | `tracos` |
| Virada | logo depois dela falando, antes de frente aproximando (x1,06 em 1,5 s; rosto 0,45 da altura) e **um quadro só** de mistura para o depois, rostos alinhados | `"entra": "funde"` no depois. **Só esse antes aproxima** e chega parado na fusão; o depois fica parado. Se a cena anterior já é a mesma foto, a do antes entra no tamanho da virada (corte claro, nunca um pulo pequeno) |
| Mensagem | ela diz que recebeu uma mensagem: a imagem dela aproxima rápido (x1,34 em 5 quadros) e o **print** entra no alto (0,06–0,22 da altura); **sem legenda** enquanto ela lê | `"mensagem"` (só se a pasta tiver o print) |
| Fim | título: 1ª linha desliza da esquerda, 2ª (itálico) **da direita**; se ela continua falando, o título abre espaço e a legenda segue | `titulo`; o resto é sozinho |

Som: só a voz. Nenhum efeito sonoro, nem nos clarões.

## Legenda
- Letras do modelo 7 (abaixo, "Letras"), **sempre na mesma linha** (0,706 da altura): a pessoa pediu a legenda
  fixa, então ela não sobe e desce como no modelo (que a põe em 0,575, 0,67 ou 0,79 conforme o plano).
- **A legenda nunca cobre o rosto**: quem se ajusta é o enquadramento. Todo close da paciente fica com o queixo a 0,66
  (logo acima da legenda), do começo ao fim da cena, inclusive o close das linhas (o modelo deixa a legenda passar no
  queixo no começo desse close; aqui não).
- **Frase forte em 2 linhas** (`"destaques"`): o trecho vira um bloco só, as palavras aparecem uma a uma e as
  palavras-chave vão em negrito (no modelo: "que **todo mundo** / estava sempre **olhando**"). 1 ou 2 por vídeo, **só
  em planos dela falando** (como no modelo), na frase do problema ou na do resultado. A 1ª linha fica no lugar de
  sempre e a 2ª logo abaixo: a legenda nunca sobe para o rosto.
- No fim, o modelo **desce** o título para a legenda caber acima dele. Aqui a legenda fica embaixo, no lugar de sempre,
  então o título **sobe** 0,04 da altura em 0,17 s, antes da legenda voltar.

## Medidas (em `scripts/cartao.py`, seção "tipo simetria")
- Cartão do meio: x 0,155, topo 0,117, 0,69 × 0,42; texto Inter Tight 650 a 66 px, no meio, pedaços de até 3 palavras;
  o pedaço fica até o seguinte (não some nas pausas).
- Clarão por quadro do modelo: 1,00 · 0,74 · 0,47 · 0,27 · 0,11 · 0,03 · 0 (ganho 30% + 38 de brilho no 1º).
- Linhas (medidas no quadro q420 pelos pontos do rosto; O = meio dos olhos, E = dos olhos ao queixo, L = largura do
  rosto): meio de -1,0 E a +1,03 E, pontos de ~4,5 px a cada 13,5 px (a 1080), 80% de opacidade; arco dos olhos com
  fundo a 0,17 E e pontas a -0,05 E, meia largura 0,51 L; arco da boca com fundo a 0,72 E (lábio de baixo) e pontas a
  0,53 E, meia largura 0,40 L; 2 px, 62%. Meio começa 0,40 s depois do corte; arcos a 0,71 s e 0,79 s.
- Close das linhas: **parado** no meio do caminho do modelo (que começa com testa-queixo 0,55 e se afasta x1,38), com
  o queixo a 0,66. Se a foto não tem nitidez para o começo, o caminho começa no limite.
- Nitidez (testada em 11/12 no celular): neste tipo a foto pode mostrar até 350 px de largura na tela (353 px ficou
  nítido); a gravação dela aguenta até x1,70. O tipo cartão continua com o limite antigo (470 px).
- **Sem a câmera na mão** (dono, 14/12 noite: "eu tinha pedido para tirar o movimento do simetria"): ela e o cartão ficam
  parados; só as trocas de plano andam. O que segue é o histórico. Câmera na mão (`assets/camera_mao.json`): por plano, na ordem, os trechos
  gancho, em pé, gancho (+0,5 s), último (+1,8 s), monitor, em pé (+1,8 s), repetindo; o último plano do vídeo usa o
  último do modelo. Na prova (paciente): deslize -114 a +12 px, giro até 2,2°, tremida 1,7 px; margem x1,00 a x1,14.
  Plano mais longo que o trecho: o movimento volta pelo mesmo caminho (nunca para).
- Foto no cartão (só neste tipo): de frente, testa-queixo 0,46 da altura do cartão, largura do rosto até 0,70, testa
  a 0,20 do alto; de perfil, násio-mento 0,28 da altura e, no meio da largura, o ponto entre a ponta do nariz e a orelha
  (a orelha fica 1,46 násio-mento atrás do nariz); de frente, o meio do rosto no meio; o rosto nunca encosta na
  borda (0,06). O meio do rosto é o do rosto que se vê (no 3/4 também); perfil com o nariz perto da beirada da foto: ver
  "Rosto no meio" em `references/cartao.md`.
- **Quando a foto da paciente anda** (dono, 12/12: "tem que aprender quando usar os efeitos"): só o antes da virada
  aproxima, porque leva ao depois. Desenho (linhas, risquinhos) e resultado ficam parados, para a pessoa olhar. Nenhuma
  foto desliza de lado. Os planos dela também ficam parados.
- Ritmo: nenhum plano com menos de 1,5 s (o modelo tem média de 3,5 s por plano).
- Fusão rápida: 2/30 s (um quadro de mistura a 30 por segundo).
- Mensagem: aproximação 1,0 · 1,043 · 1,130 · 1,217 · 1,285 · 1,341 por quadro do modelo; print com 0,80 da largura
  (no máximo 0,24 da altura), cantos redondos, entra subindo e aparecendo em 0,17 s.

## Letras (aprovadas em 12/12)
**14/12 noite (dono): uma letra só em todos os tipos**: legenda, cartão e título em EB Garamond, a mesma do
dividido, com a legenda palavra por palavra. O que segue é o histórico de 12/12 (tamanhos e bordas continuam).
O dono achou que as letras, as bordas e o jeito de usar as duas juntas não ornavam. Medido lado a lado com o modelo:
- **Uma família reta só** em tudo (legenda, cartão, título): Inter Tight com o espaço normal entre as letras (+0,015).
  Antes eram duas (Open Sans, redonda e larga, e Inter Tight, fechada). Legenda 44 px peso 450; negrito 700.
- **Itálico de título**, alto e estreito: `assets/CasoSerif-Italic.ttf` (a Newsreader no corte de título, estreitada
  para 80%), com o "x" 1,2 vez o da reta (modelo: 1,15 a 1,22).
- **Borda firme**: sombra de 3 px para baixo e para a direita, quase sem borrão (58% mais escura; 72% em fundo claro).
  Antes era um borrão escuro em volta da letra toda, que sujava a pele.
- Título: 1ª linha peso 700 (era 800 e apertada); a 2ª desce 0,012 da altura e só encosta na 1ª.
- O tipo cartão aprovado continua com as letras dele.

## Quando usar
Quando a profissional gravou falando (como no cartão) e há **foto de frente** boa do antes: as linhas de simetria
precisam do rosto de frente. Bom para casos de assimetria, harmonia e proporção. Sem foto de frente, use o cartão.
