# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""O ceu em gradiente (`Ceu3D`, engine 0.7.0): tirado da nevoa de cada mapa, horizonte mais claro
e alto mais escuro, seguindo a noite (lua se pondo, chuva, amanhecer). Sem janela: o renderer
3D e um espiao (MagicMock) e se confere o que a cena pediu a ele."""
from __future__ import annotations

import itertools
from unittest.mock import MagicMock

import pytest
from ouroboros.interfaces.renderer3d import Ceu3D

from terror_ps1 import cena, mapa, opcoes, regras


@pytest.fixture(autouse=True)
def progresso_temporario(tmp_path, monkeypatch):
    monkeypatch.setenv("TERROR_PS1_PROGRESSO", str(tmp_path / "progresso.json"))


@pytest.fixture(autouse=True)
def cenario_leve(monkeypatch):
    """A malha do cenario nao importa aqui (e leva segundos): uma gota no lugar."""
    monkeypatch.setattr(cena, "_geometria", lambda m: mapa.malha_gota())


def _cena(estado, op=None):
    ids = itertools.count(1)
    r3d = MagicMock()
    r3d.criar_malha.side_effect = lambda *a, **k: next(ids)
    renderer = MagicMock()
    renderer.renderer_3d.return_value = r3d
    renderer.get_viewport_size.return_value = (1280, 720)
    c = cena.TerrorScene(MagicMock(), renderer, None, estado=estado, opcoes=op)
    return c, r3d, renderer


def _quadro(c, r3d, renderer):
    """Desenha um quadro; devolve (o ceu pedido, o estilo pedido)."""
    c.render(None, renderer)
    return r3d.definir_ceu.call_args[0][0], r3d.definir_estilo.call_args[0][0]


def _soma(cor):
    return sum(cor)


NOITES = [(n, False) for n in range(1, len(regras.FASES) + 1)] + [(1, True), (len(regras.FASES) + 1, False)]


@pytest.mark.parametrize(("noite", "secreta"), NOITES)
def test_cada_mapa_tem_ceu_tirado_da_propria_nevoa(noite, secreta):
    e = regras.estado_da_noite(noite, secreta=secreta)
    ceu, estilo = _quadro(*_cena(e))
    assert isinstance(ceu, Ceu3D)
    assert ceu.faixa_neblina == pytest.approx(cena.CEU_FAIXA)
    # embaixo, o chao cobre: fica a nevoa do quadro (a mesma do fundo e da neblina)
    assert ceu.baixo == pytest.approx(estilo.fundo, abs=1e-3) and estilo.fundo == estilo.neblina_cor
    assert _soma(ceu.horizonte) > _soma(estilo.fundo) > _soma(ceu.alto)  # a silhueta do horizonte
    assert ceu.horizonte[2] / estilo.fundo[2] > ceu.horizonte[0] / estilo.fundo[0]  # o clarao puxa para o azul
    assert max(ceu.horizonte) < 0.6  # sutil: continua noite (o rio, o mais claro, fica abaixo disso)


def test_o_pesadelo_segue_a_nevoa_vermelha():
    e = regras.estado_da_noite(len(regras.FASES) + 1)
    assert e.espelho
    ceu, _ = _quadro(*_cena(e))
    assert ceu.horizonte[0] > ceu.horizonte[2] and ceu.alto[0] > ceu.alto[2]  # ainda vermelho


def test_a_lua_se_pondo_escurece_o_ceu():
    e = regras.estado_da_noite(1)
    c, r3d, renderer = _cena(e)
    cedo, _ = _quadro(c, r3d, renderer)
    e.relogio_noite = regras.NOITE  # a lua ja se pos
    tarde, _ = _quadro(c, r3d, renderer)
    assert _soma(tarde.horizonte) < _soma(cedo.horizonte) and _soma(tarde.alto) < _soma(cedo.alto)
    assert _soma(tarde.horizonte) > _soma(tarde.baixo)  # o horizonte ainda se destaca, so menos


def test_a_chuva_fecha_o_ceu():
    e = regras.estado_da_noite(1)
    c, r3d, renderer = _cena(e)
    seco, _ = _quadro(c, r3d, renderer)
    e.chuva = 1.0
    chuva, _ = _quadro(c, r3d, renderer)
    assert _soma(chuva.horizonte) - _soma(chuva.baixo) < _soma(seco.horizonte) - _soma(seco.baixo)
    assert _soma(chuva.baixo) - _soma(chuva.alto) < _soma(seco.baixo) - _soma(seco.alto)


def test_o_amanhecer_clareia_o_ceu():
    e = regras.estado_da_noite(1)
    c, r3d, renderer = _cena(e)
    e.relogio_noite = regras.NOITE
    noite, _ = _quadro(c, r3d, renderer)
    e.venceu, e.fim = True, "amanhecer"
    c._venceu_em = e.tempo - 4.0  # o amanhecer ja chegou inteiro
    dia, _ = _quadro(c, r3d, renderer)
    for parte in ("baixo", "horizonte", "alto"):
        assert _soma(getattr(dia, parte)) > _soma(getattr(noite, parte)) + 0.3
    assert _soma(dia.horizonte) > _soma(dia.alto)


def test_o_ceu_e_reaproveitado_enquanto_a_cor_nao_muda():
    c, r3d, renderer = _cena(regras.estado_da_noite(1))
    primeiro, _ = _quadro(c, r3d, renderer)
    segundo, _ = _quadro(c, r3d, renderer)
    assert segundo is primeiro


def test_o_mapa_pode_sobrescrever_os_ganhos():
    e = regras.estado_da_noite(1)
    e.mapa.ceu = (1.0, 1.0)  # liso: o ceu inteiro na cor da nevoa
    ceu, estilo = _quadro(*_cena(e))
    for cor in (ceu.horizonte, ceu.alto):
        assert cor == pytest.approx(estilo.fundo, abs=1e-3)


def test_a_opcao_ceu_em_zero_volta_ao_fundo_liso():
    op = opcoes.Opcoes(ceu=0.0)
    c, r3d, renderer = _cena(regras.estado_da_noite(1), op)
    ceu, _ = _quadro(c, r3d, renderer)
    assert ceu is None
    op.ceu = 0.5  # metade: o mesmo desenho, mais perto da nevoa
    meio, _ = _quadro(c, r3d, renderer)
    inteiro = cena.cores_do_ceu(meio.baixo)
    assert _soma(meio.baixo) < _soma(meio.horizonte) < _soma(inteiro[1])


def test_sair_da_noite_desliga_o_ceu():
    c, r3d, renderer = _cena(regras.estado_da_noite(1))
    _quadro(c, r3d, renderer)
    c.liberar()
    assert r3d.definir_ceu.call_args[0][0] is None


def test_opcao_ceu_salva_e_arquivo_antigo_sem_ela():
    opcoes.caminho().parent.mkdir(parents=True, exist_ok=True)
    opcoes.caminho().write_text('{"brilho": 1.2}', encoding="utf-8")  # salvo antes do ceu existir
    assert opcoes.carregar().ceu == 1.0
    o = opcoes.Opcoes()
    for _ in range(5):
        opcoes.mudar(o, "ceu", -1)
    assert o.ceu == 0.0 and "desligado" in opcoes.texto(o, "ceu")
    opcoes.salvar(o)
    assert opcoes.carregar().ceu == 0.0
