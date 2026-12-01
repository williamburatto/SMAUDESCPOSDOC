# -*- coding: utf-8 -*-
"""
Módulo de descarbonização industrial (planejamento por planta).

Calcula, para uma indústria de Santa Catarina:
  1. inventário de Escopo 1 (combustíveis, frota, processo) e Escopo 2 (eletricidade);
  2. medidas de abatimento com custo (R$/tCO2e), abatimento (tCO2e/ano) e prazo (meses),
     aplicadas em sequência para não contar a mesma tonelada duas vezes;
  3. curva de custo marginal de abatimento (MACC) e roteiro de 0-36 meses;
  4. enquadramento no SBCE (Lei 15.042/2024, art. 30) e cenário de conformidade;
  5. compensação do residual com créditos de remoção (biocarvão), mostrada à parte
     da redução própria.

Todos os valores padrão são indicativos e editáveis na interface. Fatores de emissão
consideram apenas CO2 fóssil (IPCC 2006, vol. 2, cap. 2 — valores padrão); CO2 de
biomassa é biogênico e não entra no Escopo 1.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

# --------------------------------------------------------------------------- constantes
# Fator médio de emissão do SIN (MCTI/SIRENE). 2023: 0,0385 tCO2/MWh.
# Atualize com o valor anual mais recente publicado pelo MCTI.
FATOR_EMISSAO_REDE = 0.0385       # tCO2/MWh
FATOR_ROTA = 1.3                  # distância rodoviária / distância em linha reta
LIMIAR_RELATO_SBCE = 10_000.0     # tCO2e/ano — monitoramento e relato (art. 30, I)
LIMIAR_CONFORMIDADE_SBCE = 25_000.0  # tCO2e/ano — também conciliação (art. 30, II)
ETA_ELETRICA_PIROLISE = 0.25      # mesma eficiência elétrica usada em data_sc.CROP_PARAMS
ETA_COMBUSTIVEL_PIROLISE = 0.60   # fração da energia da biomassa entregue como syngas + bio-óleo
# Permanência do biocarvão: fração do carbono que permanece após 100 anos (IPCC 2019 Refinement,
# vol. 4, cap. 2, apêndice 4, tabela 4Ap.2): 0,89 (> 600 °C), 0,80 (450–600 °C), 0,65 (350–450 °C).
FPERM_BIOCARVAO = 0.80
TEOR_CARBONO_BIOCARVAO = 0.5892   # medido no relatório do pós-doutorado (data_sc.CROP_PARAMS)
CO2_POR_T_BIOCARVAO = TEOR_CARBONO_BIOCARVAO * 44 / 12 * FPERM_BIOCARVAO   # ≈ 1,728 tCO2/t

# Combustíveis: PCI (GJ/unidade), fator de emissão (tCO2/GJ, IPCC 2006), preço padrão (R$/unidade)
COMBUSTIVEIS = {
    "Gás natural (m³)":        {"pci": 0.0368, "fe": 0.0561, "preco": 3.80},
    "GLP (kg)":                {"pci": 0.0461, "fe": 0.0631, "preco": 7.50},
    "Óleo combustível (kg)":   {"pci": 0.0404, "fe": 0.0774, "preco": 4.20},
    "Carvão mineral (t)":      {"pci": 18.8,   "fe": 0.0946, "preco": 600.0},
    "Coque de petróleo (t)":   {"pci": 32.5,   "fe": 0.0975, "preco": 900.0},
}
DIESEL = {"pci": 0.0355, "fe": 0.0741, "preco": 6.10, "fracao_fossil": 0.85}  # B15

FASES_ROTEIRO = [(0, 12, "Fase 1 (0–12 meses)"), (12, 24, "Fase 2 (12–24 meses)"),
                 (24, 36, "Fase 3 (24–36 meses)")]


# --------------------------------------------------------------------------- utilitários
def haversine_km(lat1, lon1, lat2, lon2) -> float:
    """Distância em linha reta (km) entre dois pontos geográficos."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def distancia_rodoviaria_km(lat1, lon1, lat2, lon2) -> float:
    return haversine_km(lat1, lon1, lat2, lon2) * FATOR_ROTA


def fator_recuperacao_capital(taxa: float, anos: int) -> float:
    if taxa <= 0:
        return 1.0 / anos
    f = (1 + taxa) ** anos
    return taxa * f / (f - 1)


