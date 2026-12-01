# -*- coding: utf-8 -*-
"""
Otimização do portfólio de medidas de descarbonização (MILP).

A curva de custo marginal (MACC) ordena as medidas por R$/tCO2e, mas não responde à pergunta
da diretoria: "com ESTE orçamento por ano e ESTE prazo, qual conjunto de medidas reduz mais?".
Ordenar por custo e ir somando até estourar o orçamento (guloso) falha quando uma medida barata
por tonelada é grande demais para o caixa do ano, ou quando uma medida cara é a única que fica
pronta a tempo.

Formulação (mesma lógica de seleção e localização do estudo SIG–MILP, aplicada a medidas):

  Variáveis
    x[i,t] ∈ {0,1}  — medida i começa a ser implantada no início do ano t (t = 0, 1, …);
                      para medidas modulares, x[i,t] ∈ [0,1] é a fração implantada a partir do ano t
    z[e]   ∈ [0,1]  — a medida de eletricidade renovável e também cobre o consumo adicional
                      da bomba de calor (só existe se as duas forem escolhidas)

  Objetivo (escolha do usuário)
    • "acumulada": máx Σ abat_i · (meses em operação até o prazo)/12 · x[i,t]
                   → privilegia o que reduz MAIS CEDO;
    • "no prazo":  máx Σ abat_i · x[i,t]  (redução anual em regime no prazo-limite).
    Desempate: menor custo anualizado.

  Restrições
    Σ_t x[i,t] ≤ 1                         cada medida no máximo uma vez
    12·t + prazo_i ≤ prazo-limite          só entra o que opera até o prazo
    Σ_i,t' CAPEX_i · f(i,t',t) · x[i,t'] ≤ orçamento_t   orçamento de cada ano, com o CAPEX
                                           distribuído pelos meses de implantação (f)
    Σ_i,t CAPEX_i · x[i,t] ≤ orçamento total
    Σ ΔOPEX ≤ OPEX adicional máximo        (opcional)
    z[e] ≤ Σ_t x[bomba,t],  z[e] ≤ Σ_t x[e,t]
    medidas obrigatórias = 1; excluídas = 0

Resolvido com scipy.optimize.milp (HiGHS).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

BOMBA = "Bomba de calor industrial (< 100 °C)"
# Medidas que podem ser implantadas em módulos (parte num ano, parte no seguinte)
MODULARES = ("Eficiência térmica", "Bomba de calor industrial (< 100 °C)", "Caldeira a biomassa (100–400 °C)",
             "Syngas/bio-óleo de pirólise (> 400 °C)")
ELETRICAS = ("Contrato de eletricidade da usina de pirólise", "Eletricidade renovável (certificado I-REC)")


@dataclass
class RestricoesPortfolio:
    orcamento_total: float
    orcamento_por_ano: list = field(default_factory=list)   # R$ por ano; vazio = sem limite anual
    prazo_limite_meses: int = 36
    objetivo: str = "acumulada"                             # "acumulada" ou "no prazo"
    opex_adicional_max: float | None = None                 # R$/ano; None = sem limite
    obrigatorias: list = field(default_factory=list)
    excluidas: list = field(default_factory=list)
    permitir_modular: bool = True                           # implantação parcial/escalonada das modulares


def _capex_por_ano(prazo_meses: float, t: int, anos: int) -> np.ndarray:
    """Distribui o CAPEX de uma medida iniciada no ano t ao longo dos meses de implantação."""
    out = np.zeros(anos)
    if prazo_meses <= 0:
        if t < anos:
            out[t] = 1.0
        return out
    ini, fim = 12 * t, 12 * t + prazo_meses
    for tau in range(anos):
        a, b = max(ini, 12 * tau), min(fim, 12 * tau + 12)
        if b > a:
            out[tau] = (b - a) / prazo_meses
    return out


def _partes(m: dict, fator_rede: float):
    """Separa abatimento e ΔOPEX de uma medida elétrica em parte base e parte ligada à bomba de calor."""
    mwh_b, mwh_e = m.get("_mwh_base"), m.get("_mwh_extra")
    if m["Medida"] in ELETRICAS and mwh_b is not None and (mwh_b + mwh_e) > 0:
        frac_e = mwh_e / (mwh_b + mwh_e)
        return (m["Abatimento (tCO2e/ano)"] * (1 - frac_e), m["Abatimento (tCO2e/ano)"] * frac_e,
                m["Δ OPEX (R$/ano)"] * (1 - frac_e), m["Δ OPEX (R$/ano)"] * frac_e)
    return m["Abatimento (tCO2e/ano)"], 0.0, m["Δ OPEX (R$/ano)"], 0.0


def otimizar(medidas: list[dict], r: RestricoesPortfolio, fator_rede: float = 0.0385) -> dict:
    H = int(r.prazo_limite_meses)
    T = max(1, int(np.ceil(H / 12)))
    orc_ano = list(r.orcamento_por_ano) + [np.inf] * T
    nomes = [m["Medida"] for m in medidas]
    partes = [_partes(m, fator_rede) for m in medidas]

    # variáveis x[i,t] permitidas pelo prazo
    pares = [(i, t) for i, m in enumerate(medidas) for t in range(T)
             if 12 * t + m["Prazo (meses)"] <= H and m["Medida"] not in r.excluidas]
    i_bomba = nomes.index(BOMBA) if BOMBA in nomes else None
    eletr = [i for i, n in enumerate(nomes) if n in ELETRICAS and partes[i][1] > 0 and i_bomba is not None]
    nx, nz = len(pares), len(eletr)
    n = nx + nz
    if n == 0:
        return {"status": "sem_opcoes", "mensagem": "Nenhuma medida cabe no prazo-limite."}

    custo_anual = np.array([m["Custo anualizado (R$/ano)"] for m in medidas])
    escala_custo = max(1.0, np.abs(custo_anual).sum())
    c = np.zeros(n)
    for k, (i, t) in enumerate(pares):
        abat_base = partes[i][0]
        if r.objetivo == "acumulada":
            peso = (H - 12 * t - medidas[i]["Prazo (meses)"]) / 12.0 + 1e-3  # +ε: conta mesmo se pronta no prazo
        else:
            peso = 1.0
        c[k] = -abat_base * peso + 1e-4 * custo_anual[i] / escala_custo * abs(abat_base)
    for j, i in enumerate(eletr):
        c[nx + j] = -partes[i][1]   # parte extra conta em regime (pequena)

    linhas, lo, hi = [], [], []

    def add(row, a, b):
        linhas.append(row); lo.append(a); hi.append(b)

    for i in range(len(medidas)):
        row = np.zeros(n)
        idx = [k for k, (ii, _) in enumerate(pares) if ii == i]
        if not idx:
            if nomes[i] in r.obrigatorias:
                return {"status": "inviavel", "mensagem": f"'{nomes[i]}' é obrigatória mas não fica pronta até o prazo."}
            continue
        row[idx] = 1
        add(row, 1.0 if nomes[i] in r.obrigatorias else 0.0, 1.0)
    capex = np.array([m["CAPEX (R$)"] for m in medidas])
    dist = {k: _capex_por_ano(medidas[i]["Prazo (meses)"], t, T) for k, (i, t) in enumerate(pares)}
    for tau in range(T):
        if np.isfinite(orc_ano[tau]):
            row = np.zeros(n)
            for k, (i, _) in enumerate(pares):
                row[k] = capex[i] * dist[k][tau]
            add(row, -np.inf, orc_ano[tau])
    row = np.zeros(n)
    for k, (i, _) in enumerate(pares):
        row[k] = capex[i]
    add(row, -np.inf, r.orcamento_total)
    if r.opex_adicional_max is not None:
        row = np.zeros(n)
        for k, (i, _) in enumerate(pares):
            row[k] = partes[i][2]
        for j, i in enumerate(eletr):
            row[nx + j] = partes[i][3]
        add(row, -np.inf, r.opex_adicional_max)
    for j, i in enumerate(eletr):
        for alvo in (i_bomba, i):
            row = np.zeros(n)
            row[nx + j] = 1
            for k, (ii, _) in enumerate(pares):
                if ii == alvo:
                    row[k] = -1
            add(row, -np.inf, 0.0)

    modular = [r.permitir_modular and nomes[i] in MODULARES for (i, _) in pares]
    integr = np.r_[[0 if mod else 1 for mod in modular], np.zeros(nz)]
    res = milp(c, constraints=LinearConstraint(np.array(linhas), lo, hi), integrality=integr,
               bounds=Bounds(np.zeros(n), np.ones(n)), options={"time_limit": 20})
    if res.x is None:
        return {"status": "inviavel", "mensagem": "Não há portfólio que respeite todas as restrições (verifique obrigatórias e orçamento)."}

    x = res.x[:nx]
    z = res.x[nx:]
    escolhidas = []
    for k, (i, t) in enumerate(pares):
        frac = float(x[k]) if modular[k] else float(round(x[k]))
        if frac > 0.01:
            m = dict(medidas[i])
            extra = sum(z[j] for j, ie in enumerate(eletr) if ie == i)
            m["Fração implantada"] = frac
            m["CAPEX (R$)"] = medidas[i]["CAPEX (R$)"] * frac
            m["Custo anualizado (R$/ano)"] = medidas[i]["Custo anualizado (R$/ano)"] * frac
            m["Abatimento (tCO2e/ano)"] = (partes[i][0] + extra * partes[i][1]) * frac
            m["Δ OPEX (R$/ano)"] = (partes[i][2] + extra * partes[i][3]) * frac
            m["_red_e1_est"] = medidas[i].get("_red_e1_est", 0.0) * frac
            m["Início (mês)"] = 12 * t
            m["Em operação (mês)"] = 12 * t + medidas[i]["Prazo (meses)"]
            m["_ano_inicio"] = t
            escolhidas.append(m)
    escolhidas.sort(key=lambda m: (m["Em operação (mês)"], m["Medida"]))
    return {"status": "otimo" if res.status == 0 else "limite_tempo", "escolhidas": escolhidas,
            **_resumo(escolhidas, H, T)}


def guloso_macc(medidas: list[dict], r: RestricoesPortfolio, fator_rede: float = 0.0385) -> dict:
    """Referência: segue a MACC (mais barata por tonelada primeiro) e aloca no primeiro ano com caixa."""
    H = int(r.prazo_limite_meses)
    T = max(1, int(np.ceil(H / 12)))
    orc_ano = list(r.orcamento_por_ano) + [np.inf] * T
    usado_ano, usado_total, escolhidas = [0.0] * T, 0.0, []
    nomes_escolhidos = set()
    for m in sorted(medidas, key=lambda m: m["Custo (R$/tCO2e)"]):
        if m["Medida"] in r.excluidas or m["Abatimento (tCO2e/ano)"] <= 0:
            continue
        if usado_total + m["CAPEX (R$)"] > r.orcamento_total + 1e-6:
            continue
        for t in range(T):
            if 12 * t + m["Prazo (meses)"] > H:
                break
            f = _capex_por_ano(m["Prazo (meses)"], t, T) * m["CAPEX (R$)"]
            if all(usado_ano[tau] + f[tau] <= orc_ano[tau] + 1e-6 for tau in range(T)):
                for tau in range(T):
                    usado_ano[tau] += f[tau]
                usado_total += m["CAPEX (R$)"]
                mm = dict(m)
                mm["Início (mês)"], mm["Em operação (mês)"], mm["_ano_inicio"] = 12 * t, 12 * t + m["Prazo (meses)"], t
                mm["Fração implantada"] = 1.0
                escolhidas.append(mm)
                nomes_escolhidos.add(m["Medida"])
                break
    # sem bomba de calor, a medida elétrica não cobre o consumo extra que não existe
    if BOMBA not in nomes_escolhidos:
        for mm in escolhidas:
            ab_b, _, op_b, _ = _partes(mm, fator_rede)
            mm["Abatimento (tCO2e/ano)"], mm["Δ OPEX (R$/ano)"] = ab_b, op_b
    return {"escolhidas": escolhidas, **_resumo(escolhidas, H, T)}


def _resumo(escolhidas: list[dict], H: int, T: int) -> dict:
    capex_ano = [float(v) for v in np.sum([_capex_por_ano(m["Prazo (meses)"], m["_ano_inicio"], T) * m["CAPEX (R$)"]
                             for m in escolhidas], axis=0)] if escolhidas else [0.0] * T
    traj = []
    for mes in range(H + 13):
        traj.append(sum(m["Abatimento (tCO2e/ano)"] for m in escolhidas if m["Em operação (mês)"] <= mes))
    acumulada = sum(traj[mes] / 12 for mes in range(H))  # tCO2e evitadas do mês 0 ao prazo
    return {"capex_por_ano": capex_ano, "capex_total": sum(m["CAPEX (R$)"] for m in escolhidas),
            "reducao_no_prazo_t": traj[H], "reducao_acumulada_t": acumulada,
            "delta_opex_total": sum(m["Δ OPEX (R$/ano)"] for m in escolhidas), "abatimento_mensal": traj}


def fronteira_orcamento(medidas: list[dict], r: RestricoesPortfolio, pontos: int = 9,
                        fator_rede: float = 0.0385) -> list[dict]:
    """Curva orçamento × redução: quanto cada real a mais de CAPEX compra de redução."""
    capex_max = sum(m["CAPEX (R$)"] for m in medidas if m["Medida"] not in r.excluidas)
    soma_anual = sum(r.orcamento_por_ano) if r.orcamento_por_ano else None
    out = []
    for b in np.linspace(0, capex_max, pontos):
        anuais = [v / soma_anual * b for v in r.orcamento_por_ano] if soma_anual else []
        rr = RestricoesPortfolio(orcamento_total=b, orcamento_por_ano=anuais, prazo_limite_meses=r.prazo_limite_meses,
                                 objetivo=r.objetivo, opex_adicional_max=r.opex_adicional_max,
                                 excluidas=r.excluidas, permitir_modular=r.permitir_modular)
        o = otimizar(medidas, rr, fator_rede)
        g = guloso_macc(medidas, rr, fator_rede)
        out.append({"Orçamento (R$)": b,
                    "Ótimo — redução no prazo (tCO2e/ano)": o.get("reducao_no_prazo_t", 0.0),
                    "MACC — redução no prazo (tCO2e/ano)": g["reducao_no_prazo_t"],
                    "Ótimo — redução acumulada (tCO2e)": o.get("reducao_acumulada_t", 0.0),
                    "MACC — redução acumulada (tCO2e)": g["reducao_acumulada_t"]})
    return out
