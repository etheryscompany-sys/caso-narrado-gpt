# Tipo cartão (quinta referência, estudada quadro a quadro em 11/12/2026)

A profissional gravou o caso falando para a câmera (como no dividido e no canto). O vídeo alterna os **planos dela**
com a **paciente em close**, e tem três marcas próprias: o **cartão** do gancho, o antes que **derrete** no depois e o
**título** no fim. O texto e os tempos vêm sempre da fala nova; o modelo é só a lógica.

## A sequência e o porquê de cada corte

| Momento | Na tela | Quando (regra tirada do modelo) |
|---|---|---|
| Gancho | ela no plano aberto; um cartão de cantos redondos com o rosto da paciente sobe **por trás dela** (ela fica recortada na frente) | do começo até a primeira frase nova |
| Texto do gancho | a frase escrita **dentro do cartão**, no alto, palavra por palavra (as letras chegam espalhadas e se juntam); termo forte em itálico serifado | enquanto ela fala a primeira parte |
| Aproximação | a imagem inteira aproxima x1,37 em 0,4 s, rápida no começo e freando, **sem borrão**; o texto do cartão some | começa na **palavra forte** da 2ª metade do gancho (no modelo, "ainda" de "e ainda assim") |
| Depois dela | o texto sai do cartão e vai para a linha da legenda, maior, as palavras chegando de lugares espalhados | do zoom até o fim do gancho |
| Planos dela | o modelo tem duas câmeras: perto e **parada**; aberta **andando devagar**, aproximando ou afastando ~5% por segundo. Todas as trocas são **corte seco** | **no começo de cada frase nova** (0,01–0,08 s depois da 1ª palavra) |
| Caso ao lado dela | no plano aberto do modelo **o caso fica na tela do computador, ao lado dela** (7,5 s, 30 s, 38 s, 50 s): o caso aparece quase o vídeo todo. Aqui: ela vai para um lado (plano fechado) e a foto do caso fica num cartão do outro lado, já no lugar no corte | quando ela **fala da paciente** (o nome, "me procurou", "saiu daqui") sem citar área |
| Paciente em close | a foto (ou vídeo) dela, tela cheia, **grande** (no modelo o rosto enche a tela) | **na palavra da área** ("olheira") — não no começo da frase |
| Risquinhos | brancos, finos, desenhados na hora | cada um na palavra da sua área; cada um **some sozinho** uns segundos depois |
| Volta para ela | | na frase seguinte ("Tudo isso é solucionado...") |
| Antes | close do antes, **parado** (no modelo, 10 s sem nenhum movimento) | no **nome da paciente** ou em "esse resultado" (fim da frase que anuncia) |
| Derrete | o depois aparece em manchas grandes que se abrem sobre o antes, beirada um pouco escura, 0,3 s; os dois rostos no mesmo lugar, **nenhum deformado** | no **verbo do resultado**, começo da frase seguinte ("a gente devolveu...") |
| Depois | close do depois, **aproximando devagar** (x1,06 na cena) | enquanto ela descreve o resultado |
| Fim | ela de novo; o título desliza da esquerda (negrito) e a 2ª linha chega em itálico serifado, logo **acima** da linha da legenda | na frase de fecho, **quando ela fala as palavras do título** |