# --------------------------------------------------------------------------- entradas
@dataclass
class PerfilIndustria:
    nome: str
    lat: float
    lon: float
    eletricidade_mwh: float
    preco_eletricidade: float = 680.0           # R$/MWh pago hoje
    combustiveis: dict = field(default_factory=dict)  # nome em COMBUSTIVEIS -> quantidade/ano
    diesel_frota_l: float = 0.0
    emissoes_processo_t: float = 0.0            # ex.: descarbonatação em cerâmica
    frac_baixa: float = 0.4                     # calor < 100 °C
    frac_media: float = 0.4                     # calor 100–400 °C
    frac_alta: float = 0.2                      # calor > 400 °C


@dataclass
class Premissas:
    fator_rede: float = FATOR_EMISSAO_REDE
    precos_combustiveis: dict = field(default_factory=lambda: {k: v["preco"] for k, v in COMBUSTIVEIS.items()})
    preco_diesel: float = DIESEL["preco"]
    eta_caldeira: float = 0.85
    taxa_desconto: float = 0.12
    vida_util_anos: int = 15
    horas_operacao: float = 6000.0
    # Eficiência térmica
    ganho_eficiencia: float = 0.10
    capex_eficiencia_por_gj: float = 120.0      # R$ por GJ/ano economizado
    # Bomba de calor
    cop_bomba_calor: float = 3.0
    capex_bomba_calor_kw: float = 3500.0        # R$/kW térmico
    # Caldeira a biomassa
    eta_caldeira_biomassa: float = 0.80
    preco_biomassa_gj: float = 25.0             # R$/GJ (cavaco/resíduo)
    capex_caldeira_biomassa_kw: float = 1800.0  # R$/kW térmico
    # Combustível de pirólise (syngas/bio-óleo)
    preco_combustivel_pirolise_gj: float = 60.0
    custo_transporte_gj_km: float = 0.08
    distancia_max_combustivel_km: float = 200.0
    capex_adaptacao_queimador_por_gj: float = 60.0
    # Frota
    premio_hvo_l: float = 2.0                   # R$/L acima do diesel B15
    # Eletricidade
    preco_eletricidade_pirolise: float = 550.0
    preco_certificado_mwh: float = 4.0          # I-REC
    # Créditos e SBCE
    preco_credito_remocao: float = 120.0
    preco_cota_sbce: float = 100.0
    fracao_alocacao_gratuita: float = 0.5
    limite_uso_crve: float = 0.15               # hipótese: definido no Plano Nacional de Alocação
    # Prazos de implantação (meses)
    prazos: dict = field(default_factory=lambda: {
        "Eletricidade renovável (certificado I-REC)": 2,
        "Diesel renovável (HVO) na frota": 3,
        "Contrato de eletricidade da usina de pirólise": 6,
        "Eficiência térmica": 6,
        "Bomba de calor industrial (< 100 °C)": 12,
        "Caldeira a biomassa (100–400 °C)": 15,
        "Syngas/bio-óleo de pirólise (> 400 °C)": 18,
    })


# --------------------------------------------------------------------------- usinas
def disponibilidade_usinas(plantas, lat, lon) -> list[dict]:
    """Saldo não contratado de cada usina do motor multiagente, ordenado por distância."""
    out = []
    for p in plantas:
        elec_rest = max(0.0, p.electricity_generated_mwh - getattr(p, "electricity_sold_mwh", 0.0))
        cred_rest = max(0.0, p.co2_captured_t - getattr(p, "credits_sold_t", 0.0))
        out.append({
            "usina": p.name, "municipio": p.municipality,
            "distancia_km": distancia_rodoviaria_km(lat, lon, p.lat, p.lon),
            "eletricidade_disp_mwh": elec_rest,
            "creditos_remocao_disp_t": cred_rest,
            # mesma biomassa, entregue como combustível em vez de eletricidade
            "combustivel_equiv_gj": elec_rest * 3.6 / ETA_ELETRICA_PIROLISE * ETA_COMBUSTIVEL_PIROLISE,
        })
    return sorted(out, key=lambda d: d["distancia_km"])


