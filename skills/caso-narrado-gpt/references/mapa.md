# Formato do `_cn/mapa.json`

## Leia antes dos exemplos

Nos sete estilos, complete cada item de `tracos` com `em`, `palavra` e `fase` (queixa ou tratamento). Os exemplos abaixo ilustram formas e cenas de outras gravações. Não copie palavras, índices, durações ou deslocamentos. Segundos fixos valem para cenas e comandos da profissional. Uma marca precisa de palavra. Para um conjunto de palavras, use o início real em `desde`. Omita `antes_s` e `dur`. Uma duração diferente só é aceita com pedido explícito da pessoa (`duracao_solicitada` no traço). Use câmera estável nas cenas com marcas.

O texto da legenda e do título vem da fala. Omita texto e texto2 nos títulos. `corrige` pode ajustar acentos, caixa e pontuação. Se alterar palavras, confirme com `cn.py ouvir` no trecho real. Só use `solicitado` como verdadeiro no item de correção ou título se a pessoa tiver fornecido o novo texto. Refaça a prévia completa após qualquer ajuste.

Tudo é preso às **palavras numeradas** de `_cn/frases.txt` (`[54]queixo` → `"em": 54`). Tempos em segundos só quando preciso.

```json
{
  "cenas": [
    {"em": 0,   "midia": "antes_frente.jpg"},
    {"em": 9,   "midia": "video_paciente.mov", "inicio": 1.6},
    {"em": 16,  "midia": "clipe_consulta.mov"},
    {"em": 37,  "midia": "antes_perfil.jpg"},
    {"em": 66,  "midia": "antes_frente.jpg"},
    {"em": 107, "midia": "depois_frente.jpg", "entra": "fusao"},
    {"em": 117, "comparativo": {"antes": "antes_perfil.jpg", "depois": "depois_perfil.jpg"}}
  ],
  "tracos": [
    {"area": "linha",     "em": 42},
    {"area": "queixo",    "em": 55, "antes_s": 0.10},
    {"area": "labios",    "em": 64, "antes_s": -0.12},
    {"area": "queixo",    "em": 81, "antes_s": -0.14},
    {"area": "labios",    "em": 88, "antes_s": 0.34},
    {"area": "malar",     "em": 91, "antes_s": -0.19},
    {"area": "mandibula", "em": 94, "antes_s": -0.09}
  ],
  "somem": {"em": 103},
  "logo": {"arquivo": "logo.png", "largura": 560, "y": 0.745, "alfa": 0.88},
  "corrige": [{"de": 90, "ate": 91, "texto": "malar"}],
  "ajustes": {"antes_perfil.jpg": {"pogonio": [434, 828]}, "antes_frente.jpg": {"152": [610, 980]}}
}
```

## Padrões da biblioteca

Leia `biblioteca.md`. Nos sete tipos, calcule o mapa após cortar a 1,1×. No cartão de Resultado 1, omitir zoom ativa o cálculo pela fala. Para travar uma abertura explicitamente solicitada use `"padrao_biblioteca":false` na raiz do mapa.

## Conferência das marcas

- Identifique na fala já cortada o papel da região (`"fase": "queixa"` ou `"fase": "tratamento"`). Registre em `em` o índice da palavra e em `palavra` o texto dela. O motor confere os dois para detectar índices antigos. Para uma expressão de mais de uma palavra, `desde` é o índice da primeira palavra daquela expressão. A marca pode começar até 0,40 s antes da palavra principal, apenas dentro dessa expressão e da foto correta, quando for preciso para completar o desenho. Sem expressão anterior, omita `desde`. Um `antes_s` explícito tem prioridade.
- Exemplo didático para uma fala que tenha `[14]falta [15]de [16]contorno` na transcrição atual. Use `{"area":"mandibula","fase":"queixa","em":16,"palavra":"contorno","desde":14}`. Os índices mudam a cada gravação.
- `cn.py conferir <pasta>` gera `_cn/conferencia.json` antes da montagem. Confira a imagem, o início, a conclusão e os quadros inteiros que sobram antes da saída. A conta considera a velocidade da fala, a troca de foto e o desaparecimento de traços sobrepostos. Quatro quadros são uma margem técnica mínima. Dê mais tempo de leitura sempre que a fala permitir. Se faltar espaço, retire cortes opcionais, estenda a cena correta ou use o começo real da expressão. Nunca force uma duração minúscula. Se a fala terminar cedo, explique o limite.
- Para rever uma região, use `cn.py video <pasta> --quadros 3.2,3.8` com os tempos indicados no relatório. Confira a posição na foto real. Se o corte mudar, refaça os vínculos com as palavras antes de exportar.

