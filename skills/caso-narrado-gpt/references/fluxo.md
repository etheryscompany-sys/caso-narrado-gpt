## Usar o que a história precisa
A pessoa manda o que tem; a skill entrega **a melhor edição possível com aquilo**, sem pedir mais nada (só avise na
entrega o que teria deixado melhor), seja a gravação de perto ou de longe, curta ou bruta e longa. Depois da
preparação, **abra `_cn/midias.jpg`** (cada foto e 3 quadros de cada vídeo) e decida o lugar de cada arquivo pelo que
a fala conta: entra o que a história precisa, não tudo o que veio (gravação que para na queixa não ganha o depois).
- **Narração em várias gravações** (fala1, fala2...): a preparação junta na ordem do nome.
- **Vídeo dela falando** → tipos dividido, canto, cartão, simetria ou par. **Só áudio** → perfil, lousa ou cartão com os clipes.
- **Clipes da consulta ou do procedimento** → entram nas frases em que ela conta o que fez; no cartão também viram
  planos dela quando não há vídeo dela falando.
- **Vídeo da paciente** → cena própria onde não há traço; para traço, a foto ou o quadro parado do vídeo.
- **Só fotos** → as fotos com aproximação lenta (até o início da marcação); sem perfil, o tipo lousa ou cartão.
- **Faltou o depois** → sem fusão nem derreter: termina na fala (ou na última foto) com a frase do resultado.
- **Foto torta, escura ou pequena** → entra assim mesmo, enquadrada pelo rosto; nunca ampliada além do que aguenta.
- **Rosto primeiro**: o que importa mostrar é o rosto. A cabeça da paciente inteira, sem sobra de roupa; foto estreita
  aproxima em vez de empurrar o rosto para a beirada; quem fala nunca cobre o rosto no cartão (a skill escolhe o lado).
  Sem exagero: o estilo de cada tipo continua.
- **Enquadramento**: a cabeça aparece inteira, a de quem fala também quando ela se mexe (no dividido a skill faz
  isso sozinha; ver `references/dividido.md`). A skill escolhe o de cada foto e de cada gravação olhando o modelo e o
  material (onde está o rosto, para que lado ele vira, onde a legenda cai, quanto a foto aguenta ampliar). A legenda
  nunca cobre olho, nariz ou boca: quem se ajusta é o enquadramento. A legenda fica sempre na mesma linha do vídeo
  inteiro (não pula de lugar).
- **Fotos com o nome do celular** (IMG_4402.jpg, VID_2026...mp4, WhatsApp Image...): a skill depende do nome para
  saber o que é antes, depois e perfil. Olhe as fotos, decida e dê os nomes **antes de montar**:
  `cn.py nomear <pasta> IMG_4402.jpg=antes_frente IMG_4403.jpg=antes_perfil IMG_5120.jpg=depois_frente VID_1.mp4=fala`
  (copia para `midia/`; os originais ficam). De lado = "perfil" no nome; 3/4 = `antes_34`. Se houver dúvida, confirme com a pessoa.
- **Print do Instagram ou de outra tela** (barra do aplicativo, setas e pontinhos do carrossel): dê nome primeiro,
  depois `cn.py grade <pasta> <foto>` (a foto com a régua em px), e `cn.py limpar <pasta> <foto> --recorte x0,y0,x1,y1
  --apagar "x0,y0,x1,y1;x0,y0,x1,y1"`: fica só a foto, sem as setas e os pontinhos. Abra o resultado e confira.
- **Foto pequena** (WhatsApp, ~700 px): a aproximação lenta continua, mais curta, para nunca ficar parada nem mole.
A tabela do que cada tipo faz com cada material está em `references/cartao.md` ("O que muda por causa do material");
vale a mesma ideia para os outros tipos.