# --------------------------------------------------------------------------- inventário
def inventario(perfil: PerfilIndustria, prem: Premissas) -> dict:
    linhas, e_calor, emis_calor, custo_calor = [], 0.0, 0.0, 0.0
    for nome, qtd in perfil.combustiveis.items():
        if qtd <= 0 or nome not in COMBUSTIVEIS:
            continue
        c = COMBUSTIVEIS[nome]
        gj = qtd * c["pci"]
        t = gj * c["fe"]
        custo = qtd * prem.precos_combustiveis.get(nome, c["preco"])
        e_calor, emis_calor, custo_calor = e_calor + gj, emis_calor + t, custo_calor + custo
        linhas.append({"Fonte": nome, "Escopo": "1 — combustão estacionária", "Energia (GJ/ano)": gj, "tCO2e/ano": t})
    gj_diesel = perfil.diesel_frota_l * DIESEL["pci"]
    t_diesel = gj_diesel * DIESEL["fe"] * DIESEL["fracao_fossil"]
    if t_diesel > 0:
        linhas.append({"Fonte": "Diesel B15 (frota)", "Escopo": "1 — combustão móvel", "Energia (GJ/ano)": gj_diesel, "tCO2e/ano": t_diesel})
    if perfil.emissoes_processo_t > 0:
        linhas.append({"Fonte": "Emissões de processo", "Escopo": "1 — processo", "Energia (GJ/ano)": 0.0, "tCO2e/ano": perfil.emissoes_processo_t})
    t_elec = perfil.eletricidade_mwh * prem.fator_rede
    linhas.append({"Fonte": "Eletricidade da rede (SIN)", "Escopo": "2 — localização", "Energia (GJ/ano)": perfil.eletricidade_mwh * 3.6, "tCO2e/ano": t_elec})

    escopo1_estacionario = emis_calor + perfil.emissoes_processo_t
    return {
        "linhas": linhas,
        "energia_calor_gj": e_calor,
        "fe_medio_calor": emis_calor / e_calor if e_calor else 0.0,
        "preco_medio_calor_gj": custo_calor / e_calor if e_calor else 0.0,
        "escopo1_t": emis_calor + t_diesel + perfil.emissoes_processo_t,
        "escopo1_estacionario_t": escopo1_estacionario,
        "escopo2_t": t_elec,
        "total_t": emis_calor + t_diesel + perfil.emissoes_processo_t + t_elec,
        "diesel_t": t_diesel,
    }


# --------------------------------------------------------------------------- medidas
def _medida(nome, escopo, abat, capex, delta_opex, prem: Premissas, obs="", red_e1_estacionario=0.0):
    crf = fator_recuperacao_capital(prem.taxa_desconto, prem.vida_util_anos)
    custo_anual = capex * crf + delta_opex
    return {
        "Medida": nome, "Escopo": escopo,
        "Abatimento (tCO2e/ano)": abat,
        "CAPEX (R$)": capex,
        "Δ OPEX (R$/ano)": delta_opex,
        "Custo anualizado (R$/ano)": custo_anual,
        "Custo (R$/tCO2e)": custo_anual / abat if abat > 0 else float("nan"),
        "Prazo (meses)": prem.prazos.get(nome, 12),
        "Observação": obs,
        "_red_e1_est": red_e1_estacionario,  # parcela que reduz o Escopo 1 estacionário (base do SBCE)
    }


