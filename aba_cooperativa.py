"""
Aba "Painel da cooperativa": a cooperativa envia a lista de cooperados (ou usa um exemplo), negocia o preço da
compra conjunta de biocarvão e recebe o semáforo de cada produtor, a demanda total de biocarvão, a lista de
pré-aprovados para a fintech e o ganho da compra conjunta. Textos em PT e EN ficam aqui para não alterar os
índices do gerador do app em inglês. Os dados enviados ficam só na sessão (não são gravados).
"""

from __future__ import annotations

import io
import json
import unicodedata

import numpy as np
import pandas as pd

import estilo
from coop_emissoes import render_emissoes
from assistente import ADUBACOES, BIOCARVOES, CULTURAS_ASSIST, TXT, confianca, montar_cenario, perfil_talhao, semaforo
from bdsolos import contagem_fontes, filtrar
from simulador import simular

ROTULO_COOP = "Painel da cooperativa"
ROTULO_COOP_EN = "Cooperative dashboard"

COLUNAS = ["cooperado", "uf", "municipio", "area_ha", "cultura", "adubacao", "biocarvao",
           "ph", "v_pct", "argila_pct", "c_org_gkg"]
SINONIMOS = {
    "member": "cooperado", "farmer": "cooperado", "produtor": "cooperado", "nome": "cooperado",
    "state": "uf", "estado": "uf", "municipality": "municipio", "município": "municipio", "cidade": "municipio",
    "area": "area_ha", "área": "area_ha", "area (ha)": "area_ha", "área (ha)": "area_ha",
    "crop": "cultura", "fertilisation": "adubacao", "fertilization": "adubacao", "adubação": "adubacao",
    "biochar": "biocarvao", "biocarvão": "biocarvao", "v": "v_pct", "v%": "v_pct", "clay": "argila_pct",
    "argila": "argila_pct", "c": "c_org_gkg", "corg": "c_org_gkg", "carbono": "c_org_gkg",
}
VAL_CULTURA = {"soybean": "soja", "soy": "soja", "maize": "milho", "corn": "milho", "common bean": "feijão",
               "bean": "feijão", "feijao": "feijão", "wheat": "trigo", "second-crop maize": "milho safrinha",
               "safrinha": "milho safrinha"}
VAL_ADUB = {"complete": "completa", "full": "completa", "none": "sem_adubacao", "sem": "sem_adubacao",
            "sem adubacao": "sem_adubacao", "sem adubação": "sem_adubacao", "no": "sem_adubacao"}
VAL_BIO = {"green": "verde", "residuo verde": "verde", "woody": "lenhoso", "wood": "lenhoso", "madeira": "lenhoso",
           "sludge": "lodo", "sewage sludge": "lodo"}
CULT_EN = {"soja": "soybean", "milho": "maize", "feijão": "common bean", "milho safrinha": "second-crop maize",
           "trigo": "wheat"}
EMOJI = {"verde": "🟢", "amarelo": "🟡", "vermelho": "🔴", "erro": "⚪"}

