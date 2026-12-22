# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""As regras do jogo (sem desenho): andar, a lanterna, o vulto e a floresta.

O blueprint SEN-04 L.A.N.T.E.R.N.: a luz segura o vulto -- iluminado, ele congela; no
escuro, ele anda. A pilha acaba e so recarrega apagada.

No mapa (`Estado(mapa=...)`) entra o resto:

* **Ele ouve e ve** (S.H.A.D.O.W.): so sabe onde voce esta pela lanterna acesa (que se ve
  de longe), pelo barulho (passos, gravetos, o guizo dos amuletos, a respiracao) ou de
  muito perto. Sem pista, ele procura.
* **O diretor de tensao** alterna caca e recuo: a tensao sobe com ele perto; no pico ele
  se afasta e a floresta fica calma por um tempo -- e e no calmo que ela mente.
* **Ele aprende**: quem gira a lanterna em volta de si o tempo todo o ensina a esperar a
  luz falhar. E o diretor sabe fazer a luz falhar na pior hora.
* **A floresta mente** (M.I.R.A.G.E.): fora da vista, os jizos se viram para voce, um a
  mais aparece, a arvore das fitas muda de lugar, as placas trocam de destino, surgem
  pegadas suas por onde voce nunca andou -- e o mapa do diario troca dois lugares.
* **v0.3**: esconderijos, a camera com flash, Ayame correndo ao longe, a pequena (que so
  anda NA luz), a noite que escurece e a chuva, o oitavo omamori (dois finais) e a noite
  seguinte (espelhada, e ele lembra).
