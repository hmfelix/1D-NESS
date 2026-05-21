'''
Reproduz a análise pré-configurada, feita no âmbito do Projeto de Pesquisa,
seguindo os parâmetros do script _parametros.py.

Na pasta raiz, executar:

    python default.py

Os parâmetros estão em _parametros.py. As figuras são salvas em outputs/.

Esta versão reutiliza simulações entre figuras: quando várias figuras
diferem apenas pelo modo de medir, uma única simulação é rodada com
múltiplos medidores acoplados, e cada plot lê seu medidor correspondente.
Isso reduz o número total de simulações.

O reuso vai além de figuras dentro do mesmo bloco: as varreduras de
fluxo e temporal também aproveitam as simulações dos blocos canônicos
(PEQUENO, MEDIO, GRANDE, GIGA) sempre que o L da varredura coincide
com o L de um bloco. Os L's das varreduras que não coincidem são
rodados de forma avulsa.
'''

import os
import time
from datetime import datetime

from src.simulacao.modelo import Modelo1D, SEMENTE_PADRAO
from src.simulacao.medidores import (
    MedidorEnergia,
    MedidorEstadoCompleto,
    MedidorMediaSitios,
    MedidorHistogramaE,
    MedidorPQ,
    MedidorEntradaSaida,
    MedidorFluxo,
    MedidorIndicesEntrada,
)
from src.analise import convergencia, flutuacoes, fluxo, temporal
import _parametros


SAIDA_PADRAO = 'outputs'

TEMPO_CONTINUO = True


# Cache compartilhado entre blocos: para cada L canônico, guarda os
# medidores de varredura já preenchidos. Cada medidor foi criado com
# `N_max` igual ao N que a varredura pediria para aquele L, então o
# medidor congela no momento certo mesmo se a simulação do bloco rodar
# muito além disso
CacheVarreduras = dict[int, dict[str, object]]


def _cabecalho(titulo: str) -> None:
    '''
    Imprime no terminal um cabeçalho destacado por barras de '='
    para marcar o início de uma seção da análise.
    '''
    barra = '=' * 70
    print(f'\n{barra}\n  {titulo}\n{barra}')


def _passo(rotulo: str, n: int, total: int, descricao: str = '') -> None:
    '''
    Imprime no terminal o progresso da figura atual dentro de um bloco,
    no formato `[n/total] rotulo (descricao)`.
    '''
    sufixo = f' ({descricao})' if descricao else ''
    print(f'\n  [{n}/{total}] {rotulo}{sufixo}')


def _formatar_hora(t: float) -> str:
    '''
    Formata como `YYYY-MM-DD HH:MM:SS`.
    '''
    return datetime.fromtimestamp(t).strftime('%Y-%m-%d %H:%M:%S')


