'''
Interface de linha de comando para gerar figuras individuais com
parâmetros customizáveis.

Exemplos de uso (executar a partir da pasta raiz):

    python interface.py convergencia-E --L 50 --N 1e7
    python interface.py convergencia-sigma --L 100 --N 1e6


Para ver subcomandos: python interface.py --help

A flag --tempo_continuo (default False) muda os eixos temporais
de "passos" (índice da cadeia discreta embutida) para "tempo físico".
'''
import os
import argparse

from src.simulacao.modelo import Modelo1D, SEMENTE_PADRAO
from src.simulacao import animacao
from src.analise import convergencia, flutuacoes, fluxo, temporal
from default import abrir_analise, fechar_analise


SAIDA_PADRAO = 'outputs'


def parse_int_sci(s: str) -> int:
    '''
    Aceita formatos '1e7', '10000000' ou '10**7'. Retorna int.
    '''
    s = s.strip().replace('^', '**')
    return int(float(eval(s)))


def parse_lista_L(s: str) -> list[int]:
    '''
    Recebe uma string de inteiros separados por vírgula (ex: '10,30,50')
    e retorna a lista de inteiros correspondentes.
    '''
    return [int(x.strip()) for x in s.split(',') if x.strip()]


def parse_lista_iteracoes(s: str) -> int | list[int]:
    '''
    Aceita um número (mesmo N para todos) ou lista separada por vírgula.
    '''
    if ',' in s:
        return [parse_int_sci(x) for x in s.split(',') if x.strip()]
    return parse_int_sci(s)


def parse_par_floats(s: str) -> tuple[float, float]:
    '''
    Aceita um par de floats separados por vírgula (ex: '0,6000') e
    retorna a tupla (lo, hi). Útil para argumentos --xlim/--ylim.
    '''
    partes = [p.strip() for p in s.split(',')]
    if len(partes) != 2:
        raise ValueError('Esperado par "lo,hi"')
    return (float(partes[0]), float(partes[1]))


# `inicio` define o estado inicial da rede; só vale 0, 0.5 ou 1.
HELP_INICIO = ('Estado inicial: 0 (todos vazios), 0.5 (metade aleatória) '
               'ou 1 (todos cheios). Padrão depende do subcomando.')

HELP_TEMPO_CONTINUO = ('Se ativada, expressa o eixo temporal em tempo '
                       'físico contínuo t (acumulando dt ~ Exp(L+1) a '
                       'cada passo) em vez do índice de passos. Default '
                       'False (eixo em passos).')


