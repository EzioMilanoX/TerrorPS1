# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""
Demo de terror PS1 em primeira pessoa, na placa de video (ROADMAP M21; blueprint SEN-04).

Uma floresta de 80x80 com sete marcos: ache os 7 amuletos e leve-os ao santuario do torii,
ao norte. O vulto so anda quando nao esta iluminado; as armadilhas de urso nas trilhas
prendem e fazem barulho, e ele ouve.

    pip install -r requirements.txt
    python -m terror_ps1

Mouse olha, WASD anda (Q/E ou setas tambem giram), SHIFT corre, CTRL ou C agacha, R
prende a respiracao, F ou botao direito liga/apaga a lanterna, G (ou botao do meio) acende
o sinalizador, ESPACO (ou botao esquerdo) forca a armadilha, F11 tela cheia, ESC sai.
"""
from __future__ import annotations

import dataclasses
from pathlib import Path

from ouroboros.bootstrap.engine_config import EngineConfig

import terror_ps1
from terror_ps1 import aviso_video
from terror_ps1 import registro as registro_mod
from terror_ps1.cena import TerrorScene
from terror_ps1.composition import build_game

# a pasta data do PACOTE (nao deste arquivo): no .exe o __main__ fica fora do pacote, e
# Path(__file__) apontava para _internal/data -- que nao existe (o jogo nao abria empacotado)
DADOS = Path(terror_ps1.__file__).resolve().parent / "data"


def carregar_config() -> EngineConfig:
    """O config.json com os caminhos de dados absolutos."""
    cfg = EngineConfig.from_json(str(DADOS / "config.json"))
    return dataclasses.replace(cfg, difficulty_path=str(DADOS / cfg.difficulty_path),
                               input_bindings_path=str(DADOS / cfg.input_bindings_path))


def main() -> int:
    try:  # o icone da janela e da barra de tarefas
        import pygame

        pygame.display.set_icon(pygame.image.load(str(DADOS / "icone.png")))
    except Exception:  # noqa: BLE001 -- sem icone o jogo roda igual
        pass
    registro = registro_mod.abrir()  # o registro por noite (sessao.jsonl, ao lado do progresso)
    try:
        game_loop = build_game(carregar_config(), registro)
    except Exception as exc:
        registro.close()
        if not aviso_video.falha_de_video(exc):
            raise
        # sem OpenGL 3.3 o .exe (sem console) fechava calado: agora diz o que houve
        aviso_video.mostrar(aviso_video.mensagem(exc))
        return 1
    try:  # grilos, passos, respiracao e coracao tocam juntos: mais canais que os 8 de fabrica
        import pygame

        if pygame.mixer.get_init():
            pygame.mixer.set_num_channels(32)
    except Exception:  # noqa: BLE001 -- com 8 canais o jogo roda igual, so corta sons
        pass
    try:
        game_loop.run()
    finally:
        if isinstance(game_loop.current_scene, TerrorScene):  # fechou o jogo no meio de uma noite
            game_loop.current_scene.registrar_fim("fechou")
        registro.close()
        game_loop.renderer.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
