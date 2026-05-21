import numpy as np
import matplotlib.pyplot as plt

from src.simulacao.modelo import Modelo1D, SEMENTE_PADRAO
from src.simulacao.medidores import MedidorEnergia, MedidorIndicesEntrada
from src.analise._estilo import TITULO, EIXO, LEGENDA, CMAP_TEMPOS, formatar_N


def _normalizar_iteracoes(iteracoes: int | list[int],
                          L_lista: list[int]) -> list[int]:
    '''
    Aceita `iteracoes` como int (mesmo N para todo L) ou lista (um N por L).
    Retorna sempre uma lista do tamanho de L_lista.
    '''
    if isinstance(iteracoes, int):
        return [iteracoes] * len(L_lista)
    if len(iteracoes) != len(L_lista):
        raise ValueError('iteracoes deve ser int ou lista do mesmo tamanho de L_lista')
    return list(iteracoes)


# ----------------------------------------------------------------------
# Plots puros
# ----------------------------------------------------------------------

def plot_fft_E(med: MedidorEnergia, L: int, saida_normal: str,
               saida_loglog: str) -> None:
    '''
    Plota FFT dos desvios de E a partir de um MedidorEnergia já preenchido.

    Quando `med.tempo_continuo` é False, a FFT é computada sobre a
    série indexada por passos da cadeia discreta (eixo de frequência
    em ciclos/passo).

    Quando `med.tempo_continuo` é True, a série é reamostrada em
    grade uniforme em tempo físico com `dt_grid = 1/(L+1)` (intervalo
    médio entre eventos do gerador Q) antes da FFT, e o eixo de
    frequência fica em ciclos por unidade de tempo físico.
    '''
    E = np.array(med.serie)
    N = len(E)

    if med.tempo_continuo:
        tempos = np.array(med.tempos)
        dt_grid = 1.0 / (L + 1)
        T_max = tempos[-1]
        t_grid = np.arange(0.0, T_max, dt_grid)
        E_grid = np.interp(t_grid, tempos, E)
        desvios = E_grid - E_grid.mean()
        fft = np.fft.fft(desvios)
        freqs = np.fft.fftfreq(len(desvios), d=dt_grid)
        eixo_freq = 'frequência (ciclos / unidade de tempo)'
    else:
        desvios = E - E.mean()
        fft = np.fft.fft(desvios)
        freqs = np.fft.fftfreq(len(desvios), d=1.0)
        eixo_freq = 'Frequência'

    potencia = np.abs(fft)**2
    mascara = freqs > 0
    freqs_pos = freqs[mascara]
    potencia_pos = potencia[mascara]

    # plot linear
    plt.scatter(freqs_pos, potencia_pos, s=1)
    plt.xlabel(eixo_freq, size=EIXO)
    plt.ylabel('Potência', size=EIXO)
    plt.title(f'Espaço de frequências dos desvios\n(modelo de {L} sítios, {formatar_N(N)} passos)',
              size=TITULO)
    plt.savefig(saida_normal)
    plt.close()

    # plot log-log
    log_f = np.log(freqs_pos)
    log_p = np.log(potencia_pos)
    plt.scatter(log_f, log_p, s=1)
    plt.xlabel(f'Log {eixo_freq.lower()}', size=EIXO)
    plt.ylabel('Log potência', size=EIXO)
    plt.title(f'Espaço de frequências dos desvios\n(modelo de {L} sítios, {formatar_N(N)} passos)',
              size=TITULO)
    plt.savefig(saida_loglog)
    plt.close()


def plot_tempo_entre_entradas(L_lista: list[int],
                              medidores: list[MedidorIndicesEntrada],
                              Ns: list[int], saida: str,
                              xlim: tuple[float, float] | None = (-10, 6000),
                              ylim: tuple[float, float] | None = (0, 0.002)) -> None:
    '''
    Plota os histogramas do tempo entre entradas a partir de medidores
    de índices já preenchidos (um por L). `xlim` e `ylim` controlam a
    janela visualizada; passar `None` deixa matplotlib escolher
    automaticamente.

    Quando os medidores estão em modo `tempo_continuo`, o histograma
    usa as diferenças de tempo físico em vez das diferenças de índice
    de passo da cadeia discreta (rótulo do eixo x e título refletem isso).
    '''
    tempo_continuo = bool(medidores) and getattr(medidores[0], 'tempo_continuo', False)

    listas = []
    for med in medidores:
        if tempo_continuo:
            tempos = np.array(med.tempos)
            if len(tempos) > 1:
                listas.append(np.diff(tempos))
            else:
                listas.append(np.array([]))
        else:
            indices = np.array(med.indices)
            if len(indices) > 1:
                listas.append(np.diff(indices))
            else:
                listas.append(np.array([]))

    cores = CMAP_TEMPOS(np.linspace(1, 0, len(L_lista)))
    for i, (L, x) in enumerate(zip(L_lista, listas)):
        if len(x) == 0:
            continue
        bins = int(15 + 3 * (i + 1)**(3 / 2))
        plt.hist(x, alpha=.8, histtype='step', density=True,
                 bins=bins, color=cores[i], label=f'{L}')

    if len(set(Ns)) == 1:
        sub = f'$L \\in [{min(L_lista)}, {max(L_lista)}]$, {formatar_N(Ns[0])} iterações'
    else:
        sub = f'$L \\in [{min(L_lista)}, {max(L_lista)}]$, iterações variáveis por $L$'
    plt.title(f'Histogramas do tempo entre entradas de energia\n({sub})',
              size=TITULO)
    plt.xlabel('tempo físico' if tempo_continuo else 'passos', size=EIXO)
    plt.ylabel('frequência relativa', size=EIXO)
    if xlim is not None:
        plt.xlim(*xlim)
    if ylim is not None:
        plt.ylim(*ylim)
    plt.legend(title='nº sítios', fontsize=LEGENDA, ncol=2)
    plt.tight_layout()
    plt.savefig(saida, format='svg')
    plt.close()



