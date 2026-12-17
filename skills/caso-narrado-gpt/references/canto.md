# Tipo "canto" (quarta referência, medida em 11/12/2026)

Vídeo de 50,6 s, 30 fps, assistido inteiro quadro a quadro (1.515 quadros), com a fala e o som. A profissional gravou
o caso falando para a câmera (como no tipo dividido), mas ela aparece **recortada, sem o fundo, na frente da foto da
paciente**: grande no gancho, pequena no canto de baixo à esquerda enquanto apresenta o caso, e some numa pausa; daí
em diante só se ouve a voz enquanto a foto ganha marcas. O texto e os tempos vêm sempre da fala nova.

**Mudanças pedidas pelo dono sobre o modelo (11/12):** a foto da paciente fica no centro do começo ao fim (também com a
profissional grande na frente); as marcas são os mesmos risquinhos brancos
tracejados dos outros tipos (no modelo eram pretas); a legenda é centralizada (no modelo era alinhada à esquerda).

## Sequência (o que acontece e quando)
| Trecho | Tela | Na fala |
|---|---|---|
| gancho (0–5,6 s) | ela **grande**, recortada, na frente da foto do antes (que já está inteira atrás) | a frase de impacto e "olha o caso de…" |
| no corte da fala do gancho | a imagem dela aproxima (x1,17) | |
| 5,6 s | **seco**: ela vai para o **canto de baixo à esquerda** (rosto 0,155 da altura) | logo no começo de "ela chegou assim…" |
| 5,6–22,8 s | ela falando no canto; os cortes da fala aparecem secos | queixa, contexto, conduta |
| 22,8 s | **seco**: ela some, e a foto aproxima um pouco no mesmo quadro | no meio da pausa antes da explicação do problema (0,23 s depois da última palavra) |
| 23–41 s | **marcas** desenhadas na foto, cada uma na palavra da área | o problema, área por área |
| no meio | uma marca pode sumir sozinha (o círculo saiu quando a fala passou para a linha de baixo do rosto) | |
| 41,7 s | **seco**: todas as marcas somem juntas e a foto muda de enquadramento | o começo da frase da virada ("E foi então através da minha técnica…") |
| 44 s | **fusão de 12 quadros** para o depois (outra roupa e fundo: não alinha) | logo depois de "entreguei" |
| 44–50,6 s | o depois parado até o fim (sem lado a lado) | o resultado |

As fotos ficam **paradas** (sem aproximação lenta); o enquadramento só muda seco, nos três acontecimentos acima.
Foto do antes, testa-queixo / queixo / meio do rosto: 0,424 / 0,577 / 0,5 com ela grande ou no canto; 0,45 / 0,545 / 0,5 depois que ela sai;
0,453 / 0,585 / 0,5 depois que as marcas somem; depois 0,38 / 0,47 / 0,5 (no modelo o meio do rosto ficava a 0,62–0,66). Foto pequena (rosto com menos de ~550 px) não aproxima tanto: a skill não deixa a imagem ficar mole.

## A profissional recortada
O recorte é do segmentador de várias classes do MediaPipe (cabelo, pele, roupa; Apache 2.0, em `assets/`), com a
borda refinada pela própria imagem (fios de cabelo) e suavizada no tempo; num corte da fala a máscara recomeça.
Mesa e cadeira ficam de fora. Grande: rosto 0,26 da altura, queixo a 0,55, nariz a 0,45 da largura. Canto: 0,155,
queixo a 0,737, nariz a 0,26. O corpo dela vai sempre até a borda de baixo. Em cada corte visível da fala a imagem dela
troca de aproximação (aberto / fechado x1,14), recomeçando aberta a cada troca de tamanho.

## As marcas
Os mesmos **risquinhos brancos tracejados** dos outros tipos. `queixo`, `labios`, `maca`/`malar` e `mandibula` saem com
o desenho do tipo perfil na foto de frente/3/4 (o tratamento no rosto). As outras áreas usam as formas abaixo, tiradas do
modelo (lá eram pretas e cheias), no mesmo tracejado branco; `"forma"` pede uma delas também nas quatro áreas acima.
| Forma | No modelo | Na skill (área → forma padrão) |
|---|---|---|
| círculo à mão (13 quadros) | em volta da região do problema | `papada`, `marionete`; `queixo` com `"forma": "circulo"` |
| seta reta, quase de uma vez (3–5 quadros) | a queda, na lateral do rosto; seta curta na bochecha | `queda`; `queixo` com `"forma": "seta"` (projetar) |
| riscos paralelos, um de cada vez | têmpora funda; afundamento do queixo | `tempora`; `maca` e `queixo` com `"forma": "hachura"` |
| pontinhos em fila | olheira (pontos mais grossos que os outros, em todos os tipos: pedido do dono, 14/12); queixo marcado | `olheira`; `labios` e `queixo` com `"forma": "pontos"` |
| linha | bigode chinês (só o risco pela dobra, da asa do nariz ao lado do canto da boca, sem ponta, como na antes-depois; de frente nos dois lados); mandíbula da orelha ao queixo (~2 s) | `bigode`, `mandibula`; `nariz`: reta ao longo do dorso, por fora da pele (como nos modelos do dividido e do par; de frente, colada ao lado do nariz que aparece). Pedido do dono em 13/12: nunca seta para cima no nariz |

## Legenda
A mesma de todos os tipos (dono, 14/12 noite: "padronizar a legenda sempre a mesma fonte... palavra por
palavra"): EB Garamond branca, uma palavra por vez, linha de base a 0,706 da altura, no mesmo lugar o vídeo todo. (Até
14/12 era a do modelo: duas linhas em Open Sans negrita com marca-texto rosa.)

## Enquadramento (14/12 noite)
- Grande, a gravação dela cobre a tela inteira: o recorte chega a toda beirada que o corpo toca ("ali embaixo ficou
  uma bordinha que não deveria existir"). No canto, a beirada de baixo da gravação nunca fica acima do fim da tela.
- Depois que ela sai, a paciente com a cabeça inteira ("tá cortando a cabeça dela e tem muita roupa aparecendo"): se
  o enquadramento do modelo cortaria o alto da cabeça, a foto desce até caber, com o queixo no máximo a 0,66 da
  altura (a legenda fica logo abaixo).
- A troca de tamanho dela perto de um corte cai no próprio corte e o tamanho novo começa aberto: "não precisava ter
  dado esse zoom, podia só ter cortado". A aproximação e a distância da gravação: `references/cartao.md`, última seção.

## Som
Só a voz dela. Sem música e sem efeitos (no modelo, nas pausas só o ruído da sala).

## Como pedir no mapa
`"tipo": "canto"`, `"profissional"` com as trocas (`grande`, `canto`, `sai`), as marcas em `"tracos"` (com `"forma"`
quando não for a padrão e `"some"` para uma marca sair sozinha), `"somem"` na frase da virada e o depois com
`"entra": "fusao"`. Exemplo em `references/mapa.md`.
