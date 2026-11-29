"""
Fase 1 - Download completo do Anexo I-E da DCA (despesa por funcao) no SICONFI.

853 municipios de Minas x 12 anos (2014 a 2025) = cerca de 10 mil consultas a API.
Leva algumas horas: o ideal e deixar rodando a noite.

O script pode ser interrompido e retomado a qualquer momento:
  - cada municipio-ano e salvo num arquivo proprio em data/raw/siconfi/dca_ie/;
  - ao recomecar, pula o que ja foi baixado;
  - municipio-ano sem dados fica registrado em sem_dados.csv, para nao perguntar de novo;
  - falhas de conexao ficam em falhas.csv e sao tentadas de novo na proxima execucao.

Ao terminar tudo, junta os arquivos em data/raw/siconfi/dca_ie_mg.parquet
e mostra um resumo para conferirmos.

Rodar a partir da pasta do projeto:  python src/fase1_baixar_siconfi.py
"""
import time
from pathlib import Path

import pandas as pd
import requests

BASE = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt"
ANEXO = "DCA-Anexo I-E"
ANOS = range(2014, 2026)
RAIZ = Path("data/raw/siconfi")
PASTA = RAIZ / "dca_ie"
PASTA.mkdir(parents=True, exist_ok=True)
SEM_DADOS = RAIZ / "sem_dados.csv"
FALHAS = RAIZ / "falhas.csv"
PAUSA = 0.3  # segundos entre consultas, para nao sobrecarregar a API


def baixar(params: dict) -> pd.DataFrame:
    """Baixa todas as paginas de uma consulta, com ate 3 tentativas."""
    itens, offset = [], 0
    while True:
        for tentativa in range(3):
            try:
                resp = requests.get(f"{BASE}/dca", params={**params, "offset": offset}, timeout=120)
                resp.raise_for_status()
                break
            except requests.RequestException:
                if tentativa == 2:
                    raise
                time.sleep(5 * (tentativa + 1))
        dados = resp.json()
        lote = dados.get("items", [])
        itens.extend(lote)
        if not dados.get("hasMore") or not lote:
            return pd.DataFrame(itens)
        offset += len(lote)


def ler_registro(caminho: Path) -> set:
    if not caminho.exists():
        return set()
    df = pd.read_csv(caminho)
    return set(zip(df["cod_ibge"], df["ano"]))


def anotar(caminho: Path, cod: int, ano: int, extra: str = "") -> None:
    novo = not caminho.exists()
    with open(caminho, "a", encoding="utf-8") as f:
        if novo:
            f.write("cod_ibge,ano,detalhe\n")
        f.write(f"{cod},{ano},{extra}\n")


entes = pd.read_parquet(RAIZ / "entes_mg.parquet")
codigos = sorted(entes["cod_ibge"].astype(int))
sem_dados = ler_registro(SEM_DADOS)
if FALHAS.exists():
    FALHAS.unlink()  # falhas antigas sao tentadas de novo

pendentes = [(c, a) for c in codigos for a in ANOS
             if not (PASTA / f"{c}_{a}.parquet").exists() and (c, a) not in sem_dados]
total = len(codigos) * len(ANOS)
print(f"Total: {total} municipio-anos | ja resolvidos: {total - len(pendentes)} | pendentes: {len(pendentes)}")

inicio = time.time()
for i, (cod, ano) in enumerate(pendentes, start=1):
    try:
        df = baixar({"an_exercicio": ano, "id_ente": cod, "no_anexo": ANEXO})
        if df.empty:
            anotar(SEM_DADOS, cod, ano)
        else:
            df.to_parquet(PASTA / f"{cod}_{ano}.parquet", index=False)
    except Exception as erro:  # registra e segue; sera tentado na proxima execucao
        anotar(FALHAS, cod, ano, type(erro).__name__)
    time.sleep(PAUSA)
    if i % 100 == 0 or i == len(pendentes):
        minutos = (time.time() - inicio) / 60
        restante = minutos / i * (len(pendentes) - i)
        print(f"  {i}/{len(pendentes)} | {minutos:.0f} min decorridos | cerca de {restante:.0f} min restantes")

n_falhas = len(pd.read_csv(FALHAS)) if FALHAS.exists() else 0
if n_falhas:
    raise SystemExit(f"\n{n_falhas} consultas falharam. Rode o script de novo para tentar so essas.")

# Juntar tudo e conferir -------------------------------------------------------
print("\nJuntando os arquivos...")
completo = pd.concat([pd.read_parquet(p) for p in sorted(PASTA.glob("*.parquet"))], ignore_index=True)
completo.to_parquet(RAIZ / "dca_ie_mg.parquet", index=False)

print(f"Linhas: {len(completo):,} | municipios: {completo['cod_ibge'].nunique()} | anos: {sorted(completo['exercicio'].unique())}")
print("\nMunicipios com dados, por ano:")
print(completo.groupby("exercicio")["cod_ibge"].nunique().to_string())
print("\nMunicipio-anos sem dados (nao entregaram a DCA ou anexo vazio):", len(ler_registro(SEM_DADOS)))
print("\nValores da coluna 'rotulo':")
print(completo["rotulo"].value_counts().head(10).to_string())
print("\nContas que mencionam 'Intra':")
print(completo.loc[completo["conta"].str.contains("Intra", case=False, na=False), "conta"].value_counts().to_string())
print("\nPronto. Copie e me envie o resumo acima.")
