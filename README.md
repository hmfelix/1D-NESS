# 1D-NESS

Simulação em Python de uma cadeia 1D de Markov em tempo contínuo com bordas acopladas a reservatórios energéticos com vieses opostos e interior conservativo. Caracterização do estado estacionário fora de equilíbrio (NESS). Pode ser reproduzido via interface de comando própria

## Estrutura do projeto

```
1D-NESS/
├── default.py            # script que reproduz o estudo padrão (gera todas as figuras - PODE DEMORAR!!)
├── _parametros.py        # parâmetros do estudo padrão (L, N, etc)
├── interface.py          # CLI para análises pontuais com parâmetros customizveis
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
└── outputs/              # figuras gradas em runtime (gitignored)
```

## Instalação

....

## Uso

..

## Reprodução das figuras do relatório

..

## Licença

MIT