## cenas
- `em` (palavra) ou `t` (segundos): onde a cena começa. A primeira começa em 0. O corte cai 0,08 s depois da palavra.
- `midia`: nome do arquivo em `midia/`, foto ou clipe. Clipe aceita `"inicio"` (segundo do clipe em que começa).
  **Quadro parado de vídeo**: `<vídeo>_parado.jpg` (criado pela preparação em `_cn/parados/`); entra como foto.
- Foto de **frente ou 3/4** sem `camera`: enquadrada pelo rosto como na antes-depois (cabeça perto do alto, queixo a 65%).
  `"camera": {"zoom": [1.0, 1.03]}` acrescenta a aproximação lenta da abertura. **Não** use `foco` nessas fotos.
- **Tipo perfil: deixe as fotos sem `camera`** (dono, 14/12 noite: "ficou muito parado"). Cada foto aproxima sozinha
  desde que entra até o primeiro desenho dela começar (até 15%, devagar) e chega parada ali: daí em diante só o
  traço se mexe. Foto sem desenho aproxima a cena toda.
- `camera` de foto de **perfil**: `{"D": px ou [de, até], "nariz": [fx, fy]}`. `D` = do pé do nariz ao fundo do
  queixo, na tela (~215); a lista faz um movimento lento. `nariz` = onde cai a ponta do nariz, em fração
  da tela (padrão [0.22, 0.43], espelhado sozinho quando o rosto olha para a direita).
- `camera` de foto qualquer: `{"zoom": n ou [de, até], "foco": [fx, fy], "em_tela": [fx, fy]}`.
- `"entra": "fusao"`: entra por fusão de 0,3 s (use só na virada antes → depois). Sem `camera`, a foto nova é **posta em
  cima da anterior** pelos pontos do rosto (as duas precisam ser do mesmo tipo: perfil com perfil, 3/4 com 3/4).
  `"alinhar": false` desliga.
- `{"comparativo": {"antes": "...", "depois": "..."}}`: o antes e depois deslizando. Aceita `camera_antes` / `camera_depois`.

## tracos
- `area`: `linha`, `queixo`, `labios`, `malar`, `mandibula`. O desenho sai conforme a foto da cena:
  - foto de **perfil** (fase 1): `linha` vertical, `queixo` e `labios` = contornos colados na pele; a `linha` só numa
    frase que fala do perfil (queixo, nariz, lábios, alinhamento, projeção...): em outra frase a skill a deixa de fora;
  - **frente ou 3/4** (fase 2): as linhas do estilo contorno da antes-depois (borda do queixo, contorno da boca, triângulo
    da maçã, linha da mandíbula); de frente, os dois lados juntos.
  - `forma: "seta"`: as setas medidas no modelo (no perfil, só quando não há outra foto).
- `em` + `antes_s`: começa na palavra, `antes_s` segundos antes (negativo = depois). `dur`: duração do desenho
  (padrões: linha 1,07; contornos do perfil 0,8–0,85; queixo e lábios na frente 0,7; malar 0,9; mandíbula 1,05; seta 0).
- O traço fica enquanto a mesma foto estiver na tela (atravessa cortes de câmera) e sai quando a foto muda.

## somem / logo / corrige
- `somem`: os traços que ainda estão na tela saem todos juntos, de uma vez, na palavra dada (`dur` > 0 esmaece).
- `logo`: arquivo na pasta; só aparece no comparativo.
- `corrige`: troca o texto da legenda quando a transcrição errou (`de`..`ate` = intervalo de palavras que viram `texto`;
  o texto pode ter várias palavras, como `"a maçã do"`). Antes de corrigir, `cn.py ouvir <pasta> <de> <até>` ouve o trecho sozinho.

## tipo lousa (segunda referência, `references/lousa.md`)
Tudo numa foto calma de frente ou 3/4: marca as queixas, apaga uma a uma, marca o tratamento; depois zoom para o
resultado, escurece, e os comparativos lado a lado. Linha cheia e fina.

