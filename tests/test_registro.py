# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""O registro por noite (`SessionLog` da engine em sessao.jsonl): a conta das regras e o que a
cena grava -- inicio, morte, fim (sem janela: renderer e entrada falsos)."""
from __future__ import annotations

import itertools
import math
from unittest.mock import MagicMock

import pytest
from ouroboros.bootstrap.session_log import SessionLog, read_session_log

from terror_ps1 import registro, regras


@pytest.fixture(autouse=True)
def progresso_temporario(tmp_path, monkeypatch):
    monkeypatch.setenv("TERROR_PS1_PROGRESSO", str(tmp_path / "progresso.json"))


@pytest.fixture
def cenario_leve(monkeypatch):
    """A malha do cenario nao importa aqui (e leva segundos): uma gota no lugar."""
    from terror_ps1 import cena, mapa

    monkeypatch.setattr(cena, "_geometria", lambda m: mapa.malha_gota())


class Entrada:
    """Entrada falsa: `apertadas` vale so no proximo quadro."""

    def __init__(self) -> None:
        self.apertadas: set[str] = set()

    def is_action_pressed(self, acao: str) -> bool:
        return acao in self.apertadas

    def is_action_held(self, acao: str) -> bool:
        return False

    def get_mouse_delta(self):
        return (0.0, 0.0)

    def set_mouse_captured(self, valor: bool) -> None:
        pass


def _cena(estado, log):
    from terror_ps1.cena import TerrorScene

    ids = itertools.count(1)
    r3d = MagicMock()
    r3d.criar_malha.side_effect = lambda *a, **k: next(ids)
    renderer = MagicMock()
    renderer.renderer_3d.return_value = r3d
    entrada = Entrada()
    return TerrorScene(entrada, renderer, None, estado=estado, registro=log), entrada


def _tipos(eventos):
    return [ev["tipo"] for ev in eventos]


def test_o_registro_fica_ao_lado_do_progresso(tmp_path):
    assert registro.caminho() == tmp_path / "sessao.jsonl"
    log = registro.abrir()
    log.close()
    assert _tipos(read_session_log(registro.caminho())) == ["sessao_inicio", "sessao_fim"]


# ---------------------------------------------------------------- a conta das regras

def test_as_mortes_contam_a_noite_toda_e_zeram_na_seguinte():
    e = regras.estado_da_noite(1)
    for _ in range(2):
        e.fase, e.acesa = "caca", False
        e.vulto = (e.x, e.z - 0.5)
        for _ in range(int(regras.PEGO_DURA * 60) + 120):
            regras.atualizar(e, 1 / 60, 0, 0, 0, False)
            if e.pego <= 0 and e.conta.mortes:
                break
    assert e.conta.mortes == {"vulto": 2}  # a morte reinicia a noite, a conta fica
    regras.proxima_noite(e)
    assert e.conta.mortes == {} and e.noite_n == 2


def test_ele_te_achou_pela_luz_ou_pelo_som_conta_uma_vez():
    e = regras.estado_da_noite(1)
    e.vulto = (e.x, e.z - 6.0)
    e.desde_pista = 99.0
    regras._ouviu(e, 20.0, "graveto")
    regras._ouviu(e, 20.0, "graveto")  # ele ja sabia: nao e outra vez
    assert e.conta.achou == {"graveto": 1}
    e.desde_pista = 99.0
    regras._soube(e, "luz")
    assert e.conta.achou == {"graveto": 1, "luz": 1}
    resumo = regras.resumo(e)
    assert resumo["bioma"] == "floresta" and resumo["achou"] == {"graveto": 1, "luz": 1}


def test_o_cego_ouviu_conta_o_som_na_virada():
    e = regras.estado_da_noite(2)
    e.cego = (e.x + 3.0, e.z)
    regras._ouviu(e, 5.0, "agua")
    regras._ouviu(e, 5.0, "agua")  # ja estava correndo para o som
    assert e.conta.cego_ouviu == {"agua": 1}


def test_tempo_escondido_pilhas_e_fotos():
    e = regras.estado_da_noite(1)
    e.escondido = "dentro do poco"
    for _ in range(60):
        regras.atualizar(e, 1 / 60, 0, 0, 0, False)
    regras._fotografar(e)
    assert math.isclose(e.conta.escondido_s, 1.0, abs_tol=0.05) and e.conta.fotos == 1


# ---------------------------------------------------------------- o que a cena grava

def test_a_cena_grava_inicio_morte_e_saida(tmp_path, cenario_leve):
    log = SessionLog(tmp_path / "sessao.jsonl", game_version="teste")
    e = regras.estado_da_noite(1)
    cena, _ = _cena(e, log)
    e.fase, e.acesa = "caca", False
    e.vulto = (e.x, e.z - 0.5)
    for _ in range(30):
        cena.update(None, 1 / 30)
    cena.liberar()  # ESC: volta ao menu
    cena.liberar()  # o fim grava uma vez so
    log.close()
    eventos = read_session_log(tmp_path / "sessao.jsonl")
    assert _tipos(eventos) == ["sessao_inicio", "noite_inicio", "morte", "noite_fim", "sessao_fim"]
    morte, fim = eventos[2], eventos[3]
    assert morte["quem"] == "vulto" and morte["bioma"] == "floresta"
    assert fim["como"] == "saiu" and fim["mortes"] == {"vulto": 1} and fim["duracao"] > 0


def test_a_cena_grava_o_fim_e_a_noite_seguinte(tmp_path, cenario_leve):
    log = SessionLog(tmp_path / "sessao.jsonl")
    e = regras.estado_da_noite(1)
    cena, entrada = _cena(e, log)
    e.venceu, e.fim = True, "amanhecer"
    for _ in range(80):  # mais de 2 s de amanhecer
        cena.update(None, 1 / 30)
    entrada.apertadas = {"soltar"}  # ESPACO: a noite seguinte
    cena.update(None, 1 / 30)
    entrada.apertadas = set()
    cena.registrar_fim("fechou")  # fechou o jogo na segunda noite
    log.close()
    eventos = [ev for ev in read_session_log(tmp_path / "sessao.jsonl") if ev["tipo"].startswith("noite")]
    assert [(ev["tipo"], ev["noite"]) for ev in eventos] == [("noite_inicio", 1), ("noite_fim", 1),
                                                              ("noite_inicio", 2), ("noite_fim", 2)]
    assert eventos[1]["como"] == "venceu" and eventos[1]["fim"] == "amanhecer"
    assert eventos[2]["bioma"] == "arrozal" and eventos[3]["como"] == "fechou"
