"""
Fase 1 - Inspecao da estrutura do Anexo I-E, antes de escrever a limpeza.

Perguntas que este script responde:
  1. A coluna 'rotulo' muda de ano para ano? (ela veio vazia em parte das linhas)
  2. Que valores aparecem em 'cod_conta'? Ha um codigo que separe o bloco intraorcamentario?
  3. Como e a sequencia de linhas num municipio-ano que tem o bloco intraorcamentario?
  4. A soma das funcoes bate com o total do cabecalho "Despesas Exceto Intraorcamentarias"?

Rodar a partir da pasta do projeto:  python src/fase1_inspecionar_dca.py
"""
import pandas as pd

pd.set_option("display.width", 200)
pd.set_option("display.max_colwidth", 60)

dca = pd.read_parquet("data/raw/siconfi/dca_ie_mg.parquet")
liq = dca[dca["coluna"] == "Despesas Liquidadas"]


def secao(titulo):
    print("\n" + "=" * 70 + f"\n{titulo}\n" + "=" * 70)


secao("1. Coluna 'rotulo' por ano (linhas)")
print(dca.assign(rotulo=dca["rotulo"].fillna("<vazio>"))
         .groupby(["exercicio", "rotulo"]).size().unstack(fill_value=0).to_string())

secao("2. Valores de 'cod_conta' (os 15 mais comuns)")
print(dca["cod_conta"].value_counts().head(15).to_string())

secao("3. Nomes das colunas (estagios) por ano")
print(dca.groupby(["exercicio", "coluna"]).size().unstack(fill_value=0).T.to_string())

secao("4. Sequencia de linhas num municipio-ano com bloco intraorcamentario")
tem_intra = liq[liq["conta"].str.contains(r"^Despesas \(?Intra", regex=True, na=False)]
cod, ano = tem_intra.iloc[0][["cod_ibge", "exercicio"]]
exemplo = liq[(liq["cod_ibge"] == cod) & (liq["exercicio"] == ano)]
print(f"Municipio {cod}, {ano}, despesas liquidadas, na ordem em que vieram da API:")
print(exemplo[["cod_conta", "conta", "valor"]].to_string(index=False))

secao("5. A soma das funcoes bate com o total do cabecalho?")
funcao = exemplo["conta"].str.match(r"^\d{2} - ")
cabecalhos = exemplo[exemplo["conta"].str.contains("Intra", na=False)]
print("Cabecalhos e seus valores:")
print(cabecalhos[["conta", "valor"]].to_string(index=False))
print(f"\nSoma de todas as linhas de funcao (2 digitos): {exemplo.loc[funcao, 'valor'].sum():,.2f}")
print("(Se for igual ao cabecalho 'Exceto' + 'Intra', as funcoes aparecem nos dois blocos.)")

secao("6. Quantos municipio-anos tem bloco intraorcamentario, por ano")
n_intra = tem_intra.groupby("exercicio")["cod_ibge"].nunique()
n_total = liq.groupby("exercicio")["cod_ibge"].nunique()
print(pd.DataFrame({"com_intra": n_intra, "total": n_total}).fillna(0).astype(int).to_string())

print("\nPronto. Copie e me envie tudo o que apareceu acima.")