```json
{
  "tipo": "lousa",
  "cenas": [
    {"em": 0,   "midia": "antes_frente.jpg", "camera": {"rosto": 0.24, "zoom": [1.0, 1.15]}},
    {"em": 8,   "antes_s": 0.17, "midia": "antes_perfil.jpg", "camera": {"D": [170, 195]}},
    {"em": 17,  "antes_s": 0.15, "midia": "antes_frente.jpg"},
    {"em": 102, "midia": "depois_frente.jpg", "entra": "zoom", "camera": {"zoom": [1.0, 1.05]}},
    {"em": 110, "midia": "antes_perfil.jpg", "entra": "preto"},
    {"t": 34.1, "midia": "depois_perfil.jpg", "camera": {"D": [190, 205]}},
    {"t": 37.1, "midia": "depois_frente.jpg", "camera": {"zoom": [1.0, 1.07]}},
    {"t": 40.1, "comparativo": {"antes": "antes_perfil.jpg", "depois": "depois_perfil.jpg", "modo": "metades"}},
    {"t": 43.1, "comparativo": {"antes": "antes_frente.jpg", "depois": "depois_frente.jpg", "modo": "metades"}}
  ],
  "tracos": [
    {"area": "olheira", "em": 21, "antes_s": 0.19},
    {"area": "labios",  "em": 31},
    {"area": "bigode",  "em": 39, "antes_s": 0.19},
    {"area": "malar",   "em": 68},
    {"area": "labios",  "em": 75, "antes_s": 0.1},
    {"area": "queixo",  "em": 82, "antes_s": -0.13},
    {"area": "bigode",  "em": 86, "antes_s": 0.16},
    {"area": "botox",   "em": 90, "antes_s": 0.13}
  ],
  "apaga": {"em": 59}
}
```
- `"tipo": "lousa"`: liga tudo abaixo. As marcas vão em foto de **frente ou 3/4**; num perfil, a área do perfil sai com a forma
  do tipo perfil e o traço da lousa (14/12).
- Áreas: `olheira`, `bigode`, `labios`, `malar`, `queixo`, `mandibula`, `botox`. Antes do `apaga` cada uma sai como
  **queixa** (olheira, risco do bigode, bordas dos lábios); depois, como **tratamento** (triângulo da maçã, gotinhas e
  arco do lábio, curva do queixo, triangulozinho ao lado da asa do nariz, pontinhos do Botox). `"fase"` força uma das duas.
- `apaga`: na palavra da virada ("transformar", "mudar"), as queixas somem uma por vez, da última para a primeira
  (`"passo"`: segundos entre uma e outra, padrão 0,33).
- A duração de cada marca já vem medida do modelo (`dur` muda, se precisar). Marca dos dois lados = um lado, pausa, o outro.
- Cenas: `"entra": "zoom"` = mergulho com borrão para o resultado (a troca cai 0,17 s depois da palavra);
  `"entra": "preto"` = escurece e volta (a troca cai na palavra). `camera` aceita `"rosto"` (fração da altura para a
  testa-queixo; padrão 0,30) e `"queixo"` (padrão 0,61), além de `"zoom"` e `"x"` (onde fica o rosto na largura,
  padrão 0,5; no lado a lado de 3/4, 0,38–0,42 tira a orelha e mostra os dois olhos). Uma `camera_antes`/`camera_depois`
  substitui o padrão inteiro: repita `rosto` e `queixo`.
- Comparativo `"modo": "metades"`: antes à esquerda, depois à direita, parados, a tela toda. Cortes a cada 3 s no final.
- Sem foto de 3/4: use a de frente para as marcas e a de perfil como "o outro ângulo" (como no exemplo).

## tipo dividido (terceira referência, `references/dividido.md`)
Tela dividida: em cima a paciente (as cenas e as marcas abaixo), embaixo a profissional falando (sai sozinha do vídeo
dela, já cortado). Antes do mapa, o corte da fala em `_cn/cortes.json`:

```json
{"ficam": [[52, 70], [118, 141], [150, 203], [210, 222], [240, 262], [281, 297, "junto"], [305, 331]],
 "tirar_palavras": []}
```
- Os números acima são de uma gravação inventada, só para mostrar o formato: os seus saem do `frases.txt` da sua.
- `ficam`: intervalos de palavras do `frases.txt` do bruto, inclusive, na ordem da gravação. Entre um e outro o corte é
  **visível** (a aproximação de baixo troca). `"junto"` no fim do intervalo = ele continua a mesma frase do anterior
  (outra tomada do fim da frase): corte **escondido**. Intervalos colados (o seguinte começa na palavra logo depois)
  são a mesma fala, sem corte. Sem o arquivo fica tudo. Quais ficam: `references/dividido.md`, "Quando cortar".
