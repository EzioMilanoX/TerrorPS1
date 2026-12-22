# Rascunho da página no itch.io (local, não publicado)

Rascunho para colar no itch.io quando for publicar. Nada aqui foi enviado; publicar, subir o zip
e configurar o butler ficam com quem cuida do projeto.

## Configuração da página

- **Tipo:** Downloadable. **Preço:** gratuito (sem valor sugerido, ou "pague quanto quiser" com mínimo 0).
- **Plataforma:** Windows. **Arquivo:** o `TerrorPS1-windows.zip` da release (a pasta `TerrorPS1/`
  inteira, onedir; não um `.exe` único).
- **Gênero:** Horror. **Etiquetas:** `psx`, `ps1`, `horror`, `japanese-folklore`, `first-person`,
  `low-poly`, `retro`, `singleplayer`.
- **Extra:** o `docs/diario.html` como arquivo à parte ("o diário de quem sobreviveu", abre no navegador).
- **Imagens:** capa 630×500 e 3 a 5 capturas com a fita VHS (a floresta com a lanterna, o
  arrozal com o Cego ao fundo, o cemitério com ela de pé, a roda do torii, uma polaroide com
  um recado em tinta UV).

## Texto (PT-BR)

**Terror PS1**

A Ayame sumiu na floresta. Sete omamori, um santuário, e até amanhecer.

Terror em primeira pessoa, low poly, com a imagem de um PS1 gravado numa fita VHS. Oito noites,
sete monstros e uma regra para cada um: o vulto só anda quando a luz não está nele; o Cego
não enxerga, só ouve; a falsa espera que você dê as costas. O som é a pista justa: o galho que
quebra vem do lado em que ele está.

- 7 noites, uma noite secreta, dois finais e um pesadelo.
- Morrer conta a história: cada morte revela um pouco mais da verdade.
- A câmera mostra o que a floresta esconde.
- Opções de brilho, volume, mouse, fita VHS e tremor.

Precisa de uma placa de vídeo com OpenGL 3.3 (qualquer integrada recente serve).

**Como abrir:** extraia o zip e abra `TerrorPS1/TerrorPS1.exe`. O jogo não tem assinatura
digital, então o Windows pode mostrar "O Windows protegeu o computador": clique em
**Mais informações → Executar assim mesmo**. O progresso fica salvo em `%APPDATA%\TerrorPS1`.

## Text (EN)

**Terror PS1**

Ayame went missing in the forest. Seven omamori, one shrine, and until dawn.

First-person low-poly horror that looks like a PS1 game recorded on a VHS tape. Eight nights,
seven monsters and one rule for each: the shadow only moves when your light is off it; the
Blind One cannot see, only hear; the false one waits for you to turn your back. Sound is the
fair clue: the snapping branch comes from the side he is on.

- 7 nights, a secret night, two endings and a nightmare mode.
- Dying tells the story: each death reveals a little more of the truth.
- The camera shows what the forest hides.
- Brightness, volume, mouse, VHS and shake options.

Needs a graphics card with OpenGL 3.3 (any recent integrated GPU works). The game itself is in
Portuguese for now.

**How to open:** extract the zip and run `TerrorPS1/TerrorPS1.exe`. The game is not digitally
signed, so Windows may show "Windows protected your PC": click **More info → Run anyway**.

## Correções depois de publicar (butler)

```bash
butler push dist/TerrorPS1 <conta>/terror-ps1:windows --userversion 0.4.0
```

O login do butler (`butler login`) e a chave de API ficam fora do repositório.