## Regras de todos os tipos (a voz manda)
Erros de 13/12, nos testes com material novo. Valem para os 7 tipos.
- **O resultado só aparece na frase que mostra o resultado** ("o resultado foi esse", "olha que lindo", "o
  resultado?", "ficou assim"). **Promessa não é resultado**: em "já já vocês vão ver o resultado", "no final eu
  mostro", "vocês vão ver" continua o ANTES (ou ela falando). O depois entra quando a voz o entrega.
- **Cada marca no papel que a voz dá à área.** Queixa = o que incomodava ("tinha medo", "incomodada", "fino",
  "marcado", "fundo", "cansada"). Tratamento = o que foi feito ("realçar", "fizemos", "trabalhamos", "aplicamos",
  "contornamos", "devolvemos", "suavizamos"). Área que a voz só cita no tratamento nunca ganha marca de queixa.
- **Fala curta** (menos de ~10 s depois da frase do resultado, ou a gravação inteira com menos de ~15 s): o que fica,
  nesta ordem: o antes nas marcas, o depois na frase do resultado, um antes e depois lado a lado no fim. O que sai
  primeiro: o título final, a volta para ela, o segundo lado a lado, o antes parado. Nunca um plano com menos de
  1 s só para caber o modelo inteiro. Na entrega, diga que com a gravação inteira o vídeo fica completo.
- **Legenda é o que ela disse.** Leia o `frases.txt` como quem ouve: palavra que não faz sentido na frase ("amassando
  o rosto") é erro do transcritor, mesmo sem aviso. Rode `cn.py ouvir <pasta> <de> <até>` (os segundos da frase): ele
  ouve só aquele trecho, sozinho, e quase sempre acerta. Se a escuta confirmar o erro, corrija com `"corrige"` (o texto pode ter várias palavras:
  `{"de": 31, "ate": 32, "texto": "a maçã do"}`). Nunca invente: se nem assim fizer sentido, pergunte na entrega.

Leia antes de decidir: `references/conceito.md` (o que cada elemento faz e quando entra) e
`references/mapa.md` (formato do mapa). Guia para quem vai gravar: `references/como-gravar.md`.
## A pasta

```
<pasta>/
  narracao.m4a            a narração (áudio, ou um vídeo só com a voz). Nome começando com "narra"
                          tipos dividido, canto e cartão: o vídeo da profissional falando (narracao.mov ou fala.mov),
                          bruto mesmo; em várias partes, fala1.mov, fala2.mov... (a skill junta na ordem do nome)
  midia/                  fotos e clipes (se não existir a subpasta, vale a própria pasta)
    antes_perfil.jpg      foto de perfil ANTES  (o nome precisa ter "perfil", "lado" ou "lateral")
    depois_perfil.jpg     foto de perfil DEPOIS
    antes_frente.jpg, depois_frente.jpg, clipes da consulta .mp4/.mov ...
    uma foto calma da paciente de 3/4 ou de frente: é nela que entram as linhas do tratamento
  logo.png                opcional: marca que aparece no antes e depois
  termos.txt              opcional: nomes e termos difíceis, um por linha
  _cn/                    trabalho (criado pela skill)
  caso-narrado_v01.mp4    resultado (cada rodada gera uma versão nova)
```

## Etapas

### 1. Preparar
A verificação de `scripts/iniciar.py` já executa `cn.py diagnostico`. Não repita a verificação se ela já passou nesta sessão. A voz é processada na sessão, com o modelo do ZIP ou um modelo compatível já disponível. A etapa preparar também funciona diretamente. Para uma gravação longa, repita o comando ao ler CONTINUA. A transcrição parcial fica em _cn e é retomada pelo áudio e pelos parâmetros da sessão. Não edite o arquivo de progresso. Não corte nem monte com frases parciais.

Transcreva o material do caso do zero em pasta nova. Só use `tempos.json` se a pessoa já tiver fornecido expressamente os tempos reais da gravação. Confira a ortografia, as palavras agrupadas, as pausas e principalmente o termo que aciona cada marca. Em caso de dúvida, ouça o original e rode `cn.py ouvir` no trecho. Corrija apenas a legenda e confira a sincronização antes de entregar.

`cn.py preparar <pasta>` – ouve a narração (tempo de cada palavra), padroniza os clipes (1080×1920, 30 fps),
acha o rosto de perfil nas fotos de perfil (pela silhueta: nariz, lábios, queixo), os pontos do rosto nas demais fotos e,
em cada vídeo, o quadro mais parado com o rosto de 3/4 (`<vídeo>_parado.jpg`, para a fase 2). Sai `_cn/frases.txt`: cada frase com cada
palavra numerada (`[54]queixo`). Palavra com `⚠ ouvir` = transcrição insegura (pouca certeza, ou soa quase como um
termo do rosto sem ser ele: `amassando o (maçã do?)`): rode `cn.py ouvir <pasta> <de> <até>` e corrija com
`"corrige"` no mapa. Os pontos do rosto ficam em `_cn/pontos.json` e a conferência visual em `_cn/pontos_<foto>.png`:
**abra e confira** que nariz, lábios e queixo estão no lugar certo (no perfil que não é 90° puro, os lábios e o canto
do olho, ponto branco, vêm dos pontos reais do rosto; no perfil puro, da proporção: confira com mais cuidado). Nos quadros parados confira também que é **a
paciente** (não a profissional), de boca fechada e sem mão ou lápis no rosto; se não for, escolha outro segundo do vídeo
e rode `cn.py parado <pasta> <vídeo> <segundo>`.

### 1b. Cortar nos sete tipos
A gravação da profissional costuma vir bruta e inteira (tomadas repetidas, conversa com quem filma). Antes de decidir,
leia em `references/dividido.md` a seção **"Quando cortar e quando não cortar"** (as regras tiradas da edição do
modelo) e `frases.txt` inteiro, do começo ao fim. Em resumo: de cada frase do roteiro fica a **última versão
completa** (`↻` marca a que é dita de novo depois), até na abertura; sai tudo o que não é roteiro; uma frase pode
juntar duas tomadas (`"junto"`, corte escondido). Escreva `_cn/cortes.json` e rode `cn.py cortar <pasta>`: sai a fala
cortada a 1,1×, o vídeo dela no tempo do corte e o `frases.txt` de novo (**os números das palavras
mudam**: escreva o mapa depois). A emenda seca, o silêncio longo e qual corte troca a aproximação saem sozinhos.
Se há vídeo de fala, **abra `_cn/cortes_conferir.jpg`** (quadros de cada corte) e releia o `frases.txt` cortado como quem ouve; ajuste e
corte de novo se preciso (os números do cortes.json são sempre os do bruto, guardados em `_cn/frases_bruto.txt`).
Formato em `references/mapa.md` (seção "tipo dividido").

### 2. Mapa
Leia `frases.txt` inteiro e escreva `_cn/mapa.json` (formato em `references/mapa.md`):

- **cenas**: o que aparece na tela, preso a uma palavra (`"em": 37`). Poucas: 6 a 7 trocas em 40 s.
- **tracos**: cada traço preso à palavra da área (`queixo`, `lábios`, `malar`, `mandíbula`). O mesmo nome dá um desenho
  diferente conforme a foto: no perfil, contorno (o problema); no 3/4, seta ou arco (o que foi feito).
- **somem**: os traços do tratamento saem de uma vez na frase do resultado.

No tipo **lousa** siga `references/lousa.md` e o exemplo de `references/mapa.md` (seção "tipo lousa"), com no
máximo 3 fotos até os desenhos começarem (um ângulo, o outro e a volta ao primeiro); no tipo
**dividido**, `references/dividido.md` e a seção "tipo dividido" do mapa; no **canto**, `references/canto.md` e a
seção "tipo canto"; no **cartao**, `references/cartao.md` e a seção "tipo cartao"; no **simetria**,
`references/simetria.md` e a seção "tipo simetria"; no **par**, `references/par.md` e a seção "tipo par". O resto
desta etapa é do tipo perfil.

As duas fases (como no modelo; detalhes em `references/conceito.md`):
- **Diagnóstico** (a narração conta o que falta): a foto de perfil puro, com a `linha` e os contornos de `queixo` e `labios`.
- **Tratamento** (a narração conta o que foi feito): corte para a foto calma de 3/4 (ou, sem ela, a de frente) e
  desenhe `queixo`, `labios`, `malar` e `mandibula`, cada um na sua palavra. **Nunca** um quadro de vídeo com a paciente
  falando ou fazendo careta; quadro parado só se não houver nenhuma foto além do perfil.
- **Resultado**: o depois no mesmo ângulo, por fusão (a skill alinha um em cima do outro).
- Fotos de frente e 3/4 são enquadradas sozinhas pelo rosto (como na antes-depois): não ponha `foco` nelas.
- Ângulo diferente do modelo (rosto pouco virado, sem vídeo de 3/4): adapte; o que importa é o estilo.

Regras que valem sempre:
- O corte cai **na palavra que muda o assunto**, nunca no meio de uma ideia.
- Cada traço começa perto da palavra que o explica (de 0,4 s antes a 0,1 s depois) e só existe na cena de foto.
- O comparativo final (perfis lado a lado) fica nas últimas 3 s, em cima da frase do resultado.
- A **linha do perfil** (e os contornos do diagnóstico) só entram quando a fala fala do perfil. Foto de perfil posta
  só para dar ritmo fica sem marca; nos tipos lousa e perfil, foto sem marca e sem câmera no mapa aproxima devagar
  sozinha (pedido do dono, 14/12). No tipo perfil, toda foto (com ou sem marca) fica sem câmera no mapa: aproxima
  desde que entra até o primeiro desenho começar e para ali.
- Antes de gravar o mapa confira: todas as áreas ditas ganharam traço? Os traços cabem na ordem em que são ditos?

**Marcas em todos os tipos (vale acima do que cada referência conta do seu modelo):**
- Todo tipo desenha todas as áreas. Se o tipo não tem a sua, a skill usa a forma aprovada de outro tipo, com o traço
  do tipo do vídeo: não troque de tipo nem deixe área sem marca por isso.
- **A queixa também ganha marca**, na palavra de cada área, e não só o tratamento. As marcas da queixa saem quando a
  história passa para o tratamento (`"some"` na primeira palavra do tratamento, ou a troca de foto); o tratamento
  marca de novo na palavra dele.
- **Um desenho nunca fica por cima do outro**: quando um começa cruzando ou entrando em outro que ainda está na tela
  (a linha da mandíbula no círculo da marionete), o de antes sai sozinho nessa hora, em todos os tipos (dono, 14/12
  noite). Não precisa de `"some"` para isso; desenhos que só ficam perto continuam.
- Área da frente do rosto (olheira, bigode, marionete, papada, têmpora, queda, Botox) vai numa foto de frente ou de
  3/4: se a cena da hora é o perfil, ponha a foto de frente ou de 3/4 nessa palavra. No perfil: linha, queixo, lábios,
  maçã, malar, mandíbula e nariz.
- Use o que a história precisa, não tudo o que veio: se a gravação para antes do tratamento ou do resultado (gravação
  incompleta), o vídeo termina onde a fala termina e você avisa na entrega o que falta gravar.

### 3. Conferência e prévia
Execute `cn.py conferir <pasta>` e reveja cada marca de `_cn/conferencia.json` junto com as palavras de `frases.txt`. Veja o início e o último quadro visível. O relatório mede a duração e identifica conflitos. A posição no rosto precisa de conferência visual.

`cn.py previa <pasta>` grava `_cn/previa.jpg` com os momentos que importam (cortes, fusão, cada traço
pronto, comparativo). **Abra e confira** antes de montar. Para ver um traço de perto:
`cn.py video <pasta> --quadros 18.6,26.7`. Se um traço não caiu no lugar certo, mova-o com `"ajustes"`
(`references/mapa.md`) em vez de mexer no código.

### 4. Vídeo
`cn.py video <pasta>` monta tudo (com `--ate 20` só os 20 primeiros segundos, para testar). Sai
`caso-narrado_vNN.mp4` e `_cn/conferir_vNN.jpg`. Abra a folha de conferência.

### 5. Entregar
Compartilhe o MP4 conforme as instruções de entrega da skill.

## Limites
- Uma paciente por vídeo. Narração em várias partes: juntadas na ordem do nome (nomeie fala1, fala2...).
- O perfil é achado pela silhueta: precisa de foto de perfil de verdade (de lado, fundo liso ajuda).
- Na foto de frente/3/4 as áreas usam a anatomia da antes-depois (`scripts/alvo.py`, copiado de lá); **sempre confira na prévia**.
- Não inventa doses nem nomes de produto: o texto é só o que a narração diz.

## Créditos
Fontes EB Garamond, Open Sans e Newsreader (OFL), detector de pontos do rosto MediaPipe (Apache-2.0) e técnicas próprias. Ver `CREDITOS.md`.
