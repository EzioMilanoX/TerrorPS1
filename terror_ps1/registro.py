# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""O registro por noite: o `SessionLog` da engine (v0.6.0) em `sessao.jsonl`, na pasta do
progresso (%APPDATA%/TerrorPS1; com TERROR_PS1_PROGRESSO, na pasta dele -- os testes usam).

Para medir antes de calibrar: cada noite grava `noite_inicio`, uma `morte` por vez que alguem
te pega (gravada na hora) e `noite_fim` (venceu, saiu ou fechou o jogo) com a duracao e o
`regras.resumo` -- mortes por monstro, como o vulto te achou (luz, perto ou qual som), o que fez
o Cego correr, tempo escondido, mentiras, pilhas, fotos e recados. Nunca derruba o jogo."""
from __future__ import annotations

from ouroboros.bootstrap.session_log import SessionLog

import terror_ps1
from terror_ps1 import progresso

MAX_BYTES = 1_000_000  # passou disso, o arquivo vira sessao.1.jsonl (um so) e comeca outro


def caminho():
    return progresso.caminho().with_name("sessao.jsonl")


def abrir() -> SessionLog:
    return SessionLog(caminho(), game_version=terror_ps1.__version__, max_bytes=MAX_BYTES, meta={"jogo": "TerrorPS1"})
