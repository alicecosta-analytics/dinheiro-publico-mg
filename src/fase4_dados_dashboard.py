"""
Fase 4 - Dados reduzidos para o dashboard.

Gera, a partir de data/processed e de APIs publicas do IBGE, os arquivos lidos pelo
app em dashboard/dados/. Diferentemente de data/, esta pasta e versionada no Git:
contem apenas agregados derivados de dados publicos (SICONFI, IBGE, INEP).

Rodar a partir da pasta do projeto:  python src/fase4_dados_dashboard.py
"""
import json
from pathlib import Path

import pandas as pd
import requests

PROC = Path("data/processed")
SAIDA = Path("dashboard/dados")
SAIDA.mkdir(parents=True, exist_ok=True)
IBGE = "https://servicodados.ibge.gov.br/api"

# --------------------------------------------------------------------------- 1. Tabelas do projeto
ORIGEM = {"p2_previsao.parquet": "notebooks/03_previsao.ipynb", "p3_robustez.parquet": "notebooks/04_gasto_ideb.ipynb",
          "p5_residuos_municipio.parquet": "notebooks/05_fora_da_curva.ipynb",
          "p5_residuos_edicao.parquet": "notebooks/05_fora_da_curva.ipynb",
          "p4_perfis.parquet": "notebooks/06_perfis.ipynb", "p4_vizinhos.parquet": "notebooks/06_perfis.ipynb"}
faltando = [f for f in ORIGEM if not (PROC / f).exists()]
if faltando:
    raise SystemExit("Arquivos ausentes em data/processed. Rode antes, do inicio ao fim (Run All):\n"
                     + "\n".join(f"  - {ORIGEM[f]}  (gera {f})" for f in faltando))
viz_teste = pd.read_parquet(PROC / "p4_vizinhos.parquet")
if viz_teste["ordem"].max() < 20:
    raise SystemExit("p4_vizinhos.parquet tem menos de 20 vizinhos: rode de novo notebooks/06_perfis.ipynb (versao atual).")

gf = pd.read_parquet(PROC / "gasto_funcao.parquet")
ma = pd.read_parquet(PROC / "municipio_ano.parquet")
p4 = pd.read_parquet(PROC / "p4_perfis.parquet")
viz = pd.read_parquet(PROC / "p4_vizinhos.parquet")
p5m = pd.read_parquet(PROC / "p5_residuos_municipio.parquet")
p5e = pd.read_parquet(PROC / "p5_residuos_edicao.parquet")
prev = pd.read_parquet(PROC / "p2_previsao.parquet")
rob = pd.read_parquet(PROC / "p3_robustez.parquet")

ANO_INI, ANO_FIM = 2015, int(gf["ano"].max())

gasto = gf[gf["ano"].between(ANO_INI, ANO_FIM)][["cod_ibge", "ano", "cod_funcao", "funcao", "valor_real", "per_capita_real"]]
gasto = gasto.astype({"cod_ibge": "int32", "ano": "int16", "valor_real": "float32", "per_capita_real": "float32"})

painel = ma[ma["ano"].between(ANO_INI, ANO_FIM)][["cod_ibge", "ano", "populacao", "gasto_total_real",
                                                  "gasto_total_per_capita_real"]]
painel = painel.astype({"cod_ibge": "int32", "ano": "int16"})

p5_cols = ["cod_ibge", "edicoes", "ideb_medio", "previsto_medio", "residuo_medio", "ic_inf", "ic_sup",
           "q_valor", "classe", "gasto_aluno", "salto_atipico"]
ficha = p4.merge(p5m[p5_cols], on="cod_ibge", how="left")
ficha["porte"] = ficha["porte"].astype(str)

ideb = p5e[["cod_ibge", "ano", "ideb", "previsto", "residuo"]].astype({"cod_ibge": "int32", "ano": "int16"})

# --------------------------------------------------------------------------- 2. Regioes intermediarias (IBGE)
arq_reg = SAIDA / "regioes.parquet"
if not arq_reg.exists():
    lista = requests.get(f"{IBGE}/v1/localidades/estados/31/municipios", timeout=120).json()
    regioes = pd.DataFrame([{
        "cod_ibge": int(m["id"]),
        "cod_regiao": int(m["regiao-imediata"]["regiao-intermediaria"]["id"]),
        "regiao": m["regiao-imediata"]["regiao-intermediaria"]["nome"],
    } for m in lista])
    regioes.to_parquet(arq_reg, index=False)