T = {
    "pt": {
        "titulo": "Painel da cooperativa",
        "intro": "Envie a lista de cooperados e veja, de uma vez, quem tem mais chance de retorno com biocarvão, "
                 "quanto biocarvão comprar em conjunto e quais produtores podem ir para a fintech.",
        "passos": [("solo", "1. Envie os cooperados", "Planilha CSV com município, área e cultura. A análise de "
                    "solo do talhão é opcional e aumenta a confiança."),
                   ("credito", "2. Negocie a compra conjunta", "Simule o preço que a cooperativa consegue comprando "
                    "em volume e veja quantos produtores passam a ser viáveis."),
                   ("carbono", "3. Envie à fintech", "Baixe a lista de pré-aprovados, com valor do crédito, risco e "
                    "carbono de cada um.")],
        "fonte": "Dados dos cooperados", "exemplo": "Usar exemplo", "enviar": "Enviar planilha",
        "upload": "Planilha CSV (separador vírgula ou ponto e vírgula)",
        "modelo": "Baixar modelo de planilha", "lgpd": "Os dados enviados são usados só nesta sessão e não ficam "
        "gravados no servidor.",
        "padroes": "**Padrões para linhas em branco**", "cultura": "Cultura", "adubacao": "Adubação",
        "biocarvao": "Biocarvão",
        "compra": "**Compra conjunta e crédito**",
        "p_ind": "Preço individual do biocarvão (R$/t)", "f_ind": "Frete individual (R$/t)",
        "p_conj": "Preço negociado na compra conjunta (R$/t)", "f_conj": "Frete na compra conjunta (R$/t)",
        "juros": "Juros do crédito (% ao ano)", "dose": "Dose (t/ha)",
        "calc": "Analisar cooperados", "rodando": "Analisando {n} cooperados…",
        "k_coop": "Cooperados analisados", "k_verde": "Pré-aprovados", "k_bio": "Biocarvão a comprar",
        "k_cred": "Crédito a financiar", "k_co2": "Carbono a certificar", "k_ganho": "Ganho da compra conjunta",
        "ganho_txt": "+{n} produtores", "dist": "**Distribuição dos cooperados**",
        "mapa": "**Onde estão os cooperados**", "tabela": "**Resultado por cooperado**",
        "pedido": "**Pedido conjunto de biocarvão (só pré-aprovados)**",
        "baixar_res": "Baixar resultado completo (CSV)", "baixar_fin": "Baixar lista para a fintech (CSV)",
        "baixar_json": "Baixar lista para a fintech (JSON)", "baixar_ped": "Baixar pedido de biocarvão (CSV)",
        "sem_lista": "Envie uma planilha ou use o exemplo para começar.",
        "erro_col": "A planilha precisa das colunas: {c}.", "nao_achou": "município sem perfis de solo",
        "cols": {"cooperado": "Cooperado", "municipio": "Município", "uf": "UF", "area_ha": "Área (ha)",
                 "cultura_txt": "Cultura", "sinal": "Semáforo", "p_conj": "Chance de se pagar",
                 "p_ind": "Chance (preço individual)", "risco": "Risco de atraso", "bio_t": "Biocarvão (t)",
                 "credito_r": "Crédito (R$)", "co2_t": "Carbono (tCO₂e)", "confianca": "Confiança",
                 "obs": "Observação"},
        "rot": {"verde": "Vale a pena", "amarelo": "Depende", "vermelho": "Não agora", "erro": "Sem dados"},
        "ped_cols": {"biocarvao_txt": "Biocarvão", "municipio": "Município", "uf": "UF", "produtores": "Produtores",
                     "area_ha": "Área (ha)", "bio_t": "Biocarvão (t)"},
        "conf": {"alta": "alta", "media": "média", "baixa": "baixa"},
        "nota": "Cálculo rápido (2.000 simulações por combinação de município, cultura e manejo). Para a decisão "
                "final de crédito, use o Início rápido ou a análise de solo do talhão.",
    },
    "en": {
        "titulo": "Cooperative dashboard",
        "intro": "Upload the member list and see, at once, who is most likely to profit from biochar, how much "
                 "biochar to buy jointly and which farmers can be sent to the fintech.",
        "passos": [("solo", "1. Upload members", "CSV with municipality, area and crop. The field soil analysis is "
                    "optional and raises confidence."),
                   ("credito", "2. Negotiate the joint purchase", "Simulate the price the cooperative gets by buying "
                    "in volume and see how many farmers become viable."),
                   ("carbono", "3. Send to the fintech", "Download the pre-approved list with each farmer's credit "
                    "amount, risk and carbon.")],
        "fonte": "Member data", "exemplo": "Use example", "enviar": "Upload file",
        "upload": "CSV file (comma or semicolon separated)",
        "modelo": "Download template", "lgpd": "Uploaded data is used only in this session and is not stored on "
        "the server.",
        "padroes": "**Defaults for blank cells**", "cultura": "Crop", "adubacao": "Fertilisation",
        "biocarvao": "Biochar",
        "compra": "**Joint purchase and credit**",
        "p_ind": "Individual biochar price (R$/t)", "f_ind": "Individual freight (R$/t)",
        "p_conj": "Joint-purchase biochar price (R$/t)", "f_conj": "Joint-purchase freight (R$/t)",
        "juros": "Loan interest (% per year)", "dose": "Dose (t/ha)",
        "calc": "Analyse members", "rodando": "Analysing {n} members…",
        "k_coop": "Members analysed", "k_verde": "Pre-approved", "k_bio": "Biochar to buy",
        "k_cred": "Credit to finance", "k_co2": "Carbon to certify", "k_ganho": "Joint-purchase gain",
        "ganho_txt": "+{n} farmers", "dist": "**Member distribution**",
        "mapa": "**Where the members are**", "tabela": "**Result by member**",
        "pedido": "**Joint biochar order (pre-approved only)**",
        "baixar_res": "Download full result (CSV)", "baixar_fin": "Download fintech list (CSV)",
        "baixar_json": "Download fintech list (JSON)", "baixar_ped": "Download biochar order (CSV)",
        "sem_lista": "Upload a file or use the example to start.",
        "erro_col": "The file needs the columns: {c}.", "nao_achou": "municipality without soil profiles",
        "cols": {"cooperado": "Member", "municipio": "Municipality", "uf": "State", "area_ha": "Area (ha)",
                 "cultura_txt": "Crop", "sinal": "Traffic light", "p_conj": "Chance of paying off",
                 "p_ind": "Chance (individual price)", "risco": "Late-payment risk", "bio_t": "Biochar (t)",
                 "credito_r": "Credit (R$)", "co2_t": "Carbon (tCO₂e)", "confianca": "Confidence",
                 "obs": "Note"},
        "rot": {"verde": "Worth it", "amarelo": "Depends", "vermelho": "Not now", "erro": "No data"},
        "ped_cols": {"biocarvao_txt": "Biochar", "municipio": "Municipality", "uf": "State", "produtores": "Farmers",
                     "area_ha": "Area (ha)", "bio_t": "Biochar (t)"},
        "conf": {"alta": "high", "media": "medium", "baixa": "low"},
        "nota": "Quick calculation (2,000 simulations per combination of municipality, crop and management). For the "
                "final credit decision, use Quick start or the field soil analysis.",
    },
}


