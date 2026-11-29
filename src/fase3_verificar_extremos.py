"""
Fase 3 - Verificacao dos valores extremos antes da P5.

1) IDEB dos anos iniciais (rede municipal): os 5 maiores valores, com a nota SAEB
   padronizada e o indicador de rendimento. Por construcao, IDEB = nota x rendimento;
   a coluna 'ideb_recalc' confere essa identidade.
2) Gasto real em educacao por aluno: os 5 maiores valores municipio-ano, com o gasto e
   as matriculas que o compoem, e a serie 2015-2024 de cada municipio para distinguir
   um valor pontual de um padrao persistente.

Rodar a partir da pasta do projeto:  python src/fase3_verificar_extremos.py
"""
from pathlib import Path

import pandas as pd

PROC = Path("data/processed")
pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 20)

ideb = pd.read_parquet(PROC / "ideb.parquet")
gf = pd.read_parquet(PROC / "gasto_funcao.parquet")
ma = pd.read_parquet(PROC / "municipio_ano.parquet")
mat = pd.read_parquet(PROC / "matriculas.parquet")
nomes = ma[["cod_ibge", "municipio"]].drop_duplicates()

# ----------------------------------------------------------------------------- 1) IDEB
ai = ideb[ideb["etapa"] == "anos_iniciais"].merge(nomes, on="cod_ibge", how="left")
ai["ideb_recalc"] = (ai["nota_saeb"] * ai["rendimento"]).round(1)
topo = ai.nlargest(5, "ideb")
print("=" * 90)
print("1) Maiores IDEB - anos iniciais, rede municipal")
print("=" * 90)
print(topo[["cod_ibge", "municipio", "ano", "ideb", "nota_saeb", "rendimento", "ideb_recalc"]].to_string(index=False))

print("\nSerie historica desses municipios (anos iniciais):")
serie = (ai[ai["cod_ibge"].isin(topo["cod_ibge"])]
         .pivot_table(index=["cod_ibge", "municipio"], columns="ano", values="ideb"))
print(serie.to_string())

print("\nDistribuicao do IDEB por edicao (referencia):")
print(ai.groupby("ano")["ideb"].describe(percentiles=[0.5, 0.99])[["count", "50%", "99%", "max"]].round(2).to_string())

# ----------------------------------------------------------------------------- 2) Gasto por aluno
educ = (gf[gf["cod_funcao"] == "12"][["cod_ibge", "ano", "valor_real"]]
        .merge(mat[["cod_ibge", "ano", "mat_municipal", "mat_total"]], on=["cod_ibge", "ano"], how="inner")
        .merge(ma[["cod_ibge", "ano", "populacao"]], on=["cod_ibge", "ano"], how="left")
        .merge(nomes, on="cod_ibge", how="left"))
educ["gasto_aluno"] = educ["valor_real"] / educ["mat_municipal"]
educ["gasto_mi"] = educ["valor_real"] / 1e6

topo_g = educ.nlargest(5, "gasto_aluno")
print("\n" + "=" * 90)
print("2) Maiores gastos reais em educacao por aluno da rede municipal (municipio-ano)")
print("=" * 90)
print(topo_g[["cod_ibge", "municipio", "ano", "gasto_mi", "mat_municipal", "mat_total", "populacao", "gasto_aluno"]]
      .round({"gasto_mi": 2, "gasto_aluno": 0}).to_string(index=False))

for cod in topo_g["cod_ibge"].unique():
    s = educ[educ["cod_ibge"] == cod].sort_values("ano")
    print(f"\nSerie de {s['municipio'].iloc[0]} ({cod}):")
    print(s[["ano", "gasto_mi", "mat_municipal", "gasto_aluno"]].round({"gasto_mi": 2, "gasto_aluno": 0})
          .to_string(index=False))

print("\nDistribuicao do gasto por aluno por ano (referencia):")
print(educ.groupby("ano")["gasto_aluno"].describe(percentiles=[0.5, 0.99])[["count", "50%", "99%", "max"]]
      .round(0).to_string())
