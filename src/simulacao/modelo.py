from typing import Any
import numpy as np
from tqdm import tqdm


# semente padrão
SEMENTE_PADRAO = 42


class Modelo1D:
    '''
    Objeto principal. Representa a simulação do modelo.
    '''

    def __init__(self, L: int = 10, inicio: float = 0.5,
                 medidores: list | None = None,
                 semente: int = SEMENTE_PADRAO) -> None:
        self.L = L
        self.aleatorio = np.random.default_rng(semente)

        # tempo físico acumulado: soma dos dt sorteados a cada passo.
        self.t: float = 0.0

        # criando estado inicial
        # opções possíveis:
        # 0 -> tudo zero
        # 1 -> tudo um
        # 0.5 -> uniforme
        if inicio == 0:
            self.sigma = np.zeros(L, dtype=np.int8)
        elif inicio == 1:
            self.sigma = np.ones(L, dtype=np.int8)
        elif inicio == 0.5:
            self.sigma = self.aleatorio.integers(0, 2, size=L, dtype=np.int8)
        else:
            raise ValueError('inicio deve ser 0, 1 ou 0.5')

        # impõe as bordas iniciais
        self.sigma[0] = 1
        self.sigma[-1] = 0

        self.sigma_t0 = self.sigma.copy()
        self.sitios = list(range(L))
        self.medidores = medidores if medidores is not None else []

    def passo(self) -> dict[str, Any]:
        '''
        Aplica um passo da dinâmica e notifica os medidores.
        Retorna o dicionário `info` resumindo o que aconteceu.

        Em cada passo, sorteia um dentre os L+1 mapas locais
        possíveis, todos com intensidade unitária:
            - mapa de Glauber na borda esquerda
            - mapa de Glauber na borda direita
            - mapas de Kawasaki nas L-1 arestas internas
        '''
        # passo de tempo contínuo: corrida exponencial com taxa total L+1
        # dt é o intervalo de tempo físico do passo
        # self.t é o tempo acumulado desde o início da simulação
        dt = self.aleatorio.exponential(1.0 / (self.L + 1))
        self.t += dt

        fluxo = 0
        flipou = False

        # sorteia uniformemente um dos L+1 mapas locais
        mapa = int(self.aleatorio.integers(0, self.L + 1))

        if mapa == 0:
            # mapa de Glauber esquerdo
            tipo_mapa = 'Glauber'
            local = 0
            if self.sigma[0] == 0:
                self.sigma[0] = 1
                flipou = True
                troca = 'entrada'
            else:
                troca = 'nulo'

        elif mapa == self.L:
            # mapa de Glauber direito
            tipo_mapa = 'Glauber'
            local = self.L - 1
            if self.sigma[-1] == 1:
                self.sigma[-1] = 0
                flipou = True
                troca = 'saida'
            else:
                troca = 'nulo'

        else:
            # mapa de Kawasaki na aresta interna
            tipo_mapa = 'Kawasaki'
            local = mapa - 1
            troca = 'interno'

            if self.sigma[local] != self.sigma[local + 1]:
                if local == (self.L // 2) - 1:
                    if self.sigma[local] == 1:
                        troca = 'fluxo_positivo'
                        fluxo = 1
                    else:
                        troca = 'fluxo_negativo'
                        fluxo = -1
                # efetua a troca dos dois spins
                self.sigma[local], self.sigma[local + 1] = (
                    self.sigma[local + 1], self.sigma[local]
                )
                flipou = True
            # caso contrário (par igual), passo nulo: nada muda

        info: dict[str, Any] = {
            'dt': dt,
            'tipo_mapa': tipo_mapa,
            'local': local,
            'flipou': flipou,
            'troca': troca,
            'fluxo': fluxo,
        }

        for m in self.medidores:
            m.medir(self, info)

        return info

    def rodar(self, N: int, progresso: bool = True) -> None:
        '''
        Executa N passos da dinâmica em sequência. Se `progresso=True`,
        envolve o loop com uma barra de progresso tqdm.
        '''
        iterador = tqdm(range(N), leave=False) if progresso else range(N)
        for _ in iterador:
            self.passo()
