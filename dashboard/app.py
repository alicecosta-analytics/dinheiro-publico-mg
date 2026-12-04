"""
Para Onde Vai o Dinheiro Público: Minas Gerais — painel interativo.

Executar localmente, a partir da pasta do projeto:
    streamlit run dashboard/app.py
"""
import json
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

DADOS = Path(__file__).parent / "dados"
st.set_page_config(page_title="Dinheiro Público MG", page_icon="🏛️", layout="wide",
                   initial_sidebar_state="expanded")

# =============================================================================
# Sistema visual
# -----------------------------------------------------------------------------
# A cor é reservada para significado:
#   azul   = o dado em destaque (o município em foco, a série principal)
#   cinza  = contexto (os demais municípios, medianas, faixas de referência)
#   vermelho/azul com cinza no meio = sinal (acima/abaixo, alta/queda)
#   quatro cores categóricas apenas para os perfis (validadas para daltonismo,
#   todos os pares, modos claro e escuro)
# =============================================================================
# Tema escuro: superfícies azul-grafite; no escuro, "mais intenso" significa mais claro.
SUPERFICIE, CARTAO, CARTAO2 = "#0e131f", "#161c2b", "#1c2436"
TINTA, TINTA2, TINTA3 = "#eef1f6", "#a9b2c3", "#768197"
GRADE, CONTEXTO, CONTEXTO_CLARO = "#252d3f", "#4a5469", "#232b3d"
AZUL, AZUL_ESCURO, VERMELHO = "#4c9bf0", "#8cc0f7", "#ef5b5c"
CORES_PERFIL = ["#338ced", "#eb6834", "#1baf7a", "#c2457a"]   # validada no escuro, todos os pares
SEQ = ["#1a3a63", "#1d5194", "#2370cd", "#338ced", "#6aabf1", "#9dc8f7", "#d6e9fe"]
DIV_NEG = ["#ff7a7a", "#ef5b5c", "#8f3a40"]
DIV_POS = ["#24446b", "#2f6bb0", "#4c9bf0", "#9fcbf8"]
NEUTRO_DIV = "#2c3447"
CLASSES = ["acima do esperado", "dentro do esperado", "abaixo do esperado"]
CORES_CLASSE = [AZUL, CONTEXTO, VERMELHO]

FUNCOES = ["Saúde", "Educação", "Administração", "Urbanismo", "Previdência Social",
           "Assistência Social", "Transporte", "Saneamento"]
ORDEM_FUNC = FUNCOES + ["Demais funções"]
ORDEM_PORTE = ["até 5 mil", "5 a 10 mil", "10 a 20 mil", "20 a 50 mil", "50 a 100 mil", "100 a 500 mil",
               "mais de 500 mil"]
VARS_PERFIL = ["Saúde", "Educação", "Administração", "Urbanismo", "Previdência Social", "Assistência Social",
               "Legislativa", "Transporte", "Gasto por habitante"]

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, p, li, label, input, textarea, button, td, th, h1, h2, h3, h4, h5, h6, .stMarkdown {{
    font-family: 'Inter', system-ui, sans-serif; }}
.eyebrow, .titulo, .lede, .kpi, .secao, .sub, .badge, .cap, .perfil, .nota, .mun-nome, .rodape, .foco, .tese {{
    font-family: 'Inter', system-ui, sans-serif !important; }}
