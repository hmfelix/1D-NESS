'''
Estilo visual centralizado para todas as análises.
'''
import matplotlib.pyplot as plt


# tamanhos de fonte
TITULO = 15
EIXO = 14
LEGENDA = 11.5
TICK = 11

# aplica o tamanho dos ticks globalmente
plt.rcParams['xtick.labelsize'] = TICK
plt.rcParams['ytick.labelsize'] = TICK


# cores semânticas
COR_REFERENCIA = 'red'         # linhas de referência (média, valores 0/1, simetria)
COR_MARCADOR = 'purple'        # tempo de relaxação, média e sigma em histogramas
COR_DESVIO = 'lightskyblue'    # barras de histograma e desvio padrão
COR_CONTORNO = 'steelblue'     # contorno das barras de histograma
COR_GAUSSIANA = 'crimson'      # gaussiana sobreposta para comparação
COR_MEMBRANA = 'blue'          # membrana central na animação
COR_MEDIA_SITIO = 'grey'       # linhas horizontais de média por sítio

# colormaps
CMAP_SITIOS = plt.cm.turbo     # cores por sítio nos histogramas
CMAP_TEMPOS = plt.cm.brg       # cores por L nos tempos entre entradas


def formatar_N(N: int) -> str:
    '''
    Formata um número de passos (ou similar) para exibição em títulos
    - N >= 10**6: notação 10^x em mathtext (ex: '$10^{7}$').
                  Coeficientes não-unitários aparecem como 'k\\times10^x'
    - N <  10**6: número inteiro com ponto de milhar (ex: '10.000')
    '''
    if N >= 10**6:
        # tenta detectar potência de 10 exata
        import math
        log = math.log10(N)
        if log == int(log):
            return rf'$10^{{{int(log)}}}$'
        # caso geral: separa coeficiente e expoente
        expoente = int(log)
        coef = N / 10**expoente
        if coef == int(coef):
            coef = int(coef)
        return rf'${coef}\times10^{{{expoente}}}$'
    # menor que 10^6: ponto de milhar
    return f'{N:,}'.replace(',', '.')
