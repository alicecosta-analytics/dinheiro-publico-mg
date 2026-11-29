"""
Fase 1 - IDEB em formato longo e carga do banco SQLite.

1. Transforma o IDEB (uma coluna por edicao) em formato longo: municipio x etapa x edicao,
   so a rede municipal (D7).
2. Carrega todas as tabelas processadas em data/dinheiro_mg.db.
3. Roda tres consultas de conferencia.

Rodar a partir da pasta do projeto:  python src/fase1_banco.py
"""
import sqlite3
from pathlib import Path

import pandas as pd

RAW = Path("data/raw/inep")
PROC = Path("data/processed")
BANCO = Path("data/dinheiro_mg.db")


def secao(titulo):
    print("\n" + "=" * 70 + f"\n{titulo}\n" + "=" * 70)


# 1. IDEB em formato longo ------------------------------------------------------
secao("1. IDEB da rede municipal em formato longo")
partes = []
for etapa in ["anos_iniciais", "anos_finais"]:
    df = pd.read_parquet(RAW / f"ideb_{etapa}_mg.parquet")
    df = df[df["REDE"].astype(str).str.strip().str.lower() == "municipal"]
    longo = df.melt(id_vars=["CO_MUNICIPIO"],
                    value_vars=[c for c in df.columns if c.startswith(("VL_OBSERVADO_", "VL_INDICADOR_REND_", "VL_NOTA_MEDIA_"))],
                    var_name="variavel", value_name="valor")
    longo["ano"] = longo["variavel"].str[-4:].astype(int)
    longo["medida"] = longo["variavel"].str[:-5].map({
        "VL_OBSERVADO": "ideb", "VL_INDICADOR_REND": "rendimento", "VL_NOTA_MEDIA": "nota_saeb"})
    tabela = longo.pivot_table(index=["CO_MUNICIPIO", "ano"], columns="medida", values="valor").reset_index()
    tabela.insert(1, "etapa", etapa)
    partes.append(tabela)

ideb = pd.concat(partes, ignore_index=True).rename(columns={"CO_MUNICIPIO": "cod_ibge"})
ideb["cod_ibge"] = ideb["cod_ibge"].astype(int)
ideb = ideb.dropna(subset=["ideb"])
ideb.to_parquet(PROC / "ideb.parquet", index=False)
print(ideb.groupby(["etapa", "ano"]).size().unstack(0).to_string())

# 2. Banco SQLite -----------------------------------------------------------------
secao("2. Carga do banco SQLite")
tabelas = {
    "gasto_funcao": pd.read_parquet(PROC / "gasto_funcao.parquet"),
    "gasto_subfuncao": pd.read_parquet(PROC / "gasto_subfuncao.parquet"),
    "municipio_ano": pd.read_parquet(PROC / "municipio_ano.parquet"),
    "ideb": ideb,
}
municipio = tabelas["municipio_ano"][["cod_ibge", "municipio"]].drop_duplicates()
tabelas["municipio"] = municipio

if BANCO.exists():
    BANCO.unlink()
with sqlite3.connect(BANCO) as con:
    for nome, df in tabelas.items():
        if nome != "municipio":
            df = df.drop(columns=["municipio"], errors="ignore")  # nome do municipio fica so na tabela municipio
        df.to_sql(nome, con, index=False)
        print(f"  {nome:16} {len(df):>9,} linhas")
    con.execute("CREATE INDEX ix_gf ON gasto_funcao (cod_ibge, ano, cod_funcao)")
    con.execute("CREATE INDEX ix_gs ON gasto_subfuncao (cod_ibge, ano, cod_funcao)")
    con.execute("CREATE INDEX ix_ma ON municipio_ano (cod_ibge, ano)")
    con.execute("CREATE INDEX ix_id ON ideb (cod_ibge, etapa, ano)")

# 3. Consultas de conferencia -----------------------------------------------------
secao("3. Conferencias no banco")
with sqlite3.connect(BANCO) as con:
    print("Gasto real per capita em educacao e IDEB dos anos iniciais, 2023, cinco maiores municipios:")
    print(pd.read_sql("""
        SELECT m.municipio, ma.populacao,
               ROUND(g.per_capita_real) AS educacao_per_capita,
               i.ideb AS ideb_anos_iniciais_2023
        FROM municipio_ano ma
        JOIN municipio m      ON m.cod_ibge = ma.cod_ibge
        JOIN gasto_funcao g   ON g.cod_ibge = ma.cod_ibge AND g.ano = ma.ano AND g.cod_funcao = '12'
        LEFT JOIN ideb i      ON i.cod_ibge = ma.cod_ibge AND i.ano = 2023 AND i.etapa = 'anos_iniciais'
        WHERE ma.ano = 2023
        ORDER BY ma.populacao DESC
        LIMIT 5
    """, con).to_string(index=False))

    print("\nGasto total real per capita (media entre municipios), por ano:")
    print(pd.read_sql("""
        SELECT ano, COUNT(*) AS municipios, ROUND(AVG(gasto_total_per_capita_real)) AS media
        FROM municipio_ano GROUP BY ano ORDER BY ano
    """, con).to_string(index=False))

print("\nPronto. Copie e me envie tudo o que apareceu acima.")