def main() -> None:
    '''
    Ponto de entrada da CLI. Define os subcomandos com argparse, parseia
    os argumentos da linha de comando e despacha para a função de
    análise correspondente.
    '''
    parser = argparse.ArgumentParser(description='Gera figuras individuais com parâmetros customizáveis.')
    parser.add_argument('--semente', type=int, default=SEMENTE_PADRAO,
                        help=f'Semente aleatória (padrão: {SEMENTE_PADRAO})')
    parser.add_argument('--saida', default=SAIDA_PADRAO,
                        help=f'Pasta de saída (padrão: {SAIDA_PADRAO})')

    sub = parser.add_subparsers(dest='cmd', required=True)

    # convergencia
    p = sub.add_parser('convergencia-E')
    p.add_argument('--L', type=int, required=True)
    p.add_argument('--N', type=parse_int_sci, required=True)
    p.add_argument('--inicio', type=float, default=0, help=HELP_INICIO)
    p.add_argument('--corte', type=parse_int_sci, default=None)
    p.add_argument('--tempo_continuo', action=argparse.BooleanOptionalAction,
                   default=False, help=HELP_TEMPO_CONTINUO)

    p = sub.add_parser('convergencia-sigma')
    p.add_argument('--L', type=int, required=True)
    p.add_argument('--N', type=parse_int_sci, required=True)
    p.add_argument('--inicio', type=float, default=0, help=HELP_INICIO)
    p.add_argument('--blocos', type=parse_int_sci, default=None)
    p.add_argument('--tempo_continuo', action=argparse.BooleanOptionalAction,
                   default=False, help=HELP_TEMPO_CONTINUO)

    # flutuacoes
    p = sub.add_parser('errorplot-sitios')
    p.add_argument('--L', type=int, required=True)
    p.add_argument('--N', type=parse_int_sci, required=True)
    p.add_argument('--inicio', type=float, default=0, help=HELP_INICIO)

    p = sub.add_parser('histograma-sitios')
    p.add_argument('--L', type=int, required=True)
    p.add_argument('--N', type=parse_int_sci, required=True)
    p.add_argument('--inicio', type=float, default=0, help=HELP_INICIO)

    p = sub.add_parser('histograma-E')
    p.add_argument('--L', type=int, required=True)
    p.add_argument('--N', type=parse_int_sci, required=True)
    p.add_argument('--inicio', type=float, default=0, help=HELP_INICIO)

    # fluxo
    p = sub.add_parser('p-q')
    p.add_argument('--L_lista', type=parse_lista_L, required=True,
                   help='Lista separada por vírgula, ex: 10,30,50')
    p.add_argument('--iteracoes', type=parse_lista_iteracoes, required=True,
                   help='Número (mesmo N) ou lista (um N por L)')
    p.add_argument('--inicio', type=float, default=0.5, help=HELP_INICIO)

    p = sub.add_parser('percentual-trocas-exteriores')
    p.add_argument('--L_lista', type=parse_lista_L, required=True)
    p.add_argument('--iteracoes', type=parse_lista_iteracoes, required=True)
    p.add_argument('--inicio', type=float, default=0.5, help=HELP_INICIO)

    p = sub.add_parser('fluxo-total')
    p.add_argument('--L_lista', type=parse_lista_L, required=True)
    p.add_argument('--iteracoes', type=parse_lista_iteracoes, required=True)
    p.add_argument('--inicio', type=float, default=0.5, help=HELP_INICIO)

    # temporal
    p = sub.add_parser('fft-E')
    p.add_argument('--L', type=int, required=True)
    p.add_argument('--N', type=parse_int_sci, required=True)
    p.add_argument('--inicio', type=float, default=0, help=HELP_INICIO)
    p.add_argument('--tempo_continuo', action=argparse.BooleanOptionalAction,
                   default=False, help=HELP_TEMPO_CONTINUO)

    p = sub.add_parser('tempo-entre-entradas')
    p.add_argument('--L_lista', type=parse_lista_L, required=True)
    p.add_argument('--iteracoes', type=parse_lista_iteracoes, required=True)
    p.add_argument('--inicio', type=float, default=0.5, help=HELP_INICIO)
    p.add_argument('--xlim', type=parse_par_floats, default=(-10, 6000),
                   help='Par "lo,hi" para o eixo horizontal (padrão: -10,6000).')
    p.add_argument('--ylim', type=parse_par_floats, default=(0, 0.002),
                   help='Par "lo,hi" para o eixo vertical (padrão: 0,0.002).')
    p.add_argument('--tempo_continuo', action=argparse.BooleanOptionalAction,
                   default=False, help=HELP_TEMPO_CONTINUO)

    # animação
    p = sub.add_parser('animar-discreto')
    p.add_argument('--L', type=int, required=True)
    p.add_argument('--N', type=parse_int_sci, required=True)
    p.add_argument('--fps', type=int, default=30)
    p.add_argument('--inicio', type=float, default=0.5)
    p.add_argument('--apenas_flips', action=argparse.BooleanOptionalAction, default=True,
                   help='Filtra apenas passos com mudança de estado (padrão: True). '
                        'Use --no-apenas_flips para mostrar todos os passos.')

    p = sub.add_parser('animar-continuo')
    p.add_argument('--L', type=int, required=True)
    p.add_argument('--N', type=parse_int_sci, required=True)
    p.add_argument('--fps', type=int, default=30)
    p.add_argument('--inicio', type=float, default=0.5)

    args = parser.parse_args()
    saida = args.saida
    semente = args.semente
    os.makedirs(saida, exist_ok=True)

    # Monta uma descrição curta da configuração pedida pelo usuário
    # a partir do subcomando e dos argumentos relevantes.
    pares_relevantes = [(k, v) for k, v in vars(args).items()
                        if k not in ('cmd', 'saida', 'semente') and v is not None]
    descricao_args = ' '.join(f'--{k}={v}' for k, v in pares_relevantes)
    descricao = f'{args.cmd} {descricao_args}'.strip()
    inicio_analise = abrir_analise(descricao)

    if args.cmd == 'convergencia-E':
        convergencia.convergencia_E(
            args.L, args.N,
            os.path.join(saida, f'convergencia_E_L{args.L}_N{args.N}.svg'),
            semente=semente, inicio=args.inicio, corte=args.corte,
            tempo_continuo=args.tempo_continuo,
        )
    elif args.cmd == 'convergencia-sigma':
        convergencia.convergencia_sigma(
            args.L, args.N,
            os.path.join(saida, f'convergencia_sigma_L{args.L}_N{args.N}.svg'),
            semente=semente, inicio=args.inicio, blocos=args.blocos,
            tempo_continuo=args.tempo_continuo,
        )
    elif args.cmd == 'errorplot-sitios':
        flutuacoes.errorplot_sitios(
            args.L, args.N,
            os.path.join(saida, f'flutuacoes_errorplot_L{args.L}_N{args.N}.svg'),
            semente=semente, inicio=args.inicio,
        )
    elif args.cmd == 'histograma-sitios':
        flutuacoes.histograma_sitios(
            args.L, args.N,
            os.path.join(saida, f'flutuacoes_histograma_sitios_L{args.L}_N{args.N}.svg'),
            semente=semente, inicio=args.inicio,
        )
    elif args.cmd == 'histograma-E':
        flutuacoes.histograma_E(
            args.L, args.N,
            os.path.join(saida, f'flutuacoes_histograma_E_L{args.L}_N{args.N}.svg'),
            semente=semente, inicio=args.inicio,
        )
    elif args.cmd == 'p-q':
        fluxo.p_q(
            args.L_lista, args.iteracoes,
            os.path.join(saida, 'fluxo_p_q.svg'),
            semente=semente, inicio=args.inicio,
        )
    elif args.cmd == 'percentual-trocas-exteriores':
        fluxo.percentual_trocas_exteriores(
            args.L_lista, args.iteracoes,
            os.path.join(saida, 'fluxo_percentual_trocas_exteriores.svg'),
            semente=semente, inicio=args.inicio,
        )
    elif args.cmd == 'fluxo-total':
        fluxo.total_vs_L(
            args.L_lista, args.iteracoes,
            os.path.join(saida, 'fluxo_total_vs_tamanho.svg'),
            os.path.join(saida, 'fluxo_total_vs_tamanho_loglog.svg'),
            semente=semente, inicio=args.inicio,
        )
    elif args.cmd == 'fft-E':
        temporal.fft_E(
            args.L, args.N,
            os.path.join(saida, f'temporal_FFT_normal_L{args.L}_N{args.N}.png'),
            os.path.join(saida, f'temporal_FFT_loglog_L{args.L}_N{args.N}.png'),
            semente=semente, inicio=args.inicio,
            tempo_continuo=args.tempo_continuo,
        )
    elif args.cmd == 'tempo-entre-entradas':
        temporal.tempo_entre_entradas(
            args.L_lista, args.iteracoes,
            os.path.join(saida, 'temporal_tempo_entre_entradas.svg'),
            semente=semente, inicio=args.inicio,
            xlim=args.xlim, ylim=args.ylim,
            tempo_continuo=args.tempo_continuo,
        )
    elif args.cmd == 'animar-discreto':
        modelo = Modelo1D(L=args.L, inicio=args.inicio, semente=semente)
        animacao.animar_discreto(
            modelo, N=args.N, fps=args.fps, apenas_flips=args.apenas_flips,
            saida=os.path.join(saida, f'animar_discreto_L{args.L}_N{args.N}.mp4'),
        )
    elif args.cmd == 'animar-continuo':
        modelo = Modelo1D(L=args.L, inicio=args.inicio, semente=semente)
        animacao.animar_continuo(
            modelo, N=args.N, fps=args.fps,
            saida=os.path.join(saida, f'animar_continuo_L{args.L}_N{args.N}.mp4'),
        )

    fechar_analise(inicio_analise, saida)


if __name__ == '__main__':
    main()