def avaliar_medidas(perfil: PerfilIndustria, prem: Premissas, usinas: list[dict]) -> tuple[list[dict], dict]:
    """Aplica as medidas em sequência (eficiência -> troca de combustível por faixa de
    temperatura -> frota -> eletricidade), de modo que nenhuma tonelada seja contada duas vezes."""
    inv = inventario(perfil, prem)
    fe, p_calor, eta = inv["fe_medio_calor"], inv["preco_medio_calor_gj"], prem.eta_caldeira
    medidas = []
    usinas = [dict(u) for u in usinas]  # cópia local para descontar o que for alocado

    # 1. Eficiência térmica
    e_calor = inv["energia_calor_gj"]
    econ = e_calor * prem.ganho_eficiencia
    if econ > 0:
        medidas.append(_medida("Eficiência térmica", 1, econ * fe, econ * prem.capex_eficiencia_por_gj,
                               -econ * p_calor, prem, "Isolamento, recuperação de calor, ajuste de combustão",
                               econ * fe))
    e_rest = e_calor - econ
    frac_total = perfil.frac_baixa + perfil.frac_media + perfil.frac_alta or 1.0
    fb, fm, fa = (perfil.frac_baixa / frac_total, perfil.frac_media / frac_total, perfil.frac_alta / frac_total)
    kw_por_gj_ano = 1.0 / (prem.horas_operacao * 0.0036)
    elec_extra = 0.0

    # 2. Bomba de calor (< 100 °C)
    f = e_rest * fb
    if f > 0:
        calor_util = f * eta
        elec = calor_util / 3.6 / prem.cop_bomba_calor
        elec_extra += elec
        abat = f * fe - elec * prem.fator_rede
        medidas.append(_medida("Bomba de calor industrial (< 100 °C)", 1, abat,
                               calor_util * kw_por_gj_ano * prem.capex_bomba_calor_kw,
                               elec * perfil.preco_eletricidade - f * p_calor, prem,
                               f"Acrescenta {elec:,.0f} MWh/ano de consumo elétrico", f * fe))

    # 3. Caldeira a biomassa (100–400 °C)
    f = e_rest * fm
    if f > 0:
        calor_util = f * eta
        bio = calor_util / prem.eta_caldeira_biomassa
        medidas.append(_medida("Caldeira a biomassa (100–400 °C)", 1, f * fe,
                               calor_util * kw_por_gj_ano * prem.capex_caldeira_biomassa_kw,
                               bio * prem.preco_biomassa_gj - f * p_calor, prem,
                               "CO2 da biomassa é biogênico (fora do Escopo 1)", f * fe))

    # 4. Syngas/bio-óleo de pirólise (> 400 °C), limitado pelo saldo das usinas e pela distância
    f = e_rest * fa
    if f > 0:
        suprido, custo_comb, fontes = 0.0, 0.0, []
        for u in usinas:
            if suprido >= f:
                break
            if u["distancia_km"] > prem.distancia_max_combustivel_km or u["combustivel_equiv_gj"] <= 0:
                continue
            q = min(f - suprido, u["combustivel_equiv_gj"])
            suprido += q
            custo_comb += q * (prem.preco_combustivel_pirolise_gj + prem.custo_transporte_gj_km * u["distancia_km"])
            # a biomassa usada como combustível deixa de virar eletricidade
            frac = q / u["combustivel_equiv_gj"]
            u["eletricidade_disp_mwh"] *= (1 - frac)
            u["combustivel_equiv_gj"] -= q
            fontes.append(f"{u['usina']} ({u['distancia_km']:.0f} km)")
        if suprido > 0:
            obs = "Fornecedor: " + ", ".join(fontes)
            if suprido < f:
                obs += f" — cobre {suprido / f:.0%} da demanda de alta temperatura"
            medidas.append(_medida("Syngas/bio-óleo de pirólise (> 400 °C)", 1, suprido * fe,
                                   suprido * prem.capex_adaptacao_queimador_por_gj,
                                   custo_comb - suprido * p_calor, prem, obs, suprido * fe))

    # 5. Frota
    if inv["diesel_t"] > 0:
        medidas.append(_medida("Diesel renovável (HVO) na frota", 1, inv["diesel_t"], 0.0,
                               perfil.diesel_frota_l * prem.premio_hvo_l, prem,
                               "Combustível drop-in, sem troca de veículos"))

    # 6. Eletricidade (Escopo 2, abordagem de escolha de compra)
    # A demanda base é coberta primeiro; o acréscimo da bomba de calor ("extra") vem depois.
    # Os campos _mwh_base/_mwh_extra permitem ao otimizador de portfólio ligar as duas medidas.
    demanda = perfil.eletricidade_mwh + elec_extra
    restante = demanda
    contratado, fontes = 0.0, []
    for u in usinas:
        if restante <= 0:
            break
        q = min(restante, u["eletricidade_disp_mwh"])
        if q > 0:
            contratado += q
            restante -= q
            u["eletricidade_disp_mwh"] -= q
            fontes.append(u["usina"])
    base = perfil.eletricidade_mwh
    contr_base = min(base, contratado)
    if contratado > 0:
        m = _medida("Contrato de eletricidade da usina de pirólise", 2, contratado * prem.fator_rede, 0.0,
                    contratado * (prem.preco_eletricidade_pirolise - perfil.preco_eletricidade), prem,
                    f"{contratado:,.0f} MWh/ano via mercado livre — " + ", ".join(fontes))
        m["_mwh_base"], m["_mwh_extra"] = contr_base, contratado - contr_base
        medidas.append(m)
    if restante > 0:
        m = _medida("Eletricidade renovável (certificado I-REC)", 2, restante * prem.fator_rede, 0.0,
                    restante * prem.preco_certificado_mwh, prem, f"{restante:,.0f} MWh/ano")
        m["_mwh_base"] = max(0.0, base - contr_base)
        m["_mwh_extra"] = restante - m["_mwh_base"]
        medidas.append(m)

    return medidas, {"inventario": inv, "usinas_apos": usinas, "eletricidade_extra_mwh": elec_extra}


