# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A morte conta a historia: cada vez que um deles te pega, a tela mostra um pouco mais da
verdade sobre ele. A conta de mortes fica salva (`progresso.morreu`); a quinta e a ultima."""
from __future__ import annotations

VERDADES: dict[str, tuple[str, ...]] = {
    "vulto": (
        "ele nao quer voce. quer quem contou ate dez.",
        "ele conta ate dez antes de cada salto.",
        "ele procura. mas so ate escurecer.",
        "ele veste a sua roupa de quando voce era pequeno.",
        "o vulto e voce, no torii, de olhos fechados. voce foi para casa. ele ficou contando.",
    ),
    "pequena": (
        "ela so anda na luz porque tem medo do escuro.",
        "ela sumiu antes da Ayame. ninguem veio procurar.",
        "ela procura a lanterna de alguem.",
        "ela chama todo mundo de irmao.",
        "ninguem procurou por ela. e voce, quanto tempo procurou a Ayame?",
    ),
    "cego": (
        "ele nao nasceu sem olhos.",
        "ele era o guarda dos arrozais.",
        "ele ouviu a Ayame chamar. e nao foi.",
        "ele furou os proprios olhos para nao ver o que nao fez.",
        "voce tambem ouviu ela chamar, da janela. e puxou o cobertor.",
    ),
    "imitadora": (
        "ela aprendeu o choro da Ayame.",
        "ela ouviu a Ayame chorar por tres noites.",
        "ela fechou a janela para conseguir dormir.",
        "ela so imita quem ja morreu.",
        "quando a mae perguntou da Ayame, voce fingiu que dormia.",
    ),
    "farejador": (
        "ele nao tem fome.",
        "ele limpa o caminho para ninguem achar.",
        "ele achou a sandalia dela na trilha. e jogou no rio.",
        "o cortador sumiu. ele apareceu.",
        "voce sabia onde ela tinha se escondido. e nunca disse.",
    ),
    "fantoche": (
        "ela nao anda. e andada.",
        "o quimono e de luto. o enterro era da Ayame. sem corpo.",
        "naquela tarde, ela deixou a Ayame com voce.",
        "a coisa nas costas tem o seu tamanho, de quando voce tinha dez anos.",
        "ela ja estava morta. a coisa nas costas e voce.",
    ),
}
ULTIMA = 5  # na quinta morte, a verdade inteira

# Os recados em tinta UV que so a foto mostra (a camera revela o que a floresta esconde). As frases
# sao as da tinta UV do diario (tools/gerar_diario.py, `UV`): a pista do oitavo e das verdades, sem
# tecla nova. bioma -> ((onde, texto), ...); onde = um marco do mapa ou "altar" (o altar do oitavo).
# Os lugares sao um chute: perto das rotas, 2 ou 3 por noite.
RECADOS: dict[str, tuple[tuple[str, str], ...]] = {
    "floresta": (("altar", "o oitavo e o meu"), ("jizo", "ele tambem procura alguem"),
                 ("cabana", "voce ja veio antes.")),
    "arrozal": (("altar", "o oitavo e o meu"), ("tumulo", "ele era bom. antes."), ("ponte", "a agua guarda o som")),
    "aldeia": (("altar", "o oitavo e o meu"), ("casa_mori", "eu nunca chorei. nunca."),
               ("praca", "a quinta pessoa sou eu")),
    "bambuzal": (("altar", "o oitavo e o meu"), ("cabana", "o cortador sou eu"),
                 ("tumulo", "ele lambe devagar. sem pressa.")),
    "cemiterio": (("altar", "o oitavo e o meu"), ("mori", "o quinto nome e o seu"),
                  ("ossuario", "ela me carregou no colo. antes.")),
    "escola": (("altar", "o oitavo e o meu"), ("sala", "a carteira que falta e a minha"),
               ("enfermaria", "ela nao sou eu")),
    "torii": (("altar", "o setimo e o seu"), ("clareira", "um. dois. tres. ainda to contando.")),
}


def verdade(quem: str, mortes: int) -> str:
    """A frase da `mortes`-esima vez que `quem` te pegou (depois da quinta, sempre a quinta)."""
    frases = VERDADES.get(quem)
    if not frases or mortes < 1:
        return ""
    return frases[min(mortes, len(frases)) - 1]