def _formatar_duracao(segundos: float) -> str:
    '''
    Formata uma duração em segundos como `HHh MMm SSs`, com cada
    componente omitido se for zero (sempre mostra pelo menos os
    segundos).
    '''
    h = int(segundos // 3600)
    m = int((segundos % 3600) // 60)
    s = segundos - 3600 * h - 60 * m
    partes = []
    if h:
        partes.append(f'{h}h')
    if m or h:
        partes.append(f'{m}m')
    partes.append(f'{s:.1f}s')
    return ' '.join(partes)


def abrir_analise(descricao: str) -> float:
    '''
    Imprime um cabeçalho destacado anunciando o início de uma análise
    e devolve o instante de início (em segundos) para uso posterior
    em `fechar_analise`
    '''
    inicio = time.time()
    barra = '=' * 70
    print()
    print(barra)
    print(f'  Iniciada análise na configuração [{descricao}] em {_formatar_hora(inicio)}')
    print(barra)
    return inicio


def fechar_analise(inicio: float, saida: str) -> None:
    '''
    Imprime um rodapé destacado anunciando o término da análise,
    incluindo data/hora final, duração total e instrução para localizar
    os resultados.
    '''
    fim = time.time()
    barra = '=' * 70
    print()
    print(barra)
    print(f'  Finalizados todos os gráficos em {_formatar_hora(fim)}.')
    print(f'  Duração total: {_formatar_duracao(fim - inicio)}.')
    print(f'  Resultados disponíveis na pasta {saida}/.')
    print(barra)


# Mapeamento varredura -> (módulo de parâmetros, chave em _parametros, chave do medidor).
# Usado por `_N_max_por_medidor` para descobrir o N que cada varredura
# pediria para um dado L.
_VARREDURAS = [
    (_parametros.FLUXO, 'p_q', 'pq'),
    (_parametros.FLUXO, 'percentual_trocas_exteriores', 'entrada_saida'),
    (_parametros.FLUXO, 'total_vs_L', 'fluxo'),
    (_parametros.TEMPORAL, 'tempo_entre_entradas', 'indices_entrada'),
]


def _N_max_por_medidor(L: int) -> dict[str, int]:
    '''
    Para um L canônico, descobre quantos passos cada varredura pediria
    para esse L, devolvendo um dict {chave_medidor: N_max}. Se a
    varredura não inclui esse L na sua L_lista, a chave fica ausente
    do dict (medidor não é usado naquele bloco).
    '''
    resultado: dict[str, int] = {}
    for modulo_param, chave_var, chave_med in _VARREDURAS:
        cfg = modulo_param[chave_var]
        L_lista = cfg['L_lista']
        if L not in L_lista:
            continue
        iteracoes = cfg['iteracoes']
        if isinstance(iteracoes, int):
            N = iteracoes
        else:
            N = iteracoes[L_lista.index(L)]
        resultado[chave_med] = N
    return resultado


def _criar_medidores_varredura(L: int) -> dict[str, object]:
    '''
    Cria os medidores de varredura para um L canônico, com `N_max`
    igual ao N que cada varredura pediria. Quando a varredura não
    inclui o L (e portanto não pediria nada), o medidor não é criado
    e a chave correspondente fica ausente do dict retornado.

    Apenas o `MedidorIndicesEntrada` recebe `tempo_continuo=TEMPO_CONTINUO`;
    os demais (pq, entrada_saida, fluxo) são contadores invariantes
    (a fração ou o saldo total não depende do eixo temporal escolhido).
    '''
    Ns = _N_max_por_medidor(L)
    medidores: dict[str, object] = {}
    if 'pq' in Ns:
        medidores['pq'] = MedidorPQ(N_max=Ns['pq'])
    if 'entrada_saida' in Ns:
        medidores['entrada_saida'] = MedidorEntradaSaida(N_max=Ns['entrada_saida'])
    if 'fluxo' in Ns:
        medidores['fluxo'] = MedidorFluxo(N_max=Ns['fluxo'])
    if 'indices_entrada' in Ns:
        medidores['indices_entrada'] = MedidorIndicesEntrada(
            N_max=Ns['indices_entrada'], tempo_continuo=TEMPO_CONTINUO,
        )
    return medidores


# ----------------------------------------------------------------------
# BLOCO PEQUENO (por padrão: L=10, N=10**7) - alimenta 9 figuras
# ----------------------------------------------------------------------
def rodar_bloco_pequeno(saida: str, semente: int,
                        cache: CacheVarreduras) -> None:
    '''
    Roda uma única simulação pequena (L=L_PEQUENO, N=10**7) com os
    medidores de figuras + medidores de varredura acoplados, gerando
    as figuras dos parâmetros CONVERGENCIA e FLUTUACOES que dependem
    desse tamanho. Os medidores de varredura são exportados via
    `cache` para reuso posterior pelas varreduras de fluxo e temporal.
    '''
    L = _parametros.L_PEQUENO
    N = 10**7
    p_conv = _parametros.CONVERGENCIA
    p_flut = _parametros.FLUTUACOES

    _cabecalho(f'BLOCO PEQUENO  (L={L}, N={N:.0e})  -> alimenta 10 figuras')

    print(f'\n  Rodando simulação compartilhada (L={L}, N={N:.0e})...')
    m_E = MedidorEnergia(tempo_continuo=TEMPO_CONTINUO)
    m_estado = MedidorEstadoCompleto(tempo_continuo=TEMPO_CONTINUO)
    m_sitios = MedidorMediaSitios(L, tempo_continuo=TEMPO_CONTINUO)
    m_hist_E = MedidorHistogramaE(L, tempo_continuo=TEMPO_CONTINUO)
    m_var = _criar_medidores_varredura(L)
    modelo = Modelo1D(L=L, inicio=0,
                      medidores=[m_E, m_estado, m_sitios, m_hist_E,
                                 *m_var.values()],
                      semente=semente)
    modelo.rodar(N)
    cache[L] = {**m_var, 'Ns': _N_max_por_medidor(L)}
    print('  Simulação concluída. Confeccionando gráficos:')

    # convergencia_E (curto)
    _passo('convergencia_E', 1, 6, f'corte={p_conv['E_pequeno_corte_curto']['corte']}')
    print('  Iniciada confecção da figura...')
    convergencia.plot_convergencia_E(
        m_E, L,
        os.path.join(saida, p_conv['E_pequeno_corte_curto']['arquivo']),
        corte=p_conv['E_pequeno_corte_curto']['corte'],
    )
    print('  Finalizada confecção da figura.')

    # convergencia_E (medio)
    _passo('convergencia_E', 2, 6, f'corte={p_conv['E_pequeno_corte_medio']['corte']}')
    print('  Iniciada confecção da figura...')
    convergencia.plot_convergencia_E(
        m_E, L,
        os.path.join(saida, p_conv['E_pequeno_corte_medio']['arquivo']),
        corte=p_conv['E_pequeno_corte_medio']['corte'],
    )
    print('  Finalizada confecção da figura.')

    # convergencia_sigma
    _passo('convergencia_sigma', 3, 6, f'blocos={p_conv['sigma_pequeno']['blocos']}')
    print('  Iniciada confecção da figura...')
    convergencia.plot_convergencia_sigma(
        m_estado, L,
        os.path.join(saida, p_conv['sigma_pequeno']['arquivo']),
        blocos=p_conv['sigma_pequeno']['blocos'],
    )
    print('  Finalizada confecção da figura.')

    # errorplot
    _passo('errorplot_sitios', 4, 6)
    print('  Iniciada confecção da figura...')
    flutuacoes.plot_errorplot_sitios(
        m_sitios, L, N,
        os.path.join(saida, p_flut['errorplot_pequeno']['arquivo']),
    )
    print('  Finalizada confecção da figura.')

    # histograma_sitios
    _passo('histograma_sitios', 5, 6)
    print('  Iniciada confecção da figura...')
    flutuacoes.plot_histograma_sitios(
        m_sitios, L, N,
        os.path.join(saida, p_flut['histograma_sitios_pequeno']['arquivo']),
    )
    print('  Finalizada confecção da figura.')

    # histograma_E
    _passo('histograma_E', 6, 6)
    print('  Iniciada confecção da figura...')
    flutuacoes.plot_histograma_E(
        m_hist_E, L, N,
        os.path.join(saida, p_flut['histograma_E_pequeno']['arquivo']),
        semente=semente,
    )
    print('  Finalizada confecção da figura.')

    print('\n  Gráficos do bloco concluídos.')


# ----------------------------------------------------------------------
# BLOCO MEDIO (por padrão: L=50, N=10**8) - alimenta 7 figuras
# ----------------------------------------------------------------------
def rodar_bloco_medio(saida: str, semente: int,
                      cache: CacheVarreduras) -> None:
    '''
    Roda uma única simulação média (L=L_MEDIO, N=10**8) com medidores
    de figuras + medidores de varredura acoplados, gerando as figuras
    correspondentes (errorplot, histograma de sítios e FFT da energia).
    Os medidores de varredura são exportados via `cache`.
    '''
    L = _parametros.L_MEDIO
    N = 10**8
    p_flut = _parametros.FLUTUACOES
    p_temp = _parametros.TEMPORAL

    _cabecalho(f'BLOCO MEDIO  (L={L}, N={N:.0e})  -> alimenta 8 figuras')

    print(f'\n  Rodando simulação compartilhada (L={L}, N={N:.0e})...')
    m_E = MedidorEnergia(tempo_continuo=TEMPO_CONTINUO)
    m_sitios = MedidorMediaSitios(L, tempo_continuo=TEMPO_CONTINUO)
    m_var = _criar_medidores_varredura(L)
    modelo = Modelo1D(L=L, inicio=0,
                      medidores=[m_E, m_sitios, *m_var.values()],
                      semente=semente)
    modelo.rodar(N)
    cache[L] = {**m_var, 'Ns': _N_max_por_medidor(L)}
    print('  Simulação concluída. Confeccionando gráficos:')

    # errorplot
    _passo('errorplot_sitios', 1, 3)
    print('  Iniciada confecção da figura...')
    flutuacoes.plot_errorplot_sitios(
        m_sitios, L, N,
        os.path.join(saida, p_flut['errorplot_grande']['arquivo']),
    )
    print('  Finalizada confecção da figura.')

    # histograma_sitios
    _passo('histograma_sitios', 2, 3)
    print('  Iniciada confecção da figura...')
    flutuacoes.plot_histograma_sitios(
        m_sitios, L, N,
        os.path.join(saida, p_flut['histograma_sitios_grande']['arquivo']),
    )
    print('  Finalizada confecção da figura.')

    # fft_E
    _passo('fft_E', 3, 3)
    print('  Iniciada confecção da figura...')
    temporal.plot_fft_E(
        m_E, L,
        os.path.join(saida, p_temp['fft_E']['arquivo_normal']),
        os.path.join(saida, p_temp['fft_E']['arquivo_loglog']),
    )
    print('  Finalizada confecção da figura.')

    print('\n  Gráficos do bloco concluídos.')


# ----------------------------------------------------------------------
# BLOCO GRANDE (por padrão: L=100) - alimenta 4 figuras
# ----------------------------------------------------------------------
def rodar_bloco_grande(saida: str, semente: int,
                       cache: CacheVarreduras) -> None:
    '''
    Bloco L=L_GRANDE. Roda uma simulação longa (N=10**8) que alimenta
    as figuras de convergência da energia, histograma de E e os
    medidores de varredura, e uma simulação curta separada (N=10**6)
    com MedidorEstadoCompleto para a figura de convergência de sigma
    (caro em memória se N for alto).
    '''
    L = _parametros.L_GRANDE
    N_longo = 10**8
    N_curto = 10**6  # usado só para sigma_grande (estado completo e pesado)
    p_conv = _parametros.CONVERGENCIA
    p_flut = _parametros.FLUTUACOES

    _cabecalho(f'BLOCO GRANDE  (L={L}, N={N_longo:.0e})  -> alimenta 5 figuras')

    # simulação longa: alimenta convergencia_E_grande, histograma_E_medio
    # e os medidores de varredura
    print(f'\n  Rodando simulacao longa (L={L}, N={N_longo:.0e})...')
    m_E = MedidorEnergia(tempo_continuo=TEMPO_CONTINUO)
    m_hist_E = MedidorHistogramaE(L, tempo_continuo=TEMPO_CONTINUO)
    m_var = _criar_medidores_varredura(L)
    modelo = Modelo1D(L=L, inicio=0,
                      medidores=[m_E, m_hist_E, *m_var.values()],
                      semente=semente)
    modelo.rodar(N_longo)
    cache[L] = {**m_var, 'Ns': _N_max_por_medidor(L)}
    print('  Simulação concluída. Confeccionando gráficos:')

    # convergencia_E grande
    _passo('convergencia_E', 1, 3, f'corte={p_conv['E_grande']['corte']}')
    print('  Iniciada confecção da figura...')
    convergencia.plot_convergencia_E(
        m_E, L,
        os.path.join(saida, p_conv['E_grande']['arquivo']),
        corte=p_conv['E_grande']['corte'],
    )
    print('  Finalizada confecção da figura.')

    # histograma_E medio
    _passo('histograma_E', 2, 3)
    print('  Iniciada confecção da figura...')
    flutuacoes.plot_histograma_E(
        m_hist_E, L, N_longo,
        os.path.join(saida, p_flut['histograma_E_medio']['arquivo']),
        semente=semente,
    )
    print('  Finalizada confecção da figura.')

    # liberar memória antes da segunda simulação
    del m_E, m_hist_E, modelo

    # simulação curta: alimenta sigma_grande (MedidorEstadoCompleto é pesado)
    print(f'\n  Rodando simulação curta para sigma_grande (L={L}, N={N_curto:.0e})...')
    m_estado = MedidorEstadoCompleto(tempo_continuo=TEMPO_CONTINUO)
    modelo = Modelo1D(L=L, inicio=0,
                      medidores=[m_estado],
                      semente=semente)
    modelo.rodar(N_curto)
    print('  Simulação concluída. Confeccionando gráficos:')

    _passo('convergencia_sigma', 3, 3, f'blocos={p_conv['sigma_grande']['blocos']}')
    print('  Iniciada confecção da figura...')
    convergencia.plot_convergencia_sigma(
        m_estado, L,
        os.path.join(saida, p_conv['sigma_grande']['arquivo']),
        blocos=p_conv['sigma_grande']['blocos'],
    )
    print('  Finalizada confecção da figura.')

    print('\n  Gráficos do bloco concluídos.')


# ----------------------------------------------------------------------
# BLOCO GIGA (por padrão: L=200) - alimenta 2 figuras
# ----------------------------------------------------------------------
def rodar_bloco_giga(saida: str, semente: int,
                     cache: CacheVarreduras) -> None:
    '''
    Bloco gigante (L=L_GIGA, N=10**9). Roda uma única simulação para a
    figura de histograma de E grande, com os medidores de varredura
    acoplados para reuso posterior por `p_q`.
    '''
    L = _parametros.L_GIGA
    N = 10**9
    p_flut = _parametros.FLUTUACOES

    _cabecalho(f'BLOCO GIGA  (L={L}, N={N:.0e})  -> alimenta 3 figuras')

    print(f'\n  Rodando simulação (L={L}, N={N:.0e})...')
    m_hist_E = MedidorHistogramaE(L, tempo_continuo=TEMPO_CONTINUO)
    m_var = _criar_medidores_varredura(L)
    modelo = Modelo1D(L=L, inicio=0,
                      medidores=[m_hist_E, *m_var.values()],
                      semente=semente)
    modelo.rodar(N)
    cache[L] = {**m_var, 'Ns': _N_max_por_medidor(L)}
    print('  Simulação concluída. Confeccionando gráficos:')

    _passo('histograma_E', 1, 1)
    print('  Iniciada confecção da figura...')
    flutuacoes.plot_histograma_E(
        m_hist_E, L, N,
        os.path.join(saida, p_flut['histograma_E_grande']['arquivo']),
        semente=semente,
    )
    print('  Finalizada confecção da figura.')

    print('\n  Gráficos do bloco concluídos.')


# ----------------------------------------------------------------------
# Bloco FLUXO (varredura, com reuso a partir do cache dos blocos canônicos)
# ----------------------------------------------------------------------
def _coletar_ou_rodar(L_lista: list[int], Ns: list[int],
                      chave_medidor: str, criar_medidor,
                      semente: int, inicio: float = 0.5) -> tuple[list, list[int]]:
    '''
    Para cada L da varredura, devolve (medidor, N_efetivo). Se o L
    estiver no cache de varreduras e tiver o medidor desejado já
    preenchido (com `N_max` igual ao N pedido pela varredura),
    reutiliza-o. Caso contrário, roda uma simulação avulsa com
    `criar_medidor(N_max=N)` e N pedido pela varredura.

    `chave_medidor` é a chave no dicionário de cache ('pq',
    'entrada_saida', 'fluxo' ou 'indices_entrada').
    '''
    cache: CacheVarreduras = _coletar_ou_rodar.cache
    medidores = []
    Ns_efetivos = []
    for L, N in zip(L_lista, Ns):
        cache_L = cache.get(L)
        if cache_L and chave_medidor in cache_L:
            medidores.append(cache_L[chave_medidor])
            Ns_efetivos.append(cache_L['Ns'][chave_medidor])
        else:
            med = criar_medidor(N_max=N)
            modelo = Modelo1D(L=L, inicio=inicio, medidores=[med],
                              semente=semente)
            modelo.rodar(N)
            medidores.append(med)
            Ns_efetivos.append(N)
    return medidores, Ns_efetivos


def rodar_fluxo(saida: str, semente: int, cache: CacheVarreduras) -> None:
    '''
    Gera as 4 figuras de fluxo (p_q, percentual de trocas exteriores,
    fluxo total vs. L em escala linear e em escala log-log). Cada
    figura é uma varredura sobre vários L; aproveita-se reuso a partir
    do cache canônico (PEQUENO, MEDIO, GRANDE, GIGA) e reuso
    entre as próprias varreduras: para os L em
    `_L_VARREDURA` que também estão em `_L_PQ`, uma única simulação
    avulsa alimenta `MedidorEntradaSaida`, `MedidorFluxo` e
    `MedidorPQ` em paralelo. Os L exclusivos de `p_q` (acima de
    L_MEDIO, exceto canônicos) rodam simulações dedicadas em seguida.
    Depois de todas as simulações estarem no cache, faz o plot.
    '''
    p = _parametros.FLUXO
    p_temp = _parametros.TEMPORAL

    _cabecalho('FLUXO')

    L_var = p['percentual_trocas_exteriores']['L_lista']
    L_pq = p['p_q']['L_lista']
    L_tee = p_temp['tempo_entre_entradas']['L_lista']
    Ns_var = fluxo._normalizar_iteracoes(
        p['percentual_trocas_exteriores']['iteracoes'], L_var,
    )
    Ns_fluxo = fluxo._normalizar_iteracoes(p['total_vs_L']['iteracoes'], L_var)
    Ns_pq = fluxo._normalizar_iteracoes(p['p_q']['iteracoes'], L_pq)
    Ns_tee = temporal._normalizar_iteracoes(
        p_temp['tempo_entre_entradas']['iteracoes'], L_tee,
    )
    inicio_pq = p['p_q']['inicio']

    # ----- Fase 1: pré-rodada agregada sobre _L_VARREDURA
    # Para cada L em _L_VARREDURA não canônico, uma única simulação
    # alimenta os medidores que aquela varredura de fluxo precisa,
    # mais o MedidorPQ em carona (se L também estiver em _L_PQ),
    # mais o MedidorIndicesEntrada (se L também estiver em L_tee).
    # Premissa: todas as varreduras usam inicio=0.5.
    L_avulsos_var = [L for L in L_var if L not in cache]
    print(f'\n  Fase 1: pré-rodada agregada sobre L em '
          f'range({L_var[0]},{L_var[-1]+1}) ({len(L_avulsos_var)} L\'s avulsos).')
    for k, L in enumerate(L_avulsos_var, 1):
        idx_var = L_var.index(L)
        N_es = Ns_var[idx_var]
        N_fl = Ns_fluxo[idx_var]
        med_es = MedidorEntradaSaida(N_max=N_es)
        med_fl = MedidorFluxo(N_max=N_fl)
        medidores_acoplados = [med_es, med_fl]
        Ns_acoplados = {'entrada_saida': N_es, 'fluxo': N_fl}
        cache_entry: dict[str, object] = {
            'entrada_saida': med_es, 'fluxo': med_fl,
        }
        if L in L_pq:
            N_pq_L = Ns_pq[L_pq.index(L)]
            med_pq = MedidorPQ(N_max=N_pq_L)
            medidores_acoplados.append(med_pq)
            Ns_acoplados['pq'] = N_pq_L
            cache_entry['pq'] = med_pq
        if L in L_tee:
            N_tee_L = Ns_tee[L_tee.index(L)]
            med_ie = MedidorIndicesEntrada(
                N_max=N_tee_L, tempo_continuo=TEMPO_CONTINUO,
            )
            medidores_acoplados.append(med_ie)
            Ns_acoplados['indices_entrada'] = N_tee_L
            cache_entry['indices_entrada'] = med_ie
        N_run = max(Ns_acoplados.values())
        print(f'  Rodando simulação (L={L}, N={N_run:.0e})...')
        modelo = Modelo1D(L=L, inicio=inicio_pq,
                          medidores=medidores_acoplados, semente=semente)
        modelo.rodar(N_run)
        cache_entry['Ns'] = Ns_acoplados
        cache[L] = cache_entry

    # ----- Fase 2: rodada exclusiva de p_q para L > L_MEDIO não canônicos.
    # Acopla MedidorIndicesEntrada em carona se o L também está em L_tee.
    L_avulsos_pq = [L for L in L_pq
                    if not (L in cache and 'pq' in cache[L])]
    print(f'\n  Fase 2: rodada exclusiva de p_q sobre {len(L_avulsos_pq)} '
          f'L\'s ainda não cobertos.')
    for L in L_avulsos_pq:
        N_pq_L = Ns_pq[L_pq.index(L)]
        med_pq = MedidorPQ(N_max=N_pq_L)
        medidores_acoplados = [med_pq]
        Ns_acoplados = {'pq': N_pq_L}
        cache_entry = cache.setdefault(L, {'Ns': {}})
        if L in L_tee and 'indices_entrada' not in cache_entry:
            N_tee_L = Ns_tee[L_tee.index(L)]
            med_ie = MedidorIndicesEntrada(
                N_max=N_tee_L, tempo_continuo=TEMPO_CONTINUO,
            )
            medidores_acoplados.append(med_ie)
            Ns_acoplados['indices_entrada'] = N_tee_L
            cache_entry['indices_entrada'] = med_ie
        N_run = max(Ns_acoplados.values())
        print(f'  Rodando simulação (L={L}, N={N_run:.0e})...')
        modelo = Modelo1D(L=L, inicio=inicio_pq,
                          medidores=medidores_acoplados, semente=semente)
        modelo.rodar(N_run)
        cache_entry['pq'] = med_pq
        cache_entry['Ns']['pq'] = N_pq_L
        if 'indices_entrada' in Ns_acoplados:
            cache_entry['Ns']['indices_entrada'] = Ns_acoplados['indices_entrada']

    # ----- Fase 3: plotagem (puramente leitura do cache)
    print('\n  Fase 3: confecção das figuras a partir do cache.')

    # p_q
    _passo('p_q', 1, 4, f'{len(L_pq)} pontos')
    medidores_pq = [cache[L]['pq'] for L in L_pq]
    print('  Iniciada confecção da figura...')
    fluxo.plot_p_q(L_pq, medidores_pq,
                   os.path.join(saida, p['p_q']['arquivo']))
    print('  Finalizada confecção da figura.')

    # percentual_trocas_exteriores
    _passo('percentual_trocas_exteriores', 2, 4,
           f'L_lista=range({L_var[0]},{L_var[-1]+1})')
    medidores_es = [cache[L]['entrada_saida'] for L in L_var]
    Ns_es_efetivos = [cache[L]['Ns']['entrada_saida'] for L in L_var]
    print('  Iniciada confecção da figura...')
    fluxo.plot_percentual_trocas_exteriores(
        L_var, medidores_es, Ns_es_efetivos,
        os.path.join(saida, p['percentual_trocas_exteriores']['arquivo']),
    )
    print('  Finalizada confecção da figura.')

    # total_vs_L (linear)
    _passo('total_vs_L', 3, 4,
           f'L_lista=range({L_var[0]},{L_var[-1]+1})')
    medidores_fl = [cache[L]['fluxo'] for L in L_var]
    Ns_fl_efetivos = [cache[L]['Ns']['fluxo'] for L in L_var]
    print('  Iniciada confecção da figura...')
    fluxo.plot_total_vs_L(
        L_var, medidores_fl, Ns_fl_efetivos,
        os.path.join(saida, p['total_vs_L']['arquivo']),
    )
    print('  Finalizada confecção da figura.')

    # total_vs_L_loglog (reusa os mesmos medidores da linear)
    _passo('total_vs_L_loglog', 4, 4,
           f'L_lista=range({L_var[0]},{L_var[-1]+1}) (reuso)')
    print('  Iniciada confecção da figura...')
    fluxo.plot_total_vs_L_loglog(
        L_var, medidores_fl, Ns_fl_efetivos,
        os.path.join(saida, p['total_vs_L_loglog']['arquivo']),
    )
    print('  Finalizada confecção da figura.')


# ----------------------------------------------------------------------
# Bloco TEMPORAL (varredura, com reuso a partir do cache dos blocos canônicos)
# ----------------------------------------------------------------------
def rodar_temporal_varredura(saida: str, semente: int,
                             cache: CacheVarreduras) -> None:
    '''
    Gera a figura de tempos entre entradas, que é uma varredura sobre
    vários L, reusando do cache os L's que coincidem com blocos
    canônicos. A figura de FFT já foi gerada em `rodar_bloco_medio`.
    '''
    p = _parametros.TEMPORAL
    _coletar_ou_rodar.cache = cache  # injeta o cache no helper

    _cabecalho('TEMPORAL (varredura)')

    L_lista = p['tempo_entre_entradas']['L_lista']
    Ns = temporal._normalizar_iteracoes(
        p['tempo_entre_entradas']['iteracoes'], L_lista,
    )
    _passo('tempo_entre_entradas', 1, 1, f'L_lista={L_lista}')

    def _factory_indices(N_max):
        return MedidorIndicesEntrada(N_max=N_max, tempo_continuo=TEMPO_CONTINUO)
    medidores, Ns_efetivos = _coletar_ou_rodar(
        L_lista, Ns, 'indices_entrada', _factory_indices, semente,
    )
    print('  Iniciada confecção da figura...')

    xlim = (0, 100) if TEMPO_CONTINUO else (-10, 6000)
    ylim = (0, 0.10) if TEMPO_CONTINUO else (0, 0.002)
    temporal.plot_tempo_entre_entradas(
        L_lista, medidores, Ns_efetivos,
        os.path.join(saida, p['tempo_entre_entradas']['arquivo']),
        xlim=xlim, ylim=ylim,
    )
    print('  Finalizada confecção da figura.')


def main() -> None:
    '''
    Ponto de entrada da análise pré-configurada. Cria a pasta de saída
    e chama em sequência os blocos PEQUENO, MEDIO, GRANDE, GIGA, FLUXO
    e TEMPORAL, totalizando todas as figuras do estudo. Os blocos
    canônicos populam um cache compartilhado de medidores de varredura,
    que `rodar_fluxo` e `rodar_temporal_varredura` consomem para evitar
    rerrodar as simulações nos L's já cobertos.
    '''
    saida = SAIDA_PADRAO
    semente = SEMENTE_PADRAO
    os.makedirs(saida, exist_ok=True)

    inicio = abrir_analise('default')

    cache: CacheVarreduras = {}

    rodar_bloco_pequeno(saida, semente, cache)
    rodar_bloco_medio(saida, semente, cache)
    rodar_bloco_grande(saida, semente, cache)
    rodar_bloco_giga(saida, semente, cache)
    rodar_fluxo(saida, semente, cache)
    rodar_temporal_varredura(saida, semente, cache)

    fechar_analise(inicio, saida)


if __name__ == '__main__':
    main()
