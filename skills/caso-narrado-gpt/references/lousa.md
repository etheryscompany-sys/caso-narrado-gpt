# Tipo "lousa" (segunda referência, medida em 11/12/2026)

Vídeo de 45 s, 30 fps, assistido inteiro quadro a quadro (1.361 quadros). Mesma família do tipo perfil (narração,
legenda de uma palavra em serifa branca a ~71% da altura), mas a história é contada **numa foto só**, como numa lousa:
marca as queixas, apaga, marca o tratamento. Não há vídeo, só fotos. O modelo é exemplo de lógica: o texto e os tempos
vêm sempre da narração nova.

## Sequência (o que acontece e quando)
| Trecho | Tela | Na fala |
|---|---|---|
| 0–2,5 s | antes de 3/4, aberto, aproximando rápido (escala 1,00 → 1,16) | o pedido da paciente |
| 2,5–5,1 s | antes de frente, aproximando rápido (1,00 → 1,15) | continua o pedido |
| 5,1–29,5 s | antes de 3/4, mais perto, **parado**: as marcas | "quando chegou aqui..." até o fim do tratamento |
| 29,5 s | **zoom com borrão** para o depois no mesmo ângulo | "O resultado?" |
| 29,6–32,4 s | depois de 3/4, aproximando devagar (~4,5% em 2,7 s) | o resultado |
| 32,4–32,9 s | **escurece até o preto e volta** (7 + 7 quadros); a troca cai no começo da palavra | entre duas frases do resultado |
| 32,9–34,1 s | antes de frente, parado | |
| 34,1 → 37,1 → 40,1 → 43,1 s | depois de frente → depois de 3/4 → antes e depois de frente lado a lado → de 3/4 lado a lado | cortes secos a cada **3,0 s** (não esperam palavra) |

**No máximo 3 fotos até os desenhos começarem** (dono, 14/12 noite: "mostrou o antes de 45, depois o de perfil,
voltou para o de 45, o de perfil... ficou repetitivo. O ideal é que mexa no máximo 3 vezes"): um ângulo, o outro e a
volta ao primeiro, onde os desenhos começam, como o modelo (3/4, frente, 3/4). A skill recusa o mapa com mais trocas
que isso antes do primeiro desenho. Do resultado em diante nada muda.

Enquadramento em todas as cenas: testa-queixo = 0,25–0,29 da altura, queixo a 0,58–0,63, topo da cabeça a ~0,20–0,26.
Foto sem marca e sem câmera no mapa (a de perfil da abertura, por exemplo) aproxima sozinha como as duas primeiras:
até 1,15, 6% por segundo (dono, 14/12 noite: "poderia ter dado um zoom nessa foto, assim como deu na primeira, para
gerar movimento"). De perfil, o rosto no meio: foto estreita aproxima em vez de empurrar o rosto para a beirada.
A skill usa 0,30 e 0,61 (um pouco mais perto, para o topo não sobrar). O dono escolheu este enquadramento do modelo para o tipo lousa (11/12), e não o da antes-depois. Lado a lado: cada metade com a tela inteira
de altura, sem faixas, sem deslizar, rosto 0,25.

## As marcas
Linha branca **cheia** (não tracejada), fina, ponta redonda, sem sombra visível. A skill usa 2,4 px a 1080 (o modelo
tem ~2,5–3 px a 720; o dono pediu "mais delicadas"). Cada risco se desenha como caneta em **5 a 10 quadros** (0,17–0,33 s),
de uma ponta à outra. Marca dos dois lados: um lado, ~1 s de pausa, o outro (primeiro o lado mais perto da câmera).

**Queixas** (palavra da queixa, de 0,6 s antes até a palavra):
| Área | Desenho medido (u = 1/10 da testa-queixo) |
|---|---|
| olheira | curva logo abaixo da pálpebra de baixo, do canto de dentro ao de fora, descendo de 0,47 u a 1,18 u abaixo dela |
| bigode | risco curto e reto da base da asa do nariz para baixo e para fora; para 0,8 u acima e 0,7 u por fora do canto da boca |
| labios | a borda de baixo (1,10 do contorno) e, 0,5 s depois, a de cima com o arco do cupido (1,05) |

**Apagar**: na frase da virada ("transformar esse ar de cansaço em leveza"), cada risco some **de um quadro para o
outro**, um de cada vez, **do último desenhado para o primeiro** (como desfazer), a cada ~0,33 s (0,16–0,57).

**Tratamento** (na palavra de cada área):
| Área | Desenho medido |
|---|---|
| malar | triângulo fino no osso da maçã: ponta de cima ao lado do olho (61% do caminho canto do olho → borda do rosto, 0,3 u abaixo do canto), ponta de fora (76%, 1,2 u abaixo), ponta que aponta para o meio da bochecha (8%, 1,8 u abaixo). Desenhado em ~1,2 s: sobe, desce e fecha. |
| labios | duas gotinhas em "U" (0,3 u) no lábio de baixo e, depois, o desenho do arco do cupido (borda de cima) |
| queixo | curva por baixo do queixo, de um lado ao outro (no 3/4 a 0,7 u abaixo do fundo; de frente encosta mais) |
| bigode | no modelo, gotinha (0,6 u) na dobra ao lado da asa do nariz; a skill desenha ali um triângulo pequeno e fino apontando para o canto da boca (pedido do dono, 11/12) |
| botox | pontinhos (raio 2 px) na testa, em zigue-zague em duas alturas, **um de cada vez** (~0,3 s cada) |
| mandibula | não aparece no modelo; a skill usa a linha da antes-depois, cheia |

No 3/4, malar e triangulozinho do bigode só do lado perto da câmera (o de lá fica escondido); de frente, dos dois lados.
As marcas do tratamento ficam até o zoom do resultado.

## Como pedir no mapa
`"tipo": "lousa"` no alto do mapa, `"apaga": {"em": N}` na palavra da virada; os traços antes dela saem como queixa,
os de depois como tratamento. Cenas com `"entra": "zoom"` (o resultado) e `"entra": "preto"` (a volta ao antes);
comparativo com `"modo": "metades"`. Exemplo completo em `references/mapa.md`.
