"""
Fase 3 - Deteccao sistematica de valores atipicos de gasto por funcao (SICONFI/DCA).

Motivacao: Varginha declarou R$ 2,09 bi (2022) e R$ 1,99 bi (2023) na funcao Educacao,
contra cerca de R$ 0,1 bi nos demais anos, o que indica erro de declaracao. Este script
procura o mesmo padrao em todos os municipios e funcoes.

Criterio: para cada municipio e funcao, compara o gasto real de cada ano com a mediana
do proprio municipio naquela funcao em 2015-2025. E marcado como atipico o ano em que
    razao = gasto do ano / mediana do municipio >= LIMITE_RAZAO
    e gasto do ano >= PISO_REAIS (evita funcoes de valor irrisorio).
O mesmo criterio e aplicado ao gasto total do municipio.

Saidas:
    data/processed/anomalias_gasto.csv
    resumo no terminal: casos, impacto no total de Minas Gerais por ano

Rodar a partir da pasta do projeto:  python src/fase3_anomalias_gasto.py
"""
from pathlib import Path

import pandas as pd

PROC = Path("data/processed")
LIMITE_RAZAO = 5.0
PISO_REAIS = 1_000_000
pd.set_option("display.width", 170)
pd.set_option("display.max_columns", 20)

gf = pd.read_parquet(PROC / "gasto_funcao.parquet")
gf = gf[gf["ano"].between(2015, 2025)].copy()

# ----------------------------------------------------------------------------- por funcao
med = gf.groupby(["cod_ibge", "cod_funcao"])["valor_real"].transform("median")
gf["mediana_mun"] = med
gf["razao"] = gf["valor_real"] / med.where(med > 0)
atip = gf[(gf["razao"] >= LIMITE_RAZAO) & (gf["valor_real"] >= PISO_REAIS)].copy()
atip["excesso_real"] = atip["valor_real"] - atip["mediana_mun"]

# ----------------------------------------------------------------------------- gasto total
tot = gf.groupby(["cod_ibge", "municipio", "ano"], as_index=False)["valor_real"].sum()
tot["mediana_mun"] = tot.groupby("cod_ibge")["valor_real"].transform("median")
tot["razao"] = tot["valor_real"] / tot["mediana_mun"]
atip_tot = tot[(tot["razao"] >= 2.0) & (tot["valor_real"] >= PISO_REAIS)]

# ----------------------------------------------------------------------------- relatorio
cols = ["cod_ibge", "municipio", "ano", "cod_funcao", "funcao", "valor_real", "mediana_mun", "razao", "excesso_real"]
saida = atip[cols].sort_values("excesso_real", ascending=False)
saida.to_csv(PROC / "anomalias_gasto.csv", index=False)

fmt = {"valor_real": lambda v: f"{v / 1e6:,.1f}", "mediana_mun": lambda v: f"{v / 1e6:,.1f}",
       "excesso_real": lambda v: f"{v / 1e6:,.1f}", "razao": lambda v: f"{v:,.1f}"}

print("=" * 100)
print(f"1) Funcao-ano com gasto >= {LIMITE_RAZAO:.0f}x a mediana do proprio municipio (valores em R$ milhoes de 2025)")
print("=" * 100)
print(f"Casos: {len(saida)} | municipios: {saida['cod_ibge'].nunique()}")
print("\nCasos por funcao:")
print(saida.groupby("funcao").size().sort_values(ascending=False).to_string())
print("\nOs 25 maiores casos, por excesso em relacao a mediana:")
print(saida.head(25).to_string(index=False, formatters=fmt))

print("\n" + "=" * 100)
print("2) Municipio-ano com gasto TOTAL >= 2x a mediana do proprio municipio")
print("=" * 100)
print(atip_tot.sort_values("razao", ascending=False)
      .to_string(index=False, formatters={"valor_real": fmt["valor_real"], "mediana_mun": fmt["mediana_mun"],
                                          "razao": fmt["razao"]}))

print("\n" + "=" * 100)
print("3) Impacto no gasto total de Minas Gerais (R$ bilhoes de 2025)")
print("=" * 100)
total_mg = gf.groupby("ano")["valor_real"].sum()
excesso = saida.groupby("ano")["excesso_real"].sum().reindex(total_mg.index, fill_value=0)
imp = pd.DataFrame({"total_declarado": total_mg / 1e9, "excesso_atipico": excesso / 1e9})
imp["total_corrigido"] = imp["total_declarado"] - imp["excesso_atipico"]
imp["peso_%"] = 100 * imp["excesso_atipico"] / imp["total_declarado"]
imp["var_declarado_%"] = 100 * imp["total_declarado"].pct_change()
imp["var_corrigido_%"] = 100 * imp["total_corrigido"].pct_change()
print(imp.round(2).to_string())
print(f"\nLista completa salva em {PROC / 'anomalias_gasto.csv'}")
