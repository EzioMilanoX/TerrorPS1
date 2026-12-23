# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""As opcoes de video e som (o menu "Opcoes"): brilho, volume, sensibilidade do mouse, a forca
da fita VHS e do tremor (ha quem passe mal), o ceu em gradiente e a tela cheia. Ficam ao lado do progresso
(%APPDATA%/TerrorPS1/opcoes.json; com TERROR_PS1_PROGRESSO, na pasta dele -- os testes usam).

So o que a engine v0.5.0 ja oferece: o volume e um multiplicador do jogo (em cada disparo e no
`set_track_volume`), nao as categorias de volume da engine; o brilho escala as luzes e a neblina
da cena (o Estilo3D nao tem gama)."""
from __future__ import annotations

import dataclasses
import json
from dataclasses import dataclass
from pathlib import Path

from terror_ps1 import progresso


@dataclass
class Opcoes:
    brilho: float = 1.0  # multiplica o ceu, o chao, as luzes e a neblina
    volume: float = 1.0  # multiplica todo som (e o zumbido de fundo)
    mouse: float = 1.0  # multiplica `regras.SENSIBILIDADE`
    vhs: float = 1.0  # a forca da fita (e da sujeira com ele perto); 0 = imagem limpa
    tremor: float = 1.0  # a camera sacudindo; 0 tambem desliga o tremor dos vertices (o PS1)
    ceu: float = 1.0  # o ceu em gradiente (horizonte mais claro); 0 = o fundo liso da nevoa
    tela_cheia: bool = False


# campo -> (minimo, maximo, passo de cada A/D)
FAIXAS: dict[str, tuple[float, float, float]] = {
    "brilho": (0.6, 1.8, 0.1),
    "volume": (0.0, 1.0, 0.1),
    "mouse": (0.3, 3.0, 0.1),
    "vhs": (0.0, 1.0, 0.25),
    "tremor": (0.0, 1.0, 0.25),
    "ceu": (0.0, 1.0, 0.25),
}
NOMES = {"brilho": "Brilho", "volume": "Volume", "mouse": "Mouse", "vhs": "Fita VHS", "tremor": "Tremor",
         "ceu": "Ceu", "tela_cheia": "Tela cheia"}
CAMPOS = (*FAIXAS, "tela_cheia")


def caminho() -> Path:
    return progresso.caminho().with_name("opcoes.json")


def carregar() -> Opcoes:
    """As opcoes salvas; sem arquivo (ou estragado), as de fabrica. Valor fora da faixa e corrigido."""
    try:
        dados = json.loads(caminho().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return Opcoes()
    o = Opcoes()
    if not isinstance(dados, dict):
        return o
    for campo, (lo, hi, _) in FAIXAS.items():
        v = dados.get(campo)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            setattr(o, campo, min(hi, max(lo, float(v))))
    o.tela_cheia = dados.get("tela_cheia") is True
    return o


def salvar(o: Opcoes) -> None:
    p = caminho()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(dataclasses.asdict(o), ensure_ascii=False, indent=2), encoding="utf-8")


def mudar(o: Opcoes, campo: str, lado: int) -> None:
    """A/D numa linha: um passo para o lado (`lado` = -1 ou 1), sem passar da faixa. Tela cheia alterna."""
    if campo == "tela_cheia":
        o.tela_cheia = not o.tela_cheia
        return
    lo, hi, passo = FAIXAS[campo]
    setattr(o, campo, round(min(hi, max(lo, getattr(o, campo) + lado * passo)), 2))


def texto(o: Opcoes, campo: str) -> str:
    """A linha do menu: "Brilho: 100%   A/D"."""
    if campo == "tela_cheia":
        valor = "sim" if o.tela_cheia else "nao"
    elif campo in ("vhs", "tremor", "ceu") and getattr(o, campo) == 0:
        valor = "desligado"
    else:
        valor = f"{getattr(o, campo) * 100:.0f}%"
    return f"< {NOMES[campo]}: {valor} >   A/D"
