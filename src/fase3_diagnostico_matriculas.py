"""
Fase 3 - Diagnostico das Sinopses Estatisticas do Censo Escolar (INEP).

Inspeciona a aba 1.2 de cada arquivo anual ("Numero de Matriculas da Educacao Basica,
por Localizacao e Dependencia Administrativa, segundo a Regiao Geografica, a Unidade
da Federacao e o Municipio") para verificar se o layout muda entre os anos.

Entrada: arquivos .zip das sinopses, baixados manualmente em data/raw/inep/sinopses/.
Rodar a partir da pasta do projeto:  python src/fase3_diagnostico_matriculas.py
"""
import io
import zipfile
from pathlib import Path

import pandas as pd

PASTA = Path("data/raw/inep/sinopses")
ABA = "1.2"


def eh_lixo(nome: str) -> bool:
    """Arquivos ocultos de sistema que aparecem em alguns zips (ex.: __MACOSX/._arquivo.xlsx)."""
    base = nome.replace("\\", "/").split("/")[-1]
    return "__MACOSX" in nome or base.startswith(("._", "~$"))


def planilhas_no_zip(caminho: Path):
    with zipfile.ZipFile(caminho) as z:
        for nome in z.namelist():
            if eh_lixo(nome):
                continue
            if nome.lower().endswith((".xlsx", ".xls")):
                yield nome, z.read(nome)
            elif nome.lower().endswith(".zip"):
                with zipfile.ZipFile(io.BytesIO(z.read(nome))) as z2:
                    for n2 in z2.namelist():
                        if not eh_lixo(n2) and n2.lower().endswith((".xlsx", ".xls")):
                            yield n2, z2.read(n2)


for arq in sorted(PASTA.glob("*.zip")):
    print("\n" + "=" * 78 + f"\n{arq.name}\n" + "=" * 78)
    for nome_xls, dados in planilhas_no_zip(arq):
        try:
            livro = pd.ExcelFile(io.BytesIO(dados), engine="calamine")
        except Exception as erro:
            print(f"  Nao consegui abrir {nome_xls}: {erro}")
            continue
        if ABA not in livro.sheet_names:
            print(f"  {nome_xls}: sem aba {ABA!r}. Abas iniciais: {livro.sheet_names[:8]}")
            continue
        bruto = pd.read_excel(livro, sheet_name=ABA, header=None)
        mg = bruto[bruto.astype(str).apply(lambda c: c.str.strip().eq("MG")).any(axis=1)]
        print(f"  Planilha: {nome_xls} | aba {ABA}: {bruto.shape[0]} linhas x {bruto.shape[1]} colunas")
        print(f"  Linhas com 'MG': {len(mg)}")
        print("\n  Cabecalho (primeiras 10 linhas, primeiras 16 colunas):")
        print(bruto.iloc[:10, :16].to_string(max_colwidth=18))
        if len(mg):
            print("\n  Duas linhas de municipios mineiros:")
            print(mg.iloc[1:3, :16].to_string(max_colwidth=18))
print("\nPronto. Copie e me envie tudo o que apareceu acima.")