# ----------------------------------------------------------------------------- leitura da planilha
def _chave(x) -> str:
    return unicodedata.normalize("NFKD", str(x)).encode("ascii", "ignore").decode("ascii").strip().lower()


def modelo_csv() -> bytes:
    ex = pd.DataFrame([
        {"cooperado": "Produtor A", "uf": "PR", "municipio": "Ponta Grossa", "area_ha": 120, "cultura": "soja",
         "adubacao": "sem_adubacao", "biocarvao": "verde", "ph": "", "v_pct": "", "argila_pct": "", "c_org_gkg": ""},
        {"cooperado": "Produtor B", "uf": "SC", "municipio": "Campos Novos", "area_ha": 80, "cultura": "milho",
         "adubacao": "completa", "biocarvao": "lenhoso", "ph": 5.1, "v_pct": 42, "argila_pct": 48, "c_org_gkg": 22},
    ], columns=COLUNAS)
    return ex.to_csv(index=False).encode("utf-8-sig")


def ler_planilha(arquivo) -> pd.DataFrame:
    bruto = arquivo.getvalue() if hasattr(arquivo, "getvalue") else arquivo
    texto = bruto.decode("utf-8-sig", errors="replace")
    sep = ";" if texto.split("\n", 1)[0].count(";") > texto.split("\n", 1)[0].count(",") else ","
    df = pd.read_csv(io.StringIO(texto), sep=sep, dtype=str)
    df.columns = [SINONIMOS.get(_chave(c), _chave(c)) for c in df.columns]
    for c in COLUNAS:
        if c not in df:
            df[c] = np.nan
    return df[COLUNAS]


