# 1D-NESS

Este repositório é fruto da pesquisa de iniciação científica realizada no âmbito do projeto "Desenvolvimento analítico e computacional de modelos de Ising em contextos não-magnéticos", realizado com bolsa FAPESP entre 2024 e 2026.

Consiste na simulação em Python de uma cadeia 1D de Markov em tempo contínuo com bordas acopladas a reservatórios energéticos com vieses opostos e interior conservativo. O principal objetivo é a caracterização do estado estacionário fora de equilíbrio (NESS), observando-se fluxo energético não nulo, à qual foram adicionadas análises.

A simulação é reproduzível e customizável via interface de comando própria e pode ser facilmente estendida por qualquer usuário.

## Estrutura do projeto

```
1D-NESS/
├── default.py            # script que reproduz o estudo padrão (gera todas as figuras - PODE DEMORAR!!)
├── _parametros.py        # parâmetros do estudo padrão (L, N, etc)
├── interface.py          # CLI para análises pontuais com parâmetros customizáveis
├── requirements.txt
├── src/
│   ├── simulacao/
│   │   ├── modelo.py     # classe Modelo1D (passo da dinâmica)
│   │   ├── medidores.py  # medidores acoplados ao modelo
│   │   └── animacao.py   # geração de animações da rede
│   └── analise/
│       ├── convergencia.py  # convergência p/ estado estacionário
│       ├── flutuacoes.py    # perfis e histogramas
│       ├── fluxo.py         # fluxo interno e simetria p, q
│       ├── temporal.py      # FFT, tempos entre eventos
│       └── _estilo.py       # estilo dos gráficos
└── outputs/              # figuras geradas em runtime (gitignored)
```

A simulação é encapsulada em `Modelo1D`, que implementa apenas o passo da dinâmica (sorteio uniforme entre os $L+1$ mapas locais, com intervalos $dt \sim \mathrm{Exp}(L+1)$). Medidas de interesse são feitas por objetos *medidores* (em `medidores.py`), acoplados ao modelo por composição: cada medidor é independente, pode ser ativado isoladamente, e novos medidores podem ser adicionados sem alterar `Modelo1D`. A cada passo, o modelo expõe um dicionário `info` resumindo o que aconteceu, sobre o qual medidores existentes ou novos podem operar. As funções em `src/analise/` consomem as medições e produzem as figuras.

## Instalação

O projeto foi desenvolvido e testado com Python 3.13.7, disponível em <https://www.python.org/downloads/>. Versões anteriores podem funcionar, mas não foram testadas.

A partir da raiz do projeto:

```
python -m venv .venv
.venv\Scripts\activate          # Windows; em Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

Dependências: `numpy`, `matplotlib`, `tqdm`. Versões mínimas em `requirements.txt`.

## Uso

Os comandos abaixo devem ser executados na raiz do repositório.

### Reprodução das análises do relatório

O script `default.py` reproduz todas as figuras do Relatório Científico da pesquisa:

```
python default.py
```

A execução pode demorar várias horas dependendo da máquina, pois inclui simulações com $N$ até $10^9$ passos. A semente padrão do gerador aleatório é fixa, então duas execuções com os mesmos parâmetros produzem exatamente as mesmas figuras. Para customizar a configuração padrão (tamanhos da rede, número de passos, listas de varredura etc.), basta editar `_parametros.py`.

### Análises pontuais via CLI

A CLI `interface.py` gera uma figura por vez com parâmetros à escolha do usuário:

```
python interface.py convergencia-E       --L 50  --N 1e7
python interface.py convergencia-sigma   --L 100 --N 1e6
python interface.py errorplot-sitios     --L 10  --N 1e7
python interface.py histograma-E         --L 100 --N 1e8
python interface.py fluxo-total          --L_lista 10,20,30,50 --iteracoes 1e7
python interface.py p-q                  --L_lista 10,20,30,50 --iteracoes 1e7
python interface.py fft-E                --L 50  --N 1e8
python interface.py animar-discreto      --L 20  --N 5000 --fps 30
```

Para listar todos os subcomandos e opções: `python interface.py --help` e `python interface.py <subcomando> --help`. Os parâmetros comuns são `--L` (tamanho da rede), `--N` (número de passos), `--inicio` (estado inicial: 0, 0.5 ou 1), `--semente` (semente do gerador aleatório) e `--saida` (pasta de saída, padrão `outputs/`).

Como extra, a CLI também oferece os subcomandos `animar-discreto` e `animar-continuo`, que geram vídeos `.mp4` da evolução da rede em diferentes velocidades (`--fps`) e em tempo discreto ou contínuo. Útil para inspecionar visualmente a dinâmica.



## Licença

MIT
