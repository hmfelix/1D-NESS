import numpy as np
import matplotlib.pyplot as plt

from src.simulacao.modelo import Modelo1D, SEMENTE_PADRAO
from src.simulacao.medidores import MedidorPQ, MedidorEntradaSaida, MedidorFluxo
from src.analise._estilo import TITULO, EIXO, LEGENDA, COR_REFERENCIA, COR_MARCADOR, formatar_N


def _normalizar_iteracoes(iteracoes: int | list[int],
                          L_lista: list[int]) -> list[int]:
    '''
    Aceita iteracoes como int (mesmo N para todo L) ou lista (um N por L).
    Retorna sempre uma lista do tamanho de L_lista.
    '''
    if isinstance(iteracoes, int):
        return [iteracoes] * len(L_lista)
    if len(iteracoes) != len(L_lista):
        raise ValueError('iteracoes deve ser int ou lista do mesmo tamanho de L_lista')
    return list(iteracoes)


# ----------------------------------------------------------------------
# Plots puros (recebem medidores já preenchidos)
# ----------------------------------------------------------------------

def plot_p_q(L_lista: list[int], medidores: list[MedidorPQ],
             saida: str) -> None:
    '''
    Plota p e q em função de L a partir de uma lista de MedidorPQ
    já preenchidos (um por L). Útil para reusar simulações já rodadas.
    '''
    ps = []
    qs = []
    for med in medidores:
        total = med.direita + med.esquerda
        p = med.direita / total if total > 0 else 0
        ps.append(p)
        qs.append(1 - p)

    plt.grid()
    plt.plot(L_lista, ps, linewidth=3, label='p')
    plt.plot(L_lista, qs, linewidth=3, label='q', color=COR_MARCADOR)
    plt.hlines(0.5, 0, max(L_lista) * 1.1, colors=COR_REFERENCIA,
               label='Modelo simétrico', linestyles='--')
    plt.xlim(min(L_lista) * 0.5, max(L_lista) * 1.05)
    plt.title('p e q em função do tamanho do modelo', size=TITULO)
    plt.xlabel('número de sítios', size=EIXO)
    plt.ylabel('p, q', size=EIXO)
    plt.legend(fontsize=LEGENDA)
    plt.savefig(saida, format='svg')
    plt.close()


def plot_percentual_trocas_exteriores(L_lista: list[int],
                                      medidores: list[MedidorEntradaSaida],
                                      Ns: list[int], saida: str) -> None:
    '''
    Plota o percentual de trocas exteriores (entradas / N) em função de L,
    a partir de medidores já preenchidos e seus respectivos Ns.
    '''
    pct = [100 * med.entradas / N for med, N in zip(medidores, Ns)]

    plt.grid()
    plt.hlines(0, min(L_lista) - 1, max(L_lista) + 1, colors='black', linewidth=1)
    plt.plot(L_lista, pct, linewidth=3)
    plt.title('Trocas exteriores em relação aos passos totais', size=TITULO)
    plt.xlabel('número de sítios', size=EIXO)
    plt.xlim(0, max(L_lista) + 5)
    plt.ylabel('% trocas exteriores', size=EIXO)
    plt.savefig(saida, format='svg')
    plt.close()


def plot_total_vs_L(L_lista: list[int], medidores: list[MedidorFluxo],
                    Ns: list[int], saida: str) -> None:
    '''
    Plota o fluxo total através da aresta central em função de L,
    a partir de medidores já preenchidos e seus respectivos Ns.
    '''
    fluxos = [med.fluxo_total for med in medidores]

    if len(set(Ns)) == 1:
        titulo = f'Fluxo total\n(número fixo de {formatar_N(Ns[0])} iterações)'
    else:
        titulo = 'Fluxo total\n(iterações variáveis por L)'

    plt.grid()
    plt.hlines(0, min(L_lista) - 1, max(L_lista) + 1, colors='black', linewidth=1)
    plt.plot(L_lista, fluxos, linewidth=3)
    plt.title(titulo, size=TITULO)
    plt.xlabel('número de sítios', size=EIXO)
    plt.xlim(0, max(L_lista) + 5)
    plt.ylabel('fluxo', size=EIXO)
    plt.savefig(saida, format='svg')
    plt.close()


def plot_total_vs_L_loglog(L_lista: list[int], medidores: list[MedidorFluxo],
                           Ns: list[int], saida: str) -> None:
    '''
    Versão log-log de `plot_total_vs_L`
    '''
    fluxos = [med.fluxo_total for med in medidores]

    if len(set(Ns)) == 1:
        titulo = f'Fluxo total (log-log)\n(número fixo de {formatar_N(Ns[0])} iterações)'
    else:
        titulo = 'Fluxo total (log-log)\n(iterações variáveis por L)'

    plt.grid(which='both')
    plt.loglog(L_lista, fluxos, linewidth=3, marker='o')
    plt.title(titulo, size=TITULO)
    plt.xlabel('número de sítios', size=EIXO)
    plt.ylabel('fluxo', size=EIXO)
    plt.savefig(saida, format='svg')
    plt.close()