def _num(x):
    try:
        return float(str(x).replace(",", "."))
    except (TypeError, ValueError):
        return np.nan


def normalizar(df: pd.DataFrame, cultura_pad: str, adub_pad: str, bio_pad: str) -> pd.DataFrame:
    d = df.copy()
    d["cooperado"] = d["cooperado"].fillna("").astype(str).str.strip()
    d.loc[d["cooperado"] == "", "cooperado"] = [f"#{i + 1}" for i in d.index[d["cooperado"] == ""]]
    d["uf"] = d["uf"].fillna("").astype(str).str.strip().str.upper()
    d["municipio"] = d["municipio"].fillna("").astype(str).str.strip()
    d["area_ha"] = d["area_ha"].map(_num).fillna(0.0)

    def val(x, mapa, validos, padrao):
        k = _chave(x) if isinstance(x, str) and x.strip() else ""
        if not k:
            return padrao
        k = mapa.get(k, k)
        for v in validos:
            if _chave(v) == _chave(k):
                return v
        return padrao

    d["cultura"] = [val(x, VAL_CULTURA, CULTURAS_ASSIST, cultura_pad) for x in d["cultura"]]
    d["adubacao"] = [val(x, VAL_ADUB, ADUBACOES, adub_pad) for x in d["adubacao"]]
    d["biocarvao"] = [val(x, VAL_BIO, list(BIOCARVOES), bio_pad) for x in d["biocarvao"]]
    for c in ("ph", "v_pct", "argila_pct", "c_org_gkg"):
        d[c] = d[c].map(_num)
    return d[d["municipio"] != ""].reset_index(drop=True)


def exemplo(perfis: pd.DataFrame, n: int = 18) -> pd.DataFrame:
    """Lista fictícia de cooperados em municípios reais do PR e SC (com perfis de solo)."""
    rng = np.random.default_rng(7)
    base = perfis[perfis.uf.isin(["PR", "SC"])].groupby(["uf", "municipio"]).size().reset_index(name="n")
    base = base[base.n >= 3].sample(min(n, len(base)), random_state=3).reset_index(drop=True)
    culturas = rng.choice(["soja", "soja", "milho", "feijão", "trigo"], len(base))
    return pd.DataFrame({
        "cooperado": [f"Cooperado {i + 1:02d}" for i in range(len(base))], "uf": base.uf, "municipio": base.municipio,
        "area_ha": rng.choice([30, 45, 60, 80, 100, 150, 220], len(base)), "cultura": culturas,
        "adubacao": rng.choice(["sem_adubacao", "sem_adubacao", "completa"], len(base)),
        "biocarvao": rng.choice(["verde", "verde", "lenhoso"], len(base)),
        "ph": np.nan, "v_pct": np.nan, "argila_pct": np.nan, "c_org_gkg": np.nan,
    })


# ----------------------------------------------------------------------------- análise
def _avaliar_combo(perfis, uf, municipio, cultura, adub, bio, talhao, preco, frete, juros, dose, nsim=2000):
    c = montar_cenario(cultura, adub, bio, n_simulacoes=nsim)
    c.biocarvao.preco_r_t, c.biocarvao.frete_r_t, c.biocarvao.dose_t_ha = preco, frete, dose
    c.emprestimo.taxa_anual = juros
    if talhao is not None:
        g, n_med, n_est = perfil_talhao(*talhao), 1, 0
    else:
        g = filtrar(perfis, uf=uf, municipio=municipio)
        if g.empty:
            return None
        n_med, n_est = contagem_fontes(g)
    r = simular(c, g)["resumo"]
    area = c.cultura.area_ha
    return {"p": r["prob_vpl_pos_com_carbono"], "risco": r["prob_inadimplencia"],
            "custo_ha": r["custo_inicial_r"] / area, "co2_ha": r["remocao_tco2e_por_ha"],
            "conf": confianca(n_med, talhao is not None, n_est)}