- `tirar_palavras`: tropeço dentro do que fica (corte escondido). `pausa_max` (0,55): silêncio maior que isto vira
  ~0,2 s. `velocidade` (1,1): a fala toda acelera assim, sem mudar o tom.
- Depois de `cn.py cortar`, o `frases.txt` é o do corte: é dele que saem os números do mapa. Para mexer no corte de
  novo, os números do `cortes.json` continuam os do bruto, em `_cn/frases_bruto.txt`.

```json
{
  "tipo": "dividido",
  "cenas": [
    {"t": 0,    "midia": "antes_perfil.jpg"},
    {"em": 112, "midia": "depois_34_esquerda.jpg", "camera": {"zoom": [1.0, 1.13]}},
    {"em": 120, "midia": "depois_frente.jpg",      "camera": {"zoom": [1.0, 1.15]}},
    {"em": 130, "midia": "depois_34_direita.jpg",  "camera": {"zoom": [1.0, 1.07]}},
    {"em": 137, "midia": "antes_perfil2.jpg", "entra": "preto", "camera": {"D": 236}},
    {"em": 149, "midia": "depois_34_esquerda.jpg", "entra": "fusao"}
  ],
  "tracos": [
    {"area": "queixo", "em": 56},
    {"area": "nariz",  "em": 63, "antes_s": 0.3},
    {"area": "labios", "em": 69},
    {"area": "maca",   "em": 93}
  ],
  "fala": {"trocas": null}
}
```
- `"tipo": "dividido"`: liga tudo abaixo. No modelo as marcas iam só no antes de **perfil** (`queixo`, `nariz`, `labios`,
  `maca`), cada uma na palavra da área (o queixo e o nariz começam um pouco antes) e ficavam até o corte para o depois.
  Desde 14/12 (dono) toda área dita ganha marca, também na queixa: as da frente do rosto (`olheira`, `bigode`,
  `marionete`, `papada`...) vão numa foto de frente ou de 3/4 na metade de cima (ver "Marcas em todos os tipos" na SKILL.md).
- Perfil: ponta do nariz a 14% da largura e 44% da altura da metade de cima; o tamanho sai do alto do nariz ao queixo.
  `camera: {"D": 236}` aproxima (o segundo antes do modelo vinha ~20% mais perto, sem marcas). 3/4 e frente: pelo rosto
  (testa-queixo 0,45 da metade, queixo a 0,69), com `"zoom": [1, 1.13]` = a aproximação lenta.
- `"entra": "preto"` = só a metade de cima escurece e volta; `"entra": "fusao"` = 0,47 s, o antes cresce enquanto some.
  Embaixo a profissional segue sem parar.
- `fala.trocas`: palavras em que a aproximação de baixo troca (aberto/fechado). Padrão: nos cortes visíveis da fala
  (o escondido não troca, como no modelo). `fala.rosto` (0,31) e `fala.fechado` (1,14) mudam o enquadramento de baixo.
- A legenda fica logo acima da emenda e some nas pausas (como no modelo).

## tipo canto (quarta referência, `references/canto.md`)
A profissional gravou o caso falando (como no dividido): `cn.py cortar` antes do mapa, do mesmo jeito. Ela aparece
recortada na frente da foto; as marcas são os risquinhos brancos dos outros tipos.

```json
{
  "tipo": "canto",
  "cenas": [
    {"t": 0,    "midia": "antes_34.jpg"},
    {"em": 171, "midia": "depois_34.jpg", "entra": "fusao"}
  ],
  "profissional": [{"t": 0, "modo": "grande"}, {"em": 22, "modo": "canto"}, {"em": 64, "modo": "sai"}],
  "tracos": [
    {"area": "papada",  "em": 66, "antes_s": 0.07, "some": {"em": 104}},
    {"area": "queda",   "em": 75},
    {"area": "tempora", "em": 88},
    {"area": "olheira", "em": 96},
    {"area": "queixo",  "em": 140, "forma": "pontos"}
  ],
  "somem": {"em": 158, "antes_s": 0.03}
}
```
- Os números são de uma fala inventada, só para mostrar o formato.
- `profissional`: `grande` no gancho, `canto` na palavra em que ela começa a contar o caso, `sai` na palavra que abre a
  explicação do problema (ela some no meio da pausa antes dela). Se houver corte da fala a menos de 0,15 s, a troca vai
  para o corte.
