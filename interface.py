'''
Interface de linha de comando para gerar figuras individuais com
parâmetros customizáveis. Executar a partir da pasta raiz.

    python interface.py --help
    python interface.py <subcomando> --help

A flag --tempo_continuo (default False) muda o eixo temporal de "passos
da cadeia discreta" (o índice da cadeia discreta embutida) para "tempo
físico", quando ela existe no subcomando.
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
                       'cada passo) em vez do índice de passos da cadeia '
                       'discreta. Default False (eixo em passos da cadeia '
                       'discreta).')


def adicionar_help(parser: argparse.ArgumentParser) -> None:
    parser.add_argument('--help', action='help',
                        default=argparse.SUPPRESS,
                        help='Mostra esta mensagem de ajuda e encerra.')


def novo_subparser(sub, nome: str, funcao_modulo: str, funcao_nome: str,
                   resumo: str) -> argparse.ArgumentParser:
    descricao = (f'{resumo}\n\n'
                 f'Esta análise chama a função Python "{funcao_nome}" do módulo '
                 f'"{funcao_modulo}". Para ver a docstring completa da função, '
                 f'incluindo o detalhamento de cada parâmetro, execute:\n\n'
                 f'    python -c "from {funcao_modulo} import {funcao_nome}; help({funcao_nome})"')
    p = sub.add_parser(nome, help=resumo, description=descricao, add_help=False,
                       formatter_class=argparse.RawDescriptionHelpFormatter)
    adicionar_help(p)
    return p


def main() -> None:
    '''
    Ponto de entrada da CLI. Define os subcomandos com argparse, parseia
    os argumentos da linha de comando e despacha para a função de
    análise correspondente.
    '''
    descricao_principal = (
        'Interface de linha de comando para gerar figuras individuais com '
        'parâmetros customizáveis.\n\n'
        'Uso geral:\n'
        '    python interface.py <subcomando> [opções...]\n\n'
        'Cada subcomando aceita seu próprio conjunto de parâmetros e flags. '
        'Para ver a lista de parâmetros de um subcomando específico, execute:\n\n'
        '    python interface.py <subcomando> --help\n\n'
        'Cada subcomando corresponde internamente a uma função Python no pacote '
        '"src.analise" (ou "src.simulacao.animacao"). A ajuda de cada subcomando '
        'indica qual é essa função e como ler sua docstring para detalhes '
        'adicionais sobre cada parâmetro.')

    parser = argparse.ArgumentParser(
        description=descricao_principal,
        add_help=False,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    adicionar_help(parser)
    parser.add_argument('--semente', type=int, default=SEMENTE_PADRAO,
                        help=f'Semente aleatória (padrão: {SEMENTE_PADRAO}).')
    parser.add_argument('--saida', default=SAIDA_PADRAO,
                        help=f'Pasta de saída (padrão: {SAIDA_PADRAO}).')

    sub = parser.add_subparsers(dest='cmd', required=True,
                                title='subcomandos',
                                metavar='<subcomando>')

    # convergencia
    p = novo_subparser(sub, 'convergencia-E', 'src.analise.convergencia',
                       'convergencia_E',
                       'Convergência da energia total E ao longo do tempo.')
    p.add_argument('--L', type=int, required=True, help='Tamanho da rede.')
    p.add_argument('--N', type=parse_int_sci, required=True,
                   help='Número de passos da simulação. Aceita "1e7" ou "10**7".')
    p.add_argument('--inicio', type=float, default=0, help=HELP_INICIO)
    p.add_argument('--corte', type=parse_int_sci, default=None,
                   help='Limite superior do eixo horizontal (opcional).')
    p.add_argument('--tempo_continuo', action=argparse.BooleanOptionalAction,
                   default=False, help=HELP_TEMPO_CONTINUO)

    p = novo_subparser(sub, 'convergencia-sigma', 'src.analise.convergencia',
                       'convergencia_sigma',
                       'Convergência das médias sítio a sítio.')
    p.add_argument('--L', type=int, required=True, help='Tamanho da rede.')
    p.add_argument('--N', type=parse_int_sci, required=True,
                   help='Número de passos da simulação. Aceita "1e7" ou "10**7".')
    p.add_argument('--inicio', type=float, default=0, help=HELP_INICIO)
    p.add_argument('--blocos', type=parse_int_sci, default=None,
                   help='Tamanho do bloco para agregação (opcional).')
    p.add_argument('--tempo_continuo', action=argparse.BooleanOptionalAction,
                   default=False, help=HELP_TEMPO_CONTINUO)

    # flutuacoes
    p = novo_subparser(sub, 'errorplot-sitios', 'src.analise.flutuacoes',
                       'errorplot_sitios',
                       'Perfil sítio a sítio com barras de desvio padrão.')
    p.add_argument('--L', type=int, required=True, help='Tamanho da rede.')
    p.add_argument('--N', type=parse_int_sci, required=True,
                   help='Número de passos da simulação. Aceita "1e7" ou "10**7".')
    p.add_argument('--inicio', type=float, default=0, help=HELP_INICIO)

    p = novo_subparser(sub, 'histograma-sitios', 'src.analise.flutuacoes',
                       'histograma_sitios',
                       'Histograma de ocupação de cada sítio.')
    p.add_argument('--L', type=int, required=True, help='Tamanho da rede.')
    p.add_argument('--N', type=parse_int_sci, required=True,
                   help='Número de passos da simulação. Aceita "1e7" ou "10**7".')
    p.add_argument('--inicio', type=float, default=0, help=HELP_INICIO)

    p = novo_subparser(sub, 'histograma-E', 'src.analise.flutuacoes',
                       'histograma_E',
                       'Histograma da energia total E.')
    p.add_argument('--L', type=int, required=True, help='Tamanho da rede.')
    p.add_argument('--N', type=parse_int_sci, required=True,
                   help='Número de passos da simulação. Aceita "1e7" ou "10**7".')
    p.add_argument('--inicio', type=float, default=0, help=HELP_INICIO)

    # fluxo
    p = novo_subparser(sub, 'p-q', 'src.analise.fluxo', 'p_q',
                       'Frações p e q de saltos internos em função de L.')
    p.add_argument('--L_lista', type=parse_lista_L, required=True,
                   help='Lista de tamanhos separada por vírgula, ex: "10,30,50".')
    p.add_argument('--iteracoes', type=parse_lista_iteracoes, required=True,
                   help='Número de passos (mesmo N para todos) ou lista (um N por L).')
    p.add_argument('--inicio', type=float, default=0.5, help=HELP_INICIO)

    p = novo_subparser(sub, 'percentual-trocas-exteriores', 'src.analise.fluxo',
                       'percentual_trocas_exteriores',
                       'Percentual de trocas exteriores em função de L.')
    p.add_argument('--L_lista', type=parse_lista_L, required=True,
                   help='Lista de tamanhos separada por vírgula, ex: "10,30,50".')
    p.add_argument('--iteracoes', type=parse_lista_iteracoes, required=True,
                   help='Número de passos (mesmo N para todos) ou lista (um N por L).')
    p.add_argument('--inicio', type=float, default=0.5, help=HELP_INICIO)

    p = novo_subparser(sub, 'fluxo-total', 'src.analise.fluxo', 'total_vs_L',
                       'Fluxo total Phi através da aresta central em função de L.')
    p.add_argument('--L_lista', type=parse_lista_L, required=True,
                   help='Lista de tamanhos separada por vírgula, ex: "10,30,50".')
    p.add_argument('--iteracoes', type=parse_lista_iteracoes, required=True,
                   help='Número de passos (mesmo N para todos) ou lista (um N por L).')
    p.add_argument('--inicio', type=float, default=0.5, help=HELP_INICIO)

    # temporal
    p = novo_subparser(sub, 'fft-E', 'src.analise.temporal', 'fft_E',
                       'Espectro de potência da FFT da energia total E.')
    p.add_argument('--L', type=int, required=True, help='Tamanho da rede.')
    p.add_argument('--N', type=parse_int_sci, required=True,
                   help='Número de passos da simulação. Aceita "1e7" ou "10**7".')
    p.add_argument('--inicio', type=float, default=0, help=HELP_INICIO)
    p.add_argument('--tempo_continuo', action=argparse.BooleanOptionalAction,
                   default=False, help=HELP_TEMPO_CONTINUO)

    p = novo_subparser(sub, 'tempo-entre-entradas', 'src.analise.temporal',
                       'tempo_entre_entradas',
                       'Distribuição do tempo entre entradas consecutivas pela borda esquerda.')
    p.add_argument('--L_lista', type=parse_lista_L, required=True,
                   help='Lista de tamanhos separada por vírgula, ex: "10,30,50".')
    p.add_argument('--iteracoes', type=parse_lista_iteracoes, required=True,
                   help='Número de passos (mesmo N para todos) ou lista (um N por L).')
    p.add_argument('--inicio', type=float, default=0.5, help=HELP_INICIO)
    p.add_argument('--xlim', type=parse_par_floats, default=(-10, 6000),
                   help='Par "lo,hi" para o eixo horizontal (padrão: -10,6000).')
    p.add_argument('--ylim', type=parse_par_floats, default=(0, 0.002),
                   help='Par "lo,hi" para o eixo vertical (padrão: 0,0.002).')
    p.add_argument('--tempo_continuo', action=argparse.BooleanOptionalAction,
                   default=False, help=HELP_TEMPO_CONTINUO)

    # animação
    p = novo_subparser(sub, 'animar-discreto', 'src.simulacao.animacao',
                       'animar_discreto',
                       'Animação da rede em tempo discreto.')
    p.add_argument('--L', type=int, required=True, help='Tamanho da rede.')
    p.add_argument('--N', type=parse_int_sci, required=True,
                   help='Número de passos da simulação. Aceita "1e7" ou "10**7".')
    p.add_argument('--fps', type=int, default=30,
                   help='Quadros por segundo do vídeo (padrão: 30).')
    p.add_argument('--inicio', type=float, default=0.5, help=HELP_INICIO)
    p.add_argument('--apenas_flips', action=argparse.BooleanOptionalAction, default=True,
                   help='Filtra apenas passos com mudança de estado (padrão: True). '
                        'Use --no-apenas_flips para mostrar todos os passos.')

    p = novo_subparser(sub, 'animar-continuo', 'src.simulacao.animacao',
                       'animar_continuo',
                       'Animação da rede em tempo contínuo.')
    p.add_argument('--L', type=int, required=True, help='Tamanho da rede.')
    p.add_argument('--N', type=parse_int_sci, required=True,
                   help='Número de passos da simulação. Aceita "1e7" ou "10**7".')
    p.add_argument('--fps', type=int, default=30,
                   help='Quadros por segundo do vídeo (padrão: 30).')
    p.add_argument('--inicio', type=float, default=0.5, help=HELP_INICIO)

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