Legenda: pequena, branca, peso médio, de 1 a 3 palavras, inteira de uma vez, troca seca e segue a fala por cima dos
cortes. **Sempre na mesma linha, embaixo** (base a 0,706 da altura, a mesma dos tipos perfil e lousa), em todas as
cenas: pedido do dono em 11/12 ("embaixo, do jeito que os outros modelos têm... não quero que fique trocando a
localização o tempo todo"); o modelo usa 0,59. Quem se ajusta é a foto, nunca a legenda. Enquanto as palavras do
título são faladas a legenda some; depois volta no mesmo lugar. Fundo claro embaixo dela: a sombra fica mais forte.

## O que muda por causa do material (sempre o melhor com o que veio)

- **Uma gravação só dela** (o normal): as duas câmeras do modelo viram **aberto e fechado** da mesma gravação
  (x1,30 no rosto). O fechado fica parado; cada aberto anda devagar, um aproximando e o seguinte afastando (até x1,22).
  Cada corte visível da fala (`cortes_conferir.jpg`) também troca o plano, para o pulo não aparecer.
- **Ela gravou em partes** (fala1.mov, fala2.mov...): a preparação junta na ordem do nome; o resto é igual.
- **Clipes dela na clínica** (atendendo, no computador, fazendo o procedimento): entram como cenas (`"midia"`) no lugar
  de um plano dela, nas frases em que ela conta o que fez ("eu fiz", "no procedimento", "a gente aplicou"). Veja em
  `_cn/midias.jpg` o que há em cada vídeo.
- **Só a narração em áudio** (sem vídeo dela falando): os planos dela vêm **dos clipes** (um clipe por frase, sem
  repetir trecho; `"inicio"` escolhe o segundo do clipe). O cartão do gancho vai num clipe em que ela aparece de frente
  (ela é recortada do mesmo jeito). Sem nenhum clipe dela: o gancho vai na foto do antes, com o cartão do depois.
- **A cabeça dela alta na tela** (sentada perto da câmera): a skill mede onde está o alto da cabeça dela no gancho e,
  se ficar acima de 0,36 da altura (a do modelo), desce a imagem do gancho até lá (até 0,16): tudo desce junto e só a
  parede de cima se estica, cada vez menos até a cabeça. **Mostrar o caso vem primeiro** (dono, 11/12): se mesmo assim
  ela cobre mais de 12% do rosto do caso no cartão do meio (dos olhos ao queixo), o cartão vai sozinho para o lado
  dela que está livre e fica maior (0,53 x 0,42, rosto inteiro), e a aproximação fica entre ela e o caso. No teste
  (cabeça a 0,23) ela cobria 30%: no meio só apareciam olhos e nariz. A montagem escreve a medida ("cobre N%").
- **Vídeo da paciente** (close dela se mexendo, como no modelo): use no lugar da foto onde não houver risquinho; para os
  risquinhos use a foto ou o quadro parado (`<vídeo>_parado.jpg`).
- **Só fotos da paciente**: o close é a foto, maior que o padrão da skill (rosto 0,52 da altura, queixo a 0,66): o
  rosto inteiro fica acima da linha da legenda, que cai no pescoço. Quem limita é a foto: nunca menos que 470 px dela
  na largura (mais que isso fica mole; foto de WhatsApp costuma travar aqui). O antes parado, o depois aproximando
  devagar (a skill sabe qual é qual pelo nome: antes_* / depois_*).
- **Caso ao lado dela**: em 1 a 3 frases em que ela fala da paciente sem citar área, use `"caso"` (mapa.md). Varie a
  foto: se o gancho mostra a frente, aqui o perfil; no fim, o depois. Isso também dá cortes com imagens bem
  diferentes (ela sozinha, ela com o caso, o caso em close), como no modelo.
- **Antes e depois de frente E de perfil**: use os dois, cada par com o seu derretimento (frente no verbo do
  resultado; perfil em "agora ela tem um perfil..."). Foto que veio tem que entrar.
- **Sem foto do depois**: sem derreter; o fim fica nos planos dela e no título.

## Medidas (modelo a 720, levadas a 1080x1920)

- Cartão: x 0,233–0,771 da largura, topo a 0,121 da altura, 0,363 de altura, cantos de 27 px, sem sombra nem borda.
  Sobe 0,18 da altura em 0,5 s (freando), aparecendo em 0,15 s, 2 quadros depois do começo. Olhos da paciente a 41% da
  altura do cartão. Ao lado (ela cobriria o caso): 0,53 x 0,42, topo a 0,05, rosto a 62% da largura do cartão (do
  lado de fora). Caso ao lado dela no meio do vídeo: 0,45 x 0,36, topo a 0,07; ela com o nariz a 0,68 da largura.
- **Letra única** (dono, 14/12 noite: "por que em um momento é uma fonte e em outro momento é outra?"): legenda,
  texto do cartão e título em EB Garamond, a mesma do tipo dividido, e a legenda palavra por palavra. Os tamanhos e
  lugares abaixo continuam; as fontes citadas são o histórico.
- **Rosto primeiro no cartão** (dono, 14/12 noite: "estava cortando muito o rosto"; "a parte que precisava mostrar era
  justamente a parte que estava tampada"): o rosto inteiro, de orelha a orelha, dentro do cartão (diminui se não
  couber). No gancho, se ela cobre o rosto no cartão do meio, o cartão vai para o lado em que ela cobre menos (medido
  nos dois). Caso ao lado dela, de perfil: o cartão fica do lado para onde o nariz aponta (ela cobre só a nuca); com
  o rosto perto da beirada da foto, a foto aproxima em vez de empurrar o rosto para a borda.
- **Rosto no meio** (dono, 14/12 noite: "o resultado mais centralizado dentro dos cards"; vale para todo cartão e toda
  foto de perfil, sozinho): o rosto que se vê fica no meio, com 6% de folga de cada lado, o queixo inteiro (dos olhos ao
  queixo, 0,48 da altura do cartão). De perfil, o meio é entre a ponta do nariz e a frente da orelha; se a foto acaba
  logo depois do nariz, o fundo continua espelhado um pouco (nunca alcança o rosto) e a foto aproxima até 12%.
- **Quem gravou de perto não cobre o caso** (14/12 noite): se ela cobriria mais de 12% do rosto do caso ao lado dela, fica
  no plano aberto e desce, como no gancho, e o cartão aparece inteiro acima dela; no fim da cena volta subindo suave.
  Quem cobre pouco fica como antes (plano fechado, do outro lado).
- **O cartão não sai da tela** (15/12): quando a imagem aproxima no gancho, ele cresce só o que cabe, com 2% de folga em
  cima e do lado, e não desce nem avança sobre quem fala; antes encostava no canto e o rosto saía do meio.
- **Closes** (cartão, simetria e par): a cabeça inteira, com o cabelo, e o rosto de um lado ao outro, no meio.
- Texto do cartão: Open Sans 700, 56 px, branco, à esquerda (58 px da borda), linha de base 110 px abaixo do topo;
  pedaços de até 4 palavras e ~16 letras ("Essa é a Andrea", "e como ela fez"), cada um entrando palavra por palavra:
  a palavra nasce a 55% do tamanho, no lugar dela e um pouco acima, com as letras afastadas, e cresce em 0,3 s
  (q36: "e como ᵉˡᵃ"); nunca invade o espaço da anterior.
- Aproximação: x1,37 em 0,42 s (ritmo que freia, o 1º quadro já leva ~25%), começando na palavra, em volta do rosto
  dela na largura e de 0,48 da altura (medido entre os quadros 72 e 90; o topo do cartão sai pela borda de cima).
- Legenda: Open Sans 500, 40 px, linha de base a 0,706 em todo o vídeo; no gancho depois do zoom, 56 px em negrito na
  mesma linha. Comparado letra a letra em 11/12: nesses textos a Open Sans bate com o modelo em largura e espaço.
- Itálico: Newsreader Italic (1,12 vez o tamanho da sans).
- Título: Inter Tight 800, 92 px, letras 3% mais juntas (no modelo a letra é mais pesada e fechada e as letras quase
  encostam), linha de base a 0,617, desliza em 0,4 s; 2ª linha itálica a 0,662, alinhada pela direita com a 1ª (logo
  acima da legenda). Termine nela (fala ou clipe dela), como o modelo.
- Close da paciente: rosto 0,52 da altura, queixo a 0,66 (limite: 470 px da foto na largura); antes parado, depois
  x1,06 na cena.
- Risquinhos: os brancos tracejados dos outros tipos (pedido do dono no tipo canto); somem 3 s depois de prontos.
- Derrete: 0,30 s; manchas de ruído suave e grande, limiar correndo de ponta a ponta, beirada 22% mais escura; o depois
  é posto em cima do antes pelos pontos do rosto. Nada é deformado.
- Cortes: todos secos, sem clarão nem passagem (o único efeito de passagem é o derrete).
- Som: só a voz (o modelo não tem música).

## Aproximação dela e distância da gravação (vale para dividido, canto, cartão, simetria e par)
Pedido do dono em 14/12 noite: "no corte você dá zoom em quem fala e não tem transição suave"; "a profissional
gravou mais de perto, está dando muito zoom no rosto dela: dá um zoom menor; ainda mais perto, talvez nem ter".
- A troca de aproximação (aberto ↔ fechado, no corte ou na troca de cena com ela antes e depois) não pula: anda de
  0,2 s antes a 0,3 s depois, acelerando e freando; o corte cai no meio do movimento e some.
- Quem gravou de perto aproxima menos: com o rosto até 1,2 vez o do modelo, a aproximação inteira; a partir de 2,4
  vezes, nenhuma (só corta); no meio, proporcional. Vale para a troca de plano e para a aproximação do gancho.
- A aproximação do gancho (palavra forte) leva 0,8 s, acelerando e freando.
- Troca de cena logo depois de um corte dela (ela fica pequena, sai, o cartão aparece) vai para o próprio corte, sem
  aproximação: a mudança esconde o corte.
- Tipo par: sem a câmera na mão e cada aproximação pela metade. Tipo simetria: sem a câmera na mão.

## O mapa
Formato em `references/mapa.md` (seção "tipo cartao").