- `tracos`: áreas `queixo`, `nariz`, `labios`, `maca`, `tempora`, `olheira`, `bigode`, `mandibula`, `papada`,
  `marionete`, `queda`. `queixo`, `labios`, `maca` e `mandibula` saem com o desenho branco do tipo perfil na foto de
  frente; `"forma"` (`circulo`, `seta`, `hachura`, `pontos`) pede outro desenho quando cabe. `"some": {"em": N}` = esta marca sai sozinha nessa palavra.
- `somem`: todas as marcas saem juntas no começo da frase da virada; o depois entra por fusão logo depois, na palavra
  do resultado. Sem lado a lado no fim.
- Enquadramento das fotos e o tamanho dela são automáticos (`references/canto.md`); `camera` numa cena ainda manda.

## tipo cartao (quinta referência, `references/cartao.md`)
A profissional gravou o caso falando: `cn.py cortar` antes do mapa, como no dividido. Se a narração for só áudio, sem
corte: os planos dela vêm dos clipes (`"midia"`), e `"fala"` não pode ser usado.

```json
{
  "tipo": "cartao",
  "cenas": [
    {"t": 0,    "fala": "aberto", "cartao": "antes_frente.jpg", "zoom": 13},
    {"em": 19,  "fala": "fechado", "caso": "antes_perfil.jpg"},
    {"em": 41,  "fala": "aberto"},
    {"em": 51,  "midia": "antes_frente.jpg"},
    {"em": 77,  "midia": "procedimento.mov", "inicio": 2.0},
    {"em": 87,  "midia": "antes_frente.jpg"},
    {"em": 104, "fala": "aberto"},
    {"em": 108, "midia": "antes_frente.jpg"},
    {"em": 110, "midia": "depois_frente.jpg", "entra": "derrete"},
    {"em": 123, "midia": "depois_perfil.jpg"},
    {"em": 154, "fala": "fechado", "caso": "depois_perfil.jpg"},
    {"em": 166, "fala": "aberto"}
  ],
  "tracos": [
    {"area": "queixo", "em": 51, "antes_s": -0.15},
    {"area": "nariz",  "em": 58},
    {"area": "labios", "em": 61},
    {"area": "maca",   "em": 87, "antes_s": -0.15}
  ],
  "italico": [11, 12, 17, 18],
  "titulo": {"em": 166, "texto": "cada dia", "em2": 168, "texto2": "mais linda"}
}
```
- Os números são de uma fala de teste, só para mostrar o formato.
- `"fala": "aberto"|"fechado"`: um plano dela (a gravação cortada). Cada corte visível da fala dentro da cena troca o
  plano sozinho. A troca de cena perto de um corte da fala (até 0,15 s) vai para o corte.
- Primeira cena = o gancho. `"cartao"`: a foto (ou vídeo) da paciente no cartão que sobe por trás dela; `"zoom"`: a
  palavra forte em que a imagem aproxima (o texto do gancho fica no cartão até ela; depois vai para o meio da tela).
  O cartão fica no meio, do tamanho do modelo, e quem fala desce até a altura do modelo se precisar; se mesmo assim
  ela cobrir o rosto do caso, a skill põe o cartão ao lado dela, maior (sozinha). `"lugar"` só se a pessoa pedir. O cartão também vale numa cena de clipe
  (`"midia"` de um vídeo dela) e, sem nenhum vídeo dela, numa foto.
- Cena de paciente: corte **na palavra da área**; o traço começa depois do corte (`antes_s` negativo, ~-0,15) e só
  existe na cena de foto. Cada risquinho some 3 s depois de pronto (`"fica": s` muda; `"some": {"em": N}` tira numa
  palavra). Áreas: as do tipo canto (`queixo`, `nariz`, `labios`, `maca`, `tempora`, `olheira`, `bigode`,
  `mandibula`, `papada`, `marionete`, `queda`).
- `"caso": "<foto>"` numa cena de fala: ela vai para um lado e o caso fica num cartão do outro (como a tela do
  computador do modelo). Use quando ela fala da paciente sem citar área ("A paciente me procurou...", "saiu daqui..."),
  1 a 3 vezes, variando a foto (frente/perfil, antes/depois). `"lugar": "caso_dir"` põe o caso à direita.
