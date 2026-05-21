import numpy as np
import matplotlib.pyplot as plt

from src.simulacao.modelo import Modelo1D, SEMENTE_PADRAO
from src.simulacao.medidores import MedidorEnergia, MedidorEstadoCompleto
from src.analise._estilo import (
    TITULO, EIXO, LEGENDA,
    COR_REFERENCIA, COR_MARCADOR, COR_MEDIA_SITIO,
    formatar_N,
)


# ----------------------------------------------------------------------
# Plots puros (recebem medidores já preenchidos)
# ----------------------------------------------------------------------

def plot_convergencia_E(med: MedidorEnergia, L: int, saida: str,
                        corte: int | None = None) -> None:
    '''
    Plota E(t) de um MedidorEnergia. `corte` limita a faixa em passos.
    '''
    E = np.array(med.serie)
    N = len(E)
    media = E.mean()
    relaxacao = int((E >= media).argmax())

    if corte is None:
        corte = N

    tempo_continuo = bool(getattr(med, 'tempo_continuo', False))
    if tempo_continuo:
        tempos = np.array(med.tempos)
        eixo_x = tempos[:corte]
        x_relax = float(tempos[relaxacao]) if relaxacao < corte else None
        x_max = float(eixo_x[-1]) if len(eixo_x) > 0 else corte
    else:
        eixo_x = np.arange(corte)
        x_relax = relaxacao if relaxacao < corte else None
        x_max = corte

    plt.plot(eixo_x, E[:corte])
    plt.hlines(media, -1 if not tempo_continuo else -0.05 * x_max,
               x_max * 1.1, colors=COR_REFERENCIA,
               label=f'Energia total média = {round(media, 2)}')
    if x_relax is not None:
        rotulo_relax = (f'Tempo de relaxação = {x_relax:.3g} (tempo físico)'
                        if tempo_continuo
                        else f'Tempo de relaxação = {x_relax} passos')
        plt.vlines(x_relax, 0, L, colors=COR_MARCADOR, linestyles='--',
                   label=rotulo_relax)
    plt.ylim(0, L)
    plt.xlim(0, x_max)
    plt.title(f'Convergência da energia total\n(modelo de {L} sítios, primeiros {formatar_N(corte)} passos)',
              size=TITULO)
    plt.xlabel('tempo físico' if tempo_continuo else 'passos', size=EIXO)
    plt.ylabel('energia total', size=EIXO)
    plt.legend(loc='lower right', fontsize=LEGENDA)
    plt.savefig(saida, format='svg')
    plt.close()


def plot_convergencia_sigma(med: MedidorEstadoCompleto, L: int, saida: str,
                            blocos: int | None = None,
                            limite_passos: int | None = None) -> None:
    '''
    Plota média de sigma_i por sítio em janelas de `blocos` passos.
    '''
    historico = med.historico
    if limite_passos is not None:
        historico = historico[:limite_passos]
    sigmas = np.array([h['sigma'] for h in historico])
    N = sigmas.shape[0]

    if blocos is None:
        blocos = max(1, N // 50)

    n_blocos = sigmas.shape[0] // blocos
    sigmas_ = sigmas[:n_blocos * blocos]
    medias = sigmas_.reshape(n_blocos, blocos, L).mean(axis=1)
    inicial = np.zeros(L)
    inicial[0] = 1
    medias = np.vstack([inicial, medias])

    plt.plot(medias)
    if L <= 15:
        plt.hlines(medias.mean(axis=0), -10, n_blocos + 1,
                   colors=COR_MEDIA_SITIO, alpha=0.5, label='Média do respectivo sítio')
    plt.title(f'Energia média por sítio a cada {formatar_N(blocos)} passos\n(modelo de {L} sítios, {formatar_N(N)} passos)',
              size=TITULO)
    plt.xlabel(rf'$t_0$ e blocos de {formatar_N(blocos)} passos', size=EIXO)
    xticks = list(range(0, n_blocos + 1, max(1, n_blocos // 5)))
    plt.xticks(xticks, labels=['t0'] + [str(x) for x in xticks[1:]])
    plt.ylabel(f'energia local média de {formatar_N(blocos)} passos', size=EIXO)
    plt.yticks(np.arange(0, 1.01, 0.1))
    plt.xlim(-0.2, n_blocos + 1)
    plt.ylim(-0.02, 1.02)
    if L <= 15:
        plt.legend(loc='upper right', fontsize=LEGENDA)
    plt.savefig(saida, format='svg')
    plt.close()


# ----------------------------------------------------------------------
# Wrappers usados por interface.py para chamadas pontuais com parâmetros
# definidos pelo usuário
# ----------------------------------------------------------------------

def convergencia_E(L: int, N: int, saida: str,
                   semente: int = SEMENTE_PADRAO,
                   inicio: float = 0,
                   corte: int | None = None,
                   tempo_continuo: bool = False) -> None:
    '''
    Curva da energia total ao longo do tempo, partindo do estado inicial
    até atingir a média estacionária. O gráfico marca a média e o tempo
    de relaxação.

    Argumentos:
        `L` (int): número de sítios da rede.
        `N` (int): número de passos da simulação.
        `saida` (str): caminho do arquivo .svg de saída.
        `semente` (int): semente do gerador aleatório.
        `inicio` (float): estado inicial; aceita apenas 0 (todos vazios),
            0.5 (metade aleatória) ou 1 (todos cheios).
        `corte` (int | None): limita a faixa visível em passos. Útil
            para ampliar o início da curva. Se None, mostra todos os N.
        `tempo_continuo` (bool): se True, o eixo horizontal usa o
            tempo físico acumulado em vez do índice de passos da
            cadeia discreta.
    '''
    print(f'  Rodando simulação (L={L}, N={N:.0e})...')
    med = MedidorEnergia(tempo_continuo=tempo_continuo)
    modelo = Modelo1D(L=L, inicio=inicio, medidores=[med], semente=semente)
    modelo.rodar(N)
    print('  Iniciada confecção da figura...')
    plot_convergencia_E(med, L, saida, corte=corte)
    print('  Finalizada confecção da figura.')


def convergencia_sigma(L: int, N: int, saida: str,
                       semente: int = SEMENTE_PADRAO,
                       inicio: float = 0,
                       blocos: int | None = None,
                       tempo_continuo: bool = False) -> None:
    '''
    Curvas (uma por sítio) mostrando a média local em janelas
    consecutivas de passos. Permite ver como cada sítio converge ao
    valor estacionário e quanto ainda flutua.

    Argumentos:
        `L` (int): número de sítios da rede.
        `N` (int): número de passos da simulação.
        `saida` (str): caminho do arquivo .svg de saída.
        `semente` (int): semente do gerador aleatório.
        `inicio` (float): estado inicial; aceita apenas 0 (todos vazios),
            0.5 (metade aleatória) ou 1 (todos cheios)
        `blocos` (int | None): tamanho de cada janela em passos. Maior dá
            curvas mais suaves (menos pontos no eixo x). Se None, usa N // 50.
        `tempo_continuo` (bool): se True, o medidor anexa o tempo
            físico acumulado em cada registro (a janela ainda é
            definida em passos).
    '''
    print(f'  Rodando simulação (L={L}, N={N:.0e})...')
    med = MedidorEstadoCompleto(tempo_continuo=tempo_continuo)
    modelo = Modelo1D(L=L, inicio=inicio, medidores=[med], semente=semente)
    modelo.rodar(N)
    print('  Iniciada confecção da figura...')
    plot_convergencia_sigma(med, L, saida, blocos=blocos)
    print('  Finalizada confecção da figura.')
