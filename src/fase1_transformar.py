"""
Fase 1 - Transformacao: dos dados brutos ao painel municipio-ano-funcao.

Regras aplicadas (decisoes do roteiro):
  D2  despesa liquidada
  D3  funcao extraida do texto da conta; totais so com as linhas de funcao (2 digitos)
  D4  populacao: estimativas do IBGE; 2022 pelo Censo; 2023 interpolada entre 2022 e 2024
  D5  valores reais pelo IPCA medio anual, a precos medios de 2025
  D10 so o bloco "Exceto Intraorcamentarias" (linhas antes do cabecalho "Intraorcamentarias")

Saidas em data/processed/:
  gasto_funcao.parquet     municipio x ano x funcao (nominal, real, per capita real)
  gasto_subfuncao.parquet  municipio x ano x subfuncao (para detalhes no painel)
  municipio_ano.parquet    municipio x ano (populacao, PIB, PIB per capita, gasto total)
  log_validacao.csv        municipio-anos em que a soma das funcoes nao bate com o total

Rodar a partir da pasta do projeto:  python src/fase1_transformar.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
import requests

RAW = Path("data/raw")
OUT = Path("data/processed")
OUT.mkdir(parents=True, exist_ok=True)
ANO_BASE = 2025


def secao(titulo):
    print("\n" + "=" * 70 + f"\n{titulo}\n" + "=" * 70)


# 1. Despesa por funcao ---------------------------------------------------------
secao("1. Despesa liquidada por funcao (SICONFI)")
dca = pd.read_parquet(RAW / "siconfi/dca_ie_mg.parquet")
dca["ordem"] = np.arange(len(dca))  # ordem original das linhas, vinda da API
liq = dca[dca["coluna"] == "Despesas Liquidadas"].copy()  # D2

# D10: dentro de cada municipio-ano, as linhas depois do cabecalho "Intraorcamentarias" sao do bloco intra
liq = liq.sort_values(["cod_ibge", "exercicio", "ordem"])
eh_cab_intra = liq["conta"].str.match(r"^Despesas \(?Intraor", na=False)
liq["bloco_intra"] = eh_cab_intra.groupby([liq["cod_ibge"], liq["exercicio"]]).cumsum() > 0
exceto = liq[~liq["bloco_intra"]]

# Total declarado no cabecalho "Exceto Intraorcamentarias"
cab_exceto = exceto[exceto["conta"].str.contains("Exceto Intraor", na=False)]
total_cab = cab_exceto.groupby(["cod_ibge", "exercicio"])["valor"].sum().rename("total_cabecalho")

# D3: funcoes (2 digitos) e subfuncoes (2.3 digitos), extraidas do texto
f = exceto["conta"].str.extract(r"^(?P<cod_funcao>\d{2}) - (?P<funcao>.+)$")
funcoes = exceto.join(f, how="inner").dropna(subset=["cod_funcao"])
gasto_funcao = (funcoes.groupby(["cod_ibge", "exercicio", "cod_funcao", "funcao"], as_index=False)["valor"].sum()
                       .rename(columns={"exercicio": "ano", "valor": "valor_nominal"}))

s = exceto["conta"].str.extract(r"^(?P<cod_funcao>\d{2})\.(?P<cod_subfuncao>\d{3}) - (?P<subfuncao>.+)$")
subf = exceto.join(s, how="inner").dropna(subset=["cod_subfuncao"])
gasto_subfuncao = (subf.groupby(["cod_ibge", "exercicio", "cod_funcao", "cod_subfuncao", "subfuncao"], as_index=False)["valor"].sum()
                       .rename(columns={"exercicio": "ano", "valor": "valor_nominal"}))

# Validacao: soma das funcoes = total do cabecalho?
soma = gasto_funcao.groupby(["cod_ibge", "ano"])["valor_nominal"].sum().rename("soma_funcoes")
val = pd.concat([soma, total_cab.rename_axis(["cod_ibge", "ano"])], axis=1)
val["diferenca"] = val["soma_funcoes"] - val["total_cabecalho"]
problemas = val[val["diferenca"].abs() > 1].reset_index()
problemas.to_csv(OUT / "log_validacao.csv", index=False)
print(f"Municipio-anos com despesa liquidada: {len(val)}")
print(f"Soma das funcoes difere do total em mais de R$ 1: {len(problemas)}")
if len(problemas):
    print(problemas.head(10).to_string(index=False))
print(f"Funcoes distintas: {gasto_funcao['cod_funcao'].nunique()}")
print(gasto_funcao.groupby(["cod_funcao", "funcao"]).size().rename("linhas").to_string())

# D15: exclusao de municipio-anos com erro de declaracao evidente.
# Criterio: gasto total do ano >= 5x a mediana do proprio municipio no periodo.
# Detectado na Fase 3 (Varginha 2022-2023, ~14x, todas as funcoes infladas).
LIMITE_EXCLUSAO = 5.0
tot_ma = gasto_funcao.groupby(["cod_ibge", "ano"], as_index=False)["valor_nominal"].sum()
tot_ma["mediana_mun"] = tot_ma.groupby("cod_ibge")["valor_nominal"].transform("median")
tot_ma["razao"] = tot_ma["valor_nominal"] / tot_ma["mediana_mun"]
excluir = tot_ma[tot_ma["razao"] >= LIMITE_EXCLUSAO][["cod_ibge", "ano", "valor_nominal", "mediana_mun", "razao"]]
excluir.assign(motivo="D15: gasto total >= 5x a mediana do municipio").to_csv(OUT / "exclusoes_d15.csv", index=False)
chave = ["cod_ibge", "ano"]
gasto_funcao = gasto_funcao.merge(excluir[chave], on=chave, how="left", indicator=True)
gasto_funcao = gasto_funcao[gasto_funcao["_merge"] == "left_only"].drop(columns="_merge")
gasto_subfuncao = gasto_subfuncao.merge(excluir[chave], on=chave, how="left", indicator=True)
gasto_subfuncao = gasto_subfuncao[gasto_subfuncao["_merge"] == "left_only"].drop(columns="_merge")
print(f"\nD15 - municipio-anos excluidos por erro de declaracao: {len(excluir)}")
if len(excluir):
    print(excluir.round(1).to_string(index=False))

# 2. Populacao ------------------------------------------------------------------
secao("2. Populacao (IBGE)")
pop = pd.read_parquet(RAW / "ibge/populacao.parquet")
pop = pd.DataFrame({"cod_ibge": pop["Município (Código)"].astype(int),
                    "ano": pop["Ano"].astype(int),
                    "populacao": pd.to_numeric(pop["Valor"], errors="coerce")})

censo_arq = RAW / "ibge/censo2022.parquet"
if not censo_arq.exists():
    print("Baixando a populacao do Censo 2022 (SIDRA, tabela 4709)...")
    resp = requests.get("https://apisidra.ibge.gov.br/values/t/4709/n6/in%20n3%2031/v/93/p/all", timeout=300)
    resp.raise_for_status()
    js = resp.json()
    censo = pd.DataFrame(js[1:])
    censo.columns = list(js[0].values())
    censo.to_parquet(censo_arq, index=False)
censo = pd.read_parquet(censo_arq)
print("Censo 2022 - colunas:", list(censo.columns), "| linhas:", len(censo))
censo = pd.DataFrame({"cod_ibge": censo["Município (Código)"].astype(int), "ano": 2022,
                      "populacao": pd.to_numeric(censo["Valor"], errors="coerce")})
pop = pd.concat([pop[pop["ano"] != 2022], censo], ignore_index=True)

# D4: 2023 interpolada entre 2022 e 2024
largo = pop.pivot(index="cod_ibge", columns="ano", values="populacao")
largo[2023] = ((largo[2022] + largo[2024]) / 2).round()  # pessoas inteiras
pop = largo.stack().rename("populacao").reset_index()
anos_proj = range(2014, 2026)
faltando = pop[pop["ano"].isin(anos_proj)].groupby("ano")["populacao"].count()
print("Municipios com populacao por ano (2014 a 2025):")
print(faltando.to_string())

# 3. IPCA e PIB -----------------------------------------------------------------
secao("3. IPCA medio anual e PIB")
ipca = pd.read_parquet(RAW / "ibge/ipca.parquet")
ipca = pd.DataFrame({"mes": ipca["Mês (Código)"].astype(str), "indice": pd.to_numeric(ipca["Valor"], errors="coerce")})
ipca["ano"] = ipca["mes"].str[:4].astype(int)
ipca_ano = ipca.groupby("ano")["indice"].mean()
fator = (ipca_ano[ANO_BASE] / ipca_ano).rename("fator_real")  # D5
print(f"Fator para precos de {ANO_BASE} (multiplica o valor nominal):")
print(fator.loc[2014:2025].round(4).to_string())

pib = pd.read_parquet(RAW / "ibge/pib.parquet")
pib = pd.DataFrame({"cod_ibge": pib["Município (Código)"].astype(int), "ano": pib["Ano"].astype(int),
                    "pib_mil": pd.to_numeric(pib["Valor"], errors="coerce")})

# 4. Montagem -------------------------------------------------------------------
secao("4. Paineis finais")
entes = pd.read_parquet(RAW / "siconfi/entes_mg.parquet")[["cod_ibge", "ente"]].rename(columns={"ente": "municipio"})
entes["cod_ibge"] = entes["cod_ibge"].astype(int)


def enriquecer(df):
    df = df.copy()
    df["cod_ibge"] = df["cod_ibge"].astype(int)
    df = df.merge(entes, on="cod_ibge", how="left").merge(pop, on=["cod_ibge", "ano"], how="left")
    df = df.merge(fator, left_on="ano", right_index=True, how="left")
    df["valor_real"] = df["valor_nominal"] * df["fator_real"]
    df["per_capita_real"] = df["valor_real"] / df["populacao"]
    return df


gasto_funcao = enriquecer(gasto_funcao)
gasto_subfuncao = enriquecer(gasto_subfuncao)
gasto_funcao.to_parquet(OUT / "gasto_funcao.parquet", index=False)
gasto_subfuncao.to_parquet(OUT / "gasto_subfuncao.parquet", index=False)

mun_ano = (gasto_funcao.groupby(["cod_ibge", "municipio", "ano", "populacao"], as_index=False)
                        [["valor_nominal", "valor_real"]].sum()
                        .rename(columns={"valor_nominal": "gasto_total_nominal", "valor_real": "gasto_total_real"}))
mun_ano = mun_ano.merge(pib, on=["cod_ibge", "ano"], how="left")
mun_ano["pib_per_capita"] = mun_ano["pib_mil"] * 1000 / mun_ano["populacao"]
mun_ano["gasto_total_per_capita_real"] = mun_ano["gasto_total_real"] / mun_ano["populacao"]
mun_ano.to_parquet(OUT / "municipio_ano.parquet", index=False)

print(f"gasto_funcao:    {len(gasto_funcao):,} linhas")
print(f"gasto_subfuncao: {len(gasto_subfuncao):,} linhas")
print(f"municipio_ano:   {len(mun_ano):,} linhas")
print(f"Linhas sem populacao: {gasto_funcao['populacao'].isna().sum()}")

secao("5. Conferencia rapida: Minas Gerais, 2025, gasto real per capita por funcao")
mg25 = gasto_funcao[gasto_funcao["ano"] == ANO_BASE]
resumo = (mg25.groupby("funcao")["valor_real"].sum() / mun_ano.loc[mun_ano["ano"] == ANO_BASE, "populacao"].sum())
total = resumo.sum()
tabela = pd.DataFrame({"R$ por habitante": resumo.round(0), "% do total": (100 * resumo / total).round(1)})
print(tabela.sort_values("R$ por habitante", ascending=False).head(12).to_string())
print(f"\nTotal: R$ {total:,.0f} por habitante")
print("\nPronto. Copie e me envie tudo o que apareceu acima.")