regioes = pd.read_parquet(arq_reg)
ficha = ficha.merge(regioes, on="cod_ibge", how="left")
print(f"Regioes intermediarias: {regioes['regiao'].nunique()} | municipios sem regiao: {ficha['regiao'].isna().sum()}")


# --------------------------------------------------------------------------- 3. Malhas (IBGE)
def area_assinada(anel):
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(anel, anel[1:] + anel[:1])) / 2


def orientar(poligono):
    """Anel externo no sentido horario e buracos no anti-horario, como exige o d3-geo (Vega)."""
    saida = []
    for i, anel in enumerate(poligono):
        anel = [[round(x, 3), round(y, 3)] for x, y in anel]
        horario = area_assinada(anel) < 0
        if (i == 0 and not horario) or (i > 0 and horario):
            anel = anel[::-1]
        saida.append(anel)
    return saida


def baixar_regioes():
    """Malha das regioes intermediarias de MG. A API do IBGE aceita formatos diferentes
    conforme a versao; tenta o recorte por estado e, se falhar, uma regiao por vez."""
    base = f"{IBGE}/v3/malhas/estados/31?qualidade=minima&formato=application/vnd.geo+json&intrarregiao="
    for valor in ["RegiaoIntermediaria", "regiao-intermediaria", "regiao_intermediaria"]:
        r = requests.get(base + valor, timeout=180)
        if r.ok and len(r.json().get("features", [])) > 1:
            return r.json()
    feats = []
    for cod in sorted(regioes["cod_regiao"].unique()):
        for versao in ["v3", "v4"]:
            r = requests.get(f"{IBGE}/{versao}/malhas/regioes-intermediarias/{cod}"
                             "?qualidade=minima&formato=application/vnd.geo+json", timeout=180)
            if r.ok:
                for f in r.json()["features"]:
                    f["properties"] = {"cod_regiao": int(cod)}
                    feats.append(f)
                break
    if not feats:
        raise RuntimeError("API de malhas nao retornou as regioes intermediarias")
    return {"type": "FeatureCollection", "features": feats}


def preparar_malha(url, destino, chave_saida):
    if destino.exists():
        geo = json.loads(destino.read_text(encoding="utf-8"))
    elif url is None:
        geo = baixar_regioes()
    else:
        resp = requests.get(url, timeout=180)
        resp.raise_for_status()
        geo = resp.json()
    for feat in geo["features"]:
        props = feat.get("properties", {})
        if chave_saida not in props:
            chave = next(k for k in props if "cod" in k.lower())
            feat["properties"] = {chave_saida: int(str(props[chave]))}
        g = feat["geometry"]
        if g["type"] == "Polygon":
            g["coordinates"] = orientar(g["coordinates"])
        elif g["type"] == "MultiPolygon":
            g["coordinates"] = [orientar(p) for p in g["coordinates"]]
    destino.write_text(json.dumps(geo, separators=(",", ":")), encoding="utf-8")
    return len(geo["features"])


URL_MALHA = f"{IBGE}/v3/malhas/estados/31?intrarregiao={{nivel}}&qualidade=minima&formato=application/vnd.geo+json"
n_mun = preparar_malha(URL_MALHA.format(nivel="municipio"), SAIDA / "malha_mg.json", "cod_ibge")
try:
    n_reg = preparar_malha(None, SAIDA / "malha_regioes.json", "cod_regiao")
except Exception as erro:   # o painel funciona sem os contornos das regioes
    n_reg = 0
    print(f"Aviso: contornos das regioes nao baixados ({erro}); o mapa sera exibido sem eles.")
print(f"Malhas: {n_mun} municipios, {n_reg} regioes intermediarias (orientacao dos contornos conferida)")

# --------------------------------------------------------------------------- 4. Gravacao
gasto.to_parquet(SAIDA / "gasto_funcao.parquet", index=False)
painel.to_parquet(SAIDA / "painel.parquet", index=False)
ficha.to_parquet(SAIDA / "municipios.parquet", index=False)
viz.to_parquet(SAIDA / "vizinhos.parquet", index=False)
ideb.to_parquet(SAIDA / "ideb.parquet", index=False)
prev.to_parquet(SAIDA / "previsao.parquet", index=False)
rob.to_parquet(SAIDA / "robustez_p3.parquet", index=False)

print()
for f in sorted(SAIDA.glob("*.*")):
    print(f"{f.name:<24} {f.stat().st_size / 1024:>8.0f} KB")
print(f"\nPeriodo: {ANO_INI}-{ANO_FIM} | municipios na ficha: {len(ficha)} | vizinhos por municipio: {viz['ordem'].max()}")
