"""
Fase 3 - Extracao das matriculas da educacao basica por municipio (Censo Escolar / INEP).

Fonte: aba 1.2 das Sinopses Estatisticas da Educacao Basica, 2015-2024
("Numero de Matriculas da Educacao Basica, por Localizacao e Dependencia
Administrativa, segundo a Regiao Geografica, a Unidade da Federacao e o Municipio").

Layout verificado no diagnostico (identico em todos os anos):
    col 0  Regiao | col 1 UF (nome por extenso) | col 2 Municipio | col 3 Codigo IBGE
    col 4  Total
    col 5  Urbana: Total | 6 Federal | 7 Estadual | 8 Municipal | 9 Privada
    col 10 Rural:  Total | 11 Federal | 12 Estadual | 13 Municipal | 14 Privada

Saidas:
    data/processed/matriculas.parquet   (cod_ibge, ano, mat_total, mat_municipal,
                                         mat_municipal_urbana, mat_municipal_rural)
    tabela 'matricula' em data/dinheiro_mg.db
    data/processed/matriculas_validacao.csv

Rodar a partir da pasta do projeto:  python src/fase3_matriculas.py
"""
import io
import re
import sqlite3
import zipfile
from pathlib import Path

import pandas as pd

PASTA = Path("data/raw/inep/sinopses")
SAIDA = Path("data/processed")
BANCO = Path("data/dinheiro_mg.db")
ABA = "1.2"
LINHA_ROTULOS = 8  # linha com Total / Federal / Estadual / Municipal / Privada

COLUNAS = {
    3: "cod_ibge", 4: "mat_total",
    5: "urb_total", 6: "urb_federal", 7: "urb_estadual", 8: "urb_municipal", 9: "urb_privada",
    10: "rur_total", 11: "rur_federal", 12: "rur_estadual", 13: "rur_municipal", 14: "rur_privada",
}
ROTULOS_ESPERADOS = {5: "Total", 6: "Federal", 7: "Estadual", 8: "Municipal", 9: "Privada",
                     10: "Total", 11: "Federal", 12: "Estadual", 13: "Municipal", 14: "Privada"}


def eh_lixo(nome: str) -> bool:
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


def ler_aba(dados: bytes, ano: int) -> tuple[pd.DataFrame, int]:
    bruto = pd.read_excel(io.BytesIO(dados), sheet_name=ABA, header=None, engine="calamine")

    # 1) Confere o layout antes de usar posicoes fixas.
    rotulos = bruto.iloc[LINHA_ROTULOS].astype(str).str.strip()
    divergentes = {c: rotulos[c] for c, esperado in ROTULOS_ESPERADOS.items() if rotulos[c] != esperado}
    if divergentes:
        raise ValueError(f"{ano}: layout diferente do esperado na linha {LINHA_ROTULOS}: {divergentes}")

    # 2) Mantem apenas linhas de municipios mineiros (codigo IBGE de 7 digitos iniciado por 31).
    codigo = pd.to_numeric(bruto[3], errors="coerce")
    linhas = bruto[codigo.between(3100000, 3199999)]
    df = linhas[list(COLUNAS)].rename(columns=COLUNAS)

    # 3) Converte para numero. Celulas nao numericas sao contadas e reportadas;
    #    nas colunas de desagregacao, sao tratadas como zero (ausencia de matriculas).
    nao_numericas = 0
    for c in df.columns:
        convertido = pd.to_numeric(df[c], errors="coerce")
        if c != "cod_ibge":
            nao_numericas += int((convertido.isna() & df[c].notna()).sum())
        df[c] = convertido
    if df["mat_total"].isna().any():
        raise ValueError(f"{ano}: municipios sem total de matriculas")
    df = df.fillna(0)
    df["cod_ibge"] = df["cod_ibge"].astype(int)
    df["ano"] = ano
    return df, nao_numericas


# --------------------------------------------------------------------------------------
partes, log = {}, []
for arq in sorted(PASTA.glob("*.zip")):
    achado = re.search(r"(20\d{2})", arq.name)
    if not achado:
        print(f"Ignorado (sem ano no nome): {arq.name}")
        continue
    ano = int(achado.group(1))
    for nome_xls, dados in planilhas_no_zip(arq):
        try:
            df, nao_num = ler_aba(dados, ano)
        except ValueError:
            raise
        except Exception as erro:
            print(f"  {ano}: nao foi possivel ler {nome_xls} ({erro})")
            continue
        if ano in partes:
            # Alguns zips trazem a mesma planilha duplicada; confirma que e identica.
            anterior = partes[ano].sort_values("cod_ibge").reset_index(drop=True)
            atual = df.sort_values("cod_ibge").reset_index(drop=True)
            status = "identica (descartada)" if anterior.equals(atual) else "DIFERENTE (mantida a primeira)"
            print(f"  {ano}: planilha duplicada {status}")
            continue
        partes[ano] = df
        log.append({"ano": ano, "municipios": len(df), "celulas_nao_numericas": nao_num})

mat = pd.concat(partes.values(), ignore_index=True)

# Validacao interna: as partes devem somar os totais publicados.
mat["dif_urbana"] = mat[["urb_federal", "urb_estadual", "urb_municipal", "urb_privada"]].sum(axis=1) - mat["urb_total"]
mat["dif_rural"] = mat[["rur_federal", "rur_estadual", "rur_municipal", "rur_privada"]].sum(axis=1) - mat["rur_total"]
mat["dif_total"] = mat["urb_total"] + mat["rur_total"] - mat["mat_total"]
inconsist = mat.groupby("ano")[["dif_urbana", "dif_rural", "dif_total"]].agg(lambda s: int((s != 0).sum()))

mat["mat_municipal_urbana"] = mat["urb_municipal"]
mat["mat_municipal_rural"] = mat["rur_municipal"]
mat["mat_municipal"] = mat["urb_municipal"] + mat["rur_municipal"]

final = mat[["cod_ibge", "ano", "mat_total", "mat_municipal",
             "mat_municipal_urbana", "mat_municipal_rural"]].astype(int)
final = final.sort_values(["cod_ibge", "ano"]).reset_index(drop=True)

validacao = pd.DataFrame(log).set_index("ano").join(inconsist).sort_index()
validacao["sem_rede_municipal"] = final[final["mat_municipal"] == 0].groupby("ano").size()
validacao = validacao.fillna(0).astype(int)

SAIDA.mkdir(parents=True, exist_ok=True)
final.to_parquet(SAIDA / "matriculas.parquet", index=False)
validacao.to_csv(SAIDA / "matriculas_validacao.csv")

with sqlite3.connect(BANCO) as con:
    final.to_sql("matricula", con, if_exists="replace", index=False)
    con.execute("CREATE INDEX IF NOT EXISTS ix_mat ON matricula (cod_ibge, ano)")

print("\nValidacao por ano")
print("(dif_*: municipios em que as partes nao somam o total publicado)")
print(validacao.to_string())

resumo = final.groupby("ano").agg(mat_total=("mat_total", "sum"), mat_municipal=("mat_municipal", "sum"))
resumo["pct_municipal"] = (100 * resumo["mat_municipal"] / resumo["mat_total"]).round(1)
print("\nMinas Gerais - matriculas da educacao basica")
print(resumo.to_string())

print(f"\nArquivo salvo: {SAIDA / 'matriculas.parquet'} ({len(final)} linhas)")
print(f"Tabela 'matricula' gravada em {BANCO}")
