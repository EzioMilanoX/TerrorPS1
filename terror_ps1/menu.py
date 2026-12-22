# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""O menu de entrada: a campanha (continuar ou comecar de novo), as opcoes de video e som e sair.

Escondido: o mesmo codigo dos outros jogos (Hertz & Beats): cima, cima, baixo, baixo,
esquerda, direita, esquerda, direita -- setas ou WASD. Liga e desliga o modo desenvolvedor
(so ate fechar o jogo): escolher qualquer noite, espelhada ou nao, e as trapacas -- nao
morrer, pilha infinita, filme infinito."""
from __future__ import annotations

import math
import tempfile
from collections.abc import Callable
from pathlib import Path

from ouroboros.bootstrap.scene import IScene
from ouroboros.core.world import World
from ouroboros.interfaces.audio_engine import IAudioEngine
from ouroboros.interfaces.input_provider import IInputProvider
from ouroboros.interfaces.renderer import IRenderer

from terror_ps1 import opcoes as opcoes_mod
from terror_ps1 import progresso, regras, sons

# cada passo aceita qualquer uma das acoes: as setas viram (girar_*), A/D andam de lado -- as duas valem
_CIMA, _BAIXO, _ESQ, _DIR = ("frente",), ("tras",), ("girar_esq", "esquerda"), ("girar_dir", "direita")
CODIGO = (_CIMA, _CIMA, _BAIXO, _BAIXO, _ESQ, _DIR, _ESQ, _DIR)
ACOES_DO_CODIGO = sorted({a for passo in CODIGO for a in passo})
NOME_BIOMA = {"floresta": "a floresta", "arrozal": "os arrozais", "aldeia": "a aldeia vazia", "bambuzal": "o bambuzal",
              "cemiterio": "o cemiterio do templo", "escola": "a escola", "torii": "o torii",
              "rio": "a margem do rio"}
NOME_NOITE = {1: "primeira noite", 2: "segunda noite", 3: "terceira noite", 4: "quarta noite", 5: "quinta noite",
              6: "sexta noite", 7: "setima noite", 8: "oitava noite"}
TRAPACAS = (("imortal", "nao morrer"), ("pilha_infinita", "pilha infinita"), ("filme_infinito", "filme infinito"))
TINTA, APAGADO, SANGUE = (226, 214, 190, 255), (120, 112, 104, 255), (200, 60, 50, 255)


class Codigo:
    """O codigo secreto, como no Hertz & Beats: uma tecla errada zera o progresso -- a nao
    ser que ela mesma ja seja o primeiro passo, e ai recomeca dali."""

    def __init__(self, sequencia=CODIGO) -> None:
        self.sequencia = tuple(sequencia)
        self.progresso = 0

    def apertou(self, acoes: set[str]) -> bool:
        """`acoes`: as acoes apertadas neste quadro. True no aperto que fecha a sequencia."""
        if not acoes:
            return False
        if acoes & set(self.sequencia[self.progresso]):
            self.progresso += 1
            if self.progresso == len(self.sequencia):
                self.progresso = 0
                return True
        else:
            self.progresso = 1 if acoes & set(self.sequencia[0]) else 0
        return False


def nome_da_noite(n: int, secreta: bool = False) -> str:
    if secreta:
        return f"noite secreta: {NOME_BIOMA[regras.SECRETA]}"
    bioma, espelho = regras.bioma_da_noite(n)
    return f"{NOME_NOITE.get(n, f'noite {n}')}: {NOME_BIOMA[bioma]}" + (" (espelhada)" if espelho else "")


def itens(dev: bool, campanha: dict | None, fins: set[str] | frozenset = frozenset()) -> list[str]:
    """As linhas do menu, em ordem (ids; o texto sai de `texto_do_item`). Depois de um final,
    o pesadelo (se a campanha ja nao estiver nele)."""
    no_pesadelo = campanha is not None and campanha.get("noite_n", 0) > len(regras.FASES)
    lista = (["continuar"] if campanha else []) + ["nova"] + (["pesadelo"] if fins and not no_pesadelo else [])
    lista += ["opcoes", "sair"]
    if dev:
        lista += ["noite", "espelhado"] + [k for k, _ in TRAPACAS]  # a noite: A/D troca
    return lista


class MenuScene(IScene):
    def __init__(self, entrada: IInputProvider, renderer: IRenderer, audio: IAudioEngine | None,
                 jogar: Callable[[regras.Estado, str], None], ao_sair: Callable[[], None],
                 opcoes: opcoes_mod.Opcoes | None = None) -> None:
        """`opcoes`: as mesmas que as noites usam (o menu muda e salva; a noite le)."""
        self.entrada, self.renderer, self.audio = entrada, renderer, audio
        self.jogar, self.ao_sair = jogar, ao_sair
        self.opcoes = opcoes or opcoes_mod.Opcoes()
        self.em_opcoes = False  # a tela de opcoes aberta
        self.sel_opcao = 0
        self.dev = False
        self.espelhado = False
        self.noite_dev = 1  # a noite escolhida no modo dev (a ultima e a secreta)
        self.trapacas = {k: False for k, _ in TRAPACAS}
        self.sel = 0
        self.confirmar_nova = False
        self.codigo = Codigo()
        self.tempo = 0.0
        if audio is not None:  # os sons ja ficam prontos (a primeira vez, sao sintetizados aqui)
            for nome, caminho in sons.gerar(Path(tempfile.gettempdir()) / "terror_ps1_sons").items():
                audio.load_sound(nome, str(caminho))

    def on_enter(self, world: World, renderer: IRenderer) -> None:
        self.entrada.set_mouse_captured(False)
        self.confirmar_nova = False

    # ------------------------------------------------------------ logica
    def update(self, world: World, delta_time: float) -> None:
        self.tempo += delta_time
        e = self.entrada
        if self.em_opcoes:
            self._opcoes(e)
            return
        if e.is_action_pressed("sair"):
            self.ao_sair()
            return
        apertadas = {a for a in ACOES_DO_CODIGO if e.is_action_pressed(a)}
        if self.codigo.apertou(apertadas):  # liga e desliga, como nos outros jogos
            self.dev = not self.dev
            self.sel = 0
            if self.audio is not None:
                self.audio.play_one_shot("sino" if self.dev else "clique", 0.8 * self.opcoes.volume)
        lista = itens(self.dev, progresso.campanha(), progresso.fins())
        passo = int(e.is_action_pressed("tras")) - int(e.is_action_pressed("frente"))
        if passo:
            self.sel = (self.sel + passo) % len(lista)
            self.confirmar_nova = False
        self.sel %= len(lista)
        lado = int(e.is_action_pressed("direita")) - int(e.is_action_pressed("esquerda"))
        if lado and lista[self.sel] == "noite":
            self.noite_dev = (self.noite_dev - 1 + lado) % (len(regras.FASES) + 1) + 1
        if e.is_action_pressed("soltar"):
            self._escolher(lista[self.sel])

    def _opcoes(self, e: IInputProvider) -> None:
        """A tela de opcoes: W/S escolhe, A/D muda (e salva na hora), ESC ou "Voltar" fecha."""
        lista = (*opcoes_mod.CAMPOS, "voltar")
        if e.is_action_pressed("sair"):
            self.em_opcoes = False
            return
        passo = int(e.is_action_pressed("tras")) - int(e.is_action_pressed("frente"))
        self.sel_opcao = (self.sel_opcao + passo) % len(lista)
        item = lista[self.sel_opcao]
        if item == "voltar":
            if e.is_action_pressed("soltar"):
                self.em_opcoes = False
            return
        lado = int(e.is_action_pressed("direita")) - int(e.is_action_pressed("esquerda"))
        if item == "tela_cheia" and e.is_action_pressed("soltar"):
            lado = 1
        if not lado:
            return
        opcoes_mod.mudar(self.opcoes, item, lado)
        if item == "tela_cheia":
            self.renderer.set_fullscreen(self.opcoes.tela_cheia)
        if item == "volume" and self.audio is not None:  # ouvir o volume novo
            self.audio.play_one_shot("clique", 0.6 * self.opcoes.volume)
        try:
            opcoes_mod.salvar(self.opcoes)
        except OSError:
            pass  # sem onde salvar, vale so ate fechar o jogo

    def _escolher(self, item: str) -> None:
        campanha = progresso.campanha()
        if item == "sair":
            self.ao_sair()
        elif item == "opcoes":
            self.em_opcoes, self.sel_opcao = True, 0
        elif item == "continuar" and campanha:
            self._comecar(regras.noite_da_campanha(campanha), "campanha")
        elif item == "pesadelo":
            if campanha and not self.confirmar_nova:  # tambem apaga a campanha em andamento
                self.confirmar_nova = True
                return
            n = len(regras.FASES) + 1
            progresso.salvar_campanha(n, 0.6, {}, True)  # levou_oitavo: no pesadelo o rio nao abre
            self._comecar(regras.estado_da_noite(n, 0.6), "campanha")
        elif item == "nova":
            if campanha and not self.confirmar_nova:  # apagar o progresso pede um segundo aperto
                self.confirmar_nova = True
                return
            progresso.salvar_campanha(1, 0.0, {})
            self._comecar(regras.estado_da_noite(1), "campanha")
        elif item == "noite":
            if self.noite_dev > len(regras.FASES):
                self._comecar(regras.estado_da_noite(self.noite_dev, secreta=True), "livre")
            else:
                n = self.noite_dev + (len(regras.FASES) if self.espelhado else 0)
                self._comecar(regras.estado_da_noite(n), "livre")
        elif item == "espelhado":
            self.espelhado = not self.espelhado
        elif item in self.trapacas:
            self.trapacas[item] = not self.trapacas[item]

    def _comecar(self, estado: regras.Estado, modo: str) -> None:
        for k, ligada in self.trapacas.items():
            setattr(estado, k, ligada and self.dev)
        estado.dev = self.dev
        self.confirmar_nova = False
        self.jogar(estado, modo)

    # ------------------------------------------------------------ desenho
    def texto_do_item(self, item: str) -> str:
        campanha = progresso.campanha()
        if item == "continuar" and campanha:
            n = campanha["noite_n"]
            return f"Continuar -- {nome_da_noite(n, n == len(regras.FASES) + 1 and not campanha.get('levou_oitavo'))}"
        if item == "nova":
            return "Nova campanha -- apagar o progresso? (ESPACO de novo)" if self.confirmar_nova else "Nova campanha"
        if item == "sair":
            return "Sair"
        if item == "opcoes":
            return "Opcoes -- brilho, volume, mouse, fita"
        if item == "pesadelo":
            if self.confirmar_nova and campanha:
                return "Pesadelo -- apagar a campanha? (ESPACO de novo)"
            return "Pesadelo -- tudo de novo, espelhado, pegando fogo"
        if item == "noite":
            i = self.noite_dev
            if i > len(regras.FASES):
                bioma, espelho, nome = regras.SECRETA, False, "Noite secreta"
            else:
                bioma, espelho = regras.bioma_da_noite(i + (len(regras.FASES) if self.espelhado else 0))
                nome = f"Noite {i}"
            feita = (bioma + (" espelhado" if espelho else "")) in progresso.concluidas()
            return (f"< {nome}: {NOME_BIOMA[bioma]}" + (" (espelhada)" if espelho else "")
                    + (" - concluida" if feita else "") + " >   A/D troca")
        if item == "espelhado":
            return f"Espelhado: {'sim' if self.espelhado else 'nao'}"
        nome = dict(TRAPACAS)[item]
        return f"{nome[0].upper()}{nome[1:]}: {'sim' if self.trapacas[item] else 'nao'}"

    def render(self, world: World, renderer: IRenderer) -> None:
        r = renderer
        w, h = r.get_viewport_size()
        r.draw_ui_rect(0, 0, w, h, (8, 8, 11, 255))
        _torii(r, w / 2, 70, (70, 16, 14, 255))
        tremor = 0.85 + 0.15 * math.sin(self.tempo * 9.0) * math.sin(self.tempo * 2.3)  # a luz falhando
        _centro(r, w / 2, 96, "TERROR PS1", 44, (int(210 * tremor), int(196 * tremor), int(180 * tremor), 255))
        _centro(r, w / 2, 148, "Ayame sumiu na floresta. Sete omamori, um santuario, e ate amanhecer.", 14, APAGADO)
        if self.em_opcoes:
            self._desenhar_opcoes(r, w, h)
            return
        lista = itens(self.dev, progresso.campanha(), progresso.fins())
        y, passo = (190, 24) if self.dev else (200, 28)
        for i, item in enumerate(lista):
            if item == "noite:1":
                y += 8
                _centro(r, w / 2, y, "MODO DESENVOLVEDOR", 13, SANGUE)
                y += 22
            escolhido = i == self.sel
            cor = TINTA if escolhido else APAGADO
            texto = self.texto_do_item(item)
            _centro(r, w / 2, y, f"> {texto} <" if escolhido else texto, 17 if escolhido else 16, cor)
            y += passo
        _centro(r, w / 2, h - 34, "W/S escolhe   ESPACO confirma   ESC sai", 13, APAGADO)


    def _desenhar_opcoes(self, r: IRenderer, w: float, h: float) -> None:
        """As opcoes, com uma faixa de cinzas para acertar o brilho: o 2o quadrado tem que sumir
        quase todo, o 3o tem que aparecer."""
        lista = (*opcoes_mod.CAMPOS, "voltar")
        y = 196
        for i, item in enumerate(lista):
            texto = "Voltar" if item == "voltar" else opcoes_mod.texto(self.opcoes, item)
            escolhido = i == self.sel_opcao
            _centro(r, w / 2, y, f"> {texto} <" if escolhido else texto, 17 if escolhido else 16,
                    TINTA if escolhido else APAGADO)
            y += 28
        k = self.opcoes.brilho
        for j, cinza in enumerate((4, 12, 26, 48)):  # quadrados quase pretos, como a mata a noite
            c = min(255, int(cinza * k))
            r.draw_ui_rect(w / 2 - 98 + j * 50, y + 6, 46, 28, (c, c, c + 2, 255))
        _centro(r, w / 2, y + 42, "o segundo quadrado quase some; o terceiro aparece", 13, APAGADO)
        _centro(r, w / 2, h - 34, "W/S escolhe   A/D muda   ESC volta", 13, APAGADO)


def _centro(r: IRenderer, x: float, y: float, texto: str, tam: int, cor) -> None:
    r.draw_text(x, y + tam * 0.6, texto, tam, cor, anchor="center")


def _torii(r: IRenderer, x: float, y: float, cor) -> None:
    """Um torii simples ao fundo do titulo."""
    r.draw_ui_rect(x - 150, y - 4, 300, 14, cor)
    r.draw_ui_rect(x - 120, y + 22, 240, 9, cor)
    r.draw_ui_rect(x - 100, y - 4, 12, 150, cor)
    r.draw_ui_rect(x + 88, y - 4, 12, 150, cor)