"""
from __future__ import annotations

import dataclasses
import math
import random
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from ouroboros.core.colisao3d import Capsula, MundoColisao3D, ResultadoMovimento

from terror_ps1 import verdades
from terror_ps1.mapa import CORPO, VISAO

if TYPE_CHECKING:
    from terror_ps1.mapa import Mapa

ALTURA_OLHOS = 1.55
ALTURA_CORPO = 1.7  # a capsula do jogador no MundoColisao3D (o raio e RAIO_JOGADOR)
OLHOS_VULTO = 2.4  # de onde ele olha (a cabeca dele e alta)
FOLGA_VISAO = 0.7  # o raio de visao para antes do alvo: o proprio corpo da coisa nao a esconde
FOTO_RECADO = 12.0  # a foto mostra a tinta UV ate esta distancia
ALTURA_RECADO = 1.0
ACHOU_DE_NOVO = 2.0  # o registro conta "ele te achou" so se ele estava sem saber de voce ha tanto tempo
ALTURA_SOM = 1.2  # de onde sai o som de um monstro (para saber se ha tronco ou parede no meio)
ABAIXADO = 0.6  # quanto os olhos descem agachado
VELOCIDADE = 2.2  # unidades por segundo
VEL_CORRER = 3.7
VEL_AGACHADO = 1.0
PESO_AMULETO = 0.07  # cada amuleto carregado tira 7% da velocidade
GIRO = 1.9  # radianos por segundo (teclado)
SENSIBILIDADE = 0.0024  # radianos por pixel (mouse)
INCLINA_MAX = 1.2
RAIO_JOGADOR = 0.3
PASSO_SOM = 0.85  # um som de passo a cada tanto andado
LIMITES = (-8.0, 10.0, -18.0, 7.0)  # sem mapa: x min, x max, z min, z max
INICIO = (2.5, 5.5)
VULTO_INICIO = (6.6, -8.5)
CONE_VULTO = math.radians(20)  # o vulto congela dentro deste angulo do feixe
ALCANCE_LUZ = 18.0
PASSO_VULTO = 1.4  # quanto ele anda a cada salto, no escuro
INTERVALO_VULTO = 1.1  # segundos entre saltos
PEGOU = 1.3  # distancia em que ele te alcanca
LONGE_DEMAIS = 24.0  # na caca: mais longe que isso, ele reaparece atras de voce
GASTO_PILHA = 1 / 75  # por segundo acesa (75 s de pilha cheia)
GASTO_ENCARAR = 1 / 30  # a mais, por segundo, com ele dentro do feixe
RECARGA_PILHA = 1 / 50  # por segundo apagada (o dinamo)
PEGAR_ITEM = 1.0  # distancia para pegar amuleto ou pilha
CARGA_PILHA = 0.5
ARMADILHA = 0.45  # distancia em que a armadilha fecha
PRESO = 3.0  # segundos presos (cada aperto de "soltar" tira um pouco)
FORCA_SOLTAR = 0.35
MANCANDO = 8.0  # segundos andando devagar depois de se soltar
CHEGOU_SANTUARIO = 2.5
GRAVETO = 0.4  # distancia em que o pe acha o graveto

# o que ele ouve (raio, em metros) e o que ele ve
RUIDO_PASSO = {"correndo": 16.0, "andando": 7.0, "agachado": 2.0}
RUIDO_TILINTAR = 1.6  # por amuleto carregado (metade agachado)
RUIDO_GRAVETO = 15.0
RUIDO_ARFAR = 12.0
RUIDO_RESPIRA = 5.5  # vezes o folego
VE_A_LUZ = 30.0  # a lanterna acesa se ve de longe
SENTE = 4.5  # perto assim, ele sabe
SEM_PISTA_MAX = 25.0  # sem pista por tanto tempo, a floresta conta para ele onde voce esta

# o folego
FOLEGO_SOBE = 0.22  # por segundo correndo
FOLEGO_DESCE = 0.1
RESPIRA_INTERVALO = 1.6
AR_DURA = 6.0  # segundos prendendo a respiracao
AR_VOLTA = 4.0
AR_SUBMERSO = 15.0  # embaixo d'agua o ar dura isto (e acaba sozinho)
FOLEGO_VOLTA = 0.4  # sem folego, so corre de novo com o folego abaixo disto

# o diretor de tensao
CACA_MAX = 80.0
RECUO = (18.0, 30.0)  # segundos de calma
INICIO_CALMO = 14.0
DISTANCIA_RECUO = 22.0
PISCA_DURA = (0.6, 1.3)
PISCA_ESPERA = 18.0
SINO_FALSO = (22.0, 40.0)
GIRANDO = 1.2  # rad/s em media: girar a lanterna em volta de si o tempo todo
SILENCIO = (13.0, 19.0)  # os bichos calam com ele mais perto que 13 m; voltam com ele a 19

JIZOS_A_MAIS = (3, 5)  # com tantos amuletos, aparece mais um jizo na fileira

# a vista (para a floresta saber quando pode mudar)
VISAO_METADE = math.radians(62)
VISAO_LONGE = 26.0

# o sinalizador
SINAL_DURA = 10.0
SINAL_RAIO = 16.0

# os esconderijos
ESCONDER = 1.9  # distancia para entrar
VIU_ENTRAR = 3.0  # s: se ele soube de voce ha tao pouco, ele viu voce entrar
ACHA_ESCONDIDO = 2.5  # perto assim, ele ouve quem nao prende o ar

# a camera
FILME = 6
FLASH_CONGELA = 3.0
FLASH_ALCANCE = 15.0
FLASH_CONE = math.radians(35)

# Ayame
AYAME_ESPERA = (35.0, 70.0)
AYAME_VEL = 3.2
AYAME_SOME = 7.0  # chegou perto assim, ela some
AYAME_DURA = 7.0
AYAME_LEVA_AO_AMULETO = 0.6  # o resto das vezes, a uma armadilha

# a pequena: tem medo do escuro -- vem para a luz. Lanterna acesa: ela vem; a luz nela: vem correndo
PEQUENA_APARECE = 5  # omamori (o padrao do Mapa; a escola usa `Mapa.pequena_aparece`)
PEQUENA_PASSO = 0.9
PEQUENA_INTERVALO = 0.45  # com a luz nela
PEQUENA_INTERVALO_LONGE = 1.4  # com a lanterna acesa, mas a luz em outro lugar
PEQUENA_PEGA = 1.0

# a noite
NOITE = 900.0  # em 15 min a lua se pos
CHUVA_COMECA = (240.0, 420.0)
CHUVA_DURA = (120.0, 200.0)
CHUVA_ABAFA = 0.4  # na chuva, os barulhos chegam a 40% da distancia

# a agua (os arrozais): devagar e barulhenta
VEL_AGUA = {1: 0.6, 2: 0.4}  # rasa, funda
RUIDO_AGUA = {1: 10.0, 2: 14.0}
AFUNDA_OLHOS = {1: 0.25, 2: 0.45}
SUBMERSO = -0.25  # os olhos, embaixo d'agua

# o Cego: enorme, lento, nao liga para luz -- e ouve tudo
CEGO_OUVIDO = 1.6  # ele ouve 60% mais longe que o vulto
CEGO_ANDA = 0.9
CEGO_CORRE = 2.7
CEGO_PEGA = 1.4
CEGO_PROCURA = 10.0  # sem som, ele vaga por perto de onde esta...
CEGO_DERIVA = 1 / 3  # ...puxando um terco do caminho para o seu lado (ele nao sabe onde: a area dele chega perto)

# as noites, em ordem; depois da ultima, recomecam espelhadas
FASES = ("floresta", "arrozal", "aldeia", "bambuzal", "cemiterio", "escola", "torii")

# a setima noite: a roda (Kagome). Os seis em volta de voce, de olhos fechados; quando a musica
# para, um deles esta atras. Pelo som voce sabe quem e, e faz o que a regra dele pede.
RODA_QUEM = ("vulto", "cego", "imitadora", "farejador", "fantoche", "pequena")  # o setimo lugar: o seu
RODA_PERTO = 2.5  # chegou assim perto do meio da clareira: a roda fecha
RODA_CANTO = 8.0  # a musica: olhos fechados, parado
RODA_GIRA = 0.5  # a roda gira (rad/s) enquanto cantam
RODA_RAIO = 3.0
RODA_ATRAS = 1.3  # quem fica atras de voce, a esta distancia
RODA_JANELA = 7.0  # para responder, depois que a musica para
RODA_SOM_CADA = 1.6  # quem esta atras se faz ouvir
RODA_VIRADO = math.radians(35)  # a falsa: virado para ela...
RODA_ENCARAR = 0.8  # ... tanto tempo
RODA_AR = 2.5  # o Cego: prender o ar, sem se mexer nem fazer barulho
RODA_ESCURO = 4.0  # a pequena: tanto tempo no escuro
RODA_AGACHAR = 1.5  # ela, a de luto: segurar abaixado
RODA_LONGE = 3.0  # o Farejador: sair de onde voce estava
RODA_MOSTRA = 2.5  # acertou: os olhos abrem e ele esta ali
RODA_PESADELO = 0.6  # no pesadelo, a janela para responder encolhe

# a noite secreta (Sai no Kawara): so para quem deixou o oitavo em todas as noites. Sem monstro:
# a Ayame escondida. Se a luz acha ela de longe, nao vale -- ela corre e se esconde de novo.
SECRETA = "rio"
ESCONDE_PERTO = 4.0  # mais perto que isso, a luz nela ja vale
ESCONDE_VEL = 3.2
ESCONDE_CANTA = 8.5  # ela cantarola a musica da roda, de tempos em tempos
ACHAR = 1.8  # perto assim, ESPACO: "achei voce"

# o Farejador (o bambuzal): so segue o seu sangue, gota por gota, na ordem em que caiu
SANGRA = 14.0  # segundos sangrando depois de um corte
GOTA_CADA = 0.7  # uma gota a cada tanto andado (parado, uma por segundo)
SANGUE_SECA = 75.0  # gota mais velha que isso ja nao cheira
TOCO = 0.35  # distancia em que o pe acha o toco
FAREJA_VEL = 1.9  # seguindo o rastro: mais devagar que voce andando, mais rapido que agachado
FAREJA_VAGA = 0.7
FAREJA_PEGA = 1.3

# a Imitadora (a aldeia): igual a Ayame. A de verdade foge; a falsa espera parada -- e se
# voce der as costas com ela perto, ela corre
IMITA_ESPERA = (14.0, 28.0)
IMITA_LONGE = (11.0, 16.0)  # onde ela aparece: na sua frente, no caminho
IMITA_ALCANCE = 12.0  # mais perto que isso, dar as costas e chamar
IMITA_CORRE = 3.6
IMITA_PEGA = 1.2
IMITA_VIDA = 25.0

# o fim
# o cemiterio: o Fantoche (uma regra: so cai com a luz nas costas, na coisa)
FANTOCHE_VEL = 1.5  # sempre na sua direcao: mais devagar que voce andando, mais rapido que voce carregado
FANTOCHE_GIRO = 0.6  # rad/s: ela vira devagar -- quem passa do lado dela fica atras
FANTOCHE_PARA = math.radians(50)  # virada mais que isso para longe de voce, ela so gira
FANTOCHE_PEGA = 1.2
FANTOCHE_CAIDA = 18.0  # segundos no chao depois que a luz pega a coisa
COSTAS = 0.3  # onde a coisa esta: atras dela, na altura do ombro
COISA_ALTURA = 1.25
# agarrado (so o Fantoche agarra): segure agachar, depois chute (aperte correr)
AGARRADO_TEMPO = 5.0
AGARRADO_SEGURAR = 1.0
AGARRADO_CHUTES = 8
SOLTOU_EMPURRA = 2.0

LEVOU_LONGE = 12.0  # levando o oitavo, longe assim do santuario a noite acaba do outro jeito


def direcao(giro: float, inclina: float = 0.0) -> tuple[float, float, float]:
    """Para onde se olha: giro 0 = para -z (para dentro da cena)."""
    c = math.cos(inclina)
    return (math.sin(giro) * c, math.sin(inclina), -math.cos(giro) * c)


@dataclass
class Conta:
    """O que o registro da noite guarda (`resumo`): sobrevive as mortes da mesma noite e zera na
    seguinte. Contado nos eventos, nunca a cada quadro (so o tempo escondido soma o dt)."""
    mortes: dict[str, int] = field(default_factory=dict)  # quem -> quantas
    achou: dict[str, int] = field(default_factory=dict)  # como o vulto te achou: "luz", "perto" ou o som
    cego_ouviu: dict[str, int] = field(default_factory=dict)  # o som que fez o Cego correr
    escondido_s: float = 0.0
    mentiras: int = 0
    pilhas: int = 0  # pegas no chao
    fotos: int = 0  # filme gasto (a foto de um recado devolve; conta igual)
    recados: int = 0


def _somar(contas: dict[str, int], chave: str) -> None:
    contas[chave] = contas.get(chave, 0) + 1


@dataclass
class Estado:
    x: float = INICIO[0]
    z: float = INICIO[1]
    giro: float = 0.0
    inclina: float = -0.05
    passos: float = 0.0  # distancia andada (balanco da camera)
    pilha: float = 1.0
    acesa: bool = True
    vulto: tuple[float, float] = VULTO_INICIO
    relogio_vulto: float = 0.0
    pego: float = 0.0  # >0: tempo da tela de "ele chegou"
    tempo: float = 0.0
    feixe: tuple[float, float, float] = field(default_factory=lambda: direcao(0.0, -0.05))
    eventos: list[str] = field(default_factory=list)  # o que aconteceu neste passo (para o som)
    ultimo_passo: float = 0.0
    mapa: Mapa | None = None
    amuletos: list[tuple[float, float, float]] = field(default_factory=list)  # os que faltam
    pilhas: list[tuple[float, float]] = field(default_factory=list)
    armadilhas: list[list[float]] = field(default_factory=list)  # [x, z, fechada (0/1)]
    coletados: int = 0  # pegos ao todo (carregados + depositados)
    depositados: int = 0  # ja no santuario
    preso: float = 0.0
    mancando: float = 0.0
    venceu: bool = False
    # o corpo
    agachado: bool = False
    correndo: bool = False
    abaixar: float = 0.0  # 0 em pe, 1 agachado (suave)
    folego: float = 0.0  # 0 descansado, 1 ofegante
    ar: float = 1.0  # quanto ainda da para prender a respiracao
    segurando: bool = False
    sem_ar: bool = False  # arfou: so prende de novo com o ar de volta
    sem_folego: bool = False  # correu demais: so corre de novo descansado
    relogio_respira: float = 0.0
    # o vulto e o diretor
    fase: str = "caca"  # "caca" ou "recuo"
    relogio_fase: float = 0.0
    duracao_fase: float = CACA_MAX
    tensao: float = 0.0
    pista: tuple[float, float] | None = None  # onde ele acha que voce esta
    sem_pista: float = 0.0
    procura: tuple[float, float] | None = None  # para onde ele vai quando nao sabe
    vigilancia: float = 0.0  # quanto voce gira (rad/s, media)
    aprendeu: float = 0.0
    piscando: float = 0.0  # >0: a lanterna falhando de proposito
    espera_pisca: float = PISCA_ESPERA
    encarando: bool = False
    espera_sino: float = SINO_FALSO[0]
    quieta: bool = False  # a floresta calou
    # a luz extra
    sinalizadores: int = 0  # DESATIVADO (2026-11-12): sinalizador e diario no jogo fora por enquanto -- muita coisa para lembrar
    # sinalizadores: int = 1
    sinal: float = 0.0
    sinal_pos: tuple[float, float] | None = None
    olhos_falsos: list[tuple[float, float, float, float]] = field(default_factory=list)  # x, y, z, fase
    # a floresta que mente
    jizos: list[list[float]] = field(default_factory=list)  # [x, z, giro]
    placas: list[list] = field(default_factory=list)  # [x, z, alvo, giro]
    arvore_morta: tuple[float, float] | None = None
    pegadas: list[tuple[float, float, float]] = field(default_factory=list)  # x, z, giro
    rastro: list[tuple[float, float]] = field(default_factory=list)  # por onde voce andou
    gravetos: list[list[float]] = field(default_factory=list)  # [x, z, quebrado]
    mentiras: int = 0
    mentiu: bool = False  # ja mentiu neste recuo
    mapa_trocado: tuple[str, str] | None = None  # dois lugares trocados no mapa do diario
    # v0.3
    escondido: str | None = None  # o nome do esconderijo
    fora: tuple[float, float] | None = None  # onde voce estava antes de entrar
    achado: bool = False  # ele achou o esconderijo
    desde_pista: float = 99.0  # segundos desde a ultima vez que ele soube de voce
    filme: int = FILME
    foto_recado: str = ""  # o recado em tinta UV que a ultima foto pegou
    recados_lidos: list[str] = field(default_factory=list)  # nesta noite (a primeira foto de cada um devolve o filme)
    flash: float = 0.0  # >0: o vulto ainda cego do flash
    ayame: list[float] | None = None  # [x, z, alvo x, alvo z, vida]
    espera_ayame: float = AYAME_ESPERA[0]
    pequena: tuple[float, float] | None = None
    relogio_pequena: float = 0.0
    pequena_na_luz: bool = False  # a luz esta nela (e voce a ve): a virada da o estalo
    relogio_noite: float = 0.0
    chuva: float = 0.0
    chuva_janela: tuple[float, float] = (1e9, 1e9)
    paginas: list[int] = field(default_factory=list)  # as do diario ja achadas
    paginas_no_chao: list[list[float]] = field(default_factory=list)  # [x, z, indice]
    oitavo: str = ""  # "" | "altar" | "levando"
    fim: str = ""  # "amanhecer" | "floresta"
    quem_pegou: str = ""
    # a noite seguinte (sobrevive ao recomeco)
    noite_n: int = 1
    espelho: bool = False
    aprendeu_base: float = 0.0
    memoria: dict = field(default_factory=dict)
    jizo_entrada: list[float] | None = None
    # trapacas (so pelo modo desenvolvedor do menu)
    dev: bool = False  # o modo desenvolvedor esta ligado (F2 radar, F3 ir, F4 acelerar)
    ultimo_ruido: tuple[float, float, float, float] | None = None  # x, z, raio, quando (para o radar)
    imortal: bool = False
    pilha_infinita: bool = False
    filme_infinito: bool = False
    # os arrozais
    espantalhos: list[list[float]] = field(default_factory=list)  # [x, z, giro]
    na_agua: int = 0
    cego: tuple[float, float] | None = None
    cego_alvo: tuple[float, float] | None = None
    cego_correndo: bool = False
    relogio_cego: float = 0.0
    # o bambuzal
    sangrando: float = 0.0
    sangue: list[list[float]] = field(default_factory=list)  # [x, z, quando] -- da mais velha a mais nova
    ultima_gota: float = 0.0  # `passos` na ultima gota
    relogio_gota: float = 0.0
    farejador: tuple[float, float] | None = None
    farejo_vaga: tuple[float, float] | None = None
    relogio_fareja: float = 0.0
    # a aldeia
    imitadora: list[float] | None = None  # [x, z, vida]
    # a noite secreta: a Ayame escondida
    escondida: int = -1  # em qual dos `Mapa.esconde_lugares` (-1: ainda nao escolheu)
    escondida_corre: list | None = None  # [x, z] enquanto ela corre para o lugar novo
    relogio_canta: float = 0.0
    # o torii: a roda
    roda: str = ""  # "" | "canto" | "atras" | "acertou" | "vazio" | "fim"
    roda_falta: list = field(default_factory=list)  # quem ainda esta na roda
    roda_quem: str = ""  # quem esta atras de voce
    roda_t: float = 0.0
    roda_de: tuple[float, float, float] | None = None  # onde voce estava (x, z, giro) quando a musica parou
    roda_meio: tuple[float, float] | None = None  # o meio da roda
    roda_ang: float = 0.0
    roda_conta: float = 0.0  # o quanto da resposta voce ja deu
    roda_som: float = 0.0
    roda_visto: tuple[float, float] | None = None  # acertou: os olhos abrem e ele esta na sua frente
    # o cemiterio
    fantoche: list[float] | None = None  # [x, z, rumo] (rumo: para onde o rosto dela aponta)
    fantoche_acordou: bool = False
    fantoche_caida: float = 0.0  # >0: no chao, segundos ate a coisa a levantar
    relogio_fantoche: float = 0.0
    agarrado: float = 0.0  # >0: ela te agarrou -- segundos para se soltar
    segurou: float = 0.0  # quanto ja segurou abaixado
    chutes: int = 0
    correr_antes: bool = False
    espera_imita: float = IMITA_ESPERA[0]
    rng: random.Random = field(default_factory=lambda: random.Random(13), repr=False)
    conta: Conta = field(default_factory=Conta)  # o registro da noite (sobrevive as mortes)

    def __post_init__(self) -> None:
        if self.mapa is not None and not self.amuletos and not self.coletados:
            m = self.mapa
            self.x, self.z = m.inicio
            self.vulto = (m.santuario[0], m.santuario[1] + 12.0)
            self.amuletos = list(self.mapa.amuletos)
            self.pilhas = list(self.mapa.pilhas)
            self.armadilhas = [[x, z, 0.0] for x, z in self.mapa.armadilhas]
            self.jizos = [[x, z, 0.0] for x, z in self.mapa.jizos]
            self.placas = [[x, z, alvo, _rumo((x, z), m.marcos[alvo])] for (x, z), alvo in m.placas]
            self.arvore_morta = m.marcos.get("arvore_morta")
            self.espantalhos = [[x, z, 0.0] for x, z in m.espantalhos]
            self.gravetos = [[x, z, 0.0] for x, z in self.mapa.gravetos]
            self.fase, self.duracao_fase = "recuo", INICIO_CALMO  # a noite comeca quieta
            # DESATIVADO (2026-11-12): sinalizador e diario no jogo fora por enquanto -- muita coisa para lembrar
            # self.paginas_no_chao = [[x, z, float(i)] for i, (x, z) in enumerate(self.mapa.paginas)]
            ini = self.rng.uniform(*CHUVA_COMECA)
            self.chuva_janela = (ini, ini + self.rng.uniform(*CHUVA_DURA))
            if not m.tem_vulto:  # nesta noite ele nao vem: so o calmo (e o que mais houver)
                self.vulto = (1e4, 1e4)
                self.duracao_fase = 1e9
            if m.tem_cego:
                self.cego = m.cego_inicio
            if m.tem_farejador:
                self.farejador = m.farejador_inicio
            if m.tem_fantoche:
                fx, fz = m.fantoche_inicio
                self.fantoche = [fx, fz, _rumo((fx, fz), (self.x, self.z))]

    @property
    def total_amuletos(self) -> int:
        return self.coletados + len(self.amuletos)

    @property
    def carregando(self) -> int:
        return self.coletados - self.depositados

    def olhos(self) -> tuple[float, float, float]:
        manca = 0.06 * abs(math.sin(self.passos * 2.75)) if self.mancando > 0 else 0.0
        balanco = (0.06 if self.correndo else 0.035) * math.sin(self.passos * 5.5)
        y = ALTURA_OLHOS - ABAIXADO * self.abaixar - 0.35 * (self.preso > 0) - manca + balanco
        if self.escondido == "submerso":
            y = SUBMERSO
        elif self.escondido:
            y = self.mapa.esconderijos[self.escondido][2]
        elif self.na_agua:
            y -= AFUNDA_OLHOS[self.na_agua]
        if self.agarrado > 0:  # derrubado, no chao
            y = 0.45
        return (self.x, y, self.z)

    def luz_ligada(self) -> bool:
        return self.acesa and self.pilha > 0.0

    def iluminando(self, ponto: tuple[float, float, float]) -> bool:
        """O ponto esta dentro do feixe (e perto o bastante)? Lanterna falhando nao conta."""
        if not self.luz_ligada() or forca_da_luz(self) < 0.3:
            return False
        o = self.olhos()
        d = (ponto[0] - o[0], ponto[1] - o[1], ponto[2] - o[2])
        dist = math.sqrt(sum(c * c for c in d))
        if dist > ALCANCE_LUZ or dist < 1e-6:
            return False
        cos = sum(a * b for a, b in zip(d, self.feixe, strict=True)) / dist
        return cos > math.cos(CONE_VULTO)

    def na_vista(self, x: float, z: float, y: float = 1.0) -> bool:
        """(x, z) pode estar na tela? Fora disso a floresta muda sem ninguem ver. Tronco ou
        parede no meio do caminho (`tem_visao` no MundoColisao3D do mapa) tambem esconde."""
        dx, dz = x - self.x, z - self.z
        d = math.hypot(dx, dz)
        if d > VISAO_LONGE:
            return False
        if d < 1.5:
            return True
        fx, _, fz = direcao(self.giro)
        if (dx * fx + dz * fz) / d <= math.cos(VISAO_METADE):
            return False
        return ve(self.mapa, self.olhos(), (x, y, z))

    def de_frente(self, x: float, z: float) -> bool:
        """Voce esta virado para (x, z)? So o angulo, a qualquer distancia."""
        dx, dz = x - self.x, z - self.z
        d = math.hypot(dx, dz)
        if d < 1e-6:
            return True
        fx, _, fz = direcao(self.giro)
        return (dx * fx + dz * fz) / d > math.cos(VISAO_METADE)

    def dist_vulto(self) -> float:
        return math.hypot(self.x - self.vulto[0], self.z - self.vulto[1])

    def dist_cego(self) -> float:
        return math.hypot(self.x - self.cego[0], self.z - self.cego[1]) if self.cego else 1e9

    def dist_farejador(self) -> float:
        return math.hypot(self.x - self.farejador[0], self.z - self.farejador[1]) if self.farejador else 1e9

    def dist_imitadora(self) -> float:
        return math.hypot(self.x - self.imitadora[0], self.z - self.imitadora[1]) if self.imitadora else 1e9

    def dist_pequena(self) -> float:
        if self.pequena is None:
            return 1e9
        return math.hypot(self.x - self.pequena[0], self.z - self.pequena[1])

    def dist_fantoche(self) -> float:
        if not self.fantoche or not self.fantoche_acordou:
            return 1e9
        return math.hypot(self.x - self.fantoche[0], self.z - self.fantoche[1])

    def dist_ameaca(self) -> float:
        """A distancia do monstro mais perto (o coracao, o silencio e a imagem suja usam esta)."""
        return min(self.dist_vulto(), self.dist_cego(), self.dist_imitadora(), self.dist_farejador(),
                   self.dist_fantoche(), self.dist_pequena())


def _rumo(de: tuple[float, float], para: tuple[float, float]) -> float:
    """O giro (em torno de y) que faz uma malha olhando para +z apontar de `de` para `para`."""
    return math.atan2(para[0] - de[0], para[1] - de[1])


_MOVIMENTO = ResultadoMovimento()  # reaproveitado todo quadro (o mover da engine nao aloca)


def mover(mundo: MundoColisao3D | None, x: float, z: float, dx: float, dz: float,
          extras: Sequence[tuple[float, float, float]] = (),
          limites: tuple[float, float, float, float] = LIMITES) -> tuple[float, float]:
    """Anda o jogador (a capsula em pe, `ALTURA_CORPO` x `RAIO_JOGADOR`) de (x, z) por (dx, dz):
    desliza nos troncos e paredes do `MundoColisao3D` do mapa, depois sai de dentro dos
    circulos `extras` (x, z, raio: o que se mexe e por isso nao mora no mundo -- a arvore que
    anda, os jizos a mais, o Cego) e fica dentro dos `limites` (x0, x1, z0, z1)."""
    if mundo is not None:
        r = mundo.mover_capsula((x, 0.0, z), ALTURA_CORPO, RAIO_JOGADOR, (dx, 0.0, dz), CORPO, _MOVIMENTO, 0.0)
        x, z = r.posicao[0], r.posicao[2]
    else:
        x, z = x + dx, z + dz
    for ox, oz, raio in extras:
        ex, ez = x - ox, z - oz
        d = math.hypot(ex, ez)
        minimo = raio + RAIO_JOGADOR
        if d < minimo:
            if d < 1e-6:
                ex, ez, d = 1.0, 0.0, 1.0
            x, z = ox + ex / d * minimo, oz + ez / d * minimo
    lx0, lx1, lz0, lz1 = limites
    return min(max(x, lx0), lx1), min(max(z, lz0), lz1)


def assentar(m: Mapa, x: float, z: float) -> tuple[float, float]:
    """Onde o corpo fica se aparecer em (x, z): empurrado para fora do que e solido."""
    lim = m.limite
    return mover(m.mundo, x, z, 0.0, 0.0, (), (-lim, lim, -lim, lim))


def livre(m: Mapa, x: float, z: float) -> bool:
    """Cabe o corpo inteiro em (x, z) sem encostar em nada?"""
    return m.mundo is None or not m.mundo.sobrepoe_capsula(Capsula.em_pe((x, 0.0, z), ALTURA_CORPO, RAIO_JOGADOR), CORPO)


def ve(m: Mapa | None, de: tuple[float, float, float], para: tuple[float, float, float]) -> bool:
    """Linha de visao de `de` ate `para` (o `tem_visao` do MundoColisao3D, camada `VISAO`):
    troncos e paredes tapam; o que e baixo (pedra, mesa, tumulo) nao. Para `FOLGA_VISAO`
    antes do alvo, para o colisor da propria coisa olhada (estatua, espantalho) nao esconde-la."""
    if m is None or m.mundo is None:
        return True
    dx, dy, dz = para[0] - de[0], para[1] - de[1], para[2] - de[2]
    d = math.sqrt(dx * dx + dy * dy + dz * dz)
    if d <= FOLGA_VISAO:
        return True
    k = (d - FOLGA_VISAO) / d
    return m.mundo.tem_visao(de, (de[0] + dx * k, de[1] + dy * k, de[2] + dz * k), VISAO, relevo=False)


def vulto_te_ve(e: Estado) -> bool:
    """Nada entre a cabeca dele e os seus olhos."""
    return ve(e.mapa, (e.vulto[0], OLHOS_VULTO, e.vulto[1]), e.olhos())


def atualizar(e: Estado, dt: float, frente: float, lado: float, girar: float, alternar_luz: bool,
              olhar: tuple[float, float] = (0.0, 0.0), obstaculos: Sequence[tuple[float, float, float]] = (),
              soltar: bool = False, correr: bool = False, agachar: bool = False, segurar_ar: bool = False,
              sinalizador: bool = False, foto: bool = False) -> None:
    """Um passo das regras. `frente`/`lado`/`girar` em -1..1; `olhar` = quanto o mouse andou
    (pixels); `obstaculos` = circulos extras que nao se atravessam (o mapa traz os seus);
    `soltar` = o botao de usar (forca a armadilha, entra e sai do esconderijo, deixa o oitavo
    no altar); `correr`, `agachar` e `segurar_ar` = botoes segurados; `sinalizador` e `foto`
    = apertou. Os eventos do passo (para o som) ficam em `e.eventos`."""
    e.tempo += dt
    e.eventos.clear()
    if e.pego > 0:
        e.pego -= dt
        if e.pego <= 0:
            reiniciar(e)
        return
    if e.pilha_infinita:
        e.pilha = 1.0
    if e.venceu:
        return
    chutou = correr and not e.correr_antes  # apertou agora (para chutar, agarrado)
    e.correr_antes = correr
    if e.agarrado > 0:  # agarrado: so isso importa
        _agarrado(e, dt, agachar, chutou)
        return
    if e.roda in ("canto", "vazio"):  # a roda: olhos fechados, parado, so a musica
        _roda(e, dt, alternar_luz, agachar)
        return
    e.relogio_noite += dt
    e.desde_pista += dt
    if e.escondido:
        e.conta.escondido_s += dt
    giro_antes = e.giro
    e.giro += girar * GIRO * dt + olhar[0] * SENSIBILIDADE
    e.inclina = min(max(e.inclina - olhar[1] * SENSIBILIDADE, -INCLINA_MAX), INCLINA_MAX)
    if dt > 0:  # quanto voce gira, em media nos ultimos ~6 s
        e.vigilancia += (abs(e.giro - giro_antes) / dt - e.vigilancia) * (1 - math.exp(-dt / 6.0))

    if soltar and e.preso <= 0 and e.mapa is not None:
        soltar = not _usar(e)  # perto de um esconderijo ou do altar, ESPACO e "usar"
    e.agachado = agachar and e.preso <= 0 and not e.escondido
    if e.sem_folego and e.folego < FOLEGO_VOLTA:
        e.sem_folego = False
    e.correndo = (correr and not e.agachado and frente > 0 and e.preso <= 0 and e.mancando <= 0 and not e.escondido
                  and not e.sem_folego)
    e.abaixar += ((1.0 if e.agachado else 0.0) - e.abaixar) * (1 - math.exp(-10 * dt))
    _andar(e, dt, frente, lado, soltar, obstaculos)

    k = 1 - math.exp(-8 * dt)  # o feixe segue o olhar com um pouco de atraso (a mao)
    alvo = direcao(e.giro, e.inclina)
    f = tuple(a + (b - a) * k for a, b in zip(e.feixe, alvo, strict=True))
    n = math.sqrt(sum(c * c for c in f))
    e.feixe = tuple(c / n for c in f)

    if alternar_luz:
        e.acesa = not e.acesa
        e.eventos.append("clique")
        e.olhos_falsos = _olhos_no_escuro(e) if not e.acesa and e.mapa is not None else []
    e.encarando = e.iluminando((e.vulto[0], 1.6, e.vulto[1]))
    if e.luz_ligada():
        e.pilha = max(0.0, e.pilha - (GASTO_PILHA + (GASTO_ENCARAR if e.encarando else 0.0)) * dt)
    elif not e.acesa:
        e.pilha = min(1.0, e.pilha + RECARGA_PILHA * dt)
    e.piscando = max(0.0, e.piscando - dt)

    if sinalizador and e.sinalizadores > 0 and e.sinal <= 0:
        e.sinalizadores -= 1
        e.sinal, e.sinal_pos = SINAL_DURA, (e.x, e.z)
        e.eventos.append("sinalizador")
        lembra = e.memoria.get("sinalizador", False) and e.noite_n > 1  # ja viu essa luz: congela, mas nao foge
        e.memoria["sinalizador"] = True
        if e.mapa is not None and e.dist_vulto() < SINAL_RAIO and not lembra:
            _fase(e, "recuo")  # ele foge da luz vermelha
    e.sinal = max(0.0, e.sinal - dt)

    if foto:
        _fotografar(e)
    e.flash = max(0.0, e.flash - dt)
    _respirar(e, dt, segurar_ar)
    if e.mapa is not None:
        _itens(e)
        _mentir(e)
        _silencio(e)
        _noite(e, dt)
        _ayame(e, dt)
        if e.mapa.tem_pequena:
            _pequena(e, dt)
        _cego(e, dt)
        if e.mapa.tem_imitadora:
            _imitadora(e, dt)
        if e.mapa.tem_farejador:
            _sangrar(e, dt)
            _farejador(e, dt)
        if e.mapa.tem_fantoche:
            _fantoche(e, dt)
        if e.mapa.tem_roda:
            _roda(e, dt, alternar_luz, agachar)
        if e.mapa.tem_esconde:
            _esconde(e, dt)
    if e.mapa is None or e.mapa.tem_vulto:
        _vulto(e, dt)


# ------------------------------------------------------------------ o corpo

def _ouviu(e: Estado, raio: float, som: str = "") -> None:
    """Um barulho onde voce esta: se ele estiver dentro do raio, agora ele sabe. `som`: qual
    (para o registro da noite)."""
    raio *= 1.0 - (1.0 - CHUVA_ABAFA) * e.chuva  # a chuva cobre o barulho
    e.ultimo_ruido = (e.x, e.z, raio, e.tempo)
    if e.mapa is not None and e.dist_vulto() < raio:
        _soube(e, som)
    if e.cego is not None and e.dist_cego() < raio * CEGO_OUVIDO:  # o Cego corre para o som
        if not e.cego_correndo:
            e.eventos.append("cego_ouviu")  # so na virada: o gemido de quando ele ouve
            _somar(e.conta.cego_ouviu, som or "?")
        e.cego_alvo, e.cego_correndo = (e.x, e.z), True
        if e.escondido:
            e.achado = True


def _soube(e: Estado, como: str = "") -> None:
    """Ele sabe onde voce esta (e se voce esta escondido, achou o esconderijo). `como`: pela luz,
    de perto ou qual som -- o registro conta quando ele nao sabia de voce ha `ACHOU_DE_NOVO` s."""
    if como and e.desde_pista > ACHOU_DE_NOVO:
        _somar(e.conta.achou, como)
    e.pista, e.sem_pista, e.desde_pista = (e.x, e.z), 0.0, 0.0
    if e.escondido:
        e.achado = True


def _andar(e: Estado, dt: float, frente: float, lado: float, soltar: bool, obstaculos) -> None:
    if e.escondido:
        e.folego = max(0.0, e.folego - FOLEGO_DESCE * dt)
        return
    if e.preso > 0:  # na armadilha: so sai com o tempo, mais rapido apertando "soltar"
        e.preso -= dt + (FORCA_SOLTAR if soltar else 0.0)
        if soltar:
            e.eventos.append("forca")
        if e.preso <= 0:
            e.preso = 0.0
            e.mancando = MANCANDO
        return
    e.mancando = max(0.0, e.mancando - dt)
    if e.correndo:
        vel = VEL_CORRER
    elif e.agachado:
        vel = VEL_AGACHADO
    else:
        vel = VELOCIDADE * (0.45 if e.mancando > 0 else 1.0)
    vel *= max(0.6, 1.0 - PESO_AMULETO * e.carregando)
    e.na_agua = e.mapa.chao(e.x, e.z) if e.mapa is not None else 0
    if e.na_agua:
        vel *= VEL_AGUA[e.na_agua]
    fx, _, fz = direcao(e.giro)
    dx = (fx * frente - fz * lado) * vel * dt
    dz = (fz * frente + fx * lado) * vel * dt
    if e.mapa is not None:
        lim = e.mapa.limite
        x, z = mover(e.mapa.mundo, e.x, e.z, dx, dz, list(obstaculos) + _obstaculos_vivos(e), (-lim, lim, -lim, lim))
    else:
        x, z = mover(None, e.x, e.z, dx, dz, obstaculos)
    andou = math.hypot(x - e.x, z - e.z)
    e.passos += andou
    e.x, e.z = x, z
    e.folego = min(1.0, e.folego + FOLEGO_SOBE * dt) if e.correndo and andou > 0 else max(0.0, e.folego - FOLEGO_DESCE * dt)
    if e.folego >= 1.0 and not e.sem_folego:  # a stamina: o folego encheu, nao da mais para correr
        e.sem_folego = True
        e.eventos.append("sem_folego")
    if e.passos - e.ultimo_passo > PASSO_SOM:
        e.ultimo_passo = e.passos
        e.eventos.append("passo_agua" if e.na_agua else "passo")
        modo = "correndo" if e.correndo else "agachado" if e.agachado else "andando"
        raio = RUIDO_PASSO[modo]
        if e.na_agua:  # na agua, ate agachado espirra
            raio = max(raio, RUIDO_AGUA[e.na_agua] * (0.5 if e.agachado else 1.0))
        som = "agua" if e.na_agua else modo
        if e.carregando:
            e.eventos.append("tilinta")
            tilintar = RUIDO_TILINTAR * e.carregando * (0.5 if e.agachado else 1.0)
            som = "tilintar" if tilintar > raio else som
            raio = max(raio, tilintar)
        _ouviu(e, raio, som)
    if e.mapa is not None:
        if not e.rastro or math.hypot(e.x - e.rastro[-1][0], e.z - e.rastro[-1][1]) > 2.5:
            e.rastro = (e.rastro + [(e.x, e.z)])[-120:]
        if not e.agachado and e.mapa.tocos:  # de pe, o toco em ponta corta
            for tx, tz in e.mapa.tocos:
                if abs(e.x - tx) < TOCO and abs(e.z - tz) < TOCO and math.hypot(e.x - tx, e.z - tz) < TOCO:
                    _cortar(e)
                    break
        if not e.agachado:  # agachado, o pe acha o graveto antes de pisar
            for g in e.gravetos:
                if not g[2] and math.hypot(e.x - g[0], e.z - g[1]) < GRAVETO:
                    g[2] = 1.0
                    e.eventos.append("graveto")
                    _ouviu(e, RUIDO_GRAVETO, "graveto")


def _obstaculos_vivos(e: Estado) -> list[tuple[float, float, float]]:
    """O que a floresta mudou de lugar tambem e solido: a arvore das fitas e os jizos a mais."""
    vivos = [(x, z, 0.3) for x, z, _ in e.jizos[len(e.mapa.jizos):]] if e.mapa is not None else []
    if e.cego is not None:
        vivos.append((*e.cego, 0.6))
    if e.arvore_morta is not None:
        vivos.append((*e.arvore_morta, 0.55))
    return vivos


def _respirar(e: Estado, dt: float, segurar: bool) -> None:
    if e.sem_ar and e.ar > 0.4:
        e.sem_ar = False
    if e.escondido == "submerso":  # embaixo d'agua o ar acaba sozinho (AR_SUBMERSO segundos)
        e.segurando = True
        e.ar -= dt / AR_SUBMERSO
        if e.ar <= 0:
            e.x, e.z = e.fora
            e.escondido, e.fora, e.achado = None, None, False
            e.ar, e.segurando, e.sem_ar, e.folego = 0.0, False, True, 1.0
            e.eventos += ["saiu", "arfou"]
            _ouviu(e, RUIDO_ARFAR, "arfar")
        return
    e.segurando = segurar and not e.sem_ar and e.ar > 0
    if e.segurando:
        e.ar -= dt / AR_DURA
        if e.ar <= 0:  # nao aguentou: puxa o ar alto
            e.ar, e.segurando, e.sem_ar, e.folego = 0.0, False, True, 1.0
            e.eventos.append("arfou")
            _ouviu(e, RUIDO_ARFAR, "arfar")
        return
    e.ar = min(1.0, e.ar + dt / AR_VOLTA)
    e.relogio_respira -= dt
    if e.folego > 0.25 and e.relogio_respira <= 0:  # ofegante: da para ouvir de perto
        e.relogio_respira = RESPIRA_INTERVALO * (1.2 - 0.5 * e.folego)
        e.eventos.append("respira")
        _ouviu(e, RUIDO_RESPIRA * e.folego, "respiracao")


def _itens(e: Estado) -> None:
    SANTUARIO = e.mapa.santuario  # noqa: N806 -- o santuario desta noite
    for a in list(e.amuletos):
        if math.hypot(e.x - a[0], e.z - a[1]) < PEGAR_ITEM:
            e.amuletos.remove(a)
            e.coletados += 1
            e.eventos.append("amuleto")
    for p in list(e.pilhas):
        if math.hypot(e.x - p[0], e.z - p[1]) < PEGAR_ITEM:
            e.pilhas.remove(p)
            e.pilha = min(1.0, e.pilha + CARGA_PILHA)
            e.eventos.append("pilha")
            e.conta.pilhas += 1
    for arm in e.armadilhas:
        if not arm[2] and e.preso <= 0 and math.hypot(e.x - arm[0], e.z - arm[1]) < ARMADILHA:
            arm[2] = 1.0
            e.preso = PRESO
            e.eventos.append("armadilha")
            if e.mapa.tem_farejador:
                _cortar(e)
            if e.desde_pista > ACHOU_DE_NOVO:
                _somar(e.conta.achou, "armadilha")
            _vulto_ouviu(e)
            e.desde_pista = 0.0
    for pg in list(e.paginas_no_chao):
        if math.hypot(e.x - pg[0], e.z - pg[1]) < PEGAR_ITEM:
            e.paginas_no_chao.remove(pg)
            e.paginas.append(int(pg[2]))
            e.eventos.append("pagina")
    if math.hypot(e.x - SANTUARIO[0], e.z - SANTUARIO[1]) < CHEGOU_SANTUARIO:
        if e.carregando:  # deixa no altar o que trouxe: anda mais leve e para de tilintar
            e.depositados = e.coletados
            e.eventos.append("depositou")
        if not e.amuletos and e.coletados and not e.carregando and not e.oitavo:
            e.oitavo = "altar"  # no altar ha oito. Voce trouxe sete.
            e.eventos.append("oitavo")
            _fase(e, "recuo")
            e.duracao_fase = 1e9  # enquanto voce decide, ele espera
    _oitavo(e)


def _oitavo(e: Estado) -> None:
    """Os dois finais: deixar o oitavo no altar (ESPACO) e amanhecer, ou leva-lo de volta."""
    ALTAR_OITAVO, SANTUARIO = e.mapa.altar_oitavo, e.mapa.santuario  # noqa: N806
    if e.oitavo == "altar" and math.hypot(e.x - ALTAR_OITAVO[0], e.z - ALTAR_OITAVO[1]) < PEGAR_ITEM:
        e.oitavo = "levando"
        e.eventos.append("levou_oitavo")
    if e.oitavo == "levando" and math.hypot(e.x - SANTUARIO[0], e.z - SANTUARIO[1]) > LEVOU_LONGE:
        e.venceu, e.fim = True, "floresta"
        e.eventos.append("venceu")


def _usar(e: Estado) -> bool:
    """ESPACO fora da armadilha: entra/sai do esconderijo, ou deixa o oitavo. True se usou."""
    SANTUARIO = e.mapa.santuario  # noqa: N806
    if e.escondido:
        e.x, e.z = e.fora
        e.escondido, e.fora, e.achado = None, None, False
        e.eventos.append("saiu")
        return True
    if pode_achar(e):  # a noite secreta: achei voce
        e.venceu, e.fim = True, "achou"
        e.eventos += ["achou", "venceu"]
        return True
    if e.oitavo == "altar" and math.hypot(e.x - SANTUARIO[0], e.z - SANTUARIO[1]) < 4.0:
        e.venceu, e.fim = True, "amanhecer"
        e.eventos.append("venceu")
        return True
    if e.mapa.chao(e.x, e.z) == 2 and not e.sem_ar:  # na agua funda: afundar
        e.fora, e.escondido, e.achado = (e.x, e.z), "submerso", False
        e.eventos.append("afundou")
        return True
    for nome, (x, z, *_) in e.mapa.esconderijos.items():
        if math.hypot(e.x - x, e.z - z) < ESCONDER:
            viu = e.desde_pista < VIU_ENTRAR and e.dist_vulto() < VE_A_LUZ and vulto_te_ve(e)  # de onde voce entrou
            e.fora = (e.x, e.z)
            e.x, e.z, e.escondido = x, z, nome
            lembra = e.noite_n > 1 and nome in e.memoria.get("esconderijos", ())  # ele lembra da outra noite
            e.achado = viu or lembra
            usados = e.memoria.setdefault("esconderijos", [])
            if nome not in usados:
                usados.append(nome)
            e.eventos.append("escondeu")
            return True
    return False


def _fotografar(e: Estado) -> None:
    """O flash: cega ele por uns segundos se estiver na frente. Mas e luz -- e a pequena anda na luz."""
    if e.filme <= 0:
        e.eventos.append("sem_filme")
        return
    if not e.filme_infinito:
        e.filme -= 1
    e.eventos.append("foto")
    e.conta.fotos += 1
    e.foto_recado = recado_na_foto(e) or ""
    if e.foto_recado and e.foto_recado not in e.recados_lidos:  # quem explora nao perde o filme
        e.recados_lidos.append(e.foto_recado)
        if not e.filme_infinito:
            e.filme += 1
        e.eventos.append("recado")
        e.conta.recados += 1
    fx, _, fz = direcao(e.giro)
    for alvo, nome in ((e.vulto, "vulto"), (e.pequena, "pequena")):
        if alvo is None:
            continue
        dx, dz = alvo[0] - e.x, alvo[1] - e.z
        d = math.hypot(dx, dz)
        if 0 < d < FLASH_ALCANCE and (dx * fx + dz * fz) / d > math.cos(FLASH_CONE):
            if nome == "vulto":
                e.flash = FLASH_CONGELA
            else:  # a pequena avanca no clarao
                passo = min(2 * PEQUENA_PASSO, d - 0.2)
                e.pequena = (alvo[0] - dx / d * passo, alvo[1] - dz / d * passo)
                e.eventos.append("pequena_anda")
    if e.mapa is not None and not e.flash and e.dist_vulto() < VE_A_LUZ:
        _soube(e, "luz")  # o clarao se ve de longe


def recados(e: Estado) -> list[tuple[float, float, str]]:
    """Os recados em tinta UV desta noite (`verdades.RECADOS`): (x, z, texto)."""
    if e.mapa is None:
        return []
    m, lista = e.mapa, []
    for onde, texto in verdades.RECADOS.get(m.bioma, ()):
        pos = m.altar_oitavo if onde == "altar" else m.marcos.get(onde)
        if pos is not None:
            lista.append((pos[0], pos[1], texto))
    return lista


def recado_na_foto(e: Estado) -> str | None:
    """O recado que a camera pega agora: o mais perto, a menos de `FOTO_RECADO`, na vista."""
    perto = [(math.hypot(x - e.x, z - e.z), texto) for x, z, texto in recados(e)
             if math.hypot(x - e.x, z - e.z) < FOTO_RECADO and e.na_vista(x, z, ALTURA_RECADO)]
    return min(perto)[1] if perto else None


def _noite(e: Estado, dt: float) -> None:
    """A chuva vem no meio da noite, abafa tudo, e passa."""
    ini, fim = e.chuva_janela
    alvo = 1.0 if ini <= e.relogio_noite <= fim else 0.0
    antes = e.chuva
    e.chuva += (alvo - e.chuva) * min(1.0, dt / 8.0)
    if antes < 0.3 <= e.chuva:
        e.eventos.append("chuva")


def escuridao(e: Estado) -> float:
    """0 no comeco da noite; 1 quando a lua ja se pos."""
    return min(1.0, e.relogio_noite / NOITE)


def _ayame(e: Estado, dt: float) -> None:
    """Uma crianca correndo entre as arvores, longe. Ela leva voce a algum lugar."""
    if e.ayame is None:
        e.espera_ayame -= dt
        if e.espera_ayame > 0 or e.fase != "recuo" or not e.coletados or e.escondido:
            return
        e.espera_ayame = e.rng.uniform(*AYAME_ESPERA)
        a, d = e.giro + e.rng.uniform(-0.5, 0.5), e.rng.uniform(13.0, 17.0)
        x, z = e.x + math.sin(a) * d, e.z - math.cos(a) * d
        armadilhas = [(t[0], t[1]) for t in e.armadilhas if not t[2]]
        alvo = None
        if e.amuletos and (e.rng.random() < AYAME_LEVA_AO_AMULETO or not armadilhas):
            alvo = min(((a_[0], a_[1]) for a_ in e.amuletos), key=lambda p: math.hypot(p[0] - x, p[1] - z))
        elif armadilhas:
            alvo = min(armadilhas, key=lambda p: math.hypot(p[0] - x, p[1] - z))
        if alvo is None:
            return
        e.ayame = [x, z, alvo[0], alvo[1], AYAME_DURA]
        e.eventos.append("ayame")
        return
    x, z, tx, tz, vida = e.ayame
    vida -= dt
    d = math.hypot(tx - x, tz - z)
    if d > 1.5:
        passo = min(AYAME_VEL * dt, d - 1.5)
        x, z = x + (tx - x) / d * passo, z + (tz - z) / d * passo
    perto = math.hypot(e.x - x, e.z - z)
    if perto < AYAME_SOME or vida <= 0 or perto > 30.0:
        e.ayame = None
        e.eventos.append("ayame_some")
    else:
        e.ayame = [x, z, tx, tz, vida]


def _pequena(e: Estado, dt: float) -> None:
    """Ela tem medo do escuro: vem para a luz. Lanterna acesa, ela vem devagar; a luz nela, ela vem
    correndo. Apagada, ela para. Passa pelas paredes."""
    if e.pequena is None:
        if e.coletados >= e.mapa.pequena_aparece:
            fx, _, fz = direcao(e.giro)
            e.pequena = (e.x - fx * 12.0, e.z - fz * 12.0)  # atras de voce
            e.eventos.append("pequena")
        return
    px, pz = e.pequena
    d = math.hypot(e.x - px, e.z - pz)
    if d > 30.0:
        fx, _, fz = direcao(e.giro)
        e.pequena = (e.x - fx * 12.0, e.z - fz * 12.0)
        return
    no_sinal = e.sinal > 0 and e.sinal_pos is not None and math.hypot(px - e.sinal_pos[0], pz - e.sinal_pos[1]) < SINAL_RAIO
    e.relogio_pequena += dt
    na_luz = e.iluminando((px, 0.35, pz)) or no_sinal
    visivel = na_luz and ve(e.mapa, e.olhos(), (px, 0.35, pz))  # atras da parede, nada: o sinal nao entrega onde ela esta
    if visivel and not e.pequena_na_luz:
        e.eventos.append("pequena_na_luz")
    e.pequena_na_luz = visivel
    acesa = e.luz_ligada() and forca_da_luz(e) >= 0.3
    intervalo = PEQUENA_INTERVALO if na_luz else PEQUENA_INTERVALO_LONGE
    if (na_luz or acesa) and e.relogio_pequena >= intervalo and d > 1e-6:
        e.relogio_pequena = 0.0
        passo = min(PEQUENA_PASSO, d)
        e.pequena = (px + (e.x - px) / d * passo, pz + (e.z - pz) / d * passo)
        e.eventos.append("pequena_anda")
    if math.hypot(e.x - e.pequena[0], e.z - e.pequena[1]) < PEQUENA_PEGA and not e.escondido:
        _pegar(e, "pequena")


def _cego(e: Estado, dt: float) -> None:
    """O Cego: anda sempre (luz nao muda nada), corre para cada som, e de resto vaga devagar,
    derivando para o seu lado. Se esbarrar em voce, acabou."""
    if e.cego is None:
        return
    cx, cz = e.cego
    if e.cego_alvo is None or math.hypot(e.cego_alvo[0] - cx, e.cego_alvo[1] - cz) < 0.6:
        a, lim = e.rng.uniform(0, 2 * math.pi), e.mapa.limite - 1.0
        bx, bz = cx + (e.x - cx) * CEGO_DERIVA, cz + (e.z - cz) * CEGO_DERIVA  # sem saber, ele deriva para o seu lado
        e.cego_alvo = (min(lim, max(-lim, bx + CEGO_PROCURA * math.cos(a))),
                       min(lim, max(-lim, bz + CEGO_PROCURA * math.sin(a))))
        e.cego_correndo = False
    tx, tz = e.cego_alvo
    d = math.hypot(tx - cx, tz - cz)
    passo = min((CEGO_CORRE if e.cego_correndo else CEGO_ANDA) * dt, d)
    if d > 1e-6:
        e.cego = (cx + (tx - cx) / d * passo, cz + (tz - cz) / d * passo)
    e.relogio_cego += dt
    if e.relogio_cego >= (0.45 if e.cego_correndo else 0.95):  # os passos pesados na agua: da para ouvir de onde
        e.relogio_cego = 0.0
        e.eventos.append("cego_passo")
    if e.dist_cego() < CEGO_PEGA and (not e.escondido or e.achado):
        _pegar(e, "cego")


def _cortar(e: Estado) -> None:
    if e.sangrando <= 0:
        e.eventos.append("corte")
        e.ultima_gota = e.passos - GOTA_CADA  # a primeira gota cai na hora
    e.sangrando = SANGRA


def _sangrar(e: Estado, dt: float) -> None:
    """Sangrando, voce deixa gotas pelo caminho (e uma por segundo, parado). Gota velha seca."""
    if e.sangue and e.tempo - e.sangue[0][2] > SANGUE_SECA:
        e.sangue = [g for g in e.sangue if e.tempo - g[2] <= SANGUE_SECA]
    if e.sangrando <= 0:
        return
    e.sangrando = max(0.0, e.sangrando - dt)
    e.relogio_gota += dt
    if e.passos - e.ultima_gota >= GOTA_CADA or e.relogio_gota >= 1.0:
        e.ultima_gota, e.relogio_gota = e.passos, 0.0
        x, z = e.fora if e.escondido and e.fora else (e.x, e.z)
        e.sangue.append([x, z, e.tempo])
    if e.sangrando <= 0:
        e.eventos.append("parou_de_sangrar")


def _farejador(e: Estado, dt: float) -> None:
    """A regra dele, so ela: segue as gotas na ordem em que cairam, lambendo uma por uma. Sem
    sangue, vaga devagar (derivando para o seu lado). Encostou, acabou."""
    if e.farejador is None:
        return
    fx, fz = e.farejador
    if e.sangue:
        tx, tz = e.sangue[0][0], e.sangue[0][1]
        vel = FAREJA_VEL
    else:
        if e.farejo_vaga is None or math.hypot(e.farejo_vaga[0] - fx, e.farejo_vaga[1] - fz) < 0.6:
            a, lim = e.rng.uniform(0, 2 * math.pi), e.mapa.limite - 1.0
            bx, bz = fx + (e.x - fx) * CEGO_DERIVA, fz + (e.z - fz) * CEGO_DERIVA
            e.farejo_vaga = (min(lim, max(-lim, bx + 8.0 * math.cos(a))), min(lim, max(-lim, bz + 8.0 * math.sin(a))))
        tx, tz = e.farejo_vaga
        vel = FAREJA_VAGA
    d = math.hypot(tx - fx, tz - fz)
    if d > 1e-6:
        passo = min(vel * dt, d)
        e.farejador = (fx + (tx - fx) / d * passo, fz + (tz - fz) / d * passo)
    if e.sangue and math.hypot(e.farejador[0] - tx, e.farejador[1] - tz) < 0.45:
        e.sangue.pop(0)  # lambeu
    e.relogio_fareja += dt
    if e.relogio_fareja >= (1.0 if e.sangue else 2.4):
        e.relogio_fareja = 0.0
        e.eventos.append("fareja")
    escondido_sem_rastro = e.escondido and not e.sangrando
    if e.dist_farejador() < FAREJA_PEGA and not escondido_sem_rastro:
        _pegar(e, "farejador")


def _imitadora(e: Estado, dt: float) -> None:
    """Ela aparece parada no seu caminho, olhando para voce, chorando. Enquanto voce olha,
    ela nao se mexe. De as costas com ela perto, e ela corre. Quem se esconde, ela esquece."""
    if e.imitadora is None:
        e.espera_imita -= dt
        if e.espera_imita > 0 or e.escondido:
            return
        for _ in range(12):  # um lugar livre na sua frente
            a, d = e.giro + e.rng.uniform(-0.4, 0.4), e.rng.uniform(*IMITA_LONGE)
            x, z = e.x + math.sin(a) * d, e.z - math.cos(a) * d
            lim = e.mapa.limite
            if abs(x) < lim and abs(z) < lim:
                if livre(e.mapa, x, z):
                    e.imitadora = [x, z, IMITA_VIDA]
                    e.espera_imita = e.rng.uniform(*IMITA_ESPERA)
                    e.eventos.append("imitadora")
                    return
        return
    x, z, vida = e.imitadora
    vida -= dt
    d = e.dist_imitadora()
    if e.escondido or vida <= 0 or d > 30.0:  # ela esquece de quem some
        e.imitadora = None
        e.eventos.append("imitadora_some")
        return
    if imitadora_vem(e):  # de costas para ela: ela corre
        passo = min(IMITA_CORRE * dt, d)
        x, z = x + (e.x - x) / d * passo, z + (e.z - z) / d * passo
        e.eventos.append("imitadora_corre")
    e.imitadora = [x, z, vida]
    if e.dist_imitadora() < IMITA_PEGA:
        if _pegar(e, "imitadora"):
            e.imitadora = None


def imitadora_vem(e: Estado) -> bool:
    """A regra dela: perto (menos de `IMITA_ALCANCE`) e voce de costas, ela corre. A imagem usa
    a mesma conta (a faixa da fita sobe)."""
    if e.imitadora is None:
        return False
    return not e.de_frente(e.imitadora[0], e.imitadora[1]) and e.dist_imitadora() < IMITA_ALCANCE


def costas_do_fantoche(e: Estado) -> tuple[float, float, float]:
    """Onde a coisa esta: nas costas dela, na altura do ombro."""
    fx, fz, rumo = e.fantoche
    return (fx - math.sin(rumo) * COSTAS, COISA_ALTURA, fz - math.cos(rumo) * COSTAS)


def _fantoche(e: Estado, dt: float) -> None:
    """A regra dela, so ela: ela sempre sabe onde voce esta e vem, virando devagar. So cai quando
    a luz pega a coisa nas costas dela -- e voce tem que estar atras para isso. De frente, a luz
    bate no rosto da morta, e nada acontece. Encostou, agarra."""
    if e.fantoche is None:
        return
    if not e.fantoche_acordou:  # deitada ate voce pegar o primeiro omamori
        if e.coletados == 0:
            return
        e.fantoche_acordou = True
        e.fantoche_caida = 0.0
        e.eventos.append("fantoche_acorda")
    fx, fz, rumo = e.fantoche
    if e.fantoche_caida > 0:
        e.fantoche_caida -= dt
        if e.fantoche_caida <= 0:
            e.eventos.append("fantoche_levanta")
        return
    atras = (e.x - fx) * math.sin(rumo) + (e.z - fz) * math.cos(rumo) < 0
    if atras and e.iluminando(costas_do_fantoche(e)):
        e.fantoche_caida = FANTOCHE_CAIDA
        e.eventos.append("fantoche_cai")
        return
    alvo = _rumo((fx, fz), (e.x, e.z))
    falta = (alvo - rumo + math.pi) % (2 * math.pi) - math.pi
    rumo += max(-FANTOCHE_GIRO * dt, min(FANTOCHE_GIRO * dt, falta))
    if abs(falta) < FANTOCHE_PARA:
        fx, fz = fx + math.sin(rumo) * FANTOCHE_VEL * dt, fz + math.cos(rumo) * FANTOCHE_VEL * dt
        e.relogio_fantoche += dt
        if e.relogio_fantoche >= 0.9:
            e.relogio_fantoche = 0.0
            e.eventos.append("fantoche_passo")
    e.fantoche = [fx, fz, rumo]
    if e.dist_fantoche() < FANTOCHE_PEGA and e.pego <= 0:
        e.agarrado, e.segurou, e.chutes = AGARRADO_TEMPO, 0.0, 0
        e.preso, e.escondido = 0.0, None
        e.eventos.append("agarrou")


def _agarrado(e: Estado, dt: float, agachar: bool, chutou: bool) -> None:
    """Ela te derrubou e puxa. Segure abaixado (para nao ser levantado), depois chute ate soltar.
    O tempo acabou: ela te levou. Soltou: ela cai, e voce e empurrado para longe."""
    e.agarrado -= dt
    if e.segurou < AGARRADO_SEGURAR:
        e.segurou = e.segurou + dt if agachar else max(0.0, e.segurou - dt * 0.5)
    elif chutou:
        e.chutes += 1
        e.eventos.append("chute")
    if e.chutes >= AGARRADO_CHUTES:
        _soltou(e)
    elif e.agarrado <= 0:
        e.agarrado = 0.0
        if not _pegar(e, "fantoche"):  # a trapaca de nao morrer: solta mesmo assim
            _soltou(e)


def _soltou(e: Estado) -> None:
    e.agarrado = 0.0
    fx, fz, rumo = e.fantoche
    d = math.hypot(e.x - fx, e.z - fz) or 1.0
    x, z = e.x + (e.x - fx) / d * SOLTOU_EMPURRA, e.z + (e.z - fz) / d * SOLTOU_EMPURRA
    lim = e.mapa.limite  # empurrado ate la, deslizando (nao atravessa parede)
    e.x, e.z = mover(e.mapa.mundo, e.x, e.z, x - e.x, z - e.z, (), (-lim, lim, -lim, lim))
    e.fantoche_caida = FANTOCHE_CAIDA
    e.eventos.append("soltou")


def _pegar(e: Estado, quem: str) -> bool:
    """Alguem te alcancou. O unico lugar que marca "pego" -- e onde a trapaca de nao morrer
    atua. Devolve se pegou."""
    if e.imortal or e.pego > 0:
        return False
    e.pego, e.quem_pegou = PEGO_DURA, quem
    e.eventos.append("pegou")
    _somar(e.conta.mortes, quem)
    return True


def ayame_escondida(e: Estado) -> tuple[float, float] | None:
    """Onde ela esta, na noite secreta (correndo, ou no esconderijo)."""
    if e.mapa is None or not e.mapa.tem_esconde or e.escondida < 0:
        return None
    if e.escondida_corre is not None:
        return e.escondida_corre[0], e.escondida_corre[1]
    return e.mapa.esconde_lugares[e.escondida]


def pode_achar(e: Estado) -> bool:
    p = ayame_escondida(e)
    return p is not None and e.escondida_corre is None and math.hypot(e.x - p[0], e.z - p[1]) < ACHAR


def _esconde(e: Estado, dt: float) -> None:
    """A noite secreta. Ela esta escondida atras de uma das pedras grandes e cantarola. Se a luz
    acha ela de longe, nao vale: ela corre e se esconde em outro lugar. Chegue perto no escuro."""
    lugares = e.mapa.esconde_lugares
    if e.escondida < 0:
        e.escondida = e.rng.randrange(len(lugares))
        e.relogio_canta = ESCONDE_CANTA - 2.0
        return
    if e.escondida_corre is not None:
        x, z = e.escondida_corre
        tx, tz = lugares[e.escondida]
        d = math.hypot(tx - x, tz - z)
        passo = min(ESCONDE_VEL * dt, d)
        if d <= passo + 1e-6:
            e.escondida_corre = None
        else:
            e.escondida_corre = [x + (tx - x) / d * passo, z + (tz - z) / d * passo]
        return
    x, z = lugares[e.escondida]
    e.relogio_canta += dt
    if e.relogio_canta >= ESCONDE_CANTA:
        e.relogio_canta = 0.0
        e.eventos.append("ayame_cantarola")
    if math.hypot(e.x - x, e.z - z) > ESCONDE_PERTO and e.iluminando((x, 0.7, z)):  # de longe nao vale
        e.escondida_corre = [x, z]
        e.escondida = e.rng.choice([i for i in range(len(lugares)) if i != e.escondida])
        e.eventos.append("ayame_corre")


def atras_na_roda(e: Estado) -> tuple[float, float]:
    """Onde esta quem ficou atras de voce: atras de onde voce estava quando a musica parou."""
    x, z, g = e.roda_de or (e.x, e.z, e.giro)
    fx, _, fz = direcao(g)
    return x - fx * RODA_ATRAS, z - fz * RODA_ATRAS


def roda_lugares(e: Estado) -> list[tuple[str, float, float]]:
    """Quem esta na roda e onde: sete lugares em volta do meio, girando; o setimo sempre vazio.
    Quem foi achado sai da roda; na ultima volta (e depois) os seis voltam. Quem esta atras de
    voce nao aparece; quando voce acerta, ele esta na sua frente."""
    if not e.roda or e.roda_meio is None:
        return []
    cx, cz = e.roda_meio
    membros = RODA_QUEM if e.roda in ("vazio", "fim") else e.roda_falta
    lugares = []
    for k, quem in enumerate(RODA_QUEM):
        if quem in membros:
            a = e.roda_ang + 2 * math.pi * k / 7
            lugares.append((quem, cx + math.sin(a) * RODA_RAIO, cz + math.cos(a) * RODA_RAIO))
    if e.roda == "acertou" and e.roda_visto is not None:
        lugares.append((e.roda_quem, *e.roda_visto))
    return lugares


def _roda_canta(e: Estado, vazio: bool = False) -> None:
    e.roda, e.roda_t, e.roda_meio = ("vazio" if vazio else "canto"), 0.0, (e.x, e.z)
    e.acesa = False  # olhos fechados
    e.eventos.append("roda_canta")


def _roda(e: Estado, dt: float, clicou: bool, agachar: bool) -> None:
    """A roda: chegou ao meio da clareira, ela fecha. Cada volta: a musica (olhos fechados), e
    quando ela para, um deles esta atras de voce. Acertar o que a regra dele pede tira ele da
    roda; errar, ou demorar, e ele te leva. Na ultima volta, atras de voce nao ha ninguem: o
    setimo lugar e o seu. Depois, o oitavo no altar."""
    if not e.roda:
        cx, cz = e.mapa.roda_centro or e.mapa.santuario
        if math.hypot(e.x - cx, e.z - cz) < RODA_PERTO:
            e.roda_falta = list(RODA_QUEM)
            e.rng.shuffle(e.roda_falta)
            _roda_canta(e)
        return
    e.roda_t += dt
    if e.roda in ("canto", "vazio"):
        e.roda_ang += RODA_GIRA * dt
        if e.roda_t < RODA_CANTO:
            return
        if e.roda == "vazio":  # atras de voce: ninguem
            e.roda, e.roda_t, e.oitavo = "fim", 0.0, "altar"
            e.eventos += ["roda_vazia", "oitavo"]
            return
        e.roda, e.roda_t, e.roda_conta, e.roda_som = "atras", 0.0, 0.0, RODA_SOM_CADA - 0.3
        e.roda_quem = e.roda_falta.pop(0)
        e.roda_de = (e.x, e.z, e.giro)
        e.eventos.append("roda_para")
        return
    if e.roda == "acertou":
        if e.roda_t >= RODA_MOSTRA:
            _roda_canta(e, vazio=not e.roda_falta)
        return
    if e.roda != "atras":
        return
    e.roda_som += dt
    janela = RODA_JANELA * (RODA_PESADELO if e.mapa.fogo else 1.0)
    if e.roda_som >= RODA_SOM_CADA:
        e.roda_som = 0.0
        e.eventos.append("roda_som")
    quem, (qx, qz) = e.roda_quem, atras_na_roda(e)
    x0, z0, _ = e.roda_de
    mexeu = math.hypot(e.x - x0, e.z - z0)
    acertou = errou = False
    if quem == "vulto":  # so anda fora da luz: acenda a luz nele
        acertou = e.iluminando((qx, 1.4, qz))
    elif quem == "imitadora":  # de costas ela corre: vire e olhe para ela
        dx, dz = qx - e.x, qz - e.z
        fx, _, fz = direcao(e.giro)
        if (dx * fx + dz * fz) / (math.hypot(dx, dz) or 1.0) > math.cos(RODA_VIRADO):
            e.roda_conta += dt
        acertou = e.roda_conta >= RODA_ENCARAR
    elif quem == "pequena":  # vem para a luz: fique no escuro
        errou = e.luz_ligada()
        acertou = not errou and e.roda_t >= RODA_ESCURO
    elif quem == "cego":  # ouve tudo: nao se mexa, nem a lanterna; prenda o ar
        errou = mexeu > 0.3 or clicou or e.correndo
        if e.segurando:
            e.roda_conta += dt
        acertou = not errou and e.roda_conta >= RODA_AR
    elif quem == "fantoche":  # agarrou: segure abaixado
        if agachar:
            e.roda_conta += dt
        acertou = e.roda_conta >= RODA_AGACHAR
    elif quem == "farejador":  # segue o rastro, nao voce: saia de onde voce esta
        acertou = mexeu >= RODA_LONGE
    if acertou or ((errou or e.roda_t >= janela) and not _pegar(e, quem)):  # nao morrer: conta como acerto
        fx, _, fz = direcao(e.giro)
        e.roda, e.roda_t, e.acesa = "acertou", 0.0, True  # os olhos abrem, a luz acende: ele, na sua frente
        e.roda_visto = (e.x + fx * 1.8, e.z + fz * 1.8)
        e.eventos.append("roda_acertou")


def _vulto_ouviu(e: Estado) -> None:
    """O estalo de metal se ouve longe: o vulto corre metade do caminho ate o barulho, e a
    calma acaba."""
    vx, vz = e.vulto
    d = math.hypot(e.x - vx, e.z - vz)
    if d > 6.0:
        k = (d - max(6.0, d * 0.5)) / d
        e.vulto = (vx + (e.x - vx) * k, vz + (e.z - vz) * k)
    if e.mapa is not None:
        if e.fase != "caca":
            _fase(e, "caca")
        e.pista, e.sem_pista = (e.x, e.z), 0.0
        e.tensao = min(1.0, e.tensao + 0.25)


def _olhos_no_escuro(e: Estado) -> list[tuple[float, float, float, float]]:
    """Apagou a luz: olhos entre as arvores. Nao sao ele -- os dele sao vermelhos."""
    olhos = []
    for _ in range(4):
        a = e.giro + e.rng.uniform(-1.2, 1.2)
        d = e.rng.uniform(9.0, 20.0)
        olhos.append((e.x + math.sin(a) * d, e.rng.uniform(0.9, 2.2), e.z - math.cos(a) * d, e.rng.uniform(0, 6.3)))
    return olhos


def _silencio(e: Estado) -> None:
    """Grilos, sapos e corujas calam com ele perto -- e so voltam com ele bem mais longe."""
    d = e.dist_ameaca()
    if not e.quieta and d < SILENCIO[0]:
        e.quieta = True
        e.eventos.append("silencio")
    elif e.quieta and d > SILENCIO[1]:
        e.quieta = False


# ------------------------------------------------------------------ a floresta que mente

def _mentir(e: Estado) -> None:
    if not e.coletados:
        return  # ate o primeiro amuleto, a floresta e honesta
    for j in e.jizos + e.espantalhos + ([e.jizo_entrada] if e.jizo_entrada else []):  # viram quando voce nao olha
        if not e.na_vista(j[0], j[1]) and math.hypot(j[0] - e.x, j[1] - e.z) < 30.0:
            j[2] = _rumo((j[0], j[1]), (e.x, e.z))
    base = len(e.mapa.jizos)
    if base and any(e.coletados >= n and len(e.jizos) == base + k for k, n in enumerate(JIZOS_A_MAIS)):
        x0, z0 = e.mapa.jizos[0]
        novo = (x0 + 1.1 * len(e.jizos), z0)  # mais um na fileira
        if not e.na_vista(*novo) and not e.na_vista(x0, z0):
            e.jizos.append([novo[0], novo[1], _rumo(novo, (e.x, e.z))])
    if e.fase != "recuo" or e.mentiu:
        return
    mentira = ("pegadas", "placa", "arvore", "mapa")[e.mentiras % 4]
    if {"pegadas": _pegadas, "placa": _placa_mente, "arvore": _arvore_anda, "mapa": _mapa_mente}[mentira](e):
        e.mentiras += 1
        e.conta.mentiras += 1
        e.mentiu = True


def _pegadas(e: Estado) -> bool:
    """Pegadas suas saindo da trilha por onde voce passou -- para um lado onde voce nunca foi."""
    for i in range(len(e.rastro) - 2, 0, -1):
        (ax, az), (bx, bz) = e.rastro[i - 1], e.rastro[i]
        d = math.hypot(bx - e.x, bz - e.z)
        if 8.0 < d < 25.0 and not e.na_vista(bx, bz):
            lado = e.rng.choice((-1.0, 1.0))
            ang = math.atan2(bx - ax, bz - az) + lado * e.rng.uniform(1.1, 1.6)  # quase perpendicular
            ux, uz = math.sin(ang), math.cos(ang)
            novas = []
            for k in range(12):
                lad = 0.13 if k % 2 else -0.13
                novas.append((bx + ux * 0.7 * k + uz * lad, bz + uz * 0.7 * k - ux * lad, ang))
            e.pegadas = (e.pegadas + novas)[-36:]
            return True
    return False


def _mapa_mente(e: Estado) -> bool:
    """O mapa do diario troca dois lugares (se voce ja tem a pagina; senao, a vez passa)."""
    from terror_ps1.mapa import PAGINA_MAPA
    if PAGINA_MAPA in e.paginas:
        a, b_ = e.rng.sample(sorted(e.mapa.marcos), 2)
        e.mapa_trocado = (a, b_)
    return True


def _placa_mente(e: Estado) -> bool:
    if not e.placas:
        return True  # nao ha placas nesta noite: a vez passa
    fora = [p for p in e.placas if not e.na_vista(p[0], p[1]) and math.hypot(p[0] - e.x, p[1] - e.z) > 8.0]
    if not fora:
        return False
    p = e.rng.choice(fora)
    p[2] = e.rng.choice([k for k in e.mapa.marcos if k != p[2]])
    p[3] = _rumo((p[0], p[1]), e.mapa.marcos[p[2]])
    return True


def _arvore_anda(e: Estado) -> bool:
    """A arvore das fitas troca de lugar (e o amuleto dela, se ainda estiver la, vai junto)."""
    if e.arvore_morta is None or e.mapa.arvore_outra is None:
        return True  # nao ha arvore das fitas nesta noite
    lugares = (e.mapa.marcos["arvore_morta"], e.mapa.arvore_outra)
    if any(e.na_vista(*p) or math.hypot(p[0] - e.x, p[1] - e.z) < 12.0 for p in lugares):
        return False
    velho = e.arvore_morta
    novo = lugares[1] if velho == lugares[0] else lugares[0]
    dx, dz, y = e.mapa.amuleto_no_marco["arvore_morta"]
    if (velho[0] + dx, velho[1] + dz, y) in e.amuletos:
        e.amuletos[e.amuletos.index((velho[0] + dx, velho[1] + dz, y))] = (novo[0] + dx, novo[1] + dz, y)
    e.arvore_morta = novo
    return True


# ------------------------------------------------------------------ o vulto

def _fase(e: Estado, nome: str) -> None:
    e.fase, e.relogio_fase = nome, 0.0
    e.duracao_fase = e.rng.uniform(*RECUO) if nome == "recuo" else CACA_MAX
    e.pista = e.procura = None
    e.mentiu = False
    e.eventos.append(nome)


def _diretor(e: Estado, dt: float, d: float) -> None:
    """A curva do medo: sobe com ele perto, e no pico ele recua -- para o proximo pico doer."""
    e.relogio_fase += dt
    if e.vigilancia > GIRANDO:  # quem gira a luz em volta de si o tempo todo ensina ele a esperar
        e.aprendeu = min(1.0, e.aprendeu + dt / 20.0)
    else:
        e.aprendeu = max(0.0, e.aprendeu - dt / 90.0)
    if e.fase == "recuo":
        e.tensao = max(0.0, e.tensao - dt / 12.0)
        if e.relogio_fase > e.duracao_fase:
            _fase(e, "caca")
        return
    e.tensao = min(1.0, e.tensao + dt * max(0.0, (12.0 - d) / 12.0) / 9.0 + (dt * 0.04 if e.encarando else 0.0))
    if (e.tensao >= 1.0 and d > 3.0) or e.relogio_fase > e.duracao_fase:
        _fase(e, "recuo")
        return
    e.espera_pisca -= dt
    if e.encarando and d < 10.0 and e.espera_pisca <= 0:  # a luz falha bem na hora
        e.piscando = e.rng.uniform(*PISCA_DURA)
        e.espera_pisca = PISCA_ESPERA * (1.0 - 0.6 * e.aprendeu) * e.rng.uniform(0.7, 1.3)
        e.eventos.append("pisca")
    e.espera_sino -= dt
    if e.espera_sino <= 0 and 7.0 < d < 25.0 and not e.na_vista(*e.vulto):  # ele imita o guizo
        e.espera_sino = e.rng.uniform(*SINO_FALSO)
        e.eventos.append("sino_falso")


def _saber(e: Estado, d: float, dt: float) -> None:
    """O que ele sabe de voce: a luz acesa se ve de longe, e de perto ele sente."""
    if e.escondido and not e.achado:  # escondido: so a luz acesa ou a respiracao, de pertinho, te entregam
        if e.luz_ligada() and d < VE_A_LUZ:
            _soube(e, "luz")
        elif d < ACHA_ESCONDIDO and not e.segurando:
            _soube(e, "respiracao")
        elif e.pista is None:
            e.sem_pista += dt
            if e.sem_pista > SEM_PISTA_MAX:  # ele vem conferir o esconderijo -- mas nao sabe se voce esta la
                e.pista, e.sem_pista = (e.x, e.z), 0.0
        return
    if e.luz_ligada() and forca_da_luz(e) >= 0.3 and d < VE_A_LUZ and vulto_te_ve(e):
        _soube(e, "luz")
    elif d < SENTE:
        _soube(e, "perto")
    elif e.pista is None:
        e.sem_pista += dt
        if e.sem_pista > SEM_PISTA_MAX:  # sem pista por muito tempo, a floresta conta para ele
            e.pista, e.sem_pista = (e.x, e.z), 0.0


def _vulneravel(e: Estado) -> bool:
    return e.preso > 0 or not e.luz_ligada() or forca_da_luz(e) < 0.3


def _vulto(e: Estado, dt: float) -> None:
    d = e.dist_vulto()
    vx, vz = e.vulto
    no_sinal = e.sinal > 0 and e.sinal_pos is not None and math.hypot(vx - e.sinal_pos[0], vz - e.sinal_pos[1]) < SINAL_RAIO
    congelado = e.iluminando((vx, 1.6, vz)) or no_sinal or e.flash > 0
    if e.mapa is not None:
        _diretor(e, dt, d)
        _saber(e, d, dt)
    e.relogio_vulto += dt
    intervalo = INTERVALO_VULTO - 0.08 * e.coletados  # cada amuleto o deixa mais inquieto
    if e.relogio_vulto >= intervalo:
        e.relogio_vulto = 0.0
        if e.mapa is None:
            alvo, passo = (e.x, e.z), PASSO_VULTO
        elif e.fase == "recuo":
            alvo, passo = None, PASSO_VULTO
            if d < DISTANCIA_RECUO and d > 1e-6:  # se afasta, sem pressa
                alvo = (vx + (vx - e.x) / d * 3.0, vz + (vz - e.z) / d * 3.0)
        elif d > LONGE_DEMAIS:  # nunca longe demais: reaparece atras de voce
            fx, _, fz = direcao(e.giro)
            e.vulto = (e.x - fx * 16.0, e.z - fz * 16.0)
            alvo = None
        else:
            if e.pista is None and (e.procura is None or math.hypot(vx - e.procura[0], vz - e.procura[1]) < 1.0):
                a = e.rng.uniform(0, 2 * math.pi)  # procura: um ponto qualquer perto de voce
                e.procura = (e.x + 9.0 * math.cos(a), e.z + 9.0 * math.sin(a))
            alvo = e.pista or e.procura
            passo = PASSO_VULTO + 0.1 * e.coletados
            if e.aprendeu > 0.5 and d < 14.0:  # aprendeu: de perto, so anda quando voce falha -- e anda o dobro
                if not _vulneravel(e):
                    alvo = None
                passo *= 2.0
        if alvo is not None and not congelado:
            ax, az = alvo
            da = math.hypot(ax - vx, az - vz)
            if e.mapa is None:
                passo = min(passo, max(0.0, d - 0.5))
            else:
                passo = min(passo, da)
            if passo > 0 and da > 1e-6:
                e.vulto = (vx + (ax - vx) / da * passo, vz + (az - vz) / da * passo)
                e.eventos.append("vulto")
            if e.pista is not None and math.hypot(e.vulto[0] - e.pista[0], e.vulto[1] - e.pista[1]) < 1.0:
                e.pista = None  # chegou onde achava que voce estava
    if e.dist_vulto() < PEGOU and (not e.escondido or e.achado):
        _pegar(e, "vulto")


# ------------------------------------------------------------------ consultas (som e HUD)

def lado_de(e: Estado, x: float, z: float) -> float:
    """De que lado (x, z) esta, para o som: -1 esquerda, 1 direita, 0 na frente ou atras."""
    vx, vz = x - e.x, z - e.z
    d = math.hypot(vx, vz) or 1.0
    return (vx * math.cos(e.giro) + vz * math.sin(e.giro)) / d


def abafado(e: Estado, x: float, z: float) -> bool:
    """O som que sai de (x, z) chega abafado? Submerso, sempre; senao, se ha tronco ou parede
    entre ele e os seus ouvidos (a mesma visao de `ve`: o que e baixo nao tapa)."""
    if e.escondido == "submerso":
        return True
    return not ve(e.mapa, e.olhos(), (x, ALTURA_SOM, z))


def lado_do_vulto(e: Estado) -> float:
    return lado_de(e, *e.vulto)


def batimento(e: Estado) -> float:
    """Segundos entre batidas do coracao: 0 = nao bate (longe); mais perto, mais rapido."""
    d = e.dist_ameaca()
    return 0.0 if d > 9.0 else 0.38 + 0.07 * d


def amuleto_mais_perto(e: Estado) -> tuple[float, float, float] | None:
    if not e.amuletos:
        return None
    return min(e.amuletos, key=lambda a: math.hypot(e.x - a[0], e.z - a[1]))


def bilhete_perto(e: Estado) -> str | None:
    if e.mapa is None:
        return None
    for x, z, _, texto in e.mapa.bilhetes:
        if math.hypot(e.x - x, e.z - z) < 1.8:
            return texto if e.luz_ligada() else "(escuro demais para ler)"
    return None


def placa_perto(e: Estado) -> str | None:
    NOME_MARCO = e.mapa.nome_marco  # noqa: N806
    for x, z, alvo, _ in e.placas:
        if math.hypot(e.x - x, e.z - z) < 2.5 and e.luz_ligada():
            return f"a placa aponta para {NOME_MARCO[alvo]}"
    return None


def nome_do_jizo(e: Estado) -> str | None:
    """O nome escrito no jizo que voce ilumina de perto."""
    from terror_ps1.mapa import NOMES_JIZO
    if not e.luz_ligada():
        return None
    fx, _, fz = direcao(e.giro)
    jizos = list(enumerate(e.jizos)) + ([(len(NOMES_JIZO) - 1, e.jizo_entrada)] if e.jizo_entrada else [])
    for i, (x, z, _) in jizos:
        dx, dz = x - e.x, z - e.z
        d = math.hypot(dx, dz)
        if 0.3 < d < 3.5 and (dx * fx + dz * fz) / d > math.cos(math.radians(10)):
            return NOMES_JIZO[min(i, len(NOMES_JIZO) - 1)]
    return None


PEGO_DURA = 3.0  # a tela de "pego" (os primeiros 1,3 s, o vulto: o rosto dele)

PERSISTE = ("mapa", "tempo", "eventos", "rng", "noite_n", "espelho", "aprendeu_base", "memoria", "jizo_entrada",
            "imortal", "pilha_infinita", "filme_infinito", "dev", "conta")


def reiniciar(e: Estado) -> None:
    """Recomeca a mesma noite (ele te pegou). O que e da noite seguinte fica."""
    novo = Estado(mapa=e.mapa)
    for f in dataclasses.fields(Estado):
        if f.name not in PERSISTE:
            setattr(e, f.name, getattr(novo, f.name))
    if e.noite_n > 1 and e.mapa is not None and e.mapa.tem_vulto:  # na noite seguinte ele ja sabe: sem calma
        e.aprendeu = e.aprendeu_base
        e.fase, e.duracao_fase = "caca", CACA_MAX


def bioma_da_noite(n: int) -> tuple[str, bool]:
    """Qual mapa e se espelhado: as FASES em ordem; depois da ultima, de novo, espelhadas."""
    return FASES[(n - 1) % len(FASES)], ((n - 1) // len(FASES)) % 2 == 1


def estado_da_noite(noite_n: int, aprendeu_base: float = 0.0, memoria: dict | None = None,
                    secreta: bool = False) -> Estado:
    """O comeco de uma noite qualquer (pelo menu, ou continuando a campanha): o mapa dela,
    espelhado ou nao, o jizo na entrada da floresta, e o que ele ja sabe de voce. `secreta`: a
    noite do rio, no lugar da noite `noite_n`."""
    from terror_ps1 import mapa as m
    bioma, espelho = (SECRETA, False) if secreta else bioma_da_noite(noite_n)
    e = Estado(mapa=m.pesadelo(m.gerar(bioma)) if espelho else m.gerar(bioma))
    e.noite_n, e.espelho = noite_n, espelho
    e.aprendeu_base, e.memoria = aprendeu_base, dict(memoria or {})
    if noite_n > 1 and bioma == "floresta":
        ix, iz = e.mapa.inicio
        e.jizo_entrada = [ix - 1.8, iz - 3.0, 0.0]
    reiniciar(e)
    return e


def noite_da_campanha(c: dict) -> Estado:
    """A noite em que a campanha `c` (de `progresso.campanha()`) parou. Depois do torii, quem
    nunca levou o oitavo vai para o rio."""
    n = c["noite_n"]
    secreta = n == len(FASES) + 1 and not c.get("levou_oitavo")
    return estado_da_noite(n, c.get("aprendeu_base", 0.0), c.get("memoria", {}), secreta=secreta)


def proxima_noite(e: Estado, secreta: bool = False) -> None:
    """Depois de um final: a noite seguinte. Outro mapa (os arrozais; depois as mesmas noites
    espelhadas), um jizo na entrada da floresta, e ele lembra. `secreta`: o rio."""
    from terror_ps1 import mapa as m
    e.aprendeu_base = max(e.aprendeu, e.aprendeu_base, 0.6)
    e.noite_n += 1
    bioma, e.espelho = (SECRETA, False) if secreta else bioma_da_noite(e.noite_n)
    if e.mapa is not None and (e.mapa.bioma != bioma or e.mapa.fogo != e.espelho):
        e.mapa = m.pesadelo(m.gerar(bioma)) if e.espelho else m.gerar(bioma)
    if e.mapa is not None and e.mapa.bioma == "floresta":
        ix, iz = e.mapa.inicio
        e.jizo_entrada = [ix - 1.8, iz - 3.0, 0.0]
    else:
        e.jizo_entrada = None
    reiniciar(e)
    e.conta = Conta()  # o registro comeca outra noite


def resumo(e: Estado) -> dict:
    """O registro da noite (`Conta`), pronto para o `SessionLog`: so numeros, textos e dicts."""
    c = e.conta
    return {"noite": e.noite_n, "bioma": e.mapa.bioma if e.mapa is not None else "", "espelho": e.espelho,
            "mortes": dict(c.mortes), "achou": dict(c.achou), "cego_ouviu": dict(c.cego_ouviu),
            "escondido_s": round(c.escondido_s, 1), "mentiras": c.mentiras, "pilhas": c.pilhas,
            "fotos": c.fotos, "recados": c.recados, "omamori": e.coletados}


def forca_da_luz(e: Estado) -> float:
    """1 com pilha boa; com menos de 25%, a lanterna falha (pisca) cada vez mais. O diretor
    tambem a faz falhar de proposito (`piscando`)."""
    if not e.luz_ligada():
        return 0.0
    if e.piscando > 0:
        return 0.08 if math.sin(e.tempo * 47.0) * math.sin(e.tempo * 13.0) > -0.35 else 0.7
    if e.pilha > 0.25:
        return 1.0
    falha = math.sin(e.tempo * 31.0) * math.sin(e.tempo * 7.3) > e.pilha * 3.2 - 0.2
    return (0.15 if falha else 0.85) * (0.4 + 0.6 * e.pilha / 0.25)
