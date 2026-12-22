# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Composicao: o CompositionRoot monta o renderer "gl" (config.json); o jogo abre no menu, e
cada noite e uma cena empilhada por cima dele (ESC volta)."""
from __future__ import annotations

from ouroboros.bootstrap.composition_root import CompositionRoot
from ouroboros.bootstrap.engine_config import EngineConfig
from ouroboros.bootstrap.game_loop import GameLoop
from ouroboros.bootstrap.session_log import SessionLog

from terror_ps1 import opcoes, progresso, regras
from terror_ps1.cena import TerrorScene
from terror_ps1.menu import MenuScene


def build_game(config: EngineConfig, registro: SessionLog | None = None) -> GameLoop:
    """`registro`: o registro por noite (`terror_ps1.registro.abrir()`); quem abre, fecha."""
    game_loop = CompositionRoot(config).build()
    op = opcoes.carregar()  # o menu e as noites dividem as mesmas opcoes
    if op.tela_cheia:
        game_loop.renderer.set_fullscreen(True)

    def jogar(estado, modo: str) -> None:
        game_loop.push_scene(TerrorScene(game_loop.input_provider, game_loop.renderer, game_loop.audio_engine,
                                         ao_sair=game_loop.pop_scene, estado=estado, modo=modo, opcoes=op,
                                         registro=registro))

    game_loop.reset_scenes(MenuScene(game_loop.input_provider, game_loop.renderer, game_loop.audio_engine,
                                     jogar=jogar, ao_sair=game_loop.stop, opcoes=op))
    trancada = progresso.trancada()
    if trancada:  # a noite sem saida: fechar o jogo nao adiantou -- ele abre direto nela
        c = progresso.campanha() or {}
        jogar(regras.estado_da_noite(trancada, c.get("aprendeu_base", 0.0), c.get("memoria", {})), "campanha")
    return game_loop