def analisar(d: pd.DataFrame, perfis: pd.DataFrame, precos: dict, dose: float, juros: float) -> pd.DataFrame:
    cache, linhas = {}, []
    for _, row in d.iterrows():
        tal = None
        if all(np.isfinite([row.ph, row.v_pct, row.argila_pct, row.c_org_gkg])):
            tal = (row.ph, row.v_pct, row.argila_pct, row.c_org_gkg)
        res = {}
        for cen, (preco, frete) in precos.items():
            k = (row.uf, _chave(row.municipio), row.cultura, row.adubacao, row.biocarvao, tal, preco, frete)
            if k not in cache:
                cache[k] = _avaliar_combo(perfis, row.uf, row.municipio, row.cultura, row.adubacao, row.biocarvao,
                                          tal, preco, frete, juros, dose)
            res[cen] = cache[k]
        rc, ri = res["conj"], res["ind"]
        if rc is None:
            linhas.append({**row.to_dict(), "sinal": "erro", "p_conj": np.nan, "p_ind": np.nan, "risco": np.nan,
                           "bio_t": 0.0, "credito_r": 0.0, "co2_t": 0.0, "confianca": "", "obs": "nao_achou"})
            continue
        linhas.append({**row.to_dict(), "sinal": semaforo(rc["p"]), "sinal_ind": semaforo(ri["p"]),
                       "p_conj": rc["p"], "p_ind": ri["p"], "risco": rc["risco"],
                       "bio_t": dose * row.area_ha, "credito_r": rc["custo_ha"] * row.area_ha,
                       "co2_t": rc["co2_ha"] * row.area_ha, "confianca": rc["conf"], "obs": ""})
    return pd.DataFrame(linhas)


# ----------------------------------------------------------------------------- tela
def _barra_distribuicao(res: pd.DataFrame, t: dict) -> str:
    n = max(len(res), 1)
    partes = ""
    for s in ("verde", "amarelo", "vermelho", "erro"):
        k = int((res.sinal == s).sum())
        if not k:
            continue
        cor = estilo.COR_SEMAFORO.get(s, "#9CA3AF")
        partes += (f'<div style="width:{100 * k / n:.1f}%;background:{cor};color:#fff;padding:8px 6px;'
                   f'font-weight:600;font-size:.85rem;white-space:nowrap;overflow:hidden">{k} · {t["rot"][s]}</div>')
    return f'<div style="display:flex;border-radius:10px;overflow:hidden;margin:4px 0 14px 0">{partes}</div>'


def _brl(x: float, lang: str) -> str:
    s = f"{x:,.0f}"
    return "R$ " + (s.replace(",", ".") if lang == "pt" else s)


def _n(x: float, lang: str, dec: int = 0) -> str:
    s = f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") if lang == "pt" else s


