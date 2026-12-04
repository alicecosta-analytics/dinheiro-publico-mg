# Where Does Public Money Go? Minas Gerais

[Português](README.md) · **English**

An end-to-end data science project on how the **853 municipalities of Minas Gerais, Brazil**, spend public money: where it goes, how it has changed since 2015, where it is heading, and what it does — and does not — explain about school performance.

**[▶ Open the interactive dashboard](https://dinheiro-publico-mg.streamlit.app/)** · **[📄 Read the article on Medium](https://medium.com/@alicecosta-analytics/does-spending-more-on-education-improve-student-performance-b4c04111b5c9)** · **[📑 Academic version (Portuguese, PDF)](docs/artigo/Costa_2026_Gasto-em-educacao-e-desempenho-escolar-MG.pdf)**

![Dashboard overview](docs/img/dashboard_resumo.png)

---

## Key findings

| | Finding |
|---|---|
| **How much** | Municipalities spent **R$ 134.8 billion** in 2025 (R$ 6,303 per inhabitant), **69% more than in 2015** after inflation. Health (32.0%) and education (23.2%) account for over half of it. Spending is projected to reach **R$ 145.5 billion in 2027** (80% interval: 130.8–160.1). |
| **Who spends more** | Municipalities with up to 5,000 inhabitants spend **1.7 times** more per inhabitant than the largest ones (median R$ 9,876 vs. R$ 5,737), driven by the fixed costs of running a local government. |
| **Where it grows** | Transport was the fastest-growing function (+164% in real terms), but **41% of that increase came from just five municipalities** — a concentrated rather than widespread shift. |
| **What spending buys** | After controlling for size, income and enrollment composition, a 10% increase in education spending **per student** is associated with **+0.005 IDEB points** (95% CI −0.012 to +0.022): statistically indistinguishable from zero. Among municipalities with similar spending, the top 10% outperform the bottom 10% by **1.2 points**. |
| **Spending profiles** | Four stable spending profiles emerge (K-means, stability ARI = 0.87), strongly associated with population size (Cramér's V = 0.40) and with whether the municipality runs its own pension scheme — an institutional feature rather than a yearly spending choice. |
| **Outliers** | **126 municipalities** perform consistently above (63) or below (63) the IDEB expected for their profile, identified with out-of-fold predictions and FDR-corrected tests. |

> These are **associations, not causal effects**. Caveats are listed [below](#limitations).

---

## What makes this analysis reliable

Three moments in the project where the method changed the conclusion — documented as numbered decisions in the project log:

1. **The denominator matters (D14).** Measured *per inhabitant*, education spending showed a significant **negative** association with school performance. Small municipalities have few students per inhabitant in the municipal school network, which distorts the comparison. Measured *per student*, using School Census enrollments, the effect vanished. The per-inhabitant result was kept as a robustness check to show the distortion.
2. **Catching a reporting error (D15).** One municipality reported total spending of R$ 7,230,114,743.40 — **identical to the cent in two consecutive years** and about 17 times its usual level, with every function inflated by the same factor. A systematic scan of all municipalities and functions confirmed it as the only case of this kind. Removing it lowered the estimated 2022 spending jump from +25% to +15%.
3. **Correcting for multiple testing (D16).** A first pass flagged 443 of 783 municipalities as "outliers". With only three to five observations per municipality and ~800 simultaneous tests, that was inflated. Using the *t* distribution, Benjamini-Hochberg correction and a minimum effect of 0.5 points reduced the list to 126.

---

## Research questions and methods

| | Question | Method |
|---|---|---|
| P1 | Where is the money spent? | Descriptive analysis by government function and population size; real and per-capita values |
| P2 | How has spending evolved, and where is it heading? | Naive, drift and damped exponential smoothing, compared on rolling-origin validation (MASE); prediction intervals |
| P3 | Is education spending associated with school performance (IDEB)? | OLS with controls, edition fixed effects and municipality-clustered standard errors; 7 robustness specifications |
| P4 | What spending profiles exist? | K-means on budget composition; *k* chosen by a rule fixed in advance (silhouette and bootstrap stability) |
| P5 | Which municipalities perform above or below expectations? | Gradient boosting with out-of-fold predictions (grouped cross-validation), SHAP, *t*-tests with FDR control |

---

## Data

| Source | Content | Access |
|---|---|---|
| [SICONFI — National Treasury](https://siconfi.tesouro.gov.br) | Annual Accounts Statement (DCA, Annex I-E): spending by function, 2014–2025 | API (10,236 requests, 2.3 million rows) |
| [IBGE — SIDRA](https://sidra.ibge.gov.br) | Population estimates, 2022 Census, municipal GDP, IPCA inflation | API |
| [IBGE — Localities and boundaries](https://servicodados.ibge.gov.br/api/docs) | Intermediate regions and municipal boundaries | API |
| [INEP — IDEB](https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb) | School performance index, municipal network | Manual download |
| [INEP — School Census](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/sinopses-estatisticas) | Enrollments by municipality and school network | Manual download |

Main data choices: **liquidated expenditure** (despesa liquidada), excluding intra-budget transfers; values in **2025 reais** (annual average IPCA); per-capita figures using IBGE estimates and the 2022 Census. Raw and processed data are not versioned; only small aggregates used by the dashboard are (`dashboard/dados/`).

---

## Repository structure

```
dinheiro-publico-mg/
├── src/                  # data collection, cleaning, validation and database
├── notebooks/            # analyses: 02 descriptive · 03 forecasting · 04 spending × IDEB
│                         #           05 outliers · 06 spending profiles
├── dashboard/            # Streamlit app and the aggregated data it reads
├── reports/figures/      # figures exported by the notebooks
├── data/                 # raw and processed data (not versioned)
└── requirements.txt
```

---

## How to reproduce

Requires Python 3.11+.

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (Linux/macOS: source .venv/bin/activate)
python -m pip install -r requirements.txt
```

Run in order from the project root:

| Step | Command | Notes |
|---|---|---|
| 1 | `python src/fase0_ibge.py` | Population, GDP and inflation (IBGE) |
| 2 | `python src/fase0_ideb.py` | Requires the IDEB files downloaded manually (see script header) |
| 3 | `python src/fase1_baixar_siconfi.py` | ~7.5 hours; resumable if interrupted |
| 4 | `python src/fase1_transformar.py` | Cleaning, validation, deflation, per-capita values, error exclusion |
| 5 | `python src/fase1_banco.py` | Builds the SQLite database |
| 6 | `python src/fase3_matriculas.py` | Requires the School Census synopses downloaded manually |
| 7 | Notebooks `02` to `06`, in order | Each one saves the tables used by the next steps |
| 8 | `python src/fase4_dados_dashboard.py` | Aggregates for the dashboard and IBGE boundaries |
| 9 | `streamlit run dashboard/app.py` | Opens the dashboard locally |

`fase0_siconfi.py` and scripts named `*diagnostico*`, `*inspecionar*` and `*verificar*` are diagnostic checks and are not required to reproduce the results.

---

## Limitations

- Results describe **associations**; unobserved factors (such as parents' education) may drive both spending and performance.
- In 2022 the population base changes to the 2022 Census, which counted fewer inhabitants than previous estimates; per-capita comparisons between 2021 and 2022 should be read with care.
- Spending per student uses all basic-education enrollments in the municipal network (including daycare and adult education), while IDEB evaluates only primary schooling.
- Some small municipalities show IDEB changes of more than 2 points between editions; these are flagged throughout.
- Spending profiles are regions of a continuum (silhouette = 0.16), not sharply separated groups.

---

## Tech stack

Python · pandas · SQLite · statsmodels · scikit-learn · SHAP · Altair · Streamlit · matplotlib

## Author

**Alice Costa** — Data Science & Statistics (postgraduate degree, UFMG)
[GitHub](https://github.com/alicecosta-analytics) · [Medium](https://medium.com/@alicecosta-analytics) · [LinkedIn](https://www.linkedin.com/in/alice-c-costa/)

## License

Code released under the MIT License. Data come from public Brazilian government sources and remain subject to their original terms.
