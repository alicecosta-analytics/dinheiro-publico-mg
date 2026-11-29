"""
Fase 0 - Diagnostico do IDEB (INEP).

Nao ha API oficial do IDEB, mas o INEP publica os arquivos num endereco fixo.
Este script:
  1. Baixa os resultados por municipio (anos iniciais e anos finais, edicao 2025),
     que trazem a serie historica completa desde 2005.
  2. Abre a planilha, encontra o cabecalho e filtra Minas Gerais.
  3. Mostra as colunas, as redes de ensino e quantos municipios tem IDEB em cada edicao.

Rodar a partir da pasta do projeto:  python src/fase0_ideb.py
Saidas em data/raw/inep/ (fora do Git).
"""
import time
import zipfile
from pathlib import Path

import pandas as pd
import requests

RAW = Path("data/raw/inep")
RAW.mkdir(parents=True, exist_ok=True)

URL = "https://download.inep.gov.br/ideb/resultados/divulgacao_{etapa}_municipios_2025.zip"
ETAPAS = {"anos_iniciais": "Anos iniciais", "anos_finais": "Anos finais"}


CABECALHO = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}


def baixar_zip(etapa: str) -> Path:
    """Baixa o zip, com 3 tentativas. Se o arquivo ja estiver na pasta, nao baixa de novo."""
    destino = RAW / f"ideb_{etapa}_municipios_2025.zip"
    # Aceita o arquivo com qualquer nome que contenha a etapa (ex.: o nome original do INEP)
    existentes = sorted(RAW.rglob(f"*{etapa}*municipios*2025*.zip"))
    if existentes:
        print(f"Usando o arquivo ja existente: {existentes[0]}")
        return existentes[0]
    print("Arquivos encontrados em data/raw/inep:", [p.name for p in RAW.iterdir()])
    url = URL.format(etapa=etapa)
    for tentativa in range(1, 4):
        try:
            print(f"Baixando {destino.name} (tentativa {tentativa})...")
            resp = requests.get(url, headers=CABECALHO, timeout=300)
            resp.raise_for_status()
            destino.write_bytes(resp.content)
            return destino
        except requests.RequestException as erro:
            print(f"  Falhou: {type(erro).__name__}")
            time.sleep(5)
    raise SystemExit(
        f"\nO site do INEP recusou o download pelo script.\n"
        f"Baixe pelo navegador:\n  {url}\n"
        f"e salve como:\n  {destino.resolve()}\n"
        f"Depois rode o script de novo: ele vai usar o arquivo salvo."
    )


def ler_planilha(caminho_zip: Path) -> pd.DataFrame:
    """Extrai a planilha e encontra a linha do cabecalho (as primeiras linhas sao notas)."""
    pasta = caminho_zip.with_suffix("")
    with zipfile.ZipFile(caminho_zip) as z:
        z.extractall(pasta)
    planilhas = sorted(list(pasta.rglob("*.xlsx")) + list(pasta.rglob("*.xls")))
    print("Arquivos dentro do zip:", [p.name for p in planilhas])
    arquivo = planilhas[0]

    bruto = pd.read_excel(arquivo, header=None, nrows=30, engine="calamine")
    linha_cab = bruto.index[bruto.apply(lambda r: r.astype(str).str.contains("CO_MUNICIPIO").any(), axis=1)]
    if len(linha_cab) == 0:
        print(bruto.head(15).to_string())
        raise SystemExit("Nao encontrei a coluna CO_MUNICIPIO. Me mande as linhas acima.")
    return pd.read_excel(arquivo, header=int(linha_cab[0]), engine="calamine")


for etapa, nome in ETAPAS.items():
    print("\n" + "=" * 70 + f"\nIDEB {nome}, municipios\n" + "=" * 70)
    df = ler_planilha(baixar_zip(etapa))
    print(f"Linhas no Brasil: {len(df)}")
    print(f"Colunas: {len(df.columns)} (identificacao + aprovacao, notas, IDEB observado e metas por edicao)")

    mg = df[df["SG_UF"] == "MG"].copy()
    print(f"\nLinhas de MG: {len(mg)} | municipios distintos: {mg['CO_MUNICIPIO'].nunique()}")
    print("\nRedes de ensino (linhas):")
    print(mg["REDE"].value_counts().to_string())

    # As colunas de valores misturam numeros, numeros com virgula decimal guardados
    # como texto (ex.: '170,24') e o codigo '-' para "sem resultado".
    # Regra: virgula decimal vira ponto; so o que continuar sem ser numero vira ausente.
    colunas_valor = [c for c in mg.columns if str(c).startswith("VL_")]
    recuperados, colunas_com_virgula = 0, []
    for c in colunas_valor:
        texto = mg[c].astype("string")
        tem_virgula = texto.str.contains(",", na=False)
        if tem_virgula.any():
            colunas_com_virgula.append(c)
            recuperados += int(tem_virgula.sum())
        mg[c] = pd.to_numeric(texto.str.replace(",", ".", regex=False), errors="coerce")
    print(f"\nValores com virgula decimal convertidos em numero: {recuperados}")
    print("Colunas onde isso aconteceu:", colunas_com_virgula[:12], "..." if len(colunas_com_virgula) > 12 else "")
    restantes = sorted({v for c in colunas_valor for v in df.loc[mg.index, c].dropna().astype(str)
                        if pd.isna(pd.to_numeric(v.replace(",", "."), errors="coerce"))})
    print("Textos que viraram ausentes (devem ser so codigos como '-'):", restantes)
    mg.to_parquet(RAW / f"ideb_{etapa}_mg.parquet", index=False)

    observado = [c for c in colunas_valor if c.startswith("VL_OBSERVADO")]
    municipal = mg[mg["REDE"].astype(str).str.contains("Municipal", case=False)]
    print(f"\nRede municipal ({len(municipal)} municipios): quantos tem IDEB, por edicao")
    for col in observado:
        print(f"  {col}: {municipal[col].notna().sum()}")

print("\nPronto. Copie e me envie tudo o que apareceu acima.")
