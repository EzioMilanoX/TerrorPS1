# Changelog — Terror PS1

## Não lançado

### Novo
- **Som abafado atrás do obstáculo.** Os sons de fora (monstros, bichos, chuva, a roda, o guizo)
  ganharam uma versão abafada, pré-gerada com o `_passa_baixa` de `sons.py` (nada filtrado em
  tempo real). Toca quando há tronco ou parede entre o som e você (`regras.abafado`, a mesma
  visão de `regras.ve`) e, submerso, sempre.
- **A imagem avisa a regra.** A fita sobe quando a Imitadora está perto e você de costas
  (`regras.imitadora_vem`, a mesma conta da regra dela); a imagem sacode quando a luz pega as
  costas do Fantoche; um estalo agudo (`estalo_agudo`) quando a luz entra na Pequena e você a vê
  (atrás da parede, nada: o sinal não entrega onde ela está).
- **Inscrições que só a foto mostra.** Recados em tinta UV (as frases do diário) em 2 ou 3
  lugares por noite (`verdades.RECADOS`): a foto que pega um deles mostra o recado na polaroide,
  e a primeira foto de cada um devolve o filme.
- **Registro por noite** (`registro.py`, o `SessionLog` da engine 0.6.0): `sessao.jsonl` ao lado do
  progresso, com `noite_inicio`, cada `morte` (quem e onde, gravada na hora) e `noite_fim` (venceu,
  saiu ou fechou) com a duração e a conta da noite (`regras.Conta`/`regras.resumo`): mortes por
  monstro, como o vulto te achou (luz, perto ou qual som), o que fez o Cego correr, tempo
  escondido, mentiras, pilhas, fotos e recados. Para medir antes de calibrar.
- **Opções de vídeo e som** no menu (`opcoes.py`, `opcoes.json` ao lado do progresso): brilho,
  volume, mouse, fita VHS, tremor (0 desliga também o tremor dos vértices) e tela cheia.
- **Aviso quando o OpenGL falha.** Se a placa ou o driver não abre o OpenGL 3.3, uma caixa de
  mensagem diz o que houve e o que tentar (driver, placa dedicada, fora de VM/área remota), com o
  erro no fim, e o jogo sai com código 1. Antes o `.exe` (sem console) fechava calado. Só erro de
  vídeo vira aviso (`aviso_video.falha_de_video`: ModernGL faltando, erro da ModernGL ou erro do
  SDL falando de GL/contexto); qualquer outro erro sobe como antes.
- **Céu em gradiente** (`Ceu3D` da engine 0.7.0) no lugar do fundo liso da névoa: tirado da
  `nevoa` de cada mapa (`cena.cores_do_ceu`, sem cores escritas à mão), o horizonte um pouco mais
  claro e azulado e o alto mais escuro, então a copa das árvores, os telhados e os postes recortam
  contra o horizonte em vez de sumir na névoa. Segue o que a névoa já fazia: escurece com a lua se
  pondo, achata com a chuva, abre no amanhecer, fica vermelho no pesadelo (o espelho não muda nada).
  Sutil: a noite continua escura. Os números ficam juntos no topo de `cena.py` (`CEU_*`);
  `Mapa.ceu = (horizonte, alto)` troca os ganhos num mapa só. Nova opção **Céu** (0 = o fundo liso
  de antes). O `Ceu3D` é reaproveitado enquanto a cor não muda (arredondada abaixo do que os 5 bits
  mostram); só a lua se pondo, a chuva e o amanhecer montam outro.

### Depende de
- OuroborosEngine 0.7.0 (`IRenderer3D.definir_ceu`, `Ceu3D`).

## 0.4.0 (2026-11-26)

### Mudou
- **Malhas da engine.** `terror_ps1/malhas.py` deixou de ser a cópia dos construtores da vitrine:
  `bloco`, `cone`, `esfera` (o antigo `icosaedro`), `plano`/`terreno` (o antigo `chao`) e o giro
  (`Malha.girada`, no lugar de `ang`/`pivo`) vêm de `ouroboros.interfaces.malhas3d`. Ficaram no
  jogo os modelos compostos (torii, lanterna, pinheiro, vulto). As `geometria()` e `malha_*`
  devolvem `Malha` em vez de lista de triângulos. Geometria conferida triângulo a triângulo contra
  a versão anterior: igual em tudo, menos o barco virado do arrozal (mesmos vértices; antes era
  um espelho que deixava as faces viradas para dentro, agora é um giro de 90° e as faces ficam
  para fora — a luz bate nele do lado certo).
- **Colisão da engine.** `regras.colidir` e `Mapa.circulos_perto`/`montar_grade` saíram: o mapa
  monta um `MundoColisao3D` (`Mapa.montar_colisao`, `Mapa.mundo`), troncos e postes como
  `Capsula`, paredes como `AABB`, e o jogador anda com `mover_capsula` (`regras.mover`; e
  `regras.assentar`/`regras.livre`). O movimento é dividido em passos curtos (não atravessa
  parede fina), e ser empurrado pelo Fantoche ao soltar agora desliza até lá em vez de
  teletransportar (não atravessa mais parede).
- **Árvores e paredes tapam a visão** (`tem_visao`): a floresta só considera "na vista" o que
  não está atrás de um tronco ou parede (então ela também mente atrás deles), e o vulto só vê a
  sua lanterna de longe (e você entrando no esconderijo) se nada estiver no meio. Obstáculos
  baixos (pedra, mesa, poço, túmulo, carteira, borda da piscina) seguram o corpo mas não tapam.
  Nenhum número de jogo foi recalibrado; na floresta, uma linha de 20 m entre ele e você fica
  tapada cerca de metade das vezes.

### Depende de
- OuroborosEngine com `ouroboros.core.colisao3d` e `ouroboros.interfaces.malhas3d` (engine
  0.4.0 ou mais nova).

## 0.3.0 (2026-11-12)

Publicada como v0.9.0 e renumerada em 2026-11-25 para seguir a sequência (a v0.7.0 virou v0.2.0).
Sete noites, a roda, o rio secreto e o pesadelo (ver `CLAUDE.md` e `HISTORIA.md`).
