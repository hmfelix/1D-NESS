from typing import Any
import numpy as np



class MedidorEstadoCompleto:
    '''
    Registra toda a info de cada passo + estado completo da rede.
    Útil para animações e exploração livre. Pesado em memória.

    Argumentos:
        `tempo_continuo` (bool): se True, anexa o tempo físico
            acumulado `t` em cada registro
    '''

    def __init__(self, tempo_continuo: bool = False) -> None:
        self.historico: list[dict[str, Any]] = []
        self.tempo_continuo = tempo_continuo
        self.t: float = 0.0

    def medir(self, modelo, info: dict[str, Any]) -> None:
        registro = dict(info)
        registro['sigma'] = modelo.sigma.copy()
        if self.tempo_continuo:
            self.t += info['dt']
            registro['t'] = self.t
        self.historico.append(registro)


class MedidorEnergia:
    '''
    Registra a energia total E ao longo do tempo,
    com atualização incremental.

    Argumentos:
        `tempo_continuo` (bool): se True, armazena também a série
            paralela de tempos físicos acumulados,
            para uso em análises temporais (FFT em tempo físico, etc..)
    '''

    def __init__(self, tempo_continuo: bool = False) -> None:
        self.serie: list[int] = []
        self.E: int | None = None
        self.tempo_continuo = tempo_continuo
        self.tempos: list[float] = []
        self.t: float = 0.0

    def medir(self, modelo, info: dict[str, Any]) -> None:
        # inicialização na primeira chamada
        if self.E is None:
            self.E = int(modelo.sigma.sum())

        # atualiza incrementalmente
        if info['troca'] == 'entrada':
            self.E += 1
        elif info['troca'] == 'saida':
            self.E -= 1
        # trocas internas (Kawasaki) conservam E

        self.serie.append(self.E)
        if self.tempo_continuo:
            self.t += info['dt']
            self.tempos.append(self.t)


class MedidorMediaSitios:
    '''
    Acumula contagens por sítio para calcular a média de cada sítio ao final.

    Argumentos:
        `tempo_continuo` (bool): se True, pondera cada passo pelo
            intervalo físico dt. Se False, usa a contagem discreta
            normal (1 por passo).
    '''

    def __init__(self, L: int, tempo_continuo: bool = False) -> None:
        self.tempo_continuo = tempo_continuo
        if tempo_continuo:
            self.contagens = np.zeros(L, dtype=np.float64)
            self.T: float = 0.0
        else:
            self.contagens = np.zeros(L, dtype=np.int64)

    def medir(self, modelo, info: dict[str, Any]) -> None:
        if self.tempo_continuo:
            dt = info['dt']
            self.contagens += modelo.sigma * dt
            self.T += dt
        else:
            self.contagens += modelo.sigma


class MedidorHistogramaE:
    '''
    Histograma da energia total.

    Argumentos:
        `tempo_continuo` (bool): se True, pondera cada passo pelo
            intervalo físico dt, de modo que `hist[i]` representa o
            tempo físico total passado em E = i (em vez do número de
            passos)
    '''

    def __init__(self, L: int, tempo_continuo: bool = False) -> None:
        self.tempo_continuo = tempo_continuo
        if tempo_continuo:
            self.hist = np.zeros(L + 1, dtype=np.float64)
        else:
            self.hist = np.zeros(L + 1, dtype=np.int64)
        self.E: int | None = None

    def medir(self, modelo, info: dict[str, Any]) -> None:
        if self.E is None:
            self.E = int(modelo.sigma.sum())

        if info['troca'] == 'entrada':
            self.E += 1
        elif info['troca'] == 'saida':
            self.E -= 1

        if self.tempo_continuo:
            self.hist[self.E] += info['dt']
        else:
            self.hist[self.E] += 1


class MedidorPQ:
    '''
    Conta saltos da energia para a direita (p) e para a esquerda (q)
    em qualquer sítio interior.

    Se `N_max` for fornecido, o medidor para de registrar depois de N_max
    passos (continua sendo notificado, mas ignora as chamadas). Útil
    para reusar uma simulação longa: o medidor vê só os primeiros
    N_max passos, como se a simulação tivesse parado ali.
    '''

    def __init__(self, N_max: int | None = None) -> None:
        self.direita: int = 0
        self.esquerda: int = 0
        self.N_max = N_max
        self.t: int = 0

    def medir(self, modelo, info: dict[str, Any]) -> None:
        if self.N_max is not None and self.t >= self.N_max:
            return
        self.t += 1
        if info['tipo_mapa'] != 'Kawasaki' or not info['flipou']:
            return
        # como o flip já aconteceu, sigma[local] reflete o estado DEPOIS da troca;
        # então se sigma[local] == 0, tinha 1 antes -> partícula foi para a direita
        if modelo.sigma[info['local']] == 0:
            self.direita += 1
        else:
            self.esquerda += 1


class MedidorEntradaSaida:
    '''
    Conta entradas (Glauber esquerda) e saídas (Glauber direita).
    Se `N_max` for fornecido, congela após N_max passos (ver MedidorPQ).
    '''

    def __init__(self, N_max: int | None = None) -> None:
        self.entradas: int = 0
        self.saidas: int = 0
        self.N_max = N_max
        self.t: int = 0

    def medir(self, modelo, info: dict[str, Any]) -> None:
        if self.N_max is not None and self.t >= self.N_max:
            return
        self.t += 1
        if info['troca'] == 'entrada':
            self.entradas += 1
        elif info['troca'] == 'saida':
            self.saidas += 1


class MedidorFluxo:
    '''
    Acumula o fluxo (com sinal) através da aresta central, somando
    +1 para cada Kawasaki que move energia para a direita e -1 para
    a esquerda. Se `N_max` for fornecido, congela após N_max passos
    (ver MedidorPQ).
    '''

    def __init__(self, N_max: int | None = None) -> None:
        self.fluxo_total: int = 0
        self.N_max = N_max
        self.t: int = 0

    def medir(self, modelo, info: dict[str, Any]) -> None:
        if self.N_max is not None and self.t >= self.N_max:
            return
        self.t += 1
        self.fluxo_total += info['fluxo']


class MedidorIndicesEntrada:
    '''
    Armazena os índices (passos) em que ocorrem entradas (Glauber esquerda).
    Se `N_max` for fornecido, congela após N_max passos (ver MedidorPQ).

    Argumentos:
        `tempo_continuo` (bool): se True, armazena também a lista
            paralela `tempos` com os tempos físicos em que cada
            entrada ocorreu. Útil para histogramas de tempo entre
            entradas em tempo físico
    '''

    def __init__(self, N_max: int | None = None,
                 tempo_continuo: bool = False) -> None:
        self.indices: list[int] = []
        self.t: int = 0
        self.N_max = N_max
        self.tempo_continuo = tempo_continuo
        self.tempos: list[float] = []
        self.t_fisico: float = 0.0

    def medir(self, modelo, info: dict[str, Any]) -> None:
        if self.N_max is not None and self.t >= self.N_max:
            return
        if self.tempo_continuo:
            self.t_fisico += info['dt']
        if info['troca'] == 'entrada':
            self.indices.append(self.t)
            if self.tempo_continuo:
                self.tempos.append(self.t_fisico)
        self.t += 1
