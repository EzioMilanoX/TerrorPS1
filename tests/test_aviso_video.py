# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""O aviso quando o OpenGL nao abre: so erro de video vira caixa de mensagem; bug continua bug."""
from __future__ import annotations

import moderngl
import pygame
import pytest

import terror_ps1.__main__ as principal
from terror_ps1 import aviso_video


@pytest.fixture(autouse=True)
def progresso_temporario(tmp_path, monkeypatch):
    monkeypatch.setenv("TERROR_PS1_PROGRESSO", str(tmp_path / "progresso.json"))


@pytest.mark.parametrize("exc", [
    pygame.error("Could not create GL context: O formato de pixel e invalido."),
    pygame.error("No OpenGL support in video driver"),
    pygame.error("WGL: wglCreateContextAttribsARB failed"),
    moderngl.Error("cannot create context"),
    ModuleNotFoundError("No module named 'moderngl'", name="moderngl"),
])
def test_erros_de_video_viram_aviso(exc):
    assert aviso_video.falha_de_video(exc)


def test_erro_de_video_por_baixo_de_outro_tambem_conta():
    try:
        try:
            raise moderngl.Error("cannot create context")
        except moderngl.Error as dentro:
            raise RuntimeError("a montagem falhou") from dentro
    except RuntimeError as fora:
        assert aviso_video.falha_de_video(fora)


@pytest.mark.parametrize("exc", [
    KeyError("difficulty_path"),
    ValueError("noite 9 nao existe"),
    pygame.error("Unable to open file 'icone.png'"),
    ModuleNotFoundError("No module named 'numpy'", name="numpy"),
])
def test_bug_que_nao_e_video_nao_vira_aviso(exc):
    assert not aviso_video.falha_de_video(exc)


def test_a_mensagem_diz_o_que_e_o_que_tentar_e_o_detalhe():
    texto = aviso_video.mensagem(pygame.error("Could not create GL context"))
    assert "OpenGL 3.3" in texto and "driver" in texto
    assert "Could not create GL context" in texto


def _falhar_com(monkeypatch, exc):
    vistos = []

    def build_game(*_args, **_kwargs):
        raise exc

    monkeypatch.setattr(principal, "build_game", build_game)
    monkeypatch.setattr(principal.aviso_video, "mostrar", lambda texto, *a, **k: vistos.append(texto))
    return vistos


def test_main_mostra_o_aviso_e_sai_com_1_quando_o_video_falha(monkeypatch):
    vistos = _falhar_com(monkeypatch, pygame.error("Could not create GL context"))
    assert principal.main() == 1
    assert len(vistos) == 1 and "OpenGL" in vistos[0]


def test_main_deixa_subir_o_erro_que_nao_e_de_video(monkeypatch):
    vistos = _falhar_com(monkeypatch, ValueError("bug de verdade"))
    with pytest.raises(ValueError, match="bug de verdade"):
        principal.main()
    assert vistos == []
