import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.animation import FuncAnimation
from tqdm import tqdm

from src.simulacao.medidores import MedidorEstadoCompleto


def animar_discreto(modelo, N: int = 1000, fps: int = 30,
                    apenas_flips: bool = True,
                    saida: str = 'outputs/animar_discreto.mp4') -> None:
    '''
    Animação em tempo discreto: cada passo da simulação = um frame.
    Mostra contadores de energia transportada, entradas e saídas.
    '''
    intervalo = 1000 / fps  # ms por frame

    # acopla o medidor e roda
    print(f'  Rodando simulação (L={modelo.L}, N={N:.0e})...')
    med = MedidorEstadoCompleto()
    modelo.medidores.append(med)
    modelo.rodar(N)

    historico = med.historico
    if apenas_flips:
        historico = [h for h in historico if h['flipou']]
    print(f'  Simulação concluída. Renderizando {len(historico)} frames:')

    # contadores
    fluxo_total = 0
    entradas_total = 0
    saidas_total = 0
    fluxos = [0] * len(historico)
    entradas = [0] * len(historico)
    saidas = [0] * len(historico)
    for i, h in enumerate(historico):
        fluxo_total += h['fluxo']
        if h['troca'] == 'entrada':
            entradas_total += 1
        elif h['troca'] == 'saida':
            saidas_total += 1
        fluxos[i] = fluxo_total
        entradas[i] = entradas_total
        saidas[i] = saidas_total

    L = modelo.L

    # ambiente do plot
    fig, ax = plt.subplots()
    image = ax.imshow(np.array([historico[0]['sigma']]), cmap='gray_r', vmin=0, vmax=1)
    ax.set_yticks([])
    ax.set_xticks(list(range(0, L, max(1, L // 10))))
    ax.set_ylim(-.5, .5)
    ax.vlines(L // 2 - .5, -.5, .5, colors='blue', linestyles='--')
    ax.text(L - L * 0.35, 4, f'Velocidade do vídeo: {fps} fps', color='black')
    ax.text(L // 2 - L * 0.23, 2, 'ENERGIA TRANSPORTADA', color='blue')
    ax.text(L // 2 - L * 0.17, 1.25, 'Total:', color='blue')
    txt_E = ax.text(L // 2 - L * 0.05, 1.25, '0 u.e.', color='blue')
    ax.text(L // 2 - L * 0.17, 0.75, 'Fluxo:', color='blue')
    txt_F = ax.text(L // 2 - L * 0.05, 0.75, '0 u.e./s', color='blue')
    ax.text(-1, 1, 'ENTRADAS', color='red')
    txt_in = ax.text(-1, 0.7, '0 u.e.', color='red')
    ax.text(L * 0.9, 1, 'SAÍDAS', color='purple')
    txt_out = ax.text(L * 0.9, 0.7, '0 u.e.', color='purple')
    destaque = patches.Rectangle((0, -.5), 1, 1, edgecolor='red',
                                 facecolor='none', linewidth=5,
                                 visible=False, zorder=10)
    ax.add_patch(destaque)

    def atualizar(passo: int):
        h = historico[passo]
        image.set_data(np.array([h['sigma']]))
        txt_E.set_text(f'{fluxos[passo]} u.e.')
        txt_in.set_text(f'{entradas[passo]} u.e.')
        txt_out.set_text(f'{saidas[passo]} u.e.')
        # fluxo 'por segundo'
        if (passo + 1) % fps == 0:
            f_inicio = max(0, passo - fps + 1)
            f = fluxos[passo] - fluxos[f_inicio]
            txt_F.set_text(f'{f} u.e./s')
        # destaque das bordas
        if h['troca'] == 'entrada':
            destaque.set_x(-.5)
            destaque.set_edgecolor('red')
            destaque.set_visible(True)
        elif h['troca'] == 'saida':
            destaque.set_x(L - 1.5)
            destaque.set_edgecolor('purple')
            destaque.set_visible(True)
        else:
            destaque.set_visible(False)
        return image, destaque, txt_E, txt_F, txt_in, txt_out

    anim = FuncAnimation(fig, atualizar, frames=len(historico), interval=intervalo)
    barra = tqdm(total=len(historico), leave=False)
    anim.save(saida, writer='ffmpeg',
              progress_callback=lambda _i, _n: barra.update(1))
    barra.close()
    plt.close()
    print(f'  Animação salva em {saida}')


def animar_continuo(modelo, N: int = 1000, fps: int = 30,
                    saida: str = 'outputs/animar_continuo.mp4') -> None:
    '''
    Animação em tempo contínuo: cada passo ocupa um número de frames
    proporcional ao respect. dt (corrida exponencial c/ tx L+1).
    '''
    intervalo = 1000 / fps

    print(f'  Rodando simulação (L={modelo.L}, N={N:.0e})...')
    med = MedidorEstadoCompleto()
    modelo.medidores.append(med)
    modelo.rodar(N)
    historico = med.historico

    # duração do frame em unidades da simulação = menor dt observado
    dt_min = min(h['dt'] for h in historico)

    # constrói a sequência de frames (cada passo expande para n frames)
    frames = []
    for h in historico:
        n = int(h['dt'] / dt_min)
        for _ in range(n):
            frames.append(h['sigma'])
    print(f'  Simulação concluída. Renderizando {len(frames)} frames:')

    fig, ax = plt.subplots()
    image = ax.imshow(np.array([frames[0]]), cmap='gray_r', vmin=0, vmax=1)
    ax.set_yticks([])

    def atualizar(i: int):
        image.set_data(np.array([frames[i]]))
        return image,

    anim = FuncAnimation(fig, atualizar, frames=len(frames), interval=intervalo)
    barra = tqdm(total=len(frames), leave=False)
    anim.save(saida, writer='ffmpeg',
              progress_callback=lambda _i, _n: barra.update(1))
    barra.close()
    plt.close()
    print(f'  Animação salva em {saida}')