.stApp {{ background: radial-gradient(1200px 520px at 12% -8%, #17284a 0%, rgba(14,19,31,0) 60%),
                            radial-gradient(900px 480px at 100% 0%, #1a1f3d 0%, rgba(14,19,31,0) 55%), {SUPERFICIE}; }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stSidebar"] {{ background: #0b0f19; }}
.block-container {{ padding-top: 3.4rem; padding-bottom: 2rem; padding-left: 3rem; padding-right: 3rem; max-width: 1720px; }}
@media (max-width: 760px) {{ .block-container {{ padding-left: 1rem; padding-right: 1rem; }} }}
[data-testid="stToolbar"] {{ visibility: hidden; }}
.eyebrow {{ font-size: .72rem; letter-spacing: .09em; text-transform: uppercase; color: {TINTA2}; font-weight: 600; }}
.titulo {{ background: linear-gradient(90deg, #ffffff 0%, #b9d6fb 100%); -webkit-background-clip: text;
           background-clip: text; -webkit-text-fill-color: transparent; font-size: 2.2rem; font-weight: 700; color: {TINTA}; line-height: 1.15; margin: .3rem 0 .55rem;
           letter-spacing: -0.015em; }}
.lede {{ color: {TINTA2}; font-size: 1.04rem; line-height: 1.6; }}
.kpi {{ background: linear-gradient(180deg, {CARTAO2} 0%, {CARTAO} 100%); border: 1px solid {GRADE}; border-radius: 12px; padding: 14px 18px 16px; min-height: 118px; }}
.kpi .rot {{ font-size: .78rem; color: {TINTA2}; font-weight: 500; }}
.kpi .val {{ font-size: 1.65rem; font-weight: 650; color: {TINTA}; margin: .2rem 0 .15rem;
             font-variant-numeric: tabular-nums; line-height: 1.2; }}
.kpi .ctx {{ font-size: .78rem; color: {TINTA2}; line-height: 1.4; }}
.cap {{ margin: 2.6rem 0 .3rem; padding-top: 1.4rem; border-top: 1px solid {GRADE}; }}
.cap .num {{ font-size: .74rem; font-weight: 700; letter-spacing: .09em; color: {AZUL}; text-transform: uppercase; }}
.cap .tit {{ font-size: 1.45rem; font-weight: 700; color: {TINTA}; line-height: 1.25; margin: .3rem 0 .4rem;
             letter-spacing: -0.01em; }}
.cap .txt {{ font-size: .95rem; color: {TINTA2}; line-height: 1.6; }}
.secao {{ font-size: 1.06rem; font-weight: 650; color: {TINTA}; margin: 1.3rem 0 .1rem; line-height: 1.35; }}
.sub {{ color: {TINTA2}; font-size: .86rem; margin-bottom: .5rem; line-height: 1.5; }}
.nota {{ font-size: .78rem; color: {TINTA3}; line-height: 1.5; margin-top: .2rem; }}
.badge {{ display: inline-flex; align-items: center; padding: 3px 11px; border-radius: 999px; font-size: .78rem;
          font-weight: 550; border: 1px solid {GRADE}; background: {CARTAO}; color: {TINTA}; margin: 0 6px 6px 0; }}
.badge i {{ width: 8px; height: 8px; border-radius: 50%; margin-right: 7px; display: inline-block; }}
.tese {{ background: {CARTAO}; border: 1px solid {GRADE}; border-radius: 14px; padding: 22px 24px; }}
.tese .grande {{ font-size: 2.6rem; font-weight: 700; color: {TINTA}; font-variant-numeric: tabular-nums; line-height: 1.1; }}
.tese .meio {{ font-size: .95rem; color: {TINTA}; font-weight: 600; margin: .35rem 0 .5rem; line-height: 1.45; }}
.tese .peq {{ font-size: .84rem; color: {TINTA2}; line-height: 1.55; }}
.perfil {{ background: {CARTAO}; border: 1px solid {GRADE}; border-radius: 12px; padding: 0 16px 14px; min-height: 150px; }}
.perfil .barra {{ height: 4px; border-radius: 12px 12px 0 0; margin: 0 -16px 12px; }}
.perfil .nome {{ font-weight: 650; color: {TINTA}; font-size: .98rem; line-height: 1.3; }}
.perfil .meta {{ font-size: .8rem; color: {TINTA2}; margin-top: .35rem; line-height: 1.55; }}
.foco {{ background: {CARTAO}; border: 1px solid {GRADE}; border-radius: 12px; padding: 14px 16px; }}
.foco .n {{ font-weight: 700; font-size: 1.05rem; color: {TINTA}; }}
.foco .v {{ font-size: 1.4rem; font-weight: 650; color: {TINTA}; font-variant-numeric: tabular-nums; margin: .25rem 0; }}
.foco .c {{ font-size: .8rem; color: {TINTA2}; line-height: 1.5; }}
.mun-nome {{ font-size: 1.7rem; font-weight: 700; color: {TINTA}; margin: .2rem 0 .45rem; letter-spacing: -0.01em; }}
.rodape {{ margin-top: 3rem; padding-top: 1rem; border-top: 1px solid {GRADE}; font-size: .78rem; color: {TINTA3};
           line-height: 1.6; }}
[data-testid="stSidebar"] {{ border-right: 1px solid {GRADE}; }}
div[data-testid="stExpander"] details {{ border-color: {GRADE}; border-radius: 10px; }}
button[role="tab"] p {{ font-size: .92rem; font-weight: 550; }}
</style>
""", unsafe_allow_html=True)


# =============================================================================
# Formatação
# =============================================================================
def br(x, casas=0):
    if x is None or pd.isna(x):
        return "—"
    s = f"{x:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def reais(x, casas=0):
    return "—" if x is None or pd.isna(x) else f"R$ {br(x, casas)}"


def pct(x, casas=1, sinal=False):
    if x is None or pd.isna(x):
        return "—"
    return ("+" if sinal and x > 0 else "") + f"{br(100 * x, casas)}%"


def sinal(x, casas=2):
    return "—" if x is None or pd.isna(x) else ("+" if x > 0 else "") + br(x, casas)


def eixo_br(casas=0, prefixo="", sufixo=""):
    """Expressão Vega para rótulos de eixo no padrão brasileiro (1.234,5)."""
    fmt = f",.{casas}f"
    return (f"'{prefixo}' + replace(replace(replace(format(datum.value, '{fmt}'), /,/g, '_'), /\\./g, ','), /_/g, '.')"
            f" + '{sufixo}'")


def arred(v):
    """Arredonda para dois algarismos significativos (cortes de faixas legíveis)."""
    if v <= 0:
        return 0.0
    ordem = 10 ** (np.floor(np.log10(v)) - 1)
    return float(np.round(v / ordem) * ordem)


def tema():
    return {"config": {
        "font": "Inter, system-ui, sans-serif",
        "background": "transparent",
        "padding": {"left": 4, "right": 14, "top": 8, "bottom": 4},
        "view": {"stroke": None},
        "axis": {"gridColor": GRADE, "gridWidth": 1, "domain": False, "tickColor": GRADE, "tickSize": 4,
                 "labelColor": TINTA2, "titleColor": TINTA2, "labelFontSize": 11.5, "titleFontSize": 11.5,
                 "titleFontWeight": 500, "labelPadding": 6, "titlePadding": 10},
        "axisY": {"labelLimit": 230},
        "axisBand": {"grid": False, "ticks": False},
        "legend": {"labelColor": TINTA2, "titleColor": TINTA2, "labelFontSize": 11.5, "orient": "top",
                   "direction": "horizontal", "labelLimit": 400, "symbolSize": 90, "title": None, "offset": 6},
        "line": {"strokeWidth": 2, "strokeCap": "round", "strokeJoin": "round"},
        "bar": {"cornerRadiusEnd": 4},
        "text": {"color": TINTA2, "fontSize": 11.5},
    }}


if hasattr(alt, "theme") and hasattr(alt.theme, "register"):
    alt.theme.register("dinheiro", enable=True)(tema)
else:
    alt.themes.register("dinheiro", tema)
    alt.themes.enable("dinheiro")


# =============================================================================
# Componentes
# =============================================================================
def html(texto):
    st.markdown(texto, unsafe_allow_html=True)


def kpi(col, rotulo, valor, contexto=""):
    col.markdown(f"<div class='kpi'><div class='rot'>{rotulo}</div><div class='val'>{valor}</div>"
                 f"<div class='ctx'>{contexto}</div></div>", unsafe_allow_html=True)


def capitulo(numero, rotulo, titulo, texto=""):
    html(f"<div class='cap'><div class='num'>{numero} · {rotulo}</div><div class='tit'>{titulo}</div>"
         + (f"<div class='txt'>{texto}</div>" if texto else "") + "</div>")


def secao(titulo, sub=""):
    html(f"<div class='secao'>{titulo}</div>" + (f"<div class='sub'>{sub}</div>" if sub else ""))


def nota(texto):
    html(f"<div class='nota'>{texto}</div>")


def badge(texto, cor=None):
    ponto = f"<i style='background:{cor}'></i>" if cor else ""
    return f"<span class='badge'>{ponto}{texto}</span>"


def ver_dados(df, nome, rotulo="Ver dados"):
    with st.expander(rotulo):
        st.dataframe(df, hide_index=True, width="stretch")
        csv = df.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig")
        st.download_button("Baixar CSV", csv, file_name=f"{nome}.csv", mime="text/csv")


def pontos(chart, tamanho=70, cor=AZUL):
    """Marcadores preenchidos com anel na cor da superfície."""
    return chart.mark_point(filled=True, size=tamanho, opacity=1, stroke=SUPERFICIE, strokeWidth=2, color=cor)


def grafico(chart, altura, chave=None, ao_clicar=None):
    kw = {"width": "stretch"}
    if chave:
        kw.update(key=chave, on_select=ao_clicar)
    st.altair_chart(chart.properties(height=altura), **kw)


# =============================================================================
# Dados
# =============================================================================
@st.cache_data
def carregar():
    gasto = pd.read_parquet(DADOS / "gasto_funcao.parquet")
    painel = pd.read_parquet(DADOS / "painel.parquet")
    mun = pd.read_parquet(DADOS / "municipios.parquet")
    viz = pd.read_parquet(DADOS / "vizinhos.parquet")
    ideb = pd.read_parquet(DADOS / "ideb.parquet")
    prev = pd.read_parquet(DADOS / "previsao.parquet")
    rob = pd.read_parquet(DADOS / "robustez_p3.parquet")

    def malha(nome):
        arq = DADOS / nome
        return json.loads(arq.read_text(encoding="utf-8"))["features"] if arq.exists() else None

    gasto["funcao_grupo"] = gasto["funcao"].where(gasto["funcao"].isin(FUNCOES), "Demais funções")
    ano = int(gasto["ano"].max())
    ini = int(gasto["ano"].min())
    pc = painel.pivot_table(index="cod_ibge", columns="ano", values="gasto_total_per_capita_real")
    tot = painel.pivot_table(index="cod_ibge", columns="ano", values="gasto_total_real")
    mun["gasto_hab_ano"] = mun["cod_ibge"].map(pc[ano])
    mun["crescimento"] = mun["cod_ibge"].map(tot[ano] / tot[ini] - 1)
    mun["percentil"] = mun["gasto_hab_ano"].rank(pct=True)
    mun["rotulo"] = mun["municipio"] + " · " + mun["porte"]
    if "regiao" not in mun:
        mun["regiao"], mun["cod_regiao"] = "Minas Gerais", 0
    return gasto, painel, mun, viz, ideb, prev, rob, malha("malha_mg.json"), malha("malha_regioes.json"), ano, ini


gasto, painel, mun, viz, ideb, prev, rob, MALHA, MALHA_REG, ANO, ANO_INI = carregar()
por_cod = mun.set_index("cod_ibge")
nome_de = por_cod["municipio"]
NOMES_PERFIL = mun.sort_values("grupo").drop_duplicates("grupo").set_index("grupo")["nome_grupo"]
COR_PERFIL = {nome: CORES_PERFIL[i] for i, nome in enumerate(NOMES_PERFIL)}
ESC_PERFIL = alt.Scale(domain=list(NOMES_PERFIL), range=CORES_PERFIL[:len(NOMES_PERFIL)])
ESC_CLASSE = alt.Scale(domain=CLASSES, range=CORES_CLASSE)
REGIOES = sorted(mun["regiao"].dropna().unique())
RMSE_IDEB = float(np.sqrt((ideb["residuo"] ** 2).mean()))

# =============================================================================
# Município em foco (barra lateral; também definido por cliques nos gráficos)
# =============================================================================
ROTULOS = mun.sort_values("municipio")["rotulo"].tolist()
rotulo_de = por_cod["rotulo"]
if "mun_sel" not in st.session_state:
    st.session_state["mun_sel"] = rotulo_de[mun.loc[mun["populacao"].idxmax(), "cod_ibge"]]


def selecionar(chave):
    def _cb():
        try:
            pts = st.session_state[chave]["selection"]["sel"]
        except (KeyError, TypeError):
            return
        if pts and pts[0].get("cod_ibge") in rotulo_de.index:
            st.session_state["mun_sel"] = rotulo_de[pts[0]["cod_ibge"]]
    return _cb


with st.sidebar:
    html("<div class='eyebrow'>Município em foco</div>")
    st.selectbox("Município em foco", ROTULOS, key="mun_sel", label_visibility="collapsed")
    st.caption("Também é possível escolher clicando no mapa ou nos gráficos de pontos.")
    st.divider()
    html("<div class='eyebrow'>Sobre os dados</div>")
    nota(f"Despesa liquidada por função (SICONFI/Tesouro Nacional), {ANO_INI}–{ANO}, em reais de {ANO} "
         "(IPCA médio anual). População, PIB e limites territoriais: IBGE. IDEB e matrículas: INEP.<br><br>"
         "Projeto de portfólio em ciência de dados e estatística. Métodos e decisões na aba <b>Metodologia</b>.")

foco = por_cod.loc[mun.loc[mun["rotulo"] == st.session_state["mun_sel"], "cod_ibge"].iloc[0]]
COD = int(foco.name)

# =============================================================================
# Cabeçalho
# =============================================================================
tot = painel.groupby("ano").agg(gasto=("gasto_total_real", "sum"), pop=("populacao", "sum")).reset_index()
tot["per_capita"] = tot["gasto"] / tot["pop"]
t_ini, t_fim = tot.iloc[0], tot.iloc[-1]
comp = gasto[gasto["ano"] == ANO].groupby("funcao_grupo")["valor_real"].sum()
comp = (comp / comp.sum()).reindex(ORDEM_FUNC).fillna(0)
n_classe = mun["classe"].value_counts()
n_ac, n_ab = int(n_classe.get("acima do esperado", 0)), int(n_classe.get("abaixo do esperado", 0))

html("<div class='eyebrow'>Finanças públicas municipais · Minas Gerais</div>"
     "<div class='titulo'>Para onde vai o dinheiro público dos municípios mineiros</div>"
     f"<div class='lede'>Os 853 municípios de Minas Gerais gastaram <b>R$ {br(t_fim['gasto'] / 1e9, 1)} bilhões</b> "
     f"em {ANO}. Este painel mostra onde esse dinheiro é aplicado, como o gasto evoluiu desde {ANO_INI}, para onde "
     "tende a ir e o que ele explica — e o que não explica — sobre os resultados da educação.</div>")
st.write("")

abas = st.tabs(["Resumo", "Mapa", "Município", "Comparar", "Perfis", "Gasto e educação", "Metodologia"])

# =============================================================================
# 1. RESUMO — a história em quatro capítulos
# =============================================================================
with abas[0]:
    c = st.columns(4)
    kpi(c[0], f"Gasto total em {ANO}", f"R$ {br(t_fim['gasto'] / 1e9, 1)} bi",
        f"{pct(t_fim['gasto'] / t_ini['gasto'] - 1, 0, True)} acima de {ANO_INI}, descontada a inflação")
    kpi(c[1], "Gasto por habitante", reais(t_fim["per_capita"]), f"média estadual em {ANO}")
    kpi(c[2], "Saúde e educação", pct(comp["Saúde"] + comp["Educação"]), f"do gasto total em {ANO}")
    kpi(c[3], "Fora da curva no IDEB", br(n_ac + n_ab), f"{n_ac} acima e {n_ab} abaixo do esperado para o perfil")

    # ---- Capítulo 1: quanto, e para onde vai
    p_tot = prev[prev["serie"] == "Total"].sort_values("ano")
    cresc = t_fim["gasto"] / t_ini["gasto"] - 1
    ult = p_tot.iloc[-1]
    capitulo("01", "Quanto se gasta",
             f"O gasto real cresceu {pct(cresc, 0)} em {ANO - ANO_INI} anos e deve chegar a "
             f"R$ {br(ult['previsto'], 0)} bilhões em {int(ult['ano'])}",
             f"O salto concentrou-se a partir de 2022, período que coincide com a nova regra do Fundeb, o reajuste do piso "
             f"do magistério e a alta da arrecadação. A projeção usa o modelo de melhor desempenho em validação fora da amostra; a faixa indica "
             f"o intervalo de 80%: o gasto de {int(ult['ano'])} deve ficar entre R$ {br(ult['inf80'], 0)} e "
             f"R$ {br(ult['sup80'], 0)} bilhões.")
    hist = tot.assign(v=tot["gasto"] / 1e9)[["ano", "v"]]
    ponte = pd.DataFrame({"ano": [ANO], "previsto": [hist["v"].iloc[-1]], "inf80": [hist["v"].iloc[-1]],
                          "sup80": [hist["v"].iloc[-1]]})
    fut = pd.concat([ponte, p_tot[["ano", "previsto", "inf80", "sup80"]]], ignore_index=True)
    fut["fmt"] = fut.apply(lambda r: f"R$ {br(r['previsto'], 1)} bi (80%: {br(r['inf80'], 0)}–{br(r['sup80'], 0)})", axis=1)
    hist["fmt"] = hist["v"].map(lambda v: f"R$ {br(v, 1)} bi")
    xq = alt.X("ano:Q", title=None, scale=alt.Scale(domain=[ANO_INI - 0.3, fut["ano"].max() + 0.3], nice=False),
               axis=alt.Axis(format="d", values=list(range(ANO_INI, int(fut["ano"].max()) + 1)), grid=False))
    yq = alt.Y("v:Q", title=None, scale=alt.Scale(zero=False), axis=alt.Axis(labelExpr=eixo_br(0, sufixo=" bi"), tickCount=5))
    faixa = alt.Chart(fut).mark_area(color=AZUL, opacity=0.13).encode(x=xq, y=alt.Y("inf80:Q"), y2="sup80:Q")
    linha_p = alt.Chart(fut).mark_line(color=AZUL, strokeDash=[5, 4]).encode(x=xq, y="previsto:Q")
    pts_p = pontos(alt.Chart(fut.iloc[1:]), 60, CARTAO).encode(
        x=xq, y="previsto:Q", tooltip=[alt.Tooltip("ano:Q", title="Ano", format="d"), alt.Tooltip("fmt:N", title="Projeção")])
    pts_p = pts_p.mark_point(filled=True, size=60, color=CARTAO, stroke=AZUL, strokeWidth=2)
    lh = alt.Chart(hist).encode(x=xq, y=yq, tooltip=[alt.Tooltip("ano:Q", title="Ano", format="d"),
                                                     alt.Tooltip("fmt:N", title="Gasto real")])
    regra = alt.Chart(pd.DataFrame({"ano": [2021.5, ANO + 0.5], "rot": ["Censo 2022 (nova base de população)", "projeção"]}))
    marcas = (regra.mark_rule(color=CONTEXTO, strokeWidth=1).encode(x=xq)
              + regra.mark_text(align="left", dx=5, baseline="top", color=TINTA3, fontSize=10.5).encode(
                  x=xq, y=alt.value(2), text="rot:N"))
    rot = pd.DataFrame({"ano": [ANO, ult["ano"]], "v": [hist["v"].iloc[-1], ult["previsto"]],
                        "t": [f"R$ {br(hist['v'].iloc[-1], 1)} bi", f"R$ {br(ult['previsto'], 1)} bi"]})
    textos = alt.Chart(rot).mark_text(dy=-14, fontWeight=600, color=TINTA).encode(x=xq, y="v:Q", text="t:N")
    grafico(faixa + marcas + lh.mark_line(color=AZUL, strokeWidth=2.5) + pontos(lh, 55) + linha_p + pts_p + textos, 330)
    nota(f"Valores em reais de {ANO}. Projeção: suavização exponencial com tendência amortecida; intervalo "
         "calculado a partir do erro de previsão observado em validação com janela móvel.")

    # ---- Capítulo 2: quem gasta mais
    d = mun[["cod_ibge", "municipio", "porte", "gasto_hab_ano"]].dropna().copy()
    med_p = d.groupby("porte")["gasto_hab_ano"].median().reindex(ORDEM_PORTE).dropna()
    razao = med_p.iloc[0] / med_p.iloc[-1]
    p75p25 = d.groupby("porte")["gasto_hab_ano"].quantile([0.25, 0.75]).unstack()
    disp = (p75p25[0.75] / p75p25[0.25]).median()
    capitulo("02", "Quem gasta mais",
             f"Municípios com até 5 mil habitantes gastam {br(razao, 1)} vez o que gastam os maiores, por habitante",
             "Custos fixos — prefeitura, câmara, secretarias — pesam mais quando divididos por poucos habitantes. "
             f"Mas o porte não explica tudo: dentro de uma mesma faixa, o quarto de municípios que mais gasta supera "
             f"o quarto que menos gasta em cerca de {pct(disp - 1, 0)}.")
    d["jit"] = np.random.default_rng(3).uniform(-0.32, 0.32, len(d))
    d["fmt"] = d["gasto_hab_ano"].map(reais)
    n_porte = d.groupby("porte").size()
    d["faixa_rot"] = d["porte"] + " (" + d["porte"].map(n_porte).astype(str) + ")"
    ordem_rot = [f"{p} ({n_porte[p]})" for p in ORDEM_PORTE if p in n_porte]
    lo, hi = d["gasto_hab_ano"].quantile(0.002), d["gasto_hab_ano"].max()
    ticks = [t for t in [2000, 3000, 5000, 7500, 10000, 15000, 20000, 30000, 50000] if lo * 0.9 <= t <= hi * 1.1]
    xl = alt.X("gasto_hab_ano:Q", title=None, scale=alt.Scale(type="log", domain=[lo * 0.92, hi * 1.08], nice=False),
               axis=alt.Axis(values=ticks, labelExpr=eixo_br(0, "R$ ")))
    yb = alt.Y("faixa_rot:N", sort=ordem_rot, title=None)
    nuvem = alt.Chart(d).mark_circle(size=16, color=CONTEXTO, opacity=0.75).encode(
        x=xl, y=yb, yOffset=alt.YOffset("jit:Q", scale=alt.Scale(domain=[-0.5, 0.5])),
        tooltip=[alt.Tooltip("municipio:N", title="Município"), alt.Tooltip("fmt:N", title="Gasto/hab")])
    md_ = med_p.rename("gasto_hab_ano").reset_index()
    md_["faixa_rot"] = md_["porte"] + " (" + md_["porte"].map(n_porte).astype(str) + ")"
    md_["fmt"] = "mediana " + md_["gasto_hab_ano"].map(reais)
    tick = alt.Chart(md_).mark_tick(color=AZUL, thickness=3, size=26).encode(x=xl, y=yb, tooltip=[alt.Tooltip("fmt:N", title="")])
    rotm = alt.Chart(md_).mark_text(align="left", dx=8, dy=-11, color=AZUL_ESCURO, fontWeight=600, fontSize=11).encode(
        x=xl, y=yb, text="fmt:N")
    grafico(nuvem + tick + rotm, 360)
    nota(f"Cada ponto é um município; o traço azul marca a mediana da faixa. Gasto real total por habitante em {ANO}, "
         "escala logarítmica.")

    # ---- Capítulo 3: para onde cresce
    g0 = gasto[gasto["ano"].isin([ANO_INI, ANO])].pivot_table(index=["cod_ibge", "funcao_grupo"], columns="ano",
                                                              values="valor_real", aggfunc="sum", fill_value=0)
    por_f = g0.groupby("funcao_grupo").sum()
    var = (por_f[ANO] / por_f[ANO_INI] - 1).reindex(FUNCOES).dropna().sort_values(ascending=False)
    aum = (g0[ANO] - g0[ANO_INI]).rename("aum").reset_index()
    conc = {}
    for f_ in FUNCOES:
        a = aum[aum["funcao_grupo"] == f_]["aum"]
        conc[f_] = a.nlargest(5).sum() / a.sum() if a.sum() > 0 else np.nan
    top = var.index[0]
    concentrado = conc[top] >= 0.5
    capitulo("03", "Para onde o gasto cresce",
             f"{top} foi a função que mais cresceu: {pct(var.iloc[0], 0, True)} acima da inflação"
             + (f" — mas cinco municípios respondem por {pct(conc[top], 0)} do aumento" if concentrado else ""),
             "Crescimento real do gasto de cada função entre "
             f"{ANO_INI} e {ANO}. A coluna à direita mostra quanto do aumento veio dos cinco municípios que mais "
             "ampliaram o gasto na função: valores altos indicam um movimento concentrado, e não generalizado.")
    d = var.rename("v").reset_index().rename(columns={"funcao_grupo": "Função"})
    d["fmt"] = d["v"].map(lambda v: pct(v, 0, True))
    d["conc"] = d["Função"].map(conc)
    d["conc_fmt"] = d["conc"].map(lambda v: pct(v, 0))
    d["destaque"] = np.where(d["conc"] >= 0.5, "concentrado", "difuso")
    ordem_f = d["Função"].tolist()
    # um único gráfico com dois painéis que compartilham o eixo das funções: cada linha lê-se da esquerda à direita
    y_f = alt.Y("Função:N", sort=ordem_f, title=None)
    base = alt.Chart(d).encode(
        y=y_f,
        x=alt.X("v:Q", title="Crescimento real do gasto", axis=alt.Axis(labelExpr=eixo_br(0, sufixo="%"), tickCount=4),
                scale=alt.Scale(domain=[min(0, d["v"].min() * 120), d["v"].max() * 118])),
        tooltip=["Função", alt.Tooltip("fmt:N", title="Crescimento real")]).transform_calculate(v="datum.v * 100")
    TIT = dict(anchor="start", fontSize=12.5, color=TINTA2, fontWeight=500)
    esq = (base.mark_bar(size=18, color=AZUL) + base.mark_text(align="left", dx=6).encode(text="fmt:N")).properties(
        title=alt.TitleParams("Quanto cresceu", **TIT))
    base_c = alt.Chart(d).encode(
        y=alt.Y("Função:N", sort=ordem_f, title=None, axis=None),
        tooltip=["Função", alt.Tooltip("conc_fmt:N", title="Do aumento, nos 5 municípios que mais cresceram")])
    trilho = base_c.mark_bar(size=18, color=CONTEXTO_CLARO, cornerRadiusEnd=4).encode(
        x=alt.X("um:Q", title="Parcela nos 5 municípios que mais cresceram", scale=alt.Scale(domain=[0, 1]),
                axis=alt.Axis(format="%", values=[0, 0.5, 1]))).transform_calculate(um="1")
    barra = base_c.mark_bar(size=18).encode(
        x="conc:Q", color=alt.Color("destaque:N", scale=alt.Scale(domain=["concentrado", "difuso"],
                                                                  range=[TINTA2, CONTEXTO]), legend=None))
    txt = base_c.mark_text(align="left", dx=4, color=TINTA, fontWeight=600).encode(x="conc:Q", text="conc_fmt:N")
    dir_ = (trilho + barra + txt).properties(title=alt.TitleParams("Quão concentrado foi o aumento", **TIT))
    # mesma altura, mesmo título e mesmo eixo inferior nos dois: as linhas ficam alinhadas e ocupam a largura da tela
    c_esq, c_dir = st.columns([2.6, 1], gap="medium")
    with c_esq:
        grafico(esq, 320)
    with c_dir:
        grafico(dir_, 320)
    nota("Leia cada linha da esquerda para a direita. Barra escura: mais da metade do aumento da função veio de apenas "
         "cinco municípios — um movimento concentrado, não generalizado.")

    # ---- Capítulo 4: o que o gasto compra
    principal = rob[rob["especificacao"].str.startswith("Principal")].iloc[0]
    capitulo("04", "O que o gasto compra",
             "Gastar mais por aluno não garante um IDEB maior",
             "Comparados municípios de mesmo porte, renda e composição de matrículas, a diferença de gasto por aluno "
             "praticamente não se associa ao IDEB dos anos iniciais. O que mais chama atenção é a dispersão: municípios "
             "que gastam o mesmo chegam a resultados muito diferentes.")
    col1, col2 = st.columns([1, 2], gap="large")
    with col1:
        html(f"<div class='tese'><div class='peq'>+10% de gasto por aluno está associado a</div>"
             f"<div class='grande'>{sinal(principal['efeito_10pct'], 3)}</div>"
             f"<div class='meio'>ponto de IDEB (intervalo de 95%: {sinal(principal['ic_inf'], 3)} a "
             f"{sinal(principal['ic_sup'], 3)})</div>"
             f"<div class='peq'>Efeito estatisticamente indistinguível de zero. Para comparação: dentro de uma mesma "
             f"faixa de gasto, os 10% melhores municípios superam os 10% piores em cerca de 1,2 ponto.</div></div>")
    with col2:
        fc = mun.dropna(subset=["classe", "gasto_aluno"])
        lo, hi = fc["gasto_aluno"].quantile(0.005), fc["gasto_aluno"].quantile(0.995)
        f2 = fc[fc["gasto_aluno"].between(lo, hi)].copy()
        f2["fmt"] = f2["residuo_medio"].map(sinal)
        ticks = [t for t in [5000, 7500, 10000, 15000, 20000, 30000] if lo <= t <= hi]
        x = alt.X("gasto_aluno:Q", title="Gasto em educação por aluno (escala log)",
                  scale=alt.Scale(type="log", domain=[lo * 0.97, hi * 1.03], nice=False),
                  axis=alt.Axis(values=ticks, labelExpr=eixo_br(0, "R$ ")))
        y = alt.Y("residuo_medio:Q", title="IDEB acima (+) ou abaixo (−) do esperado", axis=alt.Axis(labelExpr=eixo_br(1)))
        ch = (alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=TINTA3).encode(y="y:Q")
              + alt.Chart(f2).mark_circle(size=24, opacity=0.85).encode(
                  x=x, y=y, color=alt.Color("classe:N", scale=ESC_CLASSE, title=None),
                  tooltip=[alt.Tooltip("municipio:N", title="Município"), alt.Tooltip("fmt:N", title="Diferença")]))
        grafico(ch, 300)
    nota("Detalhes do modelo, robustez e lista completa na aba <b>Gasto e educação</b>.")

# =============================================================================
# 2. MAPA
# =============================================================================
INDICADORES = ["Gasto por habitante", "Gasto por habitante em uma função", "Participação de uma função no gasto",
               f"Crescimento real {ANO_INI}–{ANO}", "Perfil de gasto", "IDEB em relação ao esperado"]


def faixas_quantis(s, k=7, fmt=reais):
    cortes = sorted(set(arred(v) for v in s.quantile(np.linspace(0, 1, k + 1)[1:-1]).values))
    rot = [f"até {fmt(cortes[0])}"] + [f"{fmt(a)} a {fmt(b)}" for a, b in zip(cortes[:-1], cortes[1:])] \
        + [f"acima de {fmt(cortes[-1])}"]
    cat = pd.cut(s, [-np.inf] + cortes + [np.inf], labels=rot)
    return cat.astype(str).where(s.notna(), None), rot


with abas[1]:
    if MALHA is None:
        st.info("Malha municipal não encontrada. Rode `python src/fase4_dados_dashboard.py`.")
    else:
        c1, c2, c3 = st.columns([1.6, 1.2, 1.2])
        ind = c1.selectbox("Indicador", INDICADORES)
        func = c2.selectbox("Função", FUNCOES, disabled="função" not in ind.lower(),
                            help="Usada nos indicadores por função")
        reg = c3.selectbox("Região intermediária (IBGE)", ["Minas Gerais inteira"] + REGIOES)

        d = mun[["cod_ibge", "municipio", "porte", "regiao", "nome_grupo", "gasto_hab_ano", "crescimento",
                 "classe", "residuo_medio"]].copy()
        numerico, formato = True, reais
        if ind == "Gasto por habitante":
            d["valor"] = d["gasto_hab_ano"]
            titulo_mapa, sub_mapa = f"Gasto real por habitante em {ANO}", "Sete faixas com aproximadamente o mesmo número de municípios."
        elif ind == "Gasto por habitante em uma função":
            v = gasto[(gasto["ano"] == ANO) & (gasto["funcao"] == func)].groupby("cod_ibge")["per_capita_real"].sum()
            d["valor"] = d["cod_ibge"].map(v).fillna(0)
            titulo_mapa, sub_mapa = f"Gasto real por habitante em {func.lower()}, {ANO}", "Sete faixas com aproximadamente o mesmo número de municípios."
        elif ind == "Participação de uma função no gasto":
            g = gasto[gasto["ano"] == ANO]
            v = g[g["funcao"] == func].groupby("cod_ibge")["valor_real"].sum() / g.groupby("cod_ibge")["valor_real"].sum()
            d["valor"], formato = d["cod_ibge"].map(v).fillna(0), (lambda x: pct(x, 0))
            titulo_mapa, sub_mapa = f"Participação de {func.lower()} no gasto total, {ANO}", "Sete faixas com aproximadamente o mesmo número de municípios."
        elif ind.startswith("Crescimento"):
            d["valor"], formato = d["crescimento"], (lambda x: pct(x, 0, True))
            titulo_mapa = f"Crescimento real do gasto total, {ANO_INI}–{ANO}"
            sub_mapa = "Vermelho: queda real; azul: alta, mais escuro quanto maior. Mediana estadual: " \
                       f"{pct(d['valor'].median(), 0, True)}."
        else:
            numerico = False
            titulo_mapa = "Perfis de gasto (2023–2025)" if ind == "Perfil de gasto" else \
                "IDEB dos anos iniciais em relação ao esperado para o perfil"
            sub_mapa = ("Agrupamento dos municípios pelo modo como dividem o orçamento." if ind == "Perfil de gasto" else
                        "Resultado consistentemente acima ou abaixo do previsto em 2017–2025. Branco: menos de três edições.")

        if numerico:
            d["valor_fmt"] = d["valor"].map(formato)
            if ind.startswith("Crescimento"):
                cortes = [-np.inf, -0.2, 0, 0.25, 0.5, 1.0, 1.5, np.inf]
                rotulos = ["queda acima de 20%", "queda de até 20%", "alta de até 25%", "25% a 50%", "50% a 100%",
                           "100% a 150%", "acima de 150%"]
                d["faixa"] = pd.cut(d["valor"], cortes, labels=rotulos).astype(str).where(d["valor"].notna(), None)
                cores = [DIV_NEG[0], DIV_NEG[2], DIV_POS[0], DIV_POS[1], DIV_POS[2], DIV_POS[3], "#e3f0ff"]
            else:
                d["faixa"], rotulos = faixas_quantis(d["valor"], fmt=formato)
                cores = SEQ[:len(rotulos)]
            campo, esc = "faixa", alt.Scale(domain=rotulos, range=cores)
        elif ind == "Perfil de gasto":
            campo, esc, rotulos, cores = "nome_grupo", ESC_PERFIL, list(NOMES_PERFIL), CORES_PERFIL
            d["valor_fmt"] = d["nome_grupo"]
        else:
            d["classe"] = d["classe"].fillna("sem edições suficientes")
            rotulos, cores = CLASSES + ["sem edições suficientes"], CORES_CLASSE + ["#1f2738"]
            campo, esc = "classe", alt.Scale(domain=rotulos, range=cores)
            d["valor_fmt"] = d["residuo_medio"].map(sinal)

        if reg != "Minas Gerais inteira":
            d_mapa = d[d["regiao"] == reg]
            feats = [f for f in MALHA if f["properties"]["cod_ibge"] in set(d_mapa["cod_ibge"])]
            cod_reg = mun.loc[mun["regiao"] == reg, "cod_regiao"].iloc[0]
            feats_reg = [f for f in (MALHA_REG or []) if f["properties"]["cod_regiao"] == cod_reg]
        else:
            d_mapa, feats, feats_reg = d, MALHA, (MALHA_REG or [])

        col_m, col_p = st.columns([1.85, 1], gap="large")
        with col_m:
            secao(titulo_mapa, sub_mapa)
            campos = ["municipio", "porte", "regiao", "nome_grupo", "valor_fmt", campo]
            geo = alt.Data(values=feats)
            sel = alt.selection_point(fields=["cod_ibge"], name="sel", on="click", clear=False)
            tip_valor = {"nome_grupo": "Perfil", "classe": "Diferença média do IDEB"}.get(campo, ind)
            camada = (alt.Chart(geo).transform_calculate(cod_ibge="datum.properties.cod_ibge")
                      .transform_lookup(lookup="cod_ibge", from_=alt.LookupData(d_mapa, "cod_ibge", list(dict.fromkeys(campos))))
                      .mark_geoshape(stroke=SUPERFICIE, strokeWidth=0.3)
                      .encode(color=alt.Color(f"{campo}:N", scale=esc, legend=None),
                              tooltip=[alt.Tooltip("municipio:N", title="Município"), alt.Tooltip("regiao:N", title="Região"),
                                       alt.Tooltip("porte:N", title="Porte"), alt.Tooltip("valor_fmt:N", title=tip_valor)])
                      .add_params(sel))
            camadas = camada
            if feats_reg:
                camadas += alt.Chart(alt.Data(values=feats_reg)).mark_geoshape(fill=None, stroke=TINTA2, strokeWidth=1.1)
            camadas += (alt.Chart(geo).transform_calculate(cod_ibge="datum.properties.cod_ibge")
                        .transform_filter(f"datum.cod_ibge == {COD}")
                        .mark_geoshape(fill=None, stroke=TINTA, strokeWidth=2.2))
            grafico(camadas.project("mercator"), 600, "mapa", selecionar("mapa"))
            nota("Linhas escuras: as 13 regiões intermediárias do IBGE. Contorno preto: município em foco. "
                 "Clique em um município para colocá-lo em foco.")

        with col_p:
            # distribuição = legenda
            secao("Distribuição", "Quantos municípios em cada faixa — as cores são as do mapa.")
            cont = d_mapa[campo].value_counts().reindex(rotulos).fillna(0).rename("n").reset_index()
            cont.columns = ["faixa", "n"]
            cont["foco"] = cont["faixa"] == d.set_index("cod_ibge").loc[COD, campo]
            cont["marca"] = np.where(cont["foco"], "◀ " + foco["municipio"], "")
            base = alt.Chart(cont).encode(y=alt.Y("faixa:N", sort=rotulos, title=None),
                                          x=alt.X("n:Q", title=None, axis=None, scale=alt.Scale(domain=[0, cont["n"].max() * 1.9])))
            leg = (base.mark_bar(size=15).encode(color=alt.Color("faixa:N", scale=esc, legend=None),
                                                 tooltip=[alt.Tooltip("faixa:N", title="Faixa"), alt.Tooltip("n:Q", title="Municípios")])
                   + base.mark_text(align="left", dx=5).encode(text="n:Q")
                   + base.mark_text(align="left", dx=30, color=TINTA, fontWeight=600).encode(text="marca:N"))
            grafico(leg, 30 * len(rotulos) + 10)

            # regiões
            if reg == "Minas Gerais inteira":
                if numerico:
                    secao("Regiões", "Mediana do indicador por região intermediária.")
                    r = d.groupby("regiao")["valor"].median().sort_values(ascending=False).rename("v").reset_index()
                    r["fmt"] = r["v"].map(formato)
                    r["foco"] = np.where(r["regiao"] == foco["regiao"], "foco", "outras")
                    base = alt.Chart(r).encode(
                        y=alt.Y("regiao:N", sort=r["regiao"].tolist(), title=None),
                        x=alt.X("v:Q", title=None, axis=None, scale=alt.Scale(domain=[min(0, r["v"].min() * 1.2), r["v"].max() * 1.45])),
                        tooltip=[alt.Tooltip("regiao:N", title="Região"), alt.Tooltip("fmt:N", title="Mediana")])
                    ch = (base.mark_bar(size=13).encode(color=alt.Color("foco:N", scale=alt.Scale(
                        domain=["foco", "outras"], range=[AZUL, CONTEXTO]), legend=None))
                          + base.mark_text(align="left", dx=5).encode(text="fmt:N"))
                    grafico(ch, 22 * len(r) + 10)
                else:
                    secao("Regiões", "Composição de cada região intermediária.")
                    r = d.groupby(["regiao", campo]).size().rename("n").reset_index()
                    r["p"] = r["n"] / r.groupby("regiao")["n"].transform("sum")
                    ordem_r = (r[r[campo] == rotulos[0]].sort_values("p", ascending=False)["regiao"].tolist()
                               + [x for x in REGIOES if x not in set(r[r[campo] == rotulos[0]]["regiao"])])
                    r["ordem"] = r[campo].map({k: i for i, k in enumerate(rotulos)})
                    ch = alt.Chart(r).mark_bar(size=13, cornerRadiusEnd=0, stroke=SUPERFICIE, strokeWidth=1).encode(
                        y=alt.Y("regiao:N", sort=ordem_r, title=None),
                        x=alt.X("p:Q", title=None, stack="normalize", axis=alt.Axis(format="%", values=[0, 0.5, 1])),
                        color=alt.Color(f"{campo}:N", scale=esc, legend=None), order="ordem:Q",
                        tooltip=[alt.Tooltip("regiao:N", title="Região"), alt.Tooltip(f"{campo}:N", title="Categoria"),
                                 alt.Tooltip("n:Q", title="Municípios")])
                    grafico(ch, 22 * len(REGIOES) + 30)

            # município em foco
            v_foco = d.set_index("cod_ibge").loc[COD]
            contexto = f"{foco['regiao']} · {foco['porte']} habitantes"
            if numerico:
                pctl = (d["valor"] < v_foco["valor"]).mean()
                linha2 = f"maior que em {pct(pctl, 0)} dos municípios do estado"
            else:
                linha2 = ""
            html(f"<div class='foco'><div class='eyebrow'>Município em foco</div><div class='n'>{foco['municipio']}</div>"
                 f"<div class='v'>{v_foco['valor_fmt']}</div><div class='c'>{contexto}<br>{linha2}</div>"
                 f"<div class='c' style='margin-top:.4rem'>Ficha completa na aba <b>Município</b>.</div></div>")

# =============================================================================
# 3. MUNICÍPIO
# =============================================================================
with abas[2]:
    badges = (badge(foco["regiao"]) + badge(foco["porte"] + " habitantes")
              + badge(foco["nome_grupo"], COR_PERFIL.get(foco["nome_grupo"])))
    if pd.notna(foco["classe"]):
        badges += badge("IDEB " + foco["classe"], dict(zip(CLASSES, CORES_CLASSE))[foco["classe"]])
    html(f"<div class='eyebrow'>Ficha do município</div><div class='mun-nome'>{foco['municipio']}</div>{badges}")

    grupos = {"20 municípios mais parecidos": viz.loc[viz["cod_ibge"] == COD, "cod_vizinho"].tolist(),
              "Mesmo porte": mun.loc[mun["porte"] == foco["porte"], "cod_ibge"].tolist(),
              "Mesmo perfil de gasto": mun.loc[mun["grupo"] == foco["grupo"], "cod_ibge"].tolist(),
              "Mesma região": mun.loc[mun["regiao"] == foco["regiao"], "cod_ibge"].tolist()}
    escolha = st.radio("Comparar com", list(grupos), horizontal=True,
                       help="Grupo de referência usado nos indicadores e gráficos desta ficha")
    pares = [c_ for c_ in grupos[escolha] if c_ != COD]
    n_par = len(pares)
    poucos = n_par < 10

    med_par = mun.loc[mun["cod_ibge"].isin(pares), "gasto_hab_ano"].median()
    c = st.columns(4)
    kpi(c[0], "População", br(foco["populacao"]), f"{foco['porte']} habitantes")
    dif = foco["gasto_hab_ano"] / med_par - 1
    kpi(c[1], f"Gasto por habitante ({ANO})", reais(foco["gasto_hab_ano"]),
        f"{pct(abs(dif), 0)} {'acima' if dif >= 0 else 'abaixo'} da mediana do grupo ({reais(med_par)}; n = {n_par})")
    kpi(c[2], "Posição no estado", f"{br(max(1, 100 * foco['percentil']))}º percentil",
        f"gasta mais por habitante que {pct(foco['percentil'], 0)} dos municípios")
    if pd.notna(foco["ideb_medio"]):
        kpi(c[3], "IDEB médio, anos iniciais", br(foco["ideb_medio"], 1),
            f"esperado para o perfil: {br(foco['previsto_medio'], 1)} ({sinal(foco['residuo_medio'])})")
    else:
        kpi(c[3], "IDEB médio, anos iniciais", "—", "sem IDEB da rede municipal no período")
    if poucos:
        nota(f"O grupo de comparação tem apenas {n_par} municípios; as diferenças abaixo são descritivas e não "
             "devem ser lidas como padrão.")

    col1, col2 = st.columns(2, gap="large")
    pf = gasto[(gasto["ano"] == ANO) & gasto["cod_ibge"].isin(pares + [COD])].groupby(
        ["cod_ibge", "funcao_grupo"])["per_capita_real"].sum().unstack(fill_value=0).reindex(columns=ORDEM_FUNC, fill_value=0)
    with col1:
        proprio = pf.loc[COD] if COD in pf.index else pd.Series(0.0, index=ORDEM_FUNC)
        ref = pf.loc[pf.index.isin(pares)]
        q = ref.quantile([0.25, 0.5, 0.75]).T
        dif_r = (proprio - q[0.5]).drop("Demais funções")
        rel = (proprio / q[0.5].replace(0, np.nan) - 1)
        if not poucos and len(dif_r) and dif_r.abs().max() > 0:
            k = dif_r.abs().idxmax()   # maior diferença em reais por habitante, não em percentual
            tit = (f"{k} é onde {foco['municipio']} mais se afasta do grupo: "
                   f"{'+' if dif_r[k] > 0 else '−'}{reais(abs(dif_r[k]))} por habitante ({pct(rel[k], 0, True)})")
        else:
            tit = "Gasto por função em relação ao grupo de comparação"
        secao(tit, f"R$ por habitante em {ANO}. Faixa cinza: metade central do grupo (P25–P75); traço: mediana; "
                   f"ponto azul: {foco['municipio']}.")
        d = pd.DataFrame({"Função": ORDEM_FUNC, "mun": proprio.values, "p25": q[0.25].values, "p50": q[0.5].values,
                          "p75": q[0.75].values})
        for col_ in ["mun", "p25", "p50", "p75"]:
            d[col_ + "_f"] = d[col_].map(reais)
        y = alt.Y("Função:N", sort=ORDEM_FUNC, title=None)
        tip = ["Função", alt.Tooltip("mun_f:N", title=foco["municipio"]), alt.Tooltip("p50_f:N", title="Mediana do grupo"),
               alt.Tooltip("p25_f:N", title="P25"), alt.Tooltip("p75_f:N", title="P75")]
        xs = alt.X("p25:Q", title=None, axis=alt.Axis(labelExpr=eixo_br(0, "R$ "), tickCount=4))
        ch = (alt.Chart(d).mark_bar(size=14, color=CONTEXTO_CLARO, cornerRadius=3).encode(y=y, x=xs, x2="p75:Q", tooltip=tip)
              + alt.Chart(d).mark_tick(color=TINTA2, thickness=2, size=18).encode(y=y, x="p50:Q", tooltip=tip)
              + pontos(alt.Chart(d), 90).encode(y=y, x="mun:Q", tooltip=tip))
        grafico(ch, 330)
    with col2:
        serie = painel[painel["cod_ibge"].isin(pares)]
        fx = serie.groupby("ano")["gasto_total_per_capita_real"].quantile([0.25, 0.5, 0.75]).unstack().reset_index()
        fx.columns = ["ano", "p25", "p50", "p75"]
        pr = painel[painel["cod_ibge"] == COD][["ano", "gasto_total_per_capita_real"]].rename(
            columns={"gasto_total_per_capita_real": "v"})
        pr["fmt"] = pr["v"].map(reais)
        secao("Evolução do gasto real por habitante",
              f"Faixa cinza: metade central do grupo de comparação (n = {n_par}); linha cinza: mediana do grupo.")
        xa = alt.X("ano:O", title=None, axis=alt.Axis(labelAngle=0))
        ch = (alt.Chart(fx).mark_area(color=TINTA3, opacity=0.14).encode(x=xa, y="p25:Q", y2="p75:Q")
              + alt.Chart(fx).mark_line(color=TINTA3, strokeWidth=1.5).encode(x=xa, y="p50:Q")
              + alt.Chart(pr).mark_line(color=AZUL, strokeWidth=2.5).encode(
                  x=xa, y=alt.Y("v:Q", title=None, scale=alt.Scale(zero=False), axis=alt.Axis(labelExpr=eixo_br(0, "R$ "))))
              + pontos(alt.Chart(pr), 60).encode(x=xa, y="v:Q", tooltip=[alt.Tooltip("ano:O", title="Ano"),
                                                                         alt.Tooltip("fmt:N", title="Gasto/hab")]))
        grafico(ch, 330)

    col3, col4 = st.columns(2, gap="large")
    with col3:
        secao(f"{foco['municipio']} entre os 853 municípios",
              f"Gasto real por habitante em {ANO}, escala logarítmica. Pontos escuros: grupo de comparação.")
        d = mun[["cod_ibge", "municipio", "gasto_hab_ano"]].dropna().copy()
        d["jit"] = np.random.default_rng(1).uniform(-1, 1, len(d))
        d["fmt"] = d["gasto_hab_ano"].map(reais)
        d["papel"] = np.where(d["cod_ibge"].isin(pares), "grupo", "outros")
        lo, hi = d["gasto_hab_ano"].min(), d["gasto_hab_ano"].max()
        ticks = [t for t in [2000, 3000, 5000, 10000, 20000, 30000, 50000] if lo * 0.9 <= t <= hi * 1.1]
        x = alt.X("gasto_hab_ano:Q", title=None, scale=alt.Scale(type="log", domain=[lo * 0.95, hi * 1.05], nice=False),
                  axis=alt.Axis(values=ticks, labelExpr=eixo_br(0, "R$ ")))
        y = alt.Y("jit:Q", axis=None, scale=alt.Scale(domain=[-1.7, 1.9]))
        sel_d = alt.selection_point(fields=["cod_ibge"], name="sel", on="click", clear=False)
        nuvem = alt.Chart(d).mark_circle(size=22).encode(
            x=x, y=y, color=alt.Color("papel:N", scale=alt.Scale(domain=["grupo", "outros"], range=[TINTA3, CONTEXTO_CLARO]),
                                      legend=None),
            tooltip=[alt.Tooltip("municipio:N", title="Município"), alt.Tooltip("fmt:N", title="Gasto/hab")]).add_params(sel_d)
        este = d[d["cod_ibge"] == COD].assign(jit=0)
        ch = (nuvem + pontos(alt.Chart(este), 150).encode(x=x, y=y)
              + alt.Chart(este).mark_text(dy=-17, fontWeight=600, color=TINTA).encode(x=x, y=y, text="municipio:N"))
        grafico(ch, 210, "faixa", selecionar("faixa"))
    with col4:
        di = ideb[ideb["cod_ibge"] == COD].copy()
        if len(di):
            secao("IDEB observado e esperado para o perfil",
                  f"Anos iniciais, rede municipal. Faixa: erro típico do modelo (±{br(RMSE_IDEB, 2)} ponto) em torno do "
                  "esperado.")
            di["inf"], di["sup"] = di["previsto"] - RMSE_IDEB, di["previsto"] + RMSE_IDEB
            di["o_f"], di["p_f"] = di["ideb"].map(lambda v: br(v, 1)), di["previsto"].map(lambda v: br(v, 1))
            xa = alt.X("ano:O", title=None, axis=alt.Axis(labelAngle=0))
            tip = [alt.Tooltip("ano:O", title="Edição"), alt.Tooltip("o_f:N", title="Observado"),
                   alt.Tooltip("p_f:N", title="Esperado")]
            leg = alt.Scale(domain=["Observado", "Esperado pelo perfil"], range=[AZUL, TINTA2])
            ch = (alt.Chart(di).mark_area(color=TINTA3, opacity=0.13).encode(x=xa, y=alt.Y("inf:Q", title=None,
                  scale=alt.Scale(zero=False), axis=alt.Axis(labelExpr=eixo_br(1), tickCount=5)), y2="sup:Q")
                  + alt.Chart(di).mark_line(strokeDash=[5, 4], strokeWidth=1.6).encode(
                      x=xa, y="previsto:Q", color=alt.Color("s:N", scale=leg)).transform_calculate(s="'Esperado pelo perfil'")
                  + alt.Chart(di).mark_line(strokeWidth=2.5).encode(
                      x=xa, y="ideb:Q", color=alt.Color("s:N", scale=leg)).transform_calculate(s="'Observado'")
                  + pontos(alt.Chart(di), 70).encode(x=xa, y="ideb:Q", tooltip=tip))
            grafico(ch, 230)
            if pd.notna(foco["classe"]):
                txt = {"acima do esperado": "fica <b>consistentemente acima</b> do esperado",
                       "abaixo do esperado": "fica <b>consistentemente abaixo</b> do esperado",
                       "dentro do esperado": "fica <b>dentro do esperado</b>"}[foco["classe"]]
                aviso = " O IDEB variou mais de 2 pontos entre edições; leia com cautela." if foco["salto_atipico"] else ""
                nota(f"{foco['municipio']} {txt} para o seu perfil: diferença média de {sinal(foco['residuo_medio'])} "
                     f"ponto (IC 95%: {sinal(foco['ic_inf'])} a {sinal(foco['ic_sup'])}; {int(foco['edicoes'])} edições).{aviso}")
        else:
            secao("IDEB observado e esperado para o perfil")
            nota("Sem IDEB da rede municipal nas edições analisadas.")

    secao("Os 10 municípios com padrão de gasto mais parecido",
          "Semelhança calculada sobre a composição do gasto e o gasto por habitante em 2023–2025.")
    vz = viz[(viz["cod_ibge"] == COD) & (viz["ordem"] <= 10)].merge(mun, left_on="cod_vizinho", right_on="cod_ibge",
                                                                   suffixes=("", "_v"))
    st.dataframe(pd.DataFrame({
        "Município": vz["municipio"], "Região": vz["regiao"], "Porte": vz["porte"], "Perfil": vz["nome_grupo"],
        f"Gasto/hab ({ANO})": vz["gasto_hab_ano"].map(reais), "IDEB médio": vz["ideb_medio"].map(lambda v: br(v, 1)),
        "IDEB vs. esperado": vz["classe"].fillna("—"),
    }), hide_index=True, width="stretch")

# =============================================================================
# 4. COMPARAR
# =============================================================================
with abas[3]:
    SERIES_COMP = ["#338ced", "#eb6834", "#1baf7a", "#c2457a", "#9887ef"]
    if "cores_comp" not in st.session_state:
        st.session_state["cores_comp"] = {}
    padrao = [foco["rotulo"]] + [r for r in mun.nlargest(3, "populacao")["rotulo"] if r != foco["rotulo"]][:2]
    sel = st.multiselect("Municípios (até 5)", ROTULOS, default=padrao, max_selections=5)
    if sel:
        cods = [int(mun.loc[mun["rotulo"] == r, "cod_ibge"].iloc[0]) for r in sel]
        cores = {k: v for k, v in st.session_state["cores_comp"].items() if k in cods}
        for cd in cods:   # a cor acompanha o município enquanto ele estiver selecionado
            if cd not in cores:
                cores[cd] = next(c_ for c_ in SERIES_COMP if c_ not in cores.values())
        st.session_state["cores_comp"] = cores
        esc = alt.Scale(domain=[nome_de[c_] for c_ in cods], range=[cores[c_] for c_ in cods])
        altura_comp = max(380, 150 + 34 * len(cods) * 3)   # os dois gráficos com a mesma altura
        col1, col2 = st.columns(2, gap="large")
        with col1:
            secao("Gasto por habitante, por função", f"R$ por habitante em {ANO}")
            pf = gasto[(gasto["ano"] == ANO) & gasto["cod_ibge"].isin(cods)].groupby(
                ["cod_ibge", "funcao_grupo"], as_index=False)["per_capita_real"].sum()
            pf["Município"], pf["fmt"] = pf["cod_ibge"].map(nome_de), pf["per_capita_real"].map(reais)
            ch = alt.Chart(pf).mark_bar(size=max(5, 16 - 2 * len(cods))).encode(
                y=alt.Y("funcao_grupo:N", sort=ORDEM_FUNC, title=None),
                yOffset=alt.YOffset("Município:N", sort=[nome_de[c_] for c_ in cods]),
                x=alt.X("per_capita_real:Q", title=None, axis=alt.Axis(labelExpr=eixo_br(0, "R$ "), tickCount=4)),
                color=alt.Color("Município:N", scale=esc),
                tooltip=["Município", alt.Tooltip("funcao_grupo:N", title="Função"), alt.Tooltip("fmt:N", title="R$/hab")])
            grafico(ch, altura_comp)
        with col2:
            secao("Evolução do gasto real por habitante", f"R$ por habitante, {ANO_INI}–{ANO}")
            sc = painel[painel["cod_ibge"].isin(cods)].assign(Município=lambda x: x["cod_ibge"].map(nome_de))
            sc["fmt"] = sc["gasto_total_per_capita_real"].map(reais)
            base = alt.Chart(sc).encode(
                x=alt.X("ano:O", title=None, axis=alt.Axis(labelAngle=0)),
                y=alt.Y("gasto_total_per_capita_real:Q", title=None, scale=alt.Scale(zero=False),
                        axis=alt.Axis(labelExpr=eixo_br(0, "R$ "), tickCount=5)),
                color=alt.Color("Município:N", scale=esc),
                tooltip=["Município", alt.Tooltip("ano:O", title="Ano"), alt.Tooltip("fmt:N", title="R$/hab")])
            grafico(base.mark_line() + base.mark_point(filled=True, size=50, stroke=SUPERFICIE, strokeWidth=2, opacity=1),
                    altura_comp)
        secao("Indicadores lado a lado")
        t = por_cod.loc[cods]
        st.dataframe(pd.DataFrame({
            "Município": t["municipio"], "Região": t["regiao"], "População": t["populacao"].map(br),
            "Perfil": t["nome_grupo"], f"Gasto/hab ({ANO})": t["gasto_hab_ano"].map(reais),
            f"Crescimento {ANO_INI}–{ANO}": t["crescimento"].map(lambda v: pct(v, 0, True)),
            "Saúde": t["Saúde"].map(pct), "Educação": t["Educação"].map(pct), "Administração": t["Administração"].map(pct),
            "IDEB médio": t["ideb_medio"].map(lambda v: br(v, 1)), "IDEB vs. esperado": t["classe"].fillna("—"),
        }), hide_index=True, width="stretch")
        nota("Participações por função referem-se ao gasto total de 2023–2025.")

# =============================================================================
# 5. PERFIS
# =============================================================================
with abas[4]:
    secao(f"{len(NOMES_PERFIL)} maneiras de dividir o orçamento",
          "Municípios agrupados (K-means) pela participação de oito funções no gasto total e pelo gasto por habitante, "
          "2023–2025. Os grupos são regiões de um contínuo: municípios na fronteira compartilham traços de dois perfis.")
    z = mun[VARS_PERFIL].copy()
    z["Gasto por habitante"] = np.log(z["Gasto por habitante"])
    z = (z - z.mean()) / z.std()
    centro = z.groupby(mun["nome_grupo"]).mean().reindex(NOMES_PERFIL.values)
    med = mun.groupby("nome_grupo").agg(n=("cod_ibge", "size"), pop=("populacao", "median"),
                                        gph=("Gasto por habitante", "median")).reindex(NOMES_PERFIL.values)
    cols = st.columns(len(NOMES_PERFIL))
    for col, nome in zip(cols, NOMES_PERFIL.values):
        traco = centro.loc[nome].abs().idxmax()
        val = mun.loc[mun["nome_grupo"] == nome, traco].median()
        geral = mun[traco].median()
        f_ = reais if traco == "Gasto por habitante" else pct
        col.markdown(
            f"<div class='perfil'><div class='barra' style='background:{COR_PERFIL[nome]}'></div>"
            f"<div class='nome'>{nome}</div>"
            f"<div class='meta'>{br(med.loc[nome, 'n'])} municípios · população mediana {br(med.loc[nome, 'pop'] / 1000, 1)} mil"
            f"<br>{reais(med.loc[nome, 'gph'])} por habitante"
            f"<br><b>{traco}</b>: {f_(val)} (todos: {f_(geral)})</div></div>", unsafe_allow_html=True)

    secao("O que distingue cada perfil",
          "Posição média do grupo em relação a todos os municípios, em desvios-padrão. Azul: acima da média; vermelho: abaixo.")
    d = centro.reset_index(names="Perfil").melt(id_vars="Perfil", var_name="Variável", value_name="z")
    d["fmt"] = d["z"].map(lambda v: sinal(v, 1))
    lim = float(np.ceil(d["z"].abs().max() * 2) / 2)
    base = alt.Chart(d).encode(
        x=alt.X("Variável:N", sort=VARS_PERFIL, title=None,
                axis=alt.Axis(labelAngle=0, orient="bottom", labelExpr="split(datum.label, ' ')", labelLimit=160)),
        y=alt.Y("Perfil:N", sort=list(NOMES_PERFIL.values), title=None, axis=alt.Axis(labelLimit=260)))
    ch = (base.mark_rect(cornerRadius=3, stroke=SUPERFICIE, strokeWidth=2).encode(
            color=alt.Color("z:Q", scale=alt.Scale(domain=[-lim, 0, lim], range=[DIV_NEG[1], NEUTRO_DIV, AZUL],
                                                  interpolate="lab"), legend=None),
            tooltip=["Perfil", "Variável", alt.Tooltip("fmt:N", title="Desvios-padrão")])
          + base.mark_text(fontSize=11.5, fontWeight=500).encode(
            text="fmt:N", color=alt.condition(f"abs(datum.z) > {lim * 0.55}", alt.value(SUPERFICIE), alt.value(TINTA))))
    grafico(ch, 62 * len(NOMES_PERFIL) + 50)

    # legenda única para os dois gráficos abaixo, para que comecem na mesma altura
    html("<div style='margin:1.2rem 0 -.4rem'>" + "".join(badge(n, COR_PERFIL[n]) for n in NOMES_PERFIL) + "</div>")
    col1, col2 = st.columns([1.6, 1], gap="large")
    with col1:
        secao("Municípios no espaço dos perfis",
              "Componentes principais. Clique em um ponto para pôr o município em foco.")
        d = mun[["cod_ibge", "municipio", "porte", "nome_grupo", "pc1", "pc2", "gasto_hab_ano"]].copy()
        d["fmt"] = d["gasto_hab_ano"].map(reais)
        sel_p = alt.selection_point(fields=["cod_ibge"], name="sel", on="click", clear=False)
        pts = alt.Chart(d).mark_circle(size=28, opacity=0.8).encode(
            x=alt.X("pc1:Q", title="Componente 1", axis=alt.Axis(labels=False, ticks=False)),
            y=alt.Y("pc2:Q", title="Componente 2", axis=alt.Axis(labels=False, ticks=False)),
            color=alt.Color("nome_grupo:N", scale=ESC_PERFIL, legend=None),
            tooltip=[alt.Tooltip("municipio:N", title="Município"), alt.Tooltip("porte:N", title="Porte"),
                     alt.Tooltip("nome_grupo:N", title="Perfil"), alt.Tooltip("fmt:N", title=f"Gasto/hab ({ANO})")]
        ).add_params(sel_p)
        este = d[d["cod_ibge"] == COD]
        ch = (pts + alt.Chart(este).mark_point(size=190, filled=False, color=TINTA, strokeWidth=2).encode(x="pc1:Q", y="pc2:Q")
              + alt.Chart(este).mark_text(dy=-16, fontWeight=600, color=TINTA).encode(x="pc1:Q", y="pc2:Q", text="municipio:N"))
        grafico(ch, 430, "pca", selecionar("pca"))
    with col2:
        secao("Perfis por porte", "Distribuição de cada faixa de população entre os perfis.")
        r = mun.groupby(["porte", "nome_grupo"]).size().rename("n").reset_index()
        r["ordem"] = r["nome_grupo"].map({k: i for i, k in enumerate(NOMES_PERFIL)})
        ch = alt.Chart(r).mark_bar(size=26, cornerRadiusEnd=0, stroke=SUPERFICIE, strokeWidth=1).encode(
            y=alt.Y("porte:N", sort=ORDEM_PORTE, title=None),
            x=alt.X("n:Q", stack="normalize", title=None, axis=alt.Axis(format="%", values=[0, 0.5, 1])),
            color=alt.Color("nome_grupo:N", scale=ESC_PERFIL, legend=None), order="ordem:Q",
            tooltip=[alt.Tooltip("porte:N", title="Porte"), alt.Tooltip("nome_grupo:N", title="Perfil"),
                     alt.Tooltip("n:Q", title="Municípios")])
        grafico(ch, 430)
        nota("A associação entre perfil e porte é forte (V de Cramér = 0,40), mas não absoluta: há municípios de "
             "quase todas as faixas em cada perfil.")

    tab = pd.DataFrame({"Perfil": NOMES_PERFIL.values})
    for v in VARS_PERFIL:
        m = mun.groupby("nome_grupo")[v].median().reindex(NOMES_PERFIL.values).values
        tab[v] = [reais(x) if v == "Gasto por habitante" else pct(x) for x in m]
    ver_dados(tab, "perfis_medianas", "Ver medianas de cada perfil")

# =============================================================================
# 6. GASTO E EDUCAÇÃO (P3 + P5)
# =============================================================================
with abas[5]:
    capitulo("A", "O efeito do gasto",
             "Medido por aluno, o gasto em educação não se associa ao IDEB depois dos controles",
             "Regressão do IDEB dos anos iniciais (rede municipal, 2017–2025) sobre o gasto por aluno, com controles de "
             "porte, renda, número de alunos e composição das matrículas, e erros-padrão agrupados por município. Cada "
             "linha é uma variação do modelo; o resultado só muda quando o gasto é medido por habitante — o que "
             "distorce a comparação, porque municípios pequenos têm poucos alunos por habitante na rede municipal.")
    r = rob.copy()
    r["papel"] = np.select([r["especificacao"].str.startswith("Principal"), r["especificacao"] == "Gasto por habitante"],
                           ["principal", "medida distorcida"], "robustez")
    r["rot"] = r["especificacao"] + " (n = " + r["n"].map(br) + ")"
    r["fmt"] = r.apply(lambda x: f"{sinal(x['efeito_10pct'], 3)} (IC {sinal(x['ic_inf'], 3)} a {sinal(x['ic_sup'], 3)})", axis=1)
    esc_p = alt.Scale(domain=["principal", "robustez", "medida distorcida"], range=[AZUL, TINTA2, VERMELHO])
    y = alt.Y("rot:N", sort=r["rot"].tolist(), title=None)
    x = alt.X("ic_inf:Q", title="Variação do IDEB associada a +10% de gasto (IC 95%)",
              axis=alt.Axis(labelExpr=eixo_br(3), tickCount=6))
    tip = [alt.Tooltip("especificacao:N", title="Especificação"), alt.Tooltip("fmt:N", title="Efeito")]
    ch = (alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=TINTA3).encode(x="x:Q")
          + alt.Chart(r).mark_rule(strokeWidth=2.5).encode(y=y, x=x, x2="ic_sup:Q", color=alt.Color("papel:N", scale=esc_p),
                                                           tooltip=tip)
          + alt.Chart(r).mark_point(filled=True, size=110, opacity=1, stroke=SUPERFICIE, strokeWidth=2).encode(
              y=y, x="efeito_10pct:Q", color=alt.Color("papel:N", scale=esc_p, title=None), tooltip=tip))
    grafico(ch, 300)

    fc = mun.dropna(subset=["classe"]).copy()
    capitulo("B", "Quem fica fora da curva",
             f"{n_ac} municípios ficam consistentemente acima do IDEB esperado para o seu perfil, e {n_ab}, abaixo",
             "Um modelo de gradient boosting estima o IDEB esperado de cada município a partir do perfil, com previsões "
             "fora da amostra. Fica fora da curva quem, em ao menos três edições, se afasta do esperado de forma "
             "estatisticamente consistente (com correção para múltiplas comparações) e em pelo menos 0,5 ponto. "
             "<b>Isso não indica, por si só, melhor ou pior gestão</b>: a diferença também reflete fatores que o modelo "
             "não observa, como a escolaridade das famílias.")
    c1, c2 = st.columns([1, 2])
    portes = c1.multiselect("Porte", ORDEM_PORTE, default=[], placeholder="Todos os portes") or ORDEM_PORTE
    busca = c2.text_input("Destacar município", placeholder="Digite parte do nome")
    f = fc[fc["porte"].isin(portes)].copy()
    for col_, casas in [("residuo_medio", 2), ("ic_inf", 2), ("ic_sup", 2)]:
        f[col_ + "_f"] = f[col_].map(lambda v: sinal(v, casas))
    f["fmt_i"], f["fmt_p"] = f["ideb_medio"].map(lambda v: br(v, 2)), f["previsto_medio"].map(lambda v: br(v, 2))
    f["fmt_g"] = f["gasto_aluno"].map(reais)
    col1, col2 = st.columns([1.25, 1], gap="large")
    with col1:
        secao("Resultado e gasto por aluno", "Cada ponto é um município. Clique para pôr em foco.")
        lo, hi = f["gasto_aluno"].quantile(0.003), f["gasto_aluno"].max()
        ticks = [t for t in [5000, 7500, 10000, 15000, 20000, 30000, 50000, 100000] if lo * 0.95 <= t <= hi * 1.05]
        x = alt.X("gasto_aluno:Q", title="Gasto real em educação por aluno (escala log)",
                  scale=alt.Scale(type="log", nice=False, domain=[lo * 0.95, hi * 1.05]),
                  axis=alt.Axis(values=ticks, labelExpr=eixo_br(0, "R$ ")))
        y = alt.Y("residuo_medio:Q", title="IDEB observado − esperado", axis=alt.Axis(labelExpr=eixo_br(1)))
        tip = [alt.Tooltip("municipio:N", title="Município"), alt.Tooltip("porte:N", title="Porte"),
               alt.Tooltip("fmt_i:N", title="IDEB médio"), alt.Tooltip("fmt_p:N", title="Esperado"),
               alt.Tooltip("residuo_medio_f:N", title="Diferença"), alt.Tooltip("fmt_g:N", title="Gasto/aluno")]
        sel_f = alt.selection_point(fields=["cod_ibge"], name="sel", on="click", clear=False)
        camadas = (alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=TINTA3).encode(y="y:Q")
                   + alt.Chart(f).mark_circle(opacity=0.9).encode(
                       x=x, y=y, size=alt.condition("datum.classe == 'dentro do esperado'", alt.value(18), alt.value(40)),
                       color=alt.Color("classe:N", scale=ESC_CLASSE, title=None), tooltip=tip).add_params(sel_f))
        alvo = f[f["municipio"].str.contains(busca, case=False, na=False)] if busca else f[f["cod_ibge"] == COD]
        if len(alvo):
            camadas += (alt.Chart(alvo.head(10)).mark_point(size=170, filled=False, color=TINTA, strokeWidth=2).encode(x=x, y=y)
                        + alt.Chart(alvo.head(10)).mark_text(dy=-14, fontWeight=600, color=TINTA).encode(x=x, y=y, text="municipio:N"))
        grafico(camadas, 470, "fc", selecionar("fc"))
    with col2:
        secao("Os 12 maiores afastamentos em cada direção",
              "Diferença média em relação ao esperado, com intervalo de 95%. ⚠ variação de IDEB superior a 2 pontos entre edições.")
        topo = pd.concat([f[f["classe"] == "acima do esperado"].nlargest(12, "residuo_medio"),
                          f[f["classe"] == "abaixo do esperado"].nsmallest(12, "residuo_medio")])
        if topo.empty:
            nota("Nenhum município fora da curva com os filtros escolhidos.")
        topo["rot"] = topo["municipio"] + np.where(topo["salto_atipico"], " ⚠", "")
        ordem = topo.sort_values("residuo_medio", ascending=False)["rot"].tolist()
        yy = alt.Y("rot:N", sort=ordem, title=None, axis=alt.Axis(labelLimit=170))
        tipf = [alt.Tooltip("municipio:N", title="Município"), alt.Tooltip("residuo_medio_f:N", title="Diferença"),
                alt.Tooltip("ic_inf_f:N", title="IC inferior"), alt.Tooltip("ic_sup_f:N", title="IC superior"),
                alt.Tooltip("edicoes:Q", title="Edições")]
        ch = (alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=TINTA3).encode(x="x:Q")
              + alt.Chart(topo).mark_rule(strokeWidth=2).encode(
                  y=yy, x=alt.X("ic_inf:Q", title="IDEB observado − esperado", axis=alt.Axis(labelExpr=eixo_br(1))),
                  x2="ic_sup:Q", color=alt.Color("classe:N", scale=ESC_CLASSE, legend=None), tooltip=tipf)
              + alt.Chart(topo).mark_point(filled=True, size=60, opacity=1, stroke=SUPERFICIE, strokeWidth=1.5).encode(
                  y=yy, x="residuo_medio:Q", color=alt.Color("classe:N", scale=ESC_CLASSE, legend=None), tooltip=tipf))
        grafico(ch, 16 * len(topo) + 60)

    tabela = f.sort_values("residuo_medio", ascending=False)
    ver_dados(pd.DataFrame({
        "Município": tabela["municipio"], "Região": tabela["regiao"], "Porte": tabela["porte"],
        "Edições": tabela["edicoes"].astype("Int64"), "IDEB médio": tabela["fmt_i"], "Esperado": tabela["fmt_p"],
        "Diferença": tabela["residuo_medio_f"], "IC 95%": tabela["ic_inf_f"] + " a " + tabela["ic_sup_f"],
        "Gasto/aluno": tabela["fmt_g"], "Classificação": tabela["classe"],
        "Variação atípica": tabela["salto_atipico"].map({True: "sim", False: ""}),
    }), "ideb_fora_da_curva", "Ver todos os municípios")

# =============================================================================
# 7. METODOLOGIA
# =============================================================================
with abas[6]:
    col1, col2 = st.columns([1.45, 1], gap="large")
    with col1:
        st.markdown(f"""
#### Perguntas e métodos

| | Pergunta | Método |
|---|---|---|
| P1 | Onde o dinheiro é gasto? | Descritiva por função e porte, valores reais e por habitante |
| P2 | Como o gasto evoluiu e para onde vai? | *Drift* e suavização exponencial, validados em janela móvel (MASE) |
| P3 | O gasto em educação se associa ao IDEB? | Regressão com controles e erros-padrão agrupados por município |
| P4 | Que perfis de gasto existem? | K-means sobre a composição do gasto; *k* por silhueta e estabilidade |
| P5 | Quem fica fora da curva? | Gradient boosting fora da amostra, SHAP, teste *t* com correção de Benjamini-Hochberg |

#### Decisões de projeto
| | Decisão |
|---|---|
| D2 | Despesa **liquidada**, por função de governo |
| D5 | Valores reais de {ANO} (IPCA médio anual) |
| D4, D13 | População: estimativas do IBGE e Censo 2022; a quebra de 2022 é tratada como limitação |
| D10 | Exclusão do bloco intraorçamentário, para não contar duas vezes repasses internos |
| D14 | Gasto por aluno: função Educação ÷ matrículas da educação básica na rede municipal |
| D15 | Exclusão de erros de declaração: gasto total ≥ 5× a mediana do município (Varginha, 2022–2023) |
| D16 | "Fora da curva": ≥ 3 edições, FDR de 5% e ao menos 0,5 ponto de diferença |
| D17, D18 | K-means com *k* = 4, escolhido por regra fixada antes da análise; nomes dados aos grupos |

#### Ressalvas
- Associações não são relações de causa e efeito.
- Em 2022, a base de população muda para o Censo 2022; comparações por habitante entre 2021 e 2022 pedem cautela.
- O gasto por aluno inclui creche, pré-escola e EJA, enquanto o IDEB avalia o ensino fundamental.
- Municípios pequenos podem ter variações de IDEB superiores a 2 pontos entre edições; esses casos estão sinalizados.
""")
    with col2:
        st.markdown("""
#### Fontes
- [SICONFI — Tesouro Nacional](https://siconfi.tesouro.gov.br): Declaração de Contas Anuais, Anexo I-E
- [IBGE — SIDRA](https://sidra.ibge.gov.br): população, PIB dos municípios e IPCA
- [IBGE — API de localidades e malhas](https://servicodados.ibge.gov.br/api/docs): regiões e limites territoriais
- [INEP — IDEB](https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb)
- [INEP — Sinopses do Censo Escolar](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/sinopses-estatisticas)

#### Reprodutibilidade
Todo o processamento — coleta, limpeza, modelos e os dados deste painel — é feito por scripts e notebooks
versionados no repositório do projeto. Os dados brutos ficam fora do repositório e são baixados das fontes acima.
""")

# =============================================================================
# Rodapé
# =============================================================================
html(f"<div class='rodape'>Para Onde Vai o Dinheiro Público: Minas Gerais · Dados de {ANO_INI} a {ANO} · "
     f"Valores em reais de {ANO}. Fontes: SICONFI/Tesouro Nacional, IBGE e INEP. Projeto de portfólio em ciência de "
     "dados e estatística.</div>")