# ----------------------------------------------------------------------
# Wrappers
# ----------------------------------------------------------------------

def fft_E(L: int, N: int, saida_normal: str, saida_loglog: str,
          semente: int = SEMENTE_PADRAO,
          inicio: float = 0,
          tempo_continuo: bool = False) -> None:
    '''
    Espectro de potência dos desvios da energia total em relação à
    sua média, ao longo do tempo. Gera duas figuras: uma em escala
    linear e outra em log-log.

    Argumentos:
        `L` (int): número de sítios da rede.
        `N` (int): número de passos da simulação.
        `saida_normal` (str): caminho do arquivo de saída em escala linear.
        `saida_loglog` (str): caminho do arquivo de saída em escala log-log.
        `semente` (int): semente do gerador aleatório.
        `inicio` (float): estado inicial; aceita apenas 0 (todos vazios),
            0.5 (metade aleatória) ou 1 (todos cheios).
        `tempo_continuo` (bool): se True, computa a FFT em tempo
            físico. Se False, computa a FFT no índice
            de passos da cadeia discreta.
    '''
    print(f'  Rodando simulação (L={L}, N={N:.0e})...')
    med = MedidorEnergia(tempo_continuo=tempo_continuo)
    modelo = Modelo1D(L=L, inicio=inicio, medidores=[med], semente=semente)
    modelo.rodar(N)
    print('  Iniciada confecção da figura...')
    plot_fft_E(med, L, saida_normal, saida_loglog)
    print('  Finalizada confecção da figura.')

def tempo_entre_entradas(L_lista: list[int], iteracoes: int | list[int],
                         saida: str,
                         semente: int = SEMENTE_PADRAO,
                         inicio: float = 0.5,
                         xlim: tuple[float, float] | None = (-10, 6000),
                         ylim: tuple[float, float] | None = (0, 0.002),
                         tempo_continuo: bool = False) -> None:
    '''
    Histogramas (um por L) da distribuição do tempo entre duas entradas
    consecutivas (eventos Glauber pela esquerda). Dependendo de
    `tempo_continuo`, o "tempo" é o tempo físico ou o índice de passos
    da cadeia discreta (ver abaixo). Permite ver como a escala cresce com L.

    Argumentos:
        `L_lista` (list[int]): lista de tamanhos de rede a simular.
        `iteracoes` (int | list[int]): int para usar mesmo N em todo L,
            ou lista do mesmo tamanho de `L_lista` (um N por L).
        `saida` (str): caminho do arquivo .svg de saída.
        `semente` (int): semente do gerador aleatório.
        `inicio` (float): estado inicial; aceita apenas 0 (todos vazios),
            0.5 (metade aleatória) ou 1 (todos cheios).
        `xlim` (tuple[float, float] | None): limites do eixo horizontal;
            passar `None` deixa matplotlib escolher automaticamente.
        `ylim` (tuple[float, float] | None): limites do eixo vertical;
            análogo a `xlim`.
        `tempo_continuo` (bool): se True, o histograma é dos tempos
            físicos entre entradas; se False, é dos índices
            de passos da cadeia discreta. A escala horizontal muda por
            fator ~ 1/(L+1).
    '''
    Ns = _normalizar_iteracoes(iteracoes, L_lista)

    medidores = []
    for L, N in zip(L_lista, Ns):
        print(f'  Rodando simulação (L={L}, N={N:.0e})...')
        med = MedidorIndicesEntrada(tempo_continuo=tempo_continuo)
        modelo = Modelo1D(L=L, inicio=inicio, medidores=[med], semente=semente)
        modelo.rodar(N)
        medidores.append(med)

    print('  Iniciada confecção da figura...')
    plot_tempo_entre_entradas(L_lista, medidores, Ns, saida,
                              xlim=xlim, ylim=ylim)
    print('  Finalizada confecção da figura.')
