"""
Fase 0 - Diagnostico do SICONFI (Tesouro Nacional).

O que este script faz:
  1. Lista os entes de Minas Gerais e confere se sao 853 municipios.
  2. Baixa a DCA (contas anuais) de Belo Horizonte de um ano, com todos os anexos,
     para descobrirmos o nome exato do anexo de despesas por funcao e as colunas.
  3. Testa a cobertura: para alguns municipios de portes diferentes, verifica em
     quais anos ha dados de despesa por funcao.

Rodar a partir da pasta do projeto:  python src/fase0_siconfi.py
Saidas em data/raw/siconfi/ (fora do Git).
"""
import time
from pathlib import Path

import pandas as pd
import requests

BASE = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt"
RAW = Path("data/raw/siconfi")
RAW.mkdir(parents=True, exist_ok=True)

ANO_TESTE = 2023
COD_BH = 3106200
ANOS_COBERTURA = range(2013, 2026)


def baixar(endpoint: str, params: dict) -> pd.DataFrame:
    """Baixa todas as paginas de um endpoint da API (a API devolve em blocos)."""
    itens, offset = [], 0
    while True:
        resp = requests.get(f"{BASE}/{endpoint}", params={**params, "offset": offset}, timeout=120)
        resp.raise_for_status()
        dados = resp.json()
        lote = dados.get("items", [])
        itens.extend(lote)
        if not dados.get("hasMore") or not lote:
            break
        offset += len(lote)
        time.sleep(1)  # pausa curta para nao sobrecarregar a API
    return pd.DataFrame(itens)


def secao(titulo: str) -> None:
    print("\n" + "=" * 70 + f"\n{titulo}\n" + "=" * 70)


# 1. Entes de Minas Gerais ---------------------------------------------------
secao("1. Entes de Minas Gerais")
entes = baixar("entes", {})
print("Colunas da lista de entes:", list(entes.columns))
mg = entes[(entes["uf"] == "MG") & (entes["esfera"] == "M")].copy()
print(f"Municipios de MG na lista: {len(mg)} (esperado: 853)")
mg.to_parquet(RAW / "entes_mg.parquet", index=False)

# 2. DCA completa de BH para descobrir anexos e colunas ----------------------
secao(f"2. DCA de Belo Horizonte, {ANO_TESTE}, todos os anexos")
dca_bh = baixar("dca", {"an_exercicio": ANO_TESTE, "id_ente": COD_BH})
dca_bh.to_parquet(RAW / f"dca_bh_{ANO_TESTE}.parquet", index=False)
print("Colunas da DCA:", list(dca_bh.columns))
print("\nAnexos encontrados (linhas por anexo):")
print(dca_bh["anexo"].value_counts().to_string())

anexos_funcao = [a for a in dca_bh["anexo"].unique() if "I-E" in str(a)]
if not anexos_funcao:
    raise SystemExit("\nNao encontrei um anexo com 'I-E' no nome. Me mande a lista de anexos acima.")
ANEXO = anexos_funcao[0]
print(f"\nAnexo de despesas por funcao: {ANEXO!r}")

ie = dca_bh[dca_bh["anexo"] == ANEXO]
print("\nColunas (estagios da despesa) neste anexo:")
print(ie["coluna"].value_counts().to_string())
print("\nPrimeiras contas (funcoes e subfuncoes):")
print(ie[["cod_conta", "conta"]].drop_duplicates().head(40).to_string(index=False))

# 3. Cobertura por ano em municipios de portes diferentes --------------------
secao("3. Cobertura por ano (despesa por funcao)")
amostra = mg.sort_values("populacao")
codigos = {
    "Belo Horizonte": COD_BH,
    "menor municipio": int(amostra.iloc[0]["cod_ibge"]),
    "municipio mediano": int(amostra.iloc[len(amostra) // 2]["cod_ibge"]),
}
print("Municipios testados:", codigos)

linhas = []
for nome, cod in codigos.items():
    for ano in ANOS_COBERTURA:
        try:
            df = baixar("dca", {"an_exercicio": ano, "id_ente": cod, "no_anexo": ANEXO})
            n = len(df)
        except requests.HTTPError as erro:
            n = f"erro {erro.response.status_code}"
        linhas.append({"municipio": nome, "ano": ano, "linhas": n})
        print(f"  {nome:18} {ano}: {n}")

cobertura = pd.DataFrame(linhas).pivot(index="ano", columns="municipio", values="linhas")
print("\nResumo (numero de linhas por ano; vazio ou 0 = sem dados):")
print(cobertura.to_string())
cobertura.to_csv(RAW / "cobertura_teste.csv")
print("\nPronto. Copie e me envie tudo o que apareceu acima.")
