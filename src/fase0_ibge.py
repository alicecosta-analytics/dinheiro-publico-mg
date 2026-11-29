"""
Fase 0 - Diagnostico das bases do IBGE (API SIDRA).

Baixa e salva em data/raw/ibge/:
  - populacao estimada dos municipios de MG (tabela 6579)
  - PIB dos municipios de MG, a precos correntes (tabela 5938)
  - IPCA, numero-indice mensal do Brasil (tabela 1737)

Rodar a partir da pasta do projeto:  python src/fase0_ibge.py
"""
from pathlib import Path

import pandas as pd
import requests

SIDRA = "https://apisidra.ibge.gov.br/values"
RAW = Path("data/raw/ibge")
RAW.mkdir(parents=True, exist_ok=True)

CONSULTAS = {
    # nome: (caminho na API SIDRA, descricao)
    "populacao": ("t/6579/n6/in%20n3%2031/v/all/p/all", "Populacao estimada, municipios de MG"),
    "pib": ("t/5938/n6/in%20n3%2031/v/37/p/all", "PIB a precos correntes, municipios de MG"),
    "ipca": ("t/1737/n1/all/v/2266/p/all", "IPCA, numero-indice mensal, Brasil"),
}


def sidra(caminho: str) -> pd.DataFrame:
    """A API devolve uma lista: a primeira linha traz os nomes das colunas."""
    resp = requests.get(f"{SIDRA}/{caminho}", timeout=300)
    resp.raise_for_status()
    dados = resp.json()
    df = pd.DataFrame(dados[1:])
    df.columns = list(dados[0].values())
    return df


for nome, (caminho, descricao) in CONSULTAS.items():
    print("\n" + "=" * 70 + f"\n{descricao}\n" + "=" * 70)
    df = sidra(caminho)
    df.to_parquet(RAW / f"{nome}.parquet", index=False)
    print(f"Linhas: {len(df)}")
    print("Colunas:", list(df.columns))
    col_periodo = [c for c in df.columns if c.startswith(("Ano", "Mês"))]
    if col_periodo:
        periodos = sorted(df[col_periodo[0]].unique())
        print(f"Periodos: {periodos[0]} a {periodos[-1]} ({len(periodos)} no total)")
        if nome == "populacao":
            print("Anos disponiveis:", periodos)
    print(df.head(3).to_string(index=False))

print("\nPronto. Copie e me envie tudo o que apareceu acima.")
