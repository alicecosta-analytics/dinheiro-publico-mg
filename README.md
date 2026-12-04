# Para Onde Vai o Dinheiro Público: Minas Gerais

**Português** · [English](README.en.md)

Projeto completo de ciência de dados sobre como os **853 municípios de Minas Gerais** gastam o dinheiro público: onde ele é aplicado, como mudou desde 2015, para onde tende a ir e o que explica — e o que não explica — sobre o desempenho escolar.

**[▶ Abrir o painel interativo](https://dinheiro-publico-mg.streamlit.app/)** · **[📄 Ler o artigo no Medium](https://medium.com/@alicecosta-analytics/investir-mais-em-educa%C3%A7%C3%A3o-melhora-o-desempenho-dos-alunos-10cf076c64e8)** · **[📑 Versão acadêmica (ABNT, PDF)](docs/artigo/Costa_2026_Gasto-em-educacao-e-desempenho-escolar-MG.pdf)**

![Visão geral do painel](docs/img/dashboard_resumo.png)

---

## Principais resultados

| | Resultado |
|---|---|
| **Quanto** | Os municípios gastaram **R$ 134,8 bilhões** em 2025 (R$ 6.303 por habitante), **69% a mais que em 2015**, descontada a inflação. Saúde (32,0%) e educação (23,2%) somam mais da metade. A projeção indica **R$ 145,5 bilhões em 2027** (intervalo de 80%: 130,8 a 160,1). |
| **Quem gasta mais** | Municípios com até 5 mil habitantes gastam **1,7 vez** mais por habitante que os maiores (mediana de R$ 9.876 contra R$ 5.737), pelo peso dos custos fixos da administração local. |
| **Para onde cresce** | Transporte foi a função que mais cresceu (+164% em termos reais), mas **41% do aumento veio de apenas cinco municípios**: um movimento concentrado, não generalizado. |
| **O que o gasto compra** | Controlados porte, renda e composição das matrículas, 10% a mais de gasto em educação **por aluno** se associam a **+0,005 ponto no IDEB** (IC 95%: −0,012 a +0,022), valor estatisticamente indistinguível de zero. Entre municípios com gasto semelhante, os 10% melhores superam os 10% piores em **1,2 ponto**. |
| **Perfis de gasto** | Surgem quatro perfis estáveis (K-means, estabilidade ARI = 0,87), fortemente associados ao porte (V de Cramér = 0,40) e à existência de regime próprio de previdência, uma característica institucional e não uma escolha anual de gasto. |
| **Fora da curva** | **126 municípios** ficam consistentemente acima (63) ou abaixo (63) do IDEB esperado para o seu perfil, identificados com previsões fora da amostra e testes com controle da taxa de falsas descobertas. |

> São **associações, não efeitos causais**. As ressalvas estão [abaixo](#limitações).

---

## O que torna a análise confiável

Três momentos em que o método mudou a conclusão, registrados como decisões numeradas no diário do projeto:

1. **O denominador importa (D14).** Medido *por habitante*, o gasto em educação mostrava associação **negativa** e significativa com o desempenho escolar. Municípios pequenos têm poucos alunos por habitante na rede municipal, o que distorce a comparação. Medido *por aluno*, com as matrículas do Censo Escolar, o efeito desapareceu. O resultado por habitante foi mantido como teste de robustez, para mostrar a distorção.
2. **Detecção de erro de declaração (D15).** Um município declarou gasto total de R$ 7.230.114.743,40 — **idêntico até o centavo em dois anos seguidos** e cerca de 17 vezes o seu nível habitual, com todas as funções infladas pelo mesmo fator. Uma busca sistemática em todos os municípios e funções confirmou que era o único caso desse tipo. A exclusão reduziu o salto estimado do gasto em 2022 de +25% para +15%.
3. **Correção para múltiplas comparações (D16).** A primeira versão apontava 443 de 783 municípios como "fora da curva". Com apenas três a cinco observações por município e cerca de 800 testes simultâneos, o número estava inflado. O uso da distribuição *t*, da correção de Benjamini-Hochberg e de um efeito mínimo de 0,5 ponto reduziu a lista para 126.

---

## Perguntas e métodos

| | Pergunta | Método |
|---|---|---|
| P1 | Onde o dinheiro é gasto? | Análise descritiva por função de governo e porte; valores reais e por habitante |
| P2 | Como o gasto evoluiu e para onde vai? | Modelos ingênuo, *drift* e suavização exponencial amortecida, comparados em validação com janela móvel (MASE); intervalos de previsão |
| P3 | O gasto em educação se associa ao IDEB? | Regressão com controles, efeitos fixos de edição e erros-padrão agrupados por município; 7 especificações de robustez |
| P4 | Que perfis de gasto existem? | K-means sobre a composição do gasto; *k* escolhido por regra fixada antes da análise (silhueta e estabilidade por reamostragem) |
| P5 | Quais municípios ficam acima ou abaixo do esperado? | Gradient boosting com previsões fora da amostra (validação cruzada agrupada), SHAP, testes *t* com controle da taxa de falsas descobertas |

---

## Dados

| Fonte | Conteúdo | Acesso |
|---|---|---|
| [SICONFI — Tesouro Nacional](https://siconfi.tesouro.gov.br) | Declaração de Contas Anuais (DCA, Anexo I-E): despesa por função, 2014–2025 | API (10.236 consultas, 2,3 milhões de linhas) |
| [IBGE — SIDRA](https://sidra.ibge.gov.br) | Estimativas de população, Censo 2022, PIB dos municípios, IPCA | API |
| [IBGE — Localidades e malhas](https://servicodados.ibge.gov.br/api/docs) | Regiões intermediárias e limites municipais | API |
| [INEP — IDEB](https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb) | Índice de desempenho escolar, rede municipal | Download manual |
| [INEP — Censo Escolar](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/sinopses-estatisticas) | Matrículas por município e dependência administrativa | Download manual |

Principais escolhas: **despesa liquidada**, sem o bloco intraorçamentário; valores em **reais de 2025** (IPCA médio anual); valores por habitante com as estimativas do IBGE e o Censo 2022. Os dados brutos e processados não são versionados; apenas os agregados usados pelo painel (`dashboard/dados/`).

---

## Estrutura do repositório

```
dinheiro-publico-mg/
├── src/                  # coleta, limpeza, validação e banco de dados
├── notebooks/            # análises: 02 descritiva · 03 previsão · 04 gasto × IDEB
│                         #           05 fora da curva · 06 perfis de gasto
├── dashboard/            # app Streamlit e os dados agregados que ele lê
├── reports/figures/      # figuras exportadas pelos notebooks
├── data/                 # dados brutos e processados (não versionados)
└── requirements.txt
```

---

## Como reproduzir

Requer Python 3.11 ou superior.

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (Linux/macOS: source .venv/bin/activate)
python -m pip install -r requirements.txt
```

Execute na ordem, a partir da pasta do projeto:

| Passo | Comando | Observação |
|---|---|---|
| 1 | `python src/fase0_ibge.py` | População, PIB e inflação (IBGE) |
| 2 | `python src/fase0_ideb.py` | Requer os arquivos do IDEB baixados manualmente (ver cabeçalho do script) |
| 3 | `python src/fase1_baixar_siconfi.py` | Cerca de 7,5 horas; retoma de onde parou se interrompido |
| 4 | `python src/fase1_transformar.py` | Limpeza, validação, deflação, valores por habitante e exclusão de erros |
| 5 | `python src/fase1_banco.py` | Cria o banco SQLite |
| 6 | `python src/fase3_matriculas.py` | Requer as sinopses do Censo Escolar baixadas manualmente |
| 7 | Notebooks `02` a `06`, em ordem | Cada um grava as tabelas usadas nas etapas seguintes |
| 8 | `python src/fase4_dados_dashboard.py` | Agregados do painel e malhas do IBGE |
| 9 | `streamlit run dashboard/app.py` | Abre o painel localmente |

`fase0_siconfi.py` e os scripts com `diagnostico`, `inspecionar` e `verificar` no nome são verificações de diagnóstico e não são necessários para reproduzir os resultados.

---

## Limitações

- Os resultados descrevem **associações**; fatores não observados (como a escolaridade dos pais) podem afetar tanto o gasto quanto o desempenho.
- Em 2022, a base de população passa a ser o Censo 2022, que contou menos habitantes que as estimativas anteriores; comparações por habitante entre 2021 e 2022 pedem cautela.
- O gasto por aluno usa todas as matrículas da educação básica na rede municipal (inclusive creche e EJA), enquanto o IDEB avalia apenas o ensino fundamental.
- Alguns municípios pequenos têm variações de IDEB superiores a 2 pontos entre edições; esses casos estão sinalizados.
- Os perfis de gasto são regiões de um contínuo (silhueta = 0,16), não grupos nitidamente separados.

---

## Tecnologias

Python · pandas · SQLite · statsmodels · scikit-learn · SHAP · Altair · Streamlit · matplotlib

## Autora

**Alice Costa** — Ciência de Dados e Estatística (pós-graduação, UFMG)
[GitHub](https://github.com/alicecosta-analytics) · [Medium](https://medium.com/@alicecosta-analytics) · [LinkedIn](https://www.linkedin.com/in/alice-c-costa/)

## Licença

Código sob a licença MIT. Os dados vêm de fontes públicas do governo brasileiro e seguem os termos originais de cada fonte.
