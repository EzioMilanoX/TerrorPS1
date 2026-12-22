# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""O aviso quando a placa de video nao abre o OpenGL 3.3.

O jogo desenha tudo pela ModernGL (renderer "gl" da engine). Numa placa ou driver sem OpenGL
3.3 a janela nao abre, e o .exe (sem console) fechava calado: quem jogava nao sabia nem que o
problema era o video. `__main__` pergunta aqui se a excecao da montagem e do video
(`falha_de_video`) e, se for, mostra uma caixa de mensagem (`mostrar`) em vez de sumir.
Qualquer outro erro continua subindo como antes: um bug nao vira "atualize o driver".
"""
from __future__ import annotations

import re
import sys

TITULO = "Terror PS1 - o vídeo não abriu"

# o que o SDL e a ModernGL dizem quando o contexto nao sai: "Could not create GL context",
# "WGL: ...", "GLX ...", "No OpenGL support in video driver", "OpenGL 3.3 is required"...
_PALAVRAS = re.compile(r"\b(?:open)?gl\b|wgl|glx|egl|opengl|context|pixel ?format", re.IGNORECASE)


def _cadeia(exc: BaseException):
    """A excecao e as que vieram antes dela (`raise ... from`), sem repetir."""
    vistas = set()
    while exc is not None and id(exc) not in vistas:
        vistas.add(id(exc))
        yield exc
        exc = exc.__cause__ or exc.__context__


def _e_de_video(exc: BaseException) -> bool:
    if isinstance(exc, ModuleNotFoundError) and (exc.name or "").split(".")[0] == "moderngl":
        return True
    try:
        import moderngl
    except ImportError:
        moderngl = None
    if moderngl is not None and isinstance(exc, moderngl.Error):
        return True
    try:
        import pygame
    except ImportError:
        return False
    return isinstance(exc, pygame.error) and bool(_PALAVRAS.search(str(exc)))


def falha_de_video(exc: BaseException) -> bool:
    """True se `exc` (ou o que a causou) e o OpenGL nao abrindo: a ModernGL faltando, um erro
    da ModernGL ou um erro do pygame/SDL falando de GL/contexto."""
    return any(_e_de_video(e) for e in _cadeia(exc))


def mensagem(exc: BaseException) -> str:
    """O texto da caixa: o que aconteceu, o que tentar e o detalhe tecnico no fim."""
    detalhe = f"{type(exc).__name__}: {exc}".strip()
    return (
        "O jogo precisa de OpenGL 3.3, e a placa de vídeo (ou o driver dela) não conseguiu abrir.\n\n"
        "O que tentar:\n"
        "- atualizar o driver da placa de vídeo pelo site do fabricante (NVIDIA, AMD ou Intel);\n"
        "- num notebook com duas placas, rodar o jogo na placa dedicada;\n"
        "- fora de máquina virtual ou de área de trabalho remota.\n\n"
        f"Detalhe: {detalhe}"
    )


def mostrar(texto: str, titulo: str = TITULO) -> None:
    """Caixa de mensagem nativa (a do SDL, pelo pygame-ce; no Windows, a da API se o SDL
    falhar). Sempre escreve tambem no stderr, para quem rodou pelo terminal."""
    print(f"{titulo}\n{texto}", file=sys.stderr)
    try:
        import pygame

        pygame.display.message_box(titulo, texto, message_type="error")
        return
    except Exception:  # noqa: BLE001 -- sem SDL, tenta a caixa do Windows
        pass
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.user32.MessageBoxW(None, texto, titulo, 0x10)  # MB_ICONERROR
        except Exception:  # noqa: BLE001 -- ficou so o stderr
            pass
