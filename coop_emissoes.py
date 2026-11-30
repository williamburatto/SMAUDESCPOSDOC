"""
Comércio de emissões para cooperativas: em qual mercado vender o carbono, o ganho de atuar como agregadora
(projeto agrupado e pré-venda do carbono) e quais resíduos a cooperativa pode transformar em biocarvão.
Usado pelo Painel da cooperativa (aba_cooperativa.py). Textos em PT e EN.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

import estilo
from assistente import TXT, montar_cenario, perfil_talhao, semaforo
from bdsolos import filtrar
from mercados import MERCADOS
from simulador import ParametrosCarbono, custo_inicial, remocao_liquida_tco2e, simular

CAMBIO = ParametrosCarbono().cambio_r_usd

ORDEM_MERCADOS = ["CRCF", "SBCE", "GX", "UKETS", "EUETS", "CA", "NENHUM"]

# Situação do biocarvão em cada mercado (resumo de mercados.MERCADOS, para o semáforo da tabela)
ACEITA = {"CRCF": "sim", "GX": "sim", "SBCE": "possivel", "UKETS": "avaliacao", "EUETS": "nao", "CA": "nao",
          "NENHUM": "—"}

# Resíduos que cooperativas costumam ter. Rendimento = t de biocarvão por t de resíduo seco, a ~500 °C
# (faixa típica de pirólise lenta; confirme com o fornecedor do reator). Classe = biocarvão de referência do modelo.
RESIDUOS = [
    ("casca_arroz", "Casca de arroz", "Rice husk", "verde", 0.35),
    ("palha_milho", "Palha e sabugo de milho", "Maize straw and cobs", "verde", 0.30),
    ("palha_soja", "Palha de soja e trigo", "Soybean and wheat straw", "verde", 0.30),
    ("bagaco", "Bagaço de cana", "Sugarcane bagasse", "verde", 0.28),
    ("casca_cafe", "Casca de café", "Coffee husk", "verde", 0.30),
    ("cavaco", "Cavaco e serragem (eucalipto, pínus)", "Wood chips and sawdust (eucalyptus, pine)", "lenhoso", 0.28),
    ("poda", "Poda e casca de árvores", "Tree prunings and bark", "lenhoso", 0.30),
    ("cama_aviario", "Cama de aviário", "Poultry litter", "lodo", 0.45),
    ("dejeto_suino", "Dejeto suíno (fração sólida)", "Pig manure (solid fraction)", "lodo", 0.45),
    ("lodo_ete", "Lodo de ETE da agroindústria", "Agro-industry wastewater sludge", "lodo", 0.50),
]

T = {
    "pt": {
        "titulo": "🌍 Comércio de emissões: como a cooperativa pode ampliar o uso de biocarvão",
        "intro": "O carbono que o biocarvão guarda no solo vira crédito. Aqui você vê em qual mercado vender, quanto "
                 "a cooperativa ganha atuando como **agregadora** (um projeto único para todos os cooperados, com "
                 "pré-venda do carbono) e quais resíduos dela podem virar biocarvão.",
        "a_titulo": "**1. Em qual mercado vender o carbono dos cooperados**",
        "estrategia": "**2. A cooperativa como agregadora do carbono**",
        "taxa_ind": "Taxas de certificação, cada produtor sozinho (%)",
        "taxa_agr": "Taxas no projeto agrupado da cooperativa (%)",
        "parcela": "Parcela da cooperativa na receita de carbono (%)",
        "desagio": "Desconto na pré-venda do carbono (%)",
        "hip": "As taxas e o desconto são hipóteses para negociar: ajuste com a certificadora e o comprador.",
        "col": {"mercado": "Mercado", "aceita": "Biocarvão aceito?", "preco": "Preço (US$/tCO₂e)",
                "ind": "Viáveis: certificação individual", "agr": "Viáveis: projeto agrupado",
                "pre": "Viáveis: agrupado + pré-venda", "receita": "Receita de carbono dos viáveis (R$)",
                "coop": "Receita da cooperativa (R$)"},
        "aceita": {"sim": "🟢 Sim", "possivel": "🟡 Possível", "avaliacao": "🟡 Em avaliação", "nao": "🔴 Não", "—": "—"},
        "escada": "**Quantos cooperados passam a ser viáveis em cada passo** (mercado: {m})",
        "passos": ["Sem carbono", "Certificação individual", "Projeto agrupado", "Agrupado + pré-venda"],
        "melhor": "**Rota sugerida:** vender no mercado **{m}**, que já aceita biocarvão e viabiliza **{n} de {tot}** "
                  "cooperados com projeto agrupado e pré-venda. A cooperativa receberia cerca de **{r}** por ciclo.",
        "rota": ("**Como fazer, passo a passo**\n"
                 "1. **Projeto agrupado:** a cooperativa registra um único projeto (um documento de projeto para "
                 "todas as propriedades) e inclui cooperados ao longo do tempo. Isso divide os custos de validação, "
                 "verificação e registro.\n"
                 "2. **Monitoramento (MRV):** o agrônomo da cooperativa registra a entrega e a aplicação do "
                 "biocarvão (nota, lote, laudo, área, fotos com coordenadas), exigências da certificação.\n"
                 "3. **Pré-venda:** a cooperativa negocia um contrato de compra antecipada (offtake) com empresas "
                 "que precisam compensar emissões. O dinheiro paga parte do biocarvão no plantio e reduz o crédito "
                 "que a fintech precisa emprestar.\n"
                 "4. **Mercados:** hoje, o mercado voluntário certificado (Puro/CRCF) e o japonês (J-Credit, via "
                 "acordo bilateral JCM) já aceitam biocarvão; o mercado regulado brasileiro (SBCE) depende do "
                 "credenciamento da metodologia. Comece no voluntário e migre quando o SBCE operar."),
        "c_titulo": "**3. O que a cooperativa pode usar para produzir o próprio biocarvão**",
        "c_intro": "Informe quanto resíduo seco a cooperativa (ou os cooperados) gera por ano. O app calcula o "
                   "biocarvão, a área que ele atende e o crédito de carbono.",
        "c_col": {"residuo": "Resíduo", "t_ano": "Resíduo seco (t/ano)", "rend": "Rendimento em biocarvão",
                  "classe": "Tipo de biocarvão", "bio_t": "Biocarvão (t/ano)", "ha": "Área atendida (ha/ano)",
                  "co2": "Carbono (tCO₂e/ano)", "receita": "Crédito de carbono (R$/ano)"},
        "c_total": "Com esses resíduos, a cooperativa produziria **{b} t de biocarvão por ano**, suficientes para "
                   "**{h} ha**, gerando **{c} tCO₂e** e cerca de **{r}** em créditos por ano (mercado {m}).",
        "c_nota": "Rendimentos típicos de pirólise lenta a ~500 °C; confirme com o fornecedor do reator. Biocarvão de "
                  "esterco e lodo tem valor como adubo, mas com os parâmetros de referência (19% de carbono) não atinge "
                  "o mínimo de 50% de carbono exigido pela certificação e, por isso, aparece sem crédito; a mistura com "
                  "resíduo lenhoso ou agrícola pode ser avaliada com o laudo. Também há regras para metais pesados.",
        "porT": "Cada tonelada de biocarvão aplicada gera cerca de **{c} tCO₂e**, ou **{r}** em crédito no mercado {m}.",
    },
    "en": {
        "titulo": "🌍 Emissions trading: how the cooperative can expand biochar use",
        "intro": "The carbon that biochar stores in the soil becomes a credit. Here you see which market to sell in, "
                 "how much the cooperative gains as an **aggregator** (one project for all members, with carbon "
                 "pre-sale) and which of its residues can become biochar.",
        "a_titulo": "**1. Which market to sell the members' carbon in**",
        "estrategia": "**2. The cooperative as carbon aggregator**",
        "taxa_ind": "Certification fees, each farmer alone (%)",
        "taxa_agr": "Fees in the cooperative's grouped project (%)",
        "parcela": "Cooperative's share of carbon revenue (%)",
        "desagio": "Discount on carbon pre-sale (%)",
        "hip": "Fees and discount are assumptions to negotiate: adjust with the certifier and the buyer.",
        "col": {"mercado": "Market", "aceita": "Biochar accepted?", "preco": "Price (US$/tCO₂e)",
                "ind": "Viable: individual certification", "agr": "Viable: grouped project",
                "pre": "Viable: grouped + pre-sale", "receita": "Carbon revenue of viable members (R$)",
                "coop": "Cooperative revenue (R$)"},
        "aceita": {"sim": "🟢 Yes", "possivel": "🟡 Possible", "avaliacao": "🟡 Under review", "nao": "🔴 No", "—": "—"},
        "escada": "**How many members become viable at each step** (market: {m})",
        "passos": ["No carbon", "Individual certification", "Grouped project", "Grouped + pre-sale"],
        "melhor": "**Suggested route:** sell in the **{m}** market, which already accepts biochar and makes **{n} of "
                  "{tot}** members viable with a grouped project and pre-sale. The cooperative would earn about **{r}** "
                  "per cycle.",
        "rota": ("**How to do it, step by step**\n"
                 "1. **Grouped project:** the cooperative registers a single project (one project document for all "
                 "farms) and adds members over time, sharing validation, verification and registry costs.\n"
                 "2. **Monitoring (MRV):** the cooperative's agronomist records biochar delivery and application "
                 "(invoice, batch, lab report, area, geotagged photos), as certification requires.\n"
                 "3. **Pre-sale:** the cooperative negotiates an offtake contract with companies that need to "
                 "offset emissions. The money pays part of the biochar at planting and reduces the loan the fintech "
                 "must provide.\n"
                 "4. **Markets:** today, the certified voluntary market (Puro/CRCF) and Japan's (J-Credit, via the "
                 "bilateral JCM) accept biochar; Brazil's regulated market (SBCE) depends on methodology "
                 "accreditation. Start in the voluntary market and move when the SBCE operates."),
        "c_titulo": "**3. What the cooperative can use to make its own biochar**",
        "c_intro": "Enter how much dry residue the cooperative (or its members) produces per year. The app computes "
                   "the biochar, the area it covers and the carbon credit.",
        "c_col": {"residuo": "Residue", "t_ano": "Dry residue (t/year)", "rend": "Biochar yield",
                  "classe": "Biochar type", "bio_t": "Biochar (t/year)", "ha": "Area covered (ha/year)",
                  "co2": "Carbon (tCO₂e/year)", "receita": "Carbon credit (R$/year)"},
        "c_total": "With these residues, the cooperative would produce **{b} t of biochar per year**, enough for "
                   "**{h} ha**, generating **{c} tCO₂e** and about **{r}** in credits per year ({m} market).",
        "c_nota": "Typical slow-pyrolysis yields at ~500 °C; confirm with the reactor supplier. Manure and sludge "
                  "biochar is valuable as fertiliser, but with the reference parameters (19% carbon) it does not reach "
                  "the 50% carbon minimum required for certification, so it shows no credit; blending with woody or "
                  "crop residue can be assessed with a lab report. Heavy-metal limits also apply.",
        "porT": "Each tonne of biochar applied generates about **{c} tCO₂e**, or **{r}** in credits in the {m} market.",
    },
}


def _cenario(cultura, adub, bio, preco, frete, juros, dose, mercado, taxa, prevenda, desagio, nsim=2000):
    c = montar_cenario(cultura, adub, bio, n_simulacoes=nsim)
    c.biocarvao.preco_r_t, c.biocarvao.frete_r_t, c.biocarvao.dose_t_ha = preco, frete, dose
    c.emprestimo.taxa_anual = juros
    m = MERCADOS[mercado]
    c.carbono.preco_min_usd_t = m["preco_min"]
    c.carbono.preco_max_usd_t = max(m["preco_max"], m["preco_min"] + 1e-6)
    c.carbono.taxas_frac = min(max(taxa, 0.0), 0.95)
    if prevenda and m["preco_max"] > 0:
        f = 1 - desagio
        c.carbono.preco_min_usd_t *= f
        c.carbono.preco_max_usd_t *= f
        c.carbono.ano_recebimento = 0                      # o comprador paga no plantio
        medio = (c.carbono.preco_min_usd_t + c.carbono.preco_max_usd_t) / 2
        antecipado = remocao_liquida_tco2e(c) * medio * c.carbono.cambio_r_usd * (1 - c.carbono.taxas_frac)
        custo = custo_inicial(c)
        c.emprestimo.frac_financiada = float(np.clip(1 - antecipado / custo, 0.0, 1.0)) if custo > 0 else 1.0
    return c


def carteira_por_mercado(d: pd.DataFrame, perfis: pd.DataFrame, preco, frete, juros, dose,
                         taxa_ind, taxa_agr, parcela, desagio) -> tuple[pd.DataFrame, dict]:
    """Para cada mercado: viáveis com certificação individual, com projeto agrupado e com agrupado + pré-venda."""
    cache = {}
    estrategias = {"ind": (taxa_ind, False), "agr": (taxa_agr + parcela, False), "pre": (taxa_agr + parcela, True)}
    linhas, detalhe = [], {}
    for mk in ORDEM_MERCADOS:
        cont = {e: 0 for e in estrategias}
        receita = {e: 0.0 for e in estrategias}
        m = MERCADOS[mk]
        medio = (m["preco_min"] + m["preco_max"]) / 2
        for _, row in d.iterrows():
            tal = None
            if all(np.isfinite([row.ph, row.v_pct, row.argila_pct, row.c_org_gkg])):
                tal = (row.ph, row.v_pct, row.argila_pct, row.c_org_gkg)
            for e, (taxa, pre) in estrategias.items():
                k = (mk, e, row.uf, row.municipio, row.cultura, row.adubacao, row.biocarvao, tal)
                if k not in cache:
                    g = perfil_talhao(*tal) if tal else filtrar(perfis, uf=row.uf, municipio=row.municipio)
                    if g.empty:
                        cache[k] = None
                    else:
                        c = _cenario(row.cultura, row.adubacao, row.biocarvao, preco, frete, juros, dose, mk,
                                     taxa, pre, desagio)
                        with warnings.catch_warnings():
                            warnings.simplefilter("ignore", RuntimeWarning)
                            r = simular(c, g)["resumo"]
                        cache[k] = (r["prob_vpl_pos_com_carbono"], r["remocao_tco2e_por_ha"])
                res = cache[k]
                if res is None:
                    continue
                p, co2_ha = res
                if semaforo(p) == "verde":
                    cont[e] += 1
                    receita[e] += co2_ha * row.area_ha * medio * CAMBIO
        linhas.append({"chave": mk, "ind": cont["ind"], "agr": cont["agr"], "pre": cont["pre"],
                       "receita_bruta": receita["pre"], "receita_liq": receita["pre"] * (1 - taxa_agr - parcela),
                       "receita_coop": receita["pre"] * parcela})
        detalhe[mk] = cont
    return pd.DataFrame(linhas), detalhe


def fator_por_tonelada(bio: str, dose: float = 2.0) -> float:
    """tCO₂e líquidas por tonelada de biocarvão aplicada (cenário padrão, solo corrigido)."""
    c = montar_cenario("soja", "sem_adubacao", bio, n_simulacoes=10)
    c.biocarvao.dose_t_ha = dose
    return remocao_liquida_tco2e(c) / (dose * c.cultura.area_ha)


def _brl(x: float, lang: str) -> str:
    s = f"{x:,.0f}"
    return "R$ " + (s.replace(",", ".") if lang == "pt" else s)


def _n(x: float, lang: str, dec: int = 0) -> str:
    s = f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") if lang == "pt" else s


def _escada(valores: list[int], rotulos: list[str], total: int) -> str:
    """Barras horizontais em degraus (HTML)."""
    tot = max(total, 1)
    cores = ["#9CA3AF", "#7FB08F", estilo.VERDE, estilo.VERDE_ESCURO]
    linhas = ""
    for v, r, cor in zip(valores, rotulos, cores):
        linhas += (f'<div style="display:flex;align-items:center;gap:10px;margin:5px 0">'
                   f'<div style="width:190px;font-size:.88rem;color:#374151">{r}</div>'
                   f'<div style="flex:1;background:#EEF3EA;border-radius:8px;height:26px">'
                   f'<div style="width:{max(100 * v / tot, 1.5):.1f}%;background:{cor};height:26px;border-radius:8px;'
                   f'color:#fff;font-weight:700;font-size:.85rem;display:flex;align-items:center;padding-left:8px">'
                   f'{v}</div></div></div>')
    return f'<div class="bc-card" style="height:auto">{linhas}</div>'


def render_emissoes(st, d: pd.DataFrame, perfis: pd.DataFrame, preco, frete, juros, dose, lang: str = "pt"):
    t, tx = T[lang], TXT[lang]
    nome = "nome_pt" if lang == "pt" else "nome_en"
    st.divider()
    st.subheader(t["titulo"])
    st.markdown(t["intro"])

    with st.container(border=True):
        st.markdown(t["estrategia"])
        e1, e2, e3, e4 = st.columns(4)
        taxa_ind = e1.number_input(t["taxa_ind"], 0.0, 90.0, 25.0, 1.0, key="em_tind") / 100
        taxa_agr = e2.number_input(t["taxa_agr"], 0.0, 90.0, 12.0, 1.0, key="em_tagr") / 100
        parcela = e3.number_input(t["parcela"], 0.0, 50.0, 5.0, 1.0, key="em_parc") / 100
        desagio = e4.number_input(t["desagio"], 0.0, 80.0, 20.0, 1.0, key="em_des") / 100
        st.caption(t["hip"])

    @st.cache_data(show_spinner="…")
    def _calc(d_json, preco, frete, juros, dose, taxa_ind, taxa_agr, parcela, desagio):
        import io
        dd = pd.read_json(io.StringIO(d_json), orient="records", dtype=False)
        for col in ("area_ha", "ph", "v_pct", "argila_pct", "c_org_gkg"):
            dd[col] = pd.to_numeric(dd[col], errors="coerce")
        return carteira_por_mercado(dd, perfis, preco, frete, juros, dose, taxa_ind, taxa_agr, parcela, desagio)

    res, _ = _calc(d.to_json(orient="records", force_ascii=False), preco, frete, juros, dose,
                   taxa_ind, taxa_agr, parcela, desagio)
    tot = len(d)

    # 1. mercados
    st.markdown(t["a_titulo"])
    c = t["col"]
    tab = pd.DataFrame({
        c["mercado"]: [MERCADOS[k][nome] for k in res.chave],
        c["aceita"]: [t["aceita"][ACEITA[k]] for k in res.chave],
        c["preco"]: [f"{MERCADOS[k]['preco_min']:.0f}–{MERCADOS[k]['preco_max']:.0f}" if MERCADOS[k]["preco_max"]
                     else "—" for k in res.chave],
        c["ind"]: res["ind"], c["agr"]: res["agr"], c["pre"]: res["pre"],
        c["receita"]: res["receita_bruta"].round(0), c["coop"]: res["receita_coop"].round(0),
    })
    cfg = {}
    if hasattr(st, "column_config"):
        cc = st.column_config
        cfg = {c[k]: cc.ProgressColumn(c[k], min_value=0, max_value=max(tot, 1), format="%d") for k in ("ind", "agr", "pre")}
        cfg.update({c["receita"]: cc.NumberColumn(c["receita"], format="R$ %.0f"),
                    c["coop"]: cc.NumberColumn(c["coop"], format="R$ %.0f")})
    st.dataframe(tab, hide_index=True, width="stretch", column_config=cfg)

    # rota sugerida: melhor mercado que já aceita biocarvão
    aceitos = res[res.chave.map(lambda k: ACEITA[k] == "sim")]
    if not aceitos.empty:
        b = aceitos.sort_values(["pre", "receita_bruta"], ascending=False).iloc[0]
        sem = int(res.loc[res.chave == "NENHUM", "pre"].iloc[0]) if (res.chave == "NENHUM").any() else 0
        st.markdown(t["escada"].format(m=MERCADOS[b.chave][nome]))
        st.markdown(_escada([sem, int(b["ind"]), int(b["agr"]), int(b["pre"])], t["passos"], tot),
                    unsafe_allow_html=True)
        st.markdown(t["melhor"].format(m=MERCADOS[b.chave][nome], n=int(b["pre"]), tot=tot,
                                       r=_brl(b["receita_coop"], lang)))
        medio = (MERCADOS[b.chave]["preco_min"] + MERCADOS[b.chave]["preco_max"]) / 2
        f_t = fator_por_tonelada("verde", dose)
        st.markdown(t["porT"].format(c=_n(f_t, lang, 1), r=_brl(f_t * medio * CAMBIO, lang),
                                     m=MERCADOS[b.chave][nome]))
    with st.expander(t["rota"].split("\n", 1)[0].strip("*"), expanded=False):
        st.markdown(t["rota"].split("\n", 1)[1])

    # 3. matérias-primas
    st.markdown(t["c_titulo"])
    st.caption(t["c_intro"])
    cc_ = t["c_col"]
    base = pd.DataFrame({
        cc_["residuo"]: [r[1] if lang == "pt" else r[2] for r in RESIDUOS],
        cc_["t_ano"]: [0.0] * len(RESIDUOS),
        cc_["rend"]: [r[4] for r in RESIDUOS],
        cc_["classe"]: [tx[r[3]] for r in RESIDUOS],
    })
    base.loc[0, cc_["t_ano"]] = 1000.0
    cfg2 = {}
    if hasattr(st, "column_config"):
        cc = st.column_config
        cfg2 = {cc_["t_ano"]: cc.NumberColumn(cc_["t_ano"], min_value=0.0, step=10.0, format="%.0f"),
                cc_["rend"]: cc.NumberColumn(cc_["rend"], min_value=0.05, max_value=0.8, step=0.01, format="percent"),
                cc_["residuo"]: cc.TextColumn(cc_["residuo"], disabled=True),
                cc_["classe"]: cc.TextColumn(cc_["classe"], disabled=True)}
    editor = getattr(st, "data_editor", None)
    ed = editor(base, hide_index=True, width="stretch", column_config=cfg2, key="em_residuos") if editor else base
    ed = pd.DataFrame(ed)
    classes = [r[3] for r in RESIDUOS]
    mk = aceitos.sort_values(["pre", "receita_bruta"], ascending=False).iloc[0].chave if not aceitos.empty else "CRCF"
    medio = (MERCADOS[mk]["preco_min"] + MERCADOS[mk]["preco_max"]) / 2
    fat = {k: fator_por_tonelada(k, dose) for k in set(classes)}
    bio_t = pd.to_numeric(ed[cc_["t_ano"]], errors="coerce").fillna(0) * pd.to_numeric(ed[cc_["rend"]], errors="coerce").fillna(0)
    co2 = bio_t * np.array([fat[k] for k in classes])
    out = pd.DataFrame({cc_["residuo"]: ed[cc_["residuo"]], cc_["bio_t"]: bio_t.round(0),
                        cc_["ha"]: (bio_t / dose).round(0), cc_["co2"]: co2.round(0),
                        cc_["receita"]: (co2 * medio * CAMBIO * (1 - taxa_agr)).round(0)})
    out = out[out[cc_["bio_t"]] > 0]
    if not out.empty:
        st.dataframe(out, hide_index=True, width="stretch",
                     column_config={cc_["receita"]: st.column_config.NumberColumn(cc_["receita"], format="R$ %.0f")}
                     if hasattr(st, "column_config") else None)
        st.markdown(t["c_total"].format(b=_n(out[cc_["bio_t"]].sum(), lang), h=_n(out[cc_["ha"]].sum(), lang),
                                        c=_n(out[cc_["co2"]].sum(), lang), r=_brl(out[cc_["receita"]].sum(), lang),
                                        m=MERCADOS[mk][nome]))
    st.caption(t["c_nota"])