- `"entra": "derrete"`: o antes escorre no depois (use na virada; o depois é alinhado ao antes pelos pontos do rosto,
  as duas fotos do mesmo ângulo).
- `italico`: números das palavras em itálico serifado (o termo forte do gancho; no modelo, só ali).
- `titulo`: `em` = palavra em que a 1ª linha desliza; `em2` = a da 2ª linha (itálica). `texto`/`texto2` = o que
  escrever (sem eles, as palavras ditas). A legenda some a partir do título.
- Fotos no enquadramento padrão (a legenda, sempre na mesma linha embaixo, cai no pescoço); antes parado, depois
  aproximando devagar. Veio antes e depois de perfil também? Faça o segundo derretimento com eles. `camera` numa cena
  ainda manda.

## tipo simetria (sexta referência, `references/simetria.md`)
Tudo do tipo cartão vale (fala, caso ao lado, traços, itálico, título). Muda isto:

```json
{
  "tipo": "simetria",
  "cenas": [
    {"t": 0,    "fala": "aberto", "cartao": "antes_frente.jpg"},
    {"em": 19,  "fala": "fechado", "caso": "antes_perfil.jpg"},
    {"em": 30,  "midia": "antes_frente.jpg", "entra": "clarao", "linhas": true},
    {"em": 41,  "fala": "aberto"},
    {"em": 51,  "midia": "antes_frente.jpg"},
    {"em": 66,  "fala": "fechado"},
    {"em": 84,  "midia": "antes_frente.jpg"},
    {"em": 104, "fala": "aberto"},
    {"em": 106, "midia": "antes_frente.jpg"},
    {"em": 110, "midia": "depois_frente.jpg", "entra": "funde"},
    {"em": 114, "midia": "antes_perfil.jpg"},
    {"em": 118, "midia": "depois_perfil.jpg", "entra": "funde"},
    {"em": 126, "fala": "fechado"},
    {"em": 129, "midia": "depois_perfil.jpg"},
    {"em": 138, "midia": "depois_frente.jpg"},
    {"em": 154, "fala": "fechado", "caso": "depois_perfil.jpg"},
    {"em": 166, "fala": "aberto"}
  ],
  "tracos": [{"area": "queixo", "em": 51, "antes_s": -0.15}, {"area": "nariz", "em": 58}],
  "italico": [11, 12, 17, 18],
  "destaques": [{"de": 33, "ate": 40, "negrito": [36, 37]}],
  "mensagem": {"arquivo": "print.jpg", "em": 140, "ate": 160},
  "titulo": {"em": 166, "texto": "cada dia", "em2": 168, "texto2": "mais linda"}
}
```
- Gancho **sem** `"zoom"`: o texto fica no cartão até o corte, no meio, trocando em pedaços inteiros.
- Troque de plano a cada ~4 s (mais que no cartão). O plano aberto dela sempre aproxima, sozinho.
- `"entra": "clarao"`: na **primeira** paciente que mostra o problema (1 ou 2 vezes no vídeo). `"linhas": true` numa
  foto **de frente** (com pontos do rosto; num 3/4 as linhas não saem, porque comparam um lado do rosto com o outro), na frase do problema ("rosto mais marcante", "assimetria"): a cena precisa
  de ~3 s para as linhas aparecerem inteiras.
- `"entra": "funde"`: a virada antes → depois (mesmo ângulo), um quadro só de mistura. O antes aproxima x1,06.
- `destaques`: frase forte em 2 linhas, palavra por palavra; `negrito` = as palavras-chave. 1 ou 2 por vídeo, **só
  em trecho em que ela aparece falando** (nunca em cima da foto da paciente).
- Nenhum plano com menos de 1,5 s. Não ponha ela falando em cima de um corte da gravação dela (`fala_trocas`): cubra
  o corte com uma foto. A mesma foto em duas cenas seguidas pode: a 2ª entra no tamanho da virada, sozinha.
- `mensagem`: só se a pasta tiver o print (foto da tela) de uma mensagem **real** da paciente; entra na palavra `em`
  (quando ela diz que recebeu ou começa a ler) e sai em `ate`. Nunca invente uma mensagem.
- Título: a 2ª linha vem da direita; se a fala continua depois dele, o título sobe um pouco e a legenda segue embaixo.