def render_cooperativa(st, perfis, lang: str = "pt"):
    t, tx = T[lang], TXT[lang]
    st.subheader(t["titulo"])
    for col, html in zip(st.columns(3), estilo.cartoes_passos(t["passos"])):
        col.markdown(html, unsafe_allow_html=True)
    st.write("")
    st.markdown(t["intro"])
    if perfis is None:
        return

    with st.container(border=True):
        a1, a2 = st.columns([1, 2])
        with a1:
            fonte = estilo.segmento(st, t["fonte"], ["exemplo", "enviar"],
                                    format_func=lambda k: t[k], key="coop_fonte")
            st.download_button(t["modelo"], data=modelo_csv(), file_name="modelo_cooperados.csv", mime="text/csv",
                               key="coop_modelo")
        with a2:
            arq = st.file_uploader(t["upload"], type=["csv", "txt"], key="coop_arq") if fonte == "enviar" else None
            st.caption(t["lgpd"])
        st.markdown(t["padroes"])
        b1, b2, b3 = st.columns(3)
        with b1:
            cult_pad = estilo.segmento(st, t["cultura"], CULTURAS_ASSIST[:3],
                                       format_func=(lambda x: CULT_EN.get(x, x)) if lang == "en" else (lambda x: x),
                                       key="coop_cult")
        with b2:
            adub_pad = estilo.segmento(st, t["adubacao"], ADUBACOES, format_func=lambda k: tx[k], key="coop_adub",
                                       default=ADUBACOES[1])
        with b3:
            bio_pad = estilo.segmento(st, t["biocarvao"], list(BIOCARVOES), format_func=lambda k: tx[k],
                                      key="coop_bio")
        st.markdown(t["compra"])
        c1, c2, c3, c4, c5, c6 = st.columns(6)
        p_ind = c1.number_input(t["p_ind"], 0.0, 10_000.0, 1200.0, 50.0, key="coop_pind")
        f_ind = c2.number_input(t["f_ind"], 0.0, 2_000.0, 150.0, 10.0, key="coop_find")
        p_conj = c3.number_input(t["p_conj"], 0.0, 10_000.0, 800.0, 50.0, key="coop_pconj")
        f_conj = c4.number_input(t["f_conj"], 0.0, 2_000.0, 80.0, 10.0, key="coop_fconj")
        juros = c5.number_input(t["juros"], 0.0, 60.0, 18.0, 0.5, key="coop_juros") / 100
        dose = c6.number_input(t["dose"], 0.5, 20.0, 2.0, 0.5, key="coop_dose")

    if fonte == "enviar":
        if arq is None:
            st.info(t["sem_lista"])
            return
        bruto = ler_planilha(arq)
    else:
        bruto = exemplo(perfis)
    if bruto["municipio"].isna().all():
        st.error(t["erro_col"].format(c="municipio, uf, area_ha"))
        return
    d = normalizar(bruto, cult_pad, adub_pad, bio_pad)

    @st.cache_data(show_spinner=t["rodando"].format(n=len(d)))
    def _calc(d_json, p_ind, f_ind, p_conj, f_conj, juros, dose):
        dd = pd.read_json(io.StringIO(d_json), orient="records", dtype=False)
        for col in ("area_ha", "ph", "v_pct", "argila_pct", "c_org_gkg"):
            dd[col] = pd.to_numeric(dd[col], errors="coerce")
        return analisar(dd, perfis, {"ind": (p_ind, f_ind), "conj": (p_conj, f_conj)}, dose, juros)

    res = _calc(d.to_json(orient="records", force_ascii=False), p_ind, f_ind, p_conj, f_conj, juros, dose)
    if res.empty:
        st.info(t["sem_lista"])
        return
    ok = res[res.sinal == "verde"]
    ganho = int((res.sinal == "verde").sum() - (res.get("sinal_ind", pd.Series(dtype=str)) == "verde").sum())

    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric(t["k_coop"], len(res))
    k2.metric(t["k_verde"], f"{len(ok)}", f"{100 * len(ok) / max(len(res), 1):.0f}%", delta_color="off")
    k3.metric(t["k_bio"], f"{_n(ok.bio_t.sum(), lang)} t")
    k4.metric(t["k_cred"], _brl(ok.credito_r.sum(), lang))
    k5.metric(t["k_co2"], f"{_n(ok.co2_t.sum(), lang)} tCO₂e")
    k6.metric(t["k_ganho"], t["ganho_txt"].format(n=ganho))

    st.markdown(t["dist"])
    st.markdown(_barra_distribuicao(res, t), unsafe_allow_html=True)

    st.markdown(t["mapa"])
    coords = perfis.dropna(subset=["lat", "lon"]).assign(_k=lambda x: x.municipio.map(_chave)) \
        .groupby(["uf", "_k"])[["lat", "lon"]].mean().reset_index()
    geo = res.assign(_k=res.municipio.map(_chave)).merge(coords, on=["uf", "_k"], how="inner")
    if not geo.empty:
        from aba_brasil import _mapa
        g = geo.groupby(["uf", "municipio"]).agg(lat=("lat", "first"), lon=("lon", "first"),
                                                 prob_vpl_com_carbono=("p_conj", "mean")).reset_index()
        g["aumento_pct_ano1"] = np.nan
        g["ph_mediano"] = np.nan
        g["fonte_solo"] = "BDsolos"
        _mapa(st, g, 0.70, lang)

    st.markdown(t["tabela"])
    tab = res.copy()
    tab["cultura_txt"] = tab.cultura.map(lambda x: CULT_EN.get(x, x)) if lang == "en" else tab.cultura
    tab["sinal"] = [f"{EMOJI[s]} {t['rot'][s]}" for s in tab.sinal]
    tab["confianca"] = tab.confianca.map(lambda k: t["conf"].get(k, ""))
    tab["obs"] = tab.obs.map(lambda k: t["nao_achou"] if k == "nao_achou" else "")
    cols = list(t["cols"])
    tab = tab.sort_values("p_conj", ascending=False)[cols]
    cfg = {}
    if hasattr(st, "column_config"):
        cc = st.column_config
        cfg = {t["cols"]["p_conj"]: cc.ProgressColumn(t["cols"]["p_conj"], min_value=0, max_value=1, format="percent"),
               t["cols"]["p_ind"]: cc.ProgressColumn(t["cols"]["p_ind"], min_value=0, max_value=1, format="percent"),
               t["cols"]["risco"]: cc.NumberColumn(t["cols"]["risco"], format="percent"),
               t["cols"]["credito_r"]: cc.NumberColumn(t["cols"]["credito_r"], format="R$ %.0f"),
               t["cols"]["bio_t"]: cc.NumberColumn(t["cols"]["bio_t"], format="%.0f"),
               t["cols"]["co2_t"]: cc.NumberColumn(t["cols"]["co2_t"], format="%.0f")}
    st.dataframe(tab.rename(columns=t["cols"]), hide_index=True, width="stretch", column_config=cfg)

    st.markdown(t["pedido"])
    if not ok.empty:
        ped = (ok.groupby(["biocarvao", "uf", "municipio"])
               .agg(produtores=("cooperado", "count"), area_ha=("area_ha", "sum"), bio_t=("bio_t", "sum"))
               .reset_index())
        ped["biocarvao_txt"] = ped.biocarvao.map(lambda k: tx[k])
        ped = ped[list(t["ped_cols"])].rename(columns=t["ped_cols"])
        st.dataframe(ped, hide_index=True, width="stretch")
    else:
        ped = pd.DataFrame(columns=list(t["ped_cols"].values()))

    fin = ok[["cooperado", "uf", "municipio", "area_ha", "cultura", "adubacao", "biocarvao", "p_conj", "risco",
              "credito_r", "bio_t", "co2_t", "confianca"]].round(3)
    d1, d2, d3, d4 = st.columns(4)
    d1.download_button(t["baixar_res"], res.to_csv(index=False).encode("utf-8-sig"), "cooperados_resultado.csv",
                       "text/csv", key="coop_d1")
    d2.download_button(t["baixar_fin"], fin.to_csv(index=False).encode("utf-8-sig"), "pre_aprovados_fintech.csv",
                       "text/csv", key="coop_d2")
    pacote = {"origem": "BioCrédito Agro — painel da cooperativa", "preco_biocarvao_r_t": p_conj,
              "frete_r_t": f_conj, "juros_ano": juros, "dose_t_ha": dose,
              "operacoes": fin.to_dict(orient="records")}
    d3.download_button(t["baixar_json"], json.dumps(pacote, ensure_ascii=False, indent=2).encode("utf-8"),
                       "pre_aprovados_fintech.json", "application/json", key="coop_d3")
    d4.download_button(t["baixar_ped"], ped.to_csv(index=False).encode("utf-8-sig"), "pedido_biocarvao.csv",
                       "text/csv", key="coop_d4")
    st.caption(t["nota"])

    render_emissoes(st, d, perfis, p_conj, f_conj, juros, dose, lang)


def render_cooperativa_en(st, perfis, lang: str = "en"):
    render_cooperativa(st, perfis, "en")
