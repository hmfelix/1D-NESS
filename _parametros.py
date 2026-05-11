'''
Parâmetros pré-configurados para reproduzir o estudo empreendido
no Projeto de Pesquisa.

O estudo foi feito em quatro frentes:
- convergência de micro e macro estados
- flutuações de micro e macro estados
- fluxos de calor
- tempos entre eventos

No código abaixo, cada categoria expõe um dicionário com os
parâmetros usados em investigações específicas, variando
tamanhos de modelo, número de passos, observável medida etc.

Cada investigação gera uma figura exportada para a pasta outputs.
'''


# ----------------------------------------------------------------------
# TAMANHOS DOS BLOCOS
# ----------------------------------------------------------------------
# Quatro tamanhos canônicos. Os blocos de simulação em default.py
# rodam apenas com esses L's, e as varreduras de fluxo/temporal
# reusam essas simulações sempre que o L coincide.
L_PEQUENO = 10
L_MEDIO = 50
L_GRANDE = 100
L_GIGA = 200


# ----------------------------------------------------------------------
# CONVERGÊNCIA
# ----------------------------------------------------------------------
CONVERGENCIA = {
    'E_pequeno_corte_curto': {
        'L': L_PEQUENO, 'N': 10**7, 'corte': 10**3,
        'arquivo': 'convergencia_E_pequeno_corte_1000.svg',
    },
    'E_pequeno_corte_medio': {
        'L': L_PEQUENO, 'N': 10**7, 'corte': 10**4,
        'arquivo': 'convergencia_E_pequeno_corte_10000.svg',
    },
    'E_grande': {
        'L': L_GRANDE, 'N': 10**7, 'corte': 10**7 // 2,
        'arquivo': 'convergencia_E_grande.svg',
    },
    'sigma_pequeno': {
        'L': L_PEQUENO, 'N': 10**7, 'blocos': 2 * 10**4,
        'arquivo': 'convergencia_sigma_pequeno.svg',
    },
    'sigma_grande': {
        'L': L_GRANDE, 'N': 10**6, 'blocos': 10**6 // 10,
        'arquivo': 'convergencia_sigma_grande.svg',
    },
}


# ----------------------------------------------------------------------
# FLUTUAÇÕES
# ----------------------------------------------------------------------
FLUTUACOES = {
    'errorplot_pequeno': {
        'L': L_PEQUENO, 'N': 10**7,
        'arquivo': 'flutuacoes_errorplot_pequeno.svg',
    },
    'errorplot_grande': {
        'L': L_MEDIO, 'N': 10**7,
        'arquivo': 'flutuacoes_errorplot_grande.svg',
    },
    'histograma_sitios_pequeno': {
        'L': L_PEQUENO, 'N': 10**7,
        'arquivo': 'flutuacoes_histograma_sitios_pequeno.svg',
    },
    'histograma_sitios_grande': {
        'L': L_MEDIO, 'N': 10**7,
        'arquivo': 'flutuacoes_histograma_sitios_grande.svg',
    },
    'histograma_E_pequeno': {
        'L': L_PEQUENO, 'N': 10**7,
        'arquivo': 'flutuacoes_histograma_E_pequeno.svg',
    },
    'histograma_E_medio': {
        'L': L_GRANDE, 'N': 10**8,
        'arquivo': 'flutuacoes_histograma_E_medio.svg',
    },
    'histograma_E_grande': {
        'L': L_GIGA, 'N': 10**9,
        'arquivo': 'flutuacoes_histograma_E_grande.svg',
    },
}


# ----------------------------------------------------------------------
# FLUXO
# ----------------------------------------------------------------------
# Regra grosseira para N considerando L:
# N = 10**6 para L <= L_PEQUENO
# N = 10**7 para L_PEQUENO < L <= L_MEDIO - 20 (i.e. L < 30 com defaults)
# N = 10**8 para L > L_MEDIO - 20
# L >> L_GRANDE pode resultar em modelos muito lentos
def _iteracoes_por_L(L_lista: list[int]) -> list[int]:
    '''
    Aplica a regra grosseira de iterações por L (descrita acima)
    a uma lista de tamanhos. Retorna lista de Ns do mesmo tamanho.
    '''
    return [10**8 if L > L_MEDIO - 20 else 10**7 if L > L_PEQUENO else 10**6
            for L in L_lista]


# Lista de p_q: varredura densa de L_PEQUENO até L_GRANDE inclusive,
# mais o ponto isolado L_GIGA. Os L canônicos (PEQUENO, MEDIO, GRANDE,
# GIGA) aparecem para reuso direto via cache, e os L em
# {L_PEQUENO+1, ..., L_MEDIO} entram em carona com a varredura
# `_L_VARREDURA` (reuso oportunístico no rodar_fluxo).
_L_PQ = list(range(L_PEQUENO, L_GRANDE + 1)) + [L_GIGA]

# Varredura densa: de 2 até L_MEDIO inclusive.
_L_VARREDURA = list(range(2, L_MEDIO + 1))


FLUXO = {
    'p_q': {
        'L_lista': _L_PQ,
        'iteracoes': _iteracoes_por_L(_L_PQ),
        'inicio': 0.5,
        'arquivo': 'fluxo_p_q.svg',
    },
    'percentual_trocas_exteriores': {
        'L_lista': _L_VARREDURA,
        'iteracoes': _iteracoes_por_L(_L_VARREDURA),
        'arquivo': 'fluxo_percentual_trocas_exteriores.svg',
    },
    'total_vs_L': {
        'L_lista': _L_VARREDURA,
        'iteracoes': 10**7,  # mesmo N para todos
        'arquivo': 'fluxo_total_vs_tamanho.svg',
    },
    'total_vs_L_loglog': {
        'L_lista': _L_VARREDURA,
        'iteracoes': 10**7,  # mesmos dados que total_vs_L (reusa medidores)
        'arquivo': 'fluxo_total_vs_tamanho_loglog.svg',
    },
}


# ----------------------------------------------------------------------
# TEMPORAL
# ----------------------------------------------------------------------
# Varredura espaçada: de 2 até L_MEDIO inclusive, em passos de 3.
_L_TEMPOS = list(range(2, L_MEDIO + 1, 3))

TEMPORAL = {
    'fft_E': {
        'L': L_MEDIO, 'N': 10**8,
        'arquivo_normal': 'temporal_FFT_normal.png',
        'arquivo_loglog': 'temporal_FFT_loglog.png',
    },
    'tempo_entre_entradas': {
        'L_lista': _L_TEMPOS,
        'iteracoes': _iteracoes_por_L(_L_TEMPOS),
        'arquivo': 'temporal_tempo_entre_entradas.svg',
    },
}
