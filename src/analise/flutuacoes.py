import numpy as np
import matplotlib.pyplot as plt
from numpy.random import default_rng

from src.simulacao.modelo import Modelo1D, SEMENTE_PADRAO
from src.simulacao.medidores import MedidorMediaSitios, MedidorHistogramaE
from src.analise._estilo import (
    TITULO, EIXO,
    COR_REFERENCIA, COR_MARCADOR, COR_DESVIO, COR_CONTORNO, COR_GAUSSIANA,
    CMAP_SITIOS,
    formatar_N,
)


# ----------------------------------------------------------------------
# Plots puros (recebem medidores já preenchidos)
# ----------------------------------------------------------------------

def plot_errorplot_sitios(med: MedidorMediaSitios, L: int, N: int,
                          saida: str) -> None:
    '''
    Plota média e desvio padrão por sítio.
    '''
    if getattr(med, 'tempo_continuo', False):
        denom = med.T
    else:
        denom = N
    media = med.contagens / denom
    desvio = np.sqrt(media * (1 - media))

    plt.grid(zorder=0)
    plt.hlines([0, 1], -1, L + 1, colors=COR_REFERENCIA, zorder=15)
    plt.errorbar(list(range(1, L + 1)), media, desvio, ecolor='black', fmt='o',
                 color='black', capsize=3, zorder=20,
                 label=r'Média $\pm$ desvio padrão')
    plt.bar(list(range(1, L + 1)), desvio, color=COR_DESVIO,
            zorder=10, label='Desvio padrão')
    plt.yticks(np.arange(0, 1.1, 0.1))
    if L <= 20:
        plt.xticks(range(1, L + 1))
    else:
        plt.xticks([1] + list(range(5, L + 1, 5)))
    plt.xlim(-1, L + 1)
    plt.title(f'Médias e desvios padrão dos estados locais\n(modelo de {L} sítios, {formatar_N(N)} passos)',
              size=TITULO)
    plt.xlabel('sítio', size=EIXO)
    plt.legend()
    plt.savefig(saida, format='svg')
    plt.close()


def plot_histograma_sitios(med: MedidorMediaSitios, L: int, N: int,
                           saida: str) -> None:
    '''
    Plota par de barras (0 e 1) por sítio.
    '''
    cores = CMAP_SITIOS(np.linspace(0, 1, L))
    if getattr(med, 'tempo_continuo', False):
        contagens = med.contagens * (L + 1)
        denom = med.T * (L + 1)
    else:
        contagens = med.contagens
        denom = N
    plt.yticks(np.arange(0, 1.1, 0.1) * denom)
    plt.grid(True, axis='y', zorder=1)
    for i in range(L):
        contagem_1 = contagens[i]
        contagem_0 = denom - contagem_1
        plt.bar([-0.5 + i / L, 0.7 + i / L], [contagem_0, contagem_1],
                width=1 / L, color=cores[i], edgecolor='white', zorder=10)
        if (L <= 10) or (i == 0) or ((i + 1) % 5 == 0):
            plt.text(-0.525 + i / L, -denom / 20, str(i + 1))
            plt.text(0.675 + i / L, -denom / 20, str(i + 1))
    plt.xticks([0, 1.1], [0, 1], size=13)
    plt.ylim(-denom / 10, denom)
    plt.hlines(0, -2, 5, colors='black', linewidth=.5, zorder=20)
    plt.xlim(-0.6, 1.8)
    plt.title(f'Histogramas de cada sítio\n(modelo de {L} sítios, {formatar_N(N)} passos)',
              size=TITULO)
    plt.ylabel('contagem / 1', size=EIXO)
    plt.xlabel('acima: sítios | abaixo: estado local', size=EIXO)
    plt.savefig(saida, format='svg')
    plt.close()


