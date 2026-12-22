# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""O som abafado atras do obstaculo, os sinais de cada regra (a fita, o estalo da Pequena), os
recados em tinta UV que so a foto mostra e as opcoes de video e som (sem janela)."""
from __future__ import annotations

import math
import wave

import numpy as np
import pytest

from terror_ps1 import opcoes, regras, sons, verdades


@pytest.fixture(autouse=True)
def progresso_temporario(tmp_path, monkeypatch):
    monkeypatch.setenv("TERROR_PS1_PROGRESSO", str(tmp_path / "progresso.json"))


def _olhar_para(e: regras.Estado, x: float, z: float) -> None:
    """Vira (e aponta a lanterna) para (x, z), na altura do chao."""
    e.giro = math.atan2(x - e.x, -(z - e.z))
    olhos = e.olhos()
    dx, dy, dz = x - olhos[0], 0.35 - olhos[1], z - olhos[2]
    d = math.sqrt(dx * dx + dy * dy + dz * dz)
    e.feixe = (dx / d, dy / d, dz / d)


def _tronco(e: regras.Estado) -> tuple[float, float, float]:
    """Um tronco da floresta (alto: tapa a visao) com mata livre dos dois lados, a 3 m."""
    for c in e.mapa.circulos:
        x, z, raio = c[0], c[1], c[2]
        if len(c) == 3 and raio > 0.15 and regras.livre(e.mapa, x + 3.0, z) and regras.livre(e.mapa, x - 3.0, z):
            return x, z, raio
    raise AssertionError("nenhum tronco com mata livre em volta")


# ---------------------------------------------------------------- o som abafado

def test_tronco_no_meio_abafa_e_submerso_abafa_tudo():
    e = regras.estado_da_noite(1)
    x, z, _ = _tronco(e)
    e.x, e.z = x + 3.0, z
    assert regras.abafado(e, x - 3.0, z)  # o tronco entre voce e o som
    assert not regras.abafado(e, x + 1.6, z)  # do mesmo lado: nada no meio
    e.escondido = "submerso"
    assert regras.abafado(e, x + 1.6, z)


def _amostras(caminho) -> np.ndarray:
    with wave.open(str(caminho), "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(float)


def test_a_versao_abafada_perde_o_agudo(tmp_path):
    caminhos = sons.gerar(tmp_path)
    for nome in ("galho", "sino", "estalos", "grilos"):  # os que tem agudo
        cheio, abafado = _amostras(caminhos[nome]), _amostras(caminhos[nome + sons.ABAFADO])
        assert np.abs(np.diff(abafado)).mean() < 0.3 * np.abs(np.diff(cheio)).mean(), nome
    assert "estalo_agudo" in caminhos and "estalo_agudo" + sons.ABAFADO not in caminhos


# ---------------------------------------------------------------- a imagem avisa a regra

def test_a_fita_sobe_quando_a_imitadora_vem():
    e = regras.estado_da_noite(3)
    fx, _, fz = regras.direcao(e.giro)
    e.imitadora = [e.x + fx * 6.0, e.z + fz * 6.0, 20.0]  # na frente: ela espera
    assert not regras.imitadora_vem(e)
    e.imitadora = [e.x - fx * 6.0, e.z - fz * 6.0, 20.0]  # atras, perto: ela corre
    assert regras.imitadora_vem(e)
    e.imitadora = [e.x - fx * 20.0, e.z - fz * 20.0, 20.0]  # atras, mas longe
    assert not regras.imitadora_vem(e)
    e.imitadora = None
    assert not regras.imitadora_vem(e)


def test_o_estalo_quando_a_luz_entra_na_pequena():
    e = regras.estado_da_noite(1)
    x, z, _ = _tronco(e)
    e.x, e.z = x + 3.0, z
    e.pequena = (x + 7.0, z)  # do mesmo lado do tronco, a 4 m
    _olhar_para(e, *e.pequena)
    regras._pequena(e, 0.001)
    assert "pequena_na_luz" in e.eventos and e.pequena_na_luz
    e.eventos.clear()
    regras._pequena(e, 0.001)
    assert "pequena_na_luz" not in e.eventos  # so na virada
    e.acesa = False
    regras._pequena(e, 0.001)
    assert not e.pequena_na_luz
    e.acesa = True
    regras._pequena(e, 0.001)
    assert "pequena_na_luz" in e.eventos


def test_o_estalo_nao_entrega_a_pequena_atras_do_tronco():
    e = regras.estado_da_noite(1)
    x, z, _ = _tronco(e)
    e.x, e.z = x + 3.0, z
    e.pequena = (x - 3.0, z)  # atras do tronco: a luz "pega" (sem oclusao), mas voce nao a ve
    _olhar_para(e, *e.pequena)
    assert e.iluminando((e.pequena[0], 0.35, e.pequena[1]))
    regras._pequena(e, 0.001)
    assert "pequena_na_luz" not in e.eventos


# ---------------------------------------------------------------- os recados que so a foto mostra

def test_todo_recado_tem_lugar_no_mapa():
    for n in range(1, len(regras.FASES) + 1):
        e = regras.estado_da_noite(n)
        esperados = verdades.RECADOS.get(e.mapa.bioma, ())
        assert len(regras.recados(e)) == len(esperados), e.mapa.bioma
        assert 2 <= len(esperados) <= 3 or e.mapa.bioma not in verdades.RECADOS


def test_a_foto_pega_o_recado_e_devolve_o_filme_uma_vez():
    e = regras.estado_da_noite(1)
    ax, az = e.mapa.altar_oitavo
    e.x, e.z = regras.assentar(e.mapa, ax, az + 5.0)
    _olhar_para(e, ax, az)
    filme = e.filme
    regras._fotografar(e)
    assert e.foto_recado == "o oitavo e o meu" and "recado" in e.eventos
    assert e.filme == filme  # a primeira foto de um recado nao gasta filme
    regras._fotografar(e)
    assert e.foto_recado == "o oitavo e o meu" and e.filme == filme - 1
    e.giro += math.pi  # de costas para o altar: a foto nao pega nada
    regras._fotografar(e)
    assert e.foto_recado == ""


# ---------------------------------------------------------------- as opcoes de video e som

def test_as_opcoes_de_fabrica_e_salvas():
    o = opcoes.carregar()
    assert o == opcoes.Opcoes()
    opcoes.mudar(o, "brilho", 1)
    opcoes.mudar(o, "volume", -1)
    opcoes.mudar(o, "tela_cheia", 1)
    opcoes.salvar(o)
    lida = opcoes.carregar()
    assert (lida.brilho, lida.volume, lida.tela_cheia) == (1.1, 0.9, True)
    assert opcoes.caminho().parent == opcoes.progresso.caminho().parent  # ao lado do progresso


def test_as_opcoes_nao_passam_da_faixa():
    o = opcoes.Opcoes()
    for _ in range(30):
        opcoes.mudar(o, "vhs", -1)
        opcoes.mudar(o, "mouse", 1)
    assert o.vhs == 0.0 and o.mouse == opcoes.FAIXAS["mouse"][1]
    assert "desligado" in opcoes.texto(o, "vhs") and "300%" in opcoes.texto(o, "mouse")


def test_arquivo_de_opcoes_estragado_ou_fora_da_faixa():
    opcoes.caminho().parent.mkdir(parents=True, exist_ok=True)
    opcoes.caminho().write_text("{nao e json", encoding="utf-8")
    assert opcoes.carregar() == opcoes.Opcoes()
    opcoes.caminho().write_text('{"brilho": 9, "volume": "alto", "tela_cheia": 1}', encoding="utf-8")
    o = opcoes.carregar()
    assert o.brilho == opcoes.FAIXAS["brilho"][1] and o.volume == 1.0 and o.tela_cheia is False