# ----------------------------------------------------------------------
# Wrappers
# ----------------------------------------------------------------------

def p_q(L_lista: list[int], iteracoes: int | list[int], saida: str,
        semente: int = SEMENTE_PADRAO, inicio: float = 0.5) -> None:
    '''
    Curvas de p (fração de saltos para a direita) e q (para a esquerda)
    em função de L, testando empiricamente se a dinâmica se mantém
    simétrica (p = q = 0.5) quando o tamanho da rede cresce.

    Argumentos:
        `L_lista` (list[int]): lista de tamanhos de rede a simular.
        `iteracoes` (int | list[int]): int para usar mesmo N em todo L,
            ou lista do mesmo tamanho de `L_lista` (um N por L).
        `saida` (str): caminho do arquivo .svg de saída.
        `semente` (int): semente do gerador aleatório.
        `inicio` (float): estado inicial; aceita apenas 0 (todos vazios),
            0.5 (metade aleatória) ou 1 (todos cheios).
    '''
    Ns = _normalizar_iteracoes(iteracoes, L_lista)

    medidores = []
    for L, N in zip(L_lista, Ns):
        print(f'  Rodando simulação (L={L}, N={N:.0e})...')
        med = MedidorPQ()
        modelo = Modelo1D(L=L, inicio=inicio, medidores=[med], semente=semente)
        modelo.rodar(N)
        medidores.append(med)

    print('  Iniciada confecção da figura...')
    plot_p_q(L_lista, medidores, saida)
    print('  Finalizada confecção da figura.')


def percentual_trocas_exteriores(L_lista: list[int], iteracoes: int | list[int],
                                 saida: str,
                                 semente: int = SEMENTE_PADRAO,
                                 inicio: float = 0.5) -> None:
    '''
    Percentual de trocas com as bordas (entradas e saídas via Glauber)
    em relação ao total de passos, em função de L. Mostra como a fração
    de eventos de borda decresce conforme a rede cresce.

    Argumentos:
        `L_lista` (list[int]): lista de tamanhos de rede a simular.
        `iteracoes` (int | list[int]): int para usar mesmo N em todo L,
            ou lista do mesmo tamanho de `L_lista` (um N por L).
        `saida` (str): caminho do arquivo .svg de saída.
        `semente` (int): semente do gerador aleatório.
        `inicio` (float): estado inicial; aceita apenas 0 (todos vazios),
            0.5 (metade aleatória) ou 1 (todos cheios).
    '''
    Ns = _normalizar_iteracoes(iteracoes, L_lista)

    medidores = []
    for L, N in zip(L_lista, Ns):
        print(f'  Rodando simulação (L={L}, N={N:.0e})...')
        med = MedidorEntradaSaida()
        modelo = Modelo1D(L=L, inicio=inicio, medidores=[med], semente=semente)
        modelo.rodar(N)
        medidores.append(med)

    print('  Iniciada confecção da figura...')
    plot_percentual_trocas_exteriores(L_lista, medidores, Ns, saida)
    print('  Finalizada confecção da figura.')


def total_vs_L(L_lista: list[int], iteracoes: int | list[int],
               saida_linear: str, saida_loglog: str,
               semente: int = SEMENTE_PADRAO,
               inicio: float = 0.5) -> None:
    '''
    Fluxo líquido (saldo de saltos Kawasaki na aresta central, +1 para
    a direita e -1 para a esquerda), em função de L. 2 versões: em
    escala linear (em `saida_linear`) e em escala log-log (em
    `saida_loglog`).

    Argumentos:
        `L_lista` (list[int]): lista de tamanhos de rede a simular.
        `iteracoes` (int | list[int]): int para usar mesmo N em todo L,
            ou lista do mesmo tamanho de `L_lista` (um N por L).
            Para comparar fluxos é mais natural usar o mesmo N.
        `saida_linear` (str): caminho do arquivo .svg da figura linear.
        `saida_loglog` (str): caminho do arquivo .svg da figura log-log.
        `semente` (int): semente do gerador aleatório.
        `inicio` (float): estado inicial; aceita apenas 0 (todos vazios),
            0.5 (metade aleatória) ou 1 (todos cheios).
    '''
    Ns = _normalizar_iteracoes(iteracoes, L_lista)

    medidores = []
    for L, N in zip(L_lista, Ns):
        print(f'  Rodando simulação (L={L}, N={N:.0e})...')
        med = MedidorFluxo()
        modelo = Modelo1D(L=L, inicio=inicio, medidores=[med], semente=semente)
        modelo.rodar(N)
        medidores.append(med)

    print('  Iniciada confecção da figura linear...')
    plot_total_vs_L(L_lista, medidores, Ns, saida_linear)
    print('  Finalizada confecção da figura linear.')
    print('  Iniciada confecção da figura log-log...')
    plot_total_vs_L_loglog(L_lista, medidores, Ns, saida_loglog)
    print('  Finalizada confecção da figura log-log.')