## tipo par (sétima referência, `references/par.md`)
Tudo do tipo simetria vale (fala, itálico, título). Muda isto:

```json
{
  "tipo": "par",
  "cenas": [
    {"t": 0,    "fala": "aberto", "cartao": ["antes_frente.jpg", "depois_frente.jpg"]},
    {"em": 19,  "fala": "fechado"},
    {"em": 41,  "fala": "aberto"},
    {"em": 48,  "midia": "antes_perfil.jpg"},
    {"em": 59,  "midia": "antes_frente.jpg"},
    {"em": 73,  "fala": "fechado", "afasta": true},
    {"em": 84,  "midia": "antes_frente.jpg"},
    {"em": 90,  "fala": "meio", "aproxima": 94},
    {"em": 102, "midia": "antes_frente.jpg"},
    {"em": 105, "midia": "depois_frente.jpg", "entra": "empurra"},
    {"em": 110, "fala": "fechado", "afasta": true},
    {"em": 114, "dividida": ["antes_perfil.jpg", "depois_perfil.jpg"]},
    {"em": 129, "midia": "depois_perfil.jpg"},
    {"em": 138, "midia": "depois_frente.jpg"},
    {"em": 142, "fala": "meio", "aproxima": 145},
    {"em": 154, "fala": "fechado"},
    {"em": 166, "fala": "aberto", "aproxima": 170, "aproxima_suave": true}
  ],
  "tracos": [
    {"em": 51, "area": "contorno", "antes_s": 0.1},
    {"em": 58, "area": "nariz"},
    {"em": 61, "area": "labios", "antes_s": -0.4},
    {"em": 87, "area": "malar"},
    {"em": 130, "area": "linha"}
  ],
  "titulo": {"em": 166, "texto": "cada dia", "em2": 168, "texto2": "mais linda"}
}
```
- `"cartao"` com **duas** fotos (o antes e o depois do mesmo ângulo, de frente de preferência): o par lado a lado. O
  texto do gancho fica embaixo, no cartão, até o corte. A cena seguinte ela falando: o cartão continua e apaga sozinho.
- Planos: `"aberto"`, `"meio"` e `"fechado"`. `"aproxima": <palavra>` = a câmera aproxima forte a partir dessa palavra
  (x1,24 em 2,75 s; `"aproxima_x"` muda o quanto; `"aproxima_suave": true` = o do fim, que começa e termina devagar).
  `"afasta": true` = o plano começa perto e afasta. 2 ou 3 de cada no vídeo, nas frases de ênfase.
- Traços (áreas em `references/par.md`): perfil `contorno` (branco, colado no perfil), `linha`, `nariz`, `mandibula`; frente `labios`
  (pintado, sai sozinho), `malar`/`maca`, `bigode`, `queixo`, `mandibula`. Ficam até a foto sair; a mesma foto em cenas
  seguidas mantém o desenho.
- `"entra": "empurra"`: a virada antes → depois (o depois empurra o antes para a esquerda). 1 vez.
- `"dividida": [antes, depois]`: o par em cima e ela falando embaixo. 1 vez, numa frase sobre o resultado.

## quadro parado (só sem foto)
A fase 2 vai numa **foto** calma (3/4 ou frente). Só quando a pasta não tem nenhuma além do perfil, use o quadro parado que a
preparação tira de cada vídeo (`<vídeo>_parado.jpg`, conferência em `_cn/pontos_<vídeo>_parado.png`): precisa ser a
paciente (não a profissional), rosto neutro, boca fechada, sem mão nem lápis no rosto. Para trocar:
`cn.py parado <pasta> <vídeo> <segundo>`.

## ajustes
Quando o achador errou um ponto do rosto, ou um traço não caiu bem: troque o ponto, em pixels da foto original:
`"ajustes": {"<foto>": {"<ponto>": [x, y]}}`.
- Perfil: `ponta_nariz`, `subnasal`, `labio_sup`, `estomio`, `labio_inf`, `sulco`, `pogonio`, `mento`, `nasio`.
- 3/4: o número do ponto do MediaPipe (`"152"` = fundo do queixo, `"1"` = ponta do nariz, `"13"` = lábio de cima...).

As posições achadas estão em `_cn/pontos.json`, e `_cn/pontos_<foto>.png` mostra onde cada um caiu. Todos os traços se
recalculam a partir dos pontos. Prefira ajustar a mexer nos scripts.
