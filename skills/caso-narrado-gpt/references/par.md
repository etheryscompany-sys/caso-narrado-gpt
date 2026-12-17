# Tipo par (sétima referência, medida em 12/12/2026)

Modelo: Reels de 72 s (23,976 quadros por segundo), uma profissional contando o caso da mãe, medido quadro a quadro. É o
tipo **cartão com o par antes|depois** e mais movimento: a câmera **aproxima** nas frases de ênfase (14/12 noite, dono: "tirar essa movimentação dele e também aliviar nesse
zoom": sem a câmera na mão e cada aproximação pela metade), o desenho
entra **na palavra** de cada área (contorno branco colado no perfil, linhas brancas finas, lábio pintado), a virada é um
**empurrão** e uma vez a tela **se divide**. O que não está aqui é igual ao `references/simetria.md` (nos dois, sem a câmera na mão;
letras, legenda fixa, título) e ao `references/cartao.md` (planos dela, closes parados da paciente).

## O vídeo, do começo ao fim

| Momento | O que acontece no modelo | Na skill |
|---|---|---|
| Gancho | ela em pé, aberta; um cartão com o **par antes\|depois lado a lado** sobe por trás dela como vidro fosco (nítido em 0,3 s). Cartão 0,74 × 0,42 da tela, x 0,13, topo 0,14. Texto grande na **parte de baixo** do cartão, em pedaços de até 4 palavras. No último segundo a câmera **aproxima x1,19** (o cartão junto) | primeira cena com `"cartao": [antes, depois]`. O cartão se ajusta à altura dela: a linha do texto fica **logo acima da cabeça** (no modelo a cabeça cobre letras; aqui o texto tem de ser lido inteiro). Cada metade com a **cabeça inteira** e o rosto no meio. A aproximação do fim é sozinha |
| Corte depois do gancho | mais perto; o cartão **continua**, x1,2 maior, de ponta a ponta, com a borda de baixo no mesmo lugar, e **sobe** com a câmera, que segue aproximando (x1,13 em 3 quadros e depois devagar); apaga em 0,4 s, 1,55 s depois do corte | sozinho, quando a 2ª cena é ela falando. O cartão segue a cena sem a tremida e **nunca sai da tela** (14/12 noite: o alto das cabeças era cortado); quem gravou de perto desce para o par aparecer, e a frase que continua vai para a legenda, sem letra atrás da cabeça dela |
| Ela fala | planos aberto, **meio** e fechado; numa palavra de ênfase a câmera aproxima **x1,24 em 2,75 s** (rápido no começo, freando); um plano começa **perto e afasta** (x0,82 em 1,75 s) | `"fala": "meio"`; `"aproxima": <palavra>`; `"afasta": true` |
| Closes da paciente | **parados**; o desenho entra na palavra: **contorno** no perfil, do nariz ao queixo e por baixo dele (2,1 s, de cima para baixo, um pouco por fora da pele, acompanhando as curvas; branco e cheio desde 14/12, como o dono desenhou — o modelo era vermelho pontilhado); **linhas brancas finas** (0,8 s): linha do perfil (nariz–queixo), dorso do nariz, maçã, bigode chinês, queixo, mandíbula; **lábio pintado** de vermelho de uma vez, com a textura, que sai sozinho em 4,7 s | `tracos` (áreas abaixo). Os desenhos ficam até a foto sair (o lábio sai antes) |
| Virada | **empurrão**: o depois entra pela direita empurrando o antes para a esquerda, juntos, sem fusão, em 1,5 s (arranca, corre e freia devagar); começa 0,24 s antes da palavra | `"entra": "empurra"` no depois |
| Tela dividida | uma vez: o par em cima (0 a 0,44 da altura, metade cada, rostos grandes), ela falando embaixo, parada | `"dividida": [antes, depois]` (fotos do mesmo ângulo) |
| Fim | ela aberta, aproximando devagar (x1,16 em 2,5 s, começa e termina devagar); título | `"aproxima": <palavra>, "aproxima_suave": true`; `titulo` como no tipo simetria |

O modelo também tem vídeo de apoio (as duas sentadas, aproximando devagar) e música baixa: entram só se a pasta tiver.
Som: só a voz, como nos outros tipos.

## Desenhos (áreas)
- Foto de **perfil**: `contorno` (branco e cheio, como o dono desenhou em 14/12: acompanha o perfil um pouco por fora
  da pele, da ponta do nariz, por baixo dele, pelos lábios e o queixo até por baixo do queixo, rumo ao pescoço),
  `linha` (branca: a reta vertical que desce de logo abaixo do nariz até passar do queixo, a mesma linha do tipo
  perfil), `nariz` (branca: o dorso do nariz,
  "empinar", "rebitar"), `mandibula` (branca: por baixo do queixo até perto da orelha).
- Foto de **frente ou 3/4**: `labios` (pintado), `malar` ou `maca` (os triângulos da maçã), `bigode`, `queixo`,
  `mandibula` (brancas; nos dois lados quando a foto é de frente).
- O contorno é o **diagnóstico** (o perfil do antes, quando ela conta o que faltava); as linhas brancas são o
  **tratamento** (o que foi feito). Na foto do depois, a `linha` mostra o perfil alinhado.
- A foto da paciente fica **parada** do começo ao fim da cena (o desenho se vê melhor; dono, 12/12).

## Medidas (em `scripts/par.py`)
- Cartão: `CARTAO_PAR`; texto `TXT_PAR_PX` 72, linha de base a `TXT_PAR_Y` 0,80 da altura do cartão, até 4 palavras.
  Ela desce até o alto da cabeça ficar em `CABECA_PAR` 0,40; o cartão encolhe na altura se não couber até o alto.
- Aproximações: tabelas `GANCHO_FIM`, `SEGUE`, `APROXIMA`, `APROXIMA_SUAVE`, `AFASTA` (escala a cada 3 quadros do
  modelo, medida no fundo). Cada uma vale só dentro do plano em que começou (corte = outra câmera).
- Empurrão: `EMPURRA` (fração do depois na tela a cada quadro do modelo).
- Desenho: vermelho (38, 20, 205) BGR, risquinhos de 9 px com vão de 4,5 px e 5 px de grossura; branco de 3 px a 92%;
  lábio (70, 48, 152) a 85%, mantendo a luz de cada ponto.
- Tela dividida: `DIV_TOPO` 0,44; embaixo o rosto dela com 0,24 da faixa e o queixo a 0,37 dela.
