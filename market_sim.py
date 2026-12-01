# -*- coding: utf-8 -*-
"""
Simulação de mercados regionais de biomassa, energia e carbono em Santa Catarina.

Combina dois níveis:

1. Equilíbrio espacial de mercado (a cada ano) — programa linear no estilo Takayama-Judge.
   Maximiza o excedente total do sistema: valor do combustível renovável para os clusters
   industriais + receita de eletricidade + créditos de remoção − custo de coleta − frete −
   operação das usinas. Os multiplicadores duais são os PREÇOS DE EQUILÍBRIO:
     • preço da biomassa em cada polo de usinas (R$/GJ);
     • preço do combustível renovável (syngas/bio-óleo) entregue em cada cluster (R$/GJ);
     • renda de capacidade de cada polo (R$/GJ/ano), sinal de investimento.
   Em mercado competitivo, o resultado descentralizado coincide com esse ótimo.

2. Dinâmica multiagente (ano a ano):
   • agentes investidores ampliam usinas onde a renda de capacidade supera o custo anualizado
     do investimento, com prazo de construção;
   • agentes industriais (clusters) ampliam a adoção do combustível renovável quando ele é
     competitivo, seguindo uma curva logística (difusão de tecnologia);
   • preço do carbono evolui: cotas do SBCE para clusters regulados a partir do ano de início
     e créditos voluntários de remoção para o biocarvão.

Os clusters industriais padrão são um CENÁRIO ILUSTRATIVO e devem ser substituídos por dados
reais (Registro Público de Emissões, FIESC, inventários das empresas).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from data_sc import CROP_PARAMS, get_sc_dataframe
from decarb_module import CO2_POR_T_BIOCARVAO, FATOR_EMISSAO_REDE, distancia_rodoviaria_km, fator_recuperacao_capital

# Polos regionais (centro logístico usado para frete e localização das usinas)
POLOS = {
    "Sul": ("Criciúma", -28.67, -49.37),
    "Norte": ("Joinville", -26.30, -48.84),
    "Vale do Itajaí": ("Blumenau", -26.92, -49.07),
    "Planalto Norte": ("Canoinhas", -26.17, -50.39),
    "Oeste": ("Chapecó", -27.10, -52.61),
    "Meio-Oeste": ("Campos Novos", -27.40, -51.22),
    "Planalto Serrano": ("Lages", -27.81, -50.32),
    "Grande Florianópolis": ("Florianópolis", -27.59, -48.54),
}

# Capacidade inicial (t de biomassa/ano) = usinas do motor multiagente, agregadas por região
CAPACIDADE_INICIAL_T = {"Norte": 27_000, "Meio-Oeste": 45_000, "Sul": 25_000, "Oeste": 35_000}

LHV_REF = 15.0                    # GJ/t — converte capacidade em t para GJ
CO2_BIOCARVAO_T_POR_T = 0.10 * CO2_POR_T_BIOCARVAO   # tCO2 removido (100 anos) por t de biomassa
ETA_ELETRICA = 0.25
ETA_COMBUSTIVEL = 0.60


def clusters_padrao() -> pd.DataFrame:
    """Clusters industriais ilustrativos (editáveis na interface)."""
    return pd.DataFrame([
        {"Cluster": "Cerâmica de revestimento", "Região": "Sul", "Calor fóssil (GJ/ano)": 6.0e6,
         "Fator de emissão (tCO2/GJ)": 0.0561, "Preço do combustível (R$/GJ)": 100.0, "Regulado SBCE": True},
        {"Cluster": "Metalmecânica e fundição", "Região": "Norte", "Calor fóssil (GJ/ano)": 3.0e6,
         "Fator de emissão (tCO2/GJ)": 0.0561, "Preço do combustível (R$/GJ)": 105.0, "Regulado SBCE": True},
        {"Cluster": "Têxtil e confecção", "Região": "Vale do Itajaí", "Calor fóssil (GJ/ano)": 2.5e6,
         "Fator de emissão (tCO2/GJ)": 0.0600, "Preço do combustível (R$/GJ)": 95.0, "Regulado SBCE": False},
        {"Cluster": "Alimentos e frigoríficos", "Região": "Oeste", "Calor fóssil (GJ/ano)": 2.0e6,
         "Fator de emissão (tCO2/GJ)": 0.0650, "Preço do combustível (R$/GJ)": 110.0, "Regulado SBCE": True},
        {"Cluster": "Papel e celulose", "Região": "Planalto Serrano", "Calor fóssil (GJ/ano)": 1.5e6,
         "Fator de emissão (tCO2/GJ)": 0.0774, "Preço do combustível (R$/GJ)": 90.0, "Regulado SBCE": True},
        {"Cluster": "Indústria leve", "Região": "Grande Florianópolis", "Calor fóssil (GJ/ano)": 0.4e6,
         "Fator de emissão (tCO2/GJ)": 0.0631, "Preço do combustível (R$/GJ)": 150.0, "Regulado SBCE": False},
    ])


@dataclass
class ParametrosMercado:
    ano_inicial: int = 2027
    anos: int = 10
    taxa_coleta: float = 0.20
    custo_campo_t: float = 90.0          # R$/t — coleta e enfardamento
    frete_biomassa_t_km: float = 0.30    # R$/t·km
    frete_combustivel_gj_km: float = 0.02  # R$/GJ·km (bio-óleo)
    opex_usina_t: float = 150.0          # R$/t processada
    capex_usina_t_ano: float = 2500.0    # R$ por t/ano de capacidade
    modulo_expansao_t: float = 30_000.0  # t/ano por decisão de investimento
    prazo_construcao_anos: int = 2
    max_investimentos_ano: int = 2       # investidores observam uns aos outros: expansão escalonada
    margem_investimento: float = 0.10    # exige renda 10% acima do custo anualizado
    raio_captacao_km: float = 200.0      # investidor só entra se houver biomassa na bacia de captação
    taxa_desconto: float = 0.12
    vida_usina_anos: int = 20
    preco_eletricidade: float = 550.0    # R$/MWh (ACL)
    preco_credito_inicial: float = 120.0  # R$/tCO2 removida (voluntário)
    crescimento_credito: float = 0.05
    ano_inicio_sbce: int = 2030
    preco_cota_inicial: float = 100.0    # R$/tCO2e
    crescimento_cota: float = 0.10
    capex_adaptacao_gj_ano: float = 60.0  # R$ por GJ/ano adaptado (queimadores, tancagem)
    fracao_calor_substituivel: float = 0.70
    adocao_inicial: float = 0.05
    adocao_maxima: float = 0.70
    velocidade_adocao: float = 0.6
    capacidade_inicial_t: dict = field(default_factory=lambda: dict(CAPACIDADE_INICIAL_T))


# --------------------------------------------------------------------------- oferta
def oferta_biomassa(taxa_coleta: float) -> pd.DataFrame:
    """Resíduos coletáveis por município (t/ano), PCI médio e crédito de remoção por GJ."""
    df = get_sc_dataframe()
    linhas = []
    for _, r in df.iterrows():
        t, gj = 0.0, 0.0
        for cultura, p in CROP_PARAMS.items():
            res = r[cultura] * p["residue_factor"] * taxa_coleta
            t += res
            gj += res * p["lhv"]
        if t > 0:
            linhas.append({"Município": r["municipio"], "Região": r["regiao"], "lat": r["lat"], "lon": r["lon"],
                           "Biomassa (t/ano)": t, "Energia (GJ/ano)": gj, "PCI (GJ/t)": gj / t})
    return pd.DataFrame(linhas)


# --------------------------------------------------------------------------- equilíbrio anual
def equilibrio_anual(oferta: pd.DataFrame, clusters: pd.DataFrame, cap_t: dict, prm: ParametrosMercado,
                     preco_credito: float, preco_carbono_cluster: np.ndarray, adocao: np.ndarray) -> dict:
    polos = list(POLOS.keys())
    M, P, C = len(oferta), len(polos), len(clusters)
    d_mp = np.array([[distancia_rodoviaria_km(o.lat, o.lon, POLOS[p][1], POLOS[p][2]) for p in polos]
                     for o in oferta.itertuples()])
    d_pc = np.array([[distancia_rodoviaria_km(POLOS[p][1], POLOS[p][2], POLOS[c][1], POLOS[c][2])
                      for c in clusters["Região"]] for p in polos])
    pci = oferta["PCI (GJ/t)"].to_numpy()

    # índices das variáveis
    n_s = M * P
    i_s = lambda m, p: m * P + p
    i_xe = lambda p: n_s + p
    i_xf = lambda p: n_s + P + p
    i_g = lambda p, c: n_s + 2 * P + p * C + c
    i_d = lambda c: n_s + 2 * P + P * C + c
    n = n_s + 2 * P + P * C + C

    custo = np.zeros(n)
    crf_adapt = fator_recuperacao_capital(prm.taxa_desconto, 15)
    valor_cluster = (clusters["Preço do combustível (R$/GJ)"].to_numpy()
                     + clusters["Fator de emissão (tCO2/GJ)"].to_numpy() * preco_carbono_cluster
                     - prm.capex_adaptacao_gj_ano * crf_adapt)
    for m in range(M):
        for p in range(P):
            # custo por GJ de biomassa entregue; crédito de remoção do biocarvão abate o custo
            custo[i_s(m, p)] = ((prm.custo_campo_t + prm.frete_biomassa_t_km * d_mp[m, p])
                                - CO2_BIOCARVAO_T_POR_T * preco_credito) / pci[m]
    for p in range(P):
        custo[i_xe(p)] = prm.opex_usina_t / LHV_REF - prm.preco_eletricidade * ETA_ELETRICA / 3.6
        custo[i_xf(p)] = prm.opex_usina_t / LHV_REF
        for c in range(C):
            custo[i_g(p, c)] = prm.frete_combustivel_gj_km * d_pc[p, c]
    for c in range(C):
        custo[i_d(c)] = -valor_cluster[c]

    # desigualdades: oferta municipal, capacidade, teto de adoção
    A_ub, b_ub = [], []
    for m in range(M):
        row = np.zeros(n); row[[i_s(m, p) for p in range(P)]] = 1
        A_ub.append(row); b_ub.append(oferta["Energia (GJ/ano)"].iat[m])
    for p, polo in enumerate(polos):
        row = np.zeros(n); row[i_xe(p)] = 1; row[i_xf(p)] = 1
        A_ub.append(row); b_ub.append(cap_t.get(polo, 0.0) * LHV_REF)
    teto = (clusters["Calor fóssil (GJ/ano)"].to_numpy() * prm.fracao_calor_substituivel * adocao)
    for c in range(C):
        row = np.zeros(n); row[i_d(c)] = 1
        A_ub.append(row); b_ub.append(teto[c])

    # igualdades: balanço de biomassa na usina, de combustível na usina e no cluster
    A_eq, b_eq = [], []
    for p in range(P):
        row = np.zeros(n); row[[i_s(m, p) for m in range(M)]] = 1; row[i_xe(p)] = -1; row[i_xf(p)] = -1
        A_eq.append(row); b_eq.append(0.0)
    for p in range(P):
        row = np.zeros(n); row[i_xf(p)] = ETA_COMBUSTIVEL; row[[i_g(p, c) for c in range(C)]] = -1
        A_eq.append(row); b_eq.append(0.0)
    for c in range(C):
        row = np.zeros(n); row[[i_g(p, c) for p in range(P)]] = 1; row[i_d(c)] = -1
        A_eq.append(row); b_eq.append(0.0)

    res = linprog(custo, A_ub=np.array(A_ub), b_ub=np.array(b_ub), A_eq=np.array(A_eq), b_eq=np.array(b_eq),
                  bounds=[(0, None)] * n, method="highs")
    if res.status != 0:
        raise RuntimeError(f"Equilíbrio não encontrado: {res.message}")
    x = res.x
    mu_ub = -np.asarray(res.ineqlin.marginals)   # valor de 1 unidade a mais de cada recurso (R$)
    lam_eq = np.asarray(res.eqlin.marginals)

    s = np.array([[x[i_s(m, p)] for p in range(P)] for m in range(M)])
    xe = np.array([x[i_xe(p)] for p in range(P)])
    xf = np.array([x[i_xf(p)] for p in range(P)])
    g = np.array([[x[i_g(p, c)] for c in range(C)] for p in range(P)])
    dfc = np.array([x[i_d(c)] for c in range(C)])

    # Preços de equilíbrio (sinal conferido nos testes: biomassa e combustível com preço >= 0)
    preco_biomassa = np.abs(lam_eq[:P])
    preco_comb = np.abs(lam_eq[2 * P:2 * P + C])
    renda_capacidade = mu_ub[M:M + P]

    return {"polos": polos, "s": s, "xe": xe, "xf": xf, "g": g, "d": dfc, "teto": teto,
            "preco_biomassa_gj": preco_biomassa, "preco_combustivel_gj": preco_comb,
            "renda_capacidade_gj": renda_capacidade, "valor_cluster": valor_cluster,
            "excedente_r": -res.fun, "dist_pc": d_pc}


# --------------------------------------------------------------------------- dinâmica multiagente
def simular(prm: ParametrosMercado, clusters: pd.DataFrame | None = None) -> dict:
    clusters = clusters_padrao() if clusters is None else clusters.reset_index(drop=True)
    oferta = oferta_biomassa(prm.taxa_coleta)
    polos = list(POLOS.keys())
    cap = {p: float(prm.capacidade_inicial_t.get(p, 0.0)) for p in polos}
    em_obra: list[tuple[int, str, float]] = []   # (ano de entrada, polo, t/ano)
    adocao = np.full(len(clusters), prm.adocao_inicial)
    limiar_invest = prm.capex_usina_t_ano / LHV_REF * fator_recuperacao_capital(prm.taxa_desconto, prm.vida_usina_anos)

    # bacia de captação: biomassa disponível a até raio_captacao_km de cada polo
    bacia_t = {p: sum(o["Biomassa (t/ano)"] for _, o in oferta.iterrows()
                      if distancia_rodoviaria_km(o["lat"], o["lon"], POLOS[p][1], POLOS[p][2]) <= prm.raio_captacao_km)
               for p in polos}
    vizinhos = {p: [q for q in polos if distancia_rodoviaria_km(POLOS[p][1], POLOS[p][2], POLOS[q][1], POLOS[q][2])
                    <= prm.raio_captacao_km] for p in polos}

    anual, por_polo, por_cluster, investimentos = [], [], [], []
    ultimo = None
    for k in range(prm.anos):
        ano = prm.ano_inicial + k
        for item in [o for o in em_obra if o[0] == ano]:
            cap[item[1]] += item[2]
        em_obra = [o for o in em_obra if o[0] > ano]

        preco_cred = prm.preco_credito_inicial * (1 + prm.crescimento_credito) ** k
        preco_cota = (prm.preco_cota_inicial * (1 + prm.crescimento_cota) ** (ano - prm.ano_inicio_sbce)
                      if ano >= prm.ano_inicio_sbce else 0.0)
        p_carbono = np.where(clusters["Regulado SBCE"].astype(bool).to_numpy(), preco_cota, 0.0)

        eq = equilibrio_anual(oferta, clusters, cap, prm, preco_cred, p_carbono, adocao)
        ultimo = eq

        mwh = eq["xe"].sum() * ETA_ELETRICA / 3.6
        comb = eq["d"].sum()
        fe = clusters["Fator de emissão (tCO2/GJ)"].to_numpy()
        abat_comb = float((eq["d"] * fe).sum())
        abat_elet = mwh * FATOR_EMISSAO_REDE
        biomassa_t = float((eq["s"].sum(axis=1) / oferta["PCI (GJ/t)"].to_numpy()).sum())
        remocao = biomassa_t * CO2_BIOCARVAO_T_POR_T
        anual.append({"Ano": ano, "Capacidade instalada (t/ano)": sum(cap.values()),
                      "Biomassa processada (t)": biomassa_t, "Eletricidade (MWh)": mwh,
                      "Combustível renovável (GJ)": comb,
                      "Redução — combustível (tCO2e)": abat_comb, "Redução — eletricidade (tCO2e)": abat_elet,
                      "Remoção — biocarvão (tCO2)": remocao, "Preço do crédito (R$/t)": preco_cred,
                      "Preço da cota SBCE (R$/t)": preco_cota, "Excedente do sistema (R$)": eq["excedente_r"]})
        for p, polo in enumerate(polos):
            por_polo.append({"Ano": ano, "Polo": polo, "Capacidade (t/ano)": cap[polo],
                             "Processado (t)": (eq["xe"][p] + eq["xf"][p]) / LHV_REF,
                             "Para combustível (%)": eq["xf"][p] / (eq["xe"][p] + eq["xf"][p]) if eq["xe"][p] + eq["xf"][p] > 0 else 0.0,
                             "Preço da biomassa (R$/t)": eq["preco_biomassa_gj"][p] * LHV_REF,  # líquido do crédito de biocarvão
                             "Renda de capacidade (R$/t·ano)": eq["renda_capacidade_gj"][p] * LHV_REF})
        for c, row in clusters.iterrows():
            por_cluster.append({"Ano": ano, "Cluster": row["Cluster"], "Região": row["Região"],
                                "Adoção (%)": adocao[c], "Demanda liberada (GJ)": eq["teto"][c],
                                "Suprido (GJ)": eq["d"][c],
                                "Preço de equilíbrio (R$/GJ)": eq["preco_combustivel_gj"][c],
                                "Disposição a pagar (R$/GJ)": eq["valor_cluster"][c],
                                "Economia vs. fóssil (R$)": eq["d"][c] * (row["Preço do combustível (R$/GJ)"] + fe[c] * p_carbono[c] - eq["preco_combustivel_gj"][c]),
                                "Redução (tCO2e)": eq["d"][c] * fe[c]})

        # --- decisões dos agentes para o próximo ano
        # investidores: os polos de maior renda entram primeiro; no máximo N decisões por ano
        ordem = np.argsort(-eq["renda_capacidade_gj"])
        decisoes = 0
        for p in ordem:
            polo = polos[p]
            if decisoes >= prm.max_investimentos_ano:
                break
            ja_em_obra = any(o[1] == polo for o in em_obra)
            cap_vizinha = sum(cap[q] for q in vizinhos[polo]) + sum(o[2] for o in em_obra if o[1] in vizinhos[polo])
            tem_biomassa = bacia_t[polo] >= cap_vizinha + prm.modulo_expansao_t
            if (eq["renda_capacidade_gj"][p] > limiar_invest * (1 + prm.margem_investimento)
                    and not ja_em_obra and tem_biomassa):
                decisoes += 1
                em_obra.append((ano + prm.prazo_construcao_anos, polo, prm.modulo_expansao_t))
                investimentos.append({"Decisão em": ano, "Entrada em operação": ano + prm.prazo_construcao_anos,
                                      "Polo": polo, "Módulo (t/ano)": prm.modulo_expansao_t,
                                      "CAPEX (R$)": prm.modulo_expansao_t * prm.capex_usina_t_ano,
                                      "Renda observada (R$/t·ano)": eq["renda_capacidade_gj"][p] * LHV_REF,
                                      "Custo anualizado (R$/t·ano)": limiar_invest * LHV_REF})
        competitivo = eq["preco_combustivel_gj"] < eq["valor_cluster"] - 1e-6
        saturado = eq["d"] >= eq["teto"] * 0.99
        cresce = competitivo | saturado
        delta = prm.velocidade_adocao * adocao * (1 - adocao / prm.adocao_maxima)
        adocao = np.where(cresce, np.minimum(prm.adocao_maxima, adocao + delta), adocao)

    # fluxos do último ano (para o diagrama de Sankey)
    fluxos_biomassa = []
    for m, o in enumerate(oferta.itertuples()):
        for p, polo in enumerate(polos):
            if ultimo["s"][m, p] > 1:
                fluxos_biomassa.append({"Origem": o.Município, "Destino": f"Usinas {polo}",
                                        "t": ultimo["s"][m, p] / oferta["PCI (GJ/t)"].iat[m]})
    fluxos_comb = []
    for p, polo in enumerate(polos):
        for c, row in clusters.iterrows():
            if ultimo["g"][p, c] > 1:
                fluxos_comb.append({"Origem": f"Usinas {polo}", "Destino": f"{row['Cluster']} ({row['Região']})",
                                    "GJ": ultimo["g"][p, c]})
    return {"anual": pd.DataFrame(anual), "polos": pd.DataFrame(por_polo), "clusters": pd.DataFrame(por_cluster),
            "investimentos": pd.DataFrame(investimentos), "fluxos_biomassa": pd.DataFrame(fluxos_biomassa),
            "fluxos_combustivel": pd.DataFrame(fluxos_comb), "oferta": oferta,
            "limiar_invest_t": limiar_invest * LHV_REF}