# --------------------------------------------------------------------------- roteiro e residual
def roteiro(medidas: list[dict], total_base: float, meses: int = 36) -> tuple[list[dict], list[dict]]:
    """Agrupa medidas por fase (prazo) e gera a trajetória mensal de emissões."""
    fases = []
    for ini, fim, rotulo in FASES_ROTEIRO:
        sel = [m for m in medidas if ini < m["Prazo (meses)"] <= fim or (ini == 0 and m["Prazo (meses)"] == 0)]
        sel.sort(key=lambda m: m["Custo (R$/tCO2e)"])
        for m in sel:
            fases.append({"Fase": rotulo, **m})
    traj = []
    for mes in range(meses + 1):
        abat = sum(m["Abatimento (tCO2e/ano)"] for m in medidas if m["Prazo (meses)"] <= mes)
        traj.append({"Mês": mes, "Sem ação": total_base, "Com roteiro": max(0.0, total_base - abat)})
    return fases, traj


def compensacao_residual(residual_t: float, usinas_apos: list[dict], prem: Premissas) -> dict:
    disp = sum(u["creditos_remocao_disp_t"] for u in usinas_apos)
    q = min(residual_t, disp)
    return {"residual_t": residual_t, "creditos_disponiveis_t": disp, "creditos_comprados_t": q,
            "custo_r": q * prem.preco_credito_remocao, "nao_coberto_t": residual_t - q}


def enquadramento_sbce(escopo1_estacionario_t: float) -> str:
    if escopo1_estacionario_t > LIMIAR_CONFORMIDADE_SBCE:
        return "Regulada — relato e conciliação de cotas (acima de 25 mil tCO2e/ano)"
    if escopo1_estacionario_t > LIMIAR_RELATO_SBCE:
        return "Regulada — monitoramento e relato (acima de 10 mil tCO2e/ano)"
    return "Não regulada pelo SBCE (até 10 mil tCO2e/ano) — mercado voluntário"


def custo_conformidade_sbce(e1_base: float, e1_apos: float, creditos_t: float, prem: Premissas) -> dict:
    """Cenário ilustrativo: cotas gratuitas proporcionais às emissões de base, uso de CRVE limitado."""
    if e1_base <= LIMIAR_CONFORMIDADE_SBCE:
        return {"aplicavel": False, "sem_acao_r": 0.0, "com_roteiro_r": 0.0}
    gratuita = e1_base * prem.fracao_alocacao_gratuita

    def custo(emis, cred):
        deficit = max(0.0, emis - gratuita)
        uso_crve = min(cred, deficit, emis * prem.limite_uso_crve)
        return (deficit - uso_crve) * prem.preco_cota_sbce

    return {"aplicavel": True, "sem_acao_r": custo(e1_base, 0.0), "com_roteiro_r": custo(e1_apos, creditos_t),
            "cotas_gratuitas_t": gratuita}


def plano_completo(perfil: PerfilIndustria, prem: Premissas, plantas) -> dict:
    usinas = disponibilidade_usinas(plantas, perfil.lat, perfil.lon)
    medidas, ctx = avaliar_medidas(perfil, prem, usinas)
    inv = ctx["inventario"]
    abat_total = sum(m["Abatimento (tCO2e/ano)"] for m in medidas)
    residual = max(0.0, inv["total_t"] - abat_total)
    fases, traj = roteiro(medidas, inv["total_t"])
    comp = compensacao_residual(residual, ctx["usinas_apos"], prem)
    e1_est_apos = max(0.0, inv["escopo1_estacionario_t"] - sum(m["_red_e1_est"] for m in medidas))
    sbce = custo_conformidade_sbce(inv["escopo1_estacionario_t"], e1_est_apos, comp["creditos_comprados_t"], prem)
    sbce["enquadramento"] = enquadramento_sbce(inv["escopo1_estacionario_t"])
    return {"usinas": usinas, "medidas": medidas, "inventario": inv, "abatimento_total_t": abat_total,
            "residual_t": residual, "fases": fases, "trajetoria": traj, "compensacao": comp, "sbce": sbce,
            "eletricidade_extra_mwh": ctx["eletricidade_extra_mwh"]}