def plot_histograma_E(med: MedidorHistogramaE, L: int, N: int, saida: str,
                      semente: int = SEMENTE_PADRAO) -> None:
    '''
    Plota histograma de E sobreposto a uma gaussiana de mesma média, var e nº de sorteios.
    '''
    hist = med.hist
    nz = hist > 0
    if not nz.any():
        return
    tempo_continuo = bool(getattr(med, 'tempo_continuo', False))
    if tempo_continuo:
        denom_estatistico = float(hist.sum())
        fator_visual = N / denom_estatistico
    else:
        denom_estatistico = N
        fator_visual = 1.0

    primeiro = int(nz.argmax())
    valores = hist[nz] * fator_visual
    xticks = np.arange(primeiro, primeiro + len(valores))
    media = float((hist[nz] * xticks).sum() / denom_estatistico)
    variancia = float((hist[nz] * (xticks - media)**2).sum() / denom_estatistico)
    desvio = np.sqrt(variancia)

    aleatorio = default_rng(semente)
    gauss = aleatorio.normal(media, desvio, N)
    bins = np.append(xticks - 0.5, xticks[-1] + 0.5)
    gauss_hist, _ = np.histogram(gauss, bins=bins)

    plt.bar(xticks, valores, width=1, label=f'Modelo de {L} sítios',
            color=COR_DESVIO, edgecolor=COR_CONTORNO)
    plt.step(xticks + 0.5, gauss_hist, color=COR_GAUSSIANA,
             label='Sorteios gaussianos', linewidth=2)
    plt.vlines(media, 0, valores.max() * 1.1, colors=COR_MARCADOR,
               label=f'Média ({round(media, 2)})')
    plt.vlines([media - desvio, media + desvio], 0, valores.max() * 1.1,
               colors=COR_MARCADOR, label=f'1 desvio padrão ({round(desvio, 2)})',
               linestyles='--')
    plt.ylim(0, valores.max() * 1.05)
    # folga de 10% à direita para a legenda
    largura = 8 * desvio
    x_lo = media - 4 * desvio
    x_hi = media + 4 * desvio + 0.1 * largura
    plt.xlim(x_lo, x_hi)
    visiveis = xticks[(xticks >= media - 4 * desvio) & (xticks <= media + 4 * desvio)]
    if len(visiveis) <= 30:
        plt.xticks(visiveis)
    else:
        plt.xticks([visiveis[i] for i in range(0, len(visiveis)) if (i + 1) % 5 == 0])
    plt.title(f'Histograma da energia total em {formatar_N(N)} passos/sorteios', size=TITULO)
    plt.ylabel('contagem / 1', size=EIXO)
    plt.xlabel('energia total', size=EIXO)
    plt.legend(loc='upper right')
    plt.savefig(saida, format='svg')
    plt.close()


# ----------------------------------------------------------------------
# Wrappers
# ----------------------------------------------------------------------

def errorplot_sitios(L: int, N: int, saida: str,
                     semente: int = SEMENTE_PADRAO,
                     inicio: float = 0) -> None:
    '''
    Para cada sítio, plota um ponto de média estacionária do estado do sítio
    com barra de erro de um desvio padrão. Mostra o perfil do estado estacionário.

    Argumentos:
        `L` (int): número de sítios da rede.
        `N` (int): número de passos da simulação.
        `saida` (str): caminho do arquivo .svg de saída.
        `semente` (int): semente do gerador aleatório.
        `inicio` (float): estado inicial; aceita apenas 0 (todos vazios),
            0.5 (metade aleatória) ou 1 (todos cheios).
    '''
    print(f'  Rodando simulação (L={L}, N={N:.0e})...')
    med = MedidorMediaSitios(L)
    modelo = Modelo1D(L=L, inicio=inicio, medidores=[med], semente=semente)
    modelo.rodar(N)
    print('  Iniciada confecção da figura...')
    plot_errorplot_sitios(med, L, N, saida)
    print('  Finalizada confecção da figura.')


def histograma_sitios(L: int, N: int, saida: str,
                      semente: int = SEMENTE_PADRAO,
                      inicio: float = 0) -> None:
    '''
    Para cada sítio, plota um par de barras com a fração de passos em que ele
    valeu 0 e a fração em que valeu 1. Permite comparar visualmente
    a ocupação dos sítios ao longo da rede.

    Argumentos:
        `L` (int): número de sítios da rede.
        `N` (int): número de passos da simulação.
        `saida` (str): caminho do arquivo .svg de saída.
        `semente` (int): semente do gerador aleatório
        `inicio` (float): estado inicial; aceita apenas 0 (todos vazios),
            0.5 (metade aleatória) ou 1 (todos cheios).
    '''
    print(f'  Rodando simulação (L={L}, N={N:.0e})...')
    med = MedidorMediaSitios(L)
    modelo = Modelo1D(L=L, inicio=inicio, medidores=[med], semente=semente)
    modelo.rodar(N)
    print('  Iniciada confecção da figura...')
    plot_histograma_sitios(med, L, N, saida)
    print('  Finalizada confecção da figura.')


def histograma_E(L: int, N: int, saida: str,
                 semente: int = SEMENTE_PADRAO,
                 inicio: float = 0) -> None:
    '''
    Histograma da energia total E ao longo dos N passos, sobreposto a
    uma gaussiana de mesma média e variância para comparação visual.
    O gráfico é aprox. centrado na média +- 4 desvios padrão.

    Argumentos:
        `L` (int): número de sítios da rede.
        `N` (int): número de passos da simulação.
        `saida` (str): caminho do arquivo .svg de saída.
        `semente` (int): semente do gerador aleatório.
        `inicio` (float): estado inicial; aceita apenas 0 (todos vazios),
            0.5 (metade aleatória) ou 1 (todos cheios).
    '''
    print(f'  Rodando simulação (L={L}, N={N:.0e})...')
    med = MedidorHistogramaE(L)
    modelo = Modelo1D(L=L, inicio=inicio, medidores=[med], semente=semente)
    modelo.rodar(N)
    print('  Iniciada confecção da figura...')
    plot_histograma_E(med, L, N, saida, semente=semente)
    print('  Finalizada confecção da figura.')
