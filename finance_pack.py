# -*- coding: utf-8 -*-
"""
Pacote de financiamento do plano de descarbonização.

Transforma o plano gerado por decarb_module.plano_completo em:
  • fluxo de caixa do projeto e do acionista (com financiamento SAC e carência);
  • indicadores para banco: VPL, TIR, payback, DSCR mínimo e médio;
  • plano de monitoramento (MRV) por medida — o que medir, com que fonte e frequência;
  • relatório HTML imprimível (Ctrl+P → PDF) e arquivo JSON com hash SHA-256 de integridade.

Valores indicativos: o pacote é um estudo preliminar para abrir a conversa com o agente
financeiro, não substitui o estudo de viabilidade nem a verificação independente.
"""
from __future__ import annotations

import hashlib
import html
import json
import math
from dataclasses import asdict, dataclass
from datetime import date

import numpy as np


@dataclass
class CondicoesFinanciamento:
    fracao_financiada: float = 0.70
    taxa_juros: float = 0.11          # a.a.
    prazo_anos: int = 8               # inclui carência
    carencia_anos: int = 1            # só juros
    taxa_desconto: float = 0.12
    horizonte_anos: int = 15
    incluir_economia_sbce: bool = True


# Plano de monitoramento padrão por tipo de medida
MRV_POR_MEDIDA = {
    "Eficiência térmica": ("Consumo de combustível por unidade produzida (GJ/t)",
                           "Medidores de vazão/faturas da concessionária + produção do ERP", "Mensal"),
    "Bomba de calor industrial (< 100 °C)": ("Calor entregue (MWh térmico) e eletricidade consumida (MWh)",
                                             "Medidor de energia térmica e medidor elétrico dedicado", "Contínua, consolidada mensalmente"),
    "Caldeira a biomassa (100–400 °C)": ("Biomassa consumida (t, umidade %) e vapor gerado (t)",
                                         "Balança rodoviária, análise de umidade e medidor de vapor", "Por carga / mensal"),
    "Syngas/bio-óleo de pirólise (> 400 °C)": ("Combustível renovável recebido (GJ) e combustível fóssil evitado",
                                               "Notas fiscais, PCI por laudo laboratorial, medidor de vazão", "Por lote / mensal"),
    "Diesel renovável (HVO) na frota": ("Volume de HVO e de diesel B15 abastecidos (L)",
                                        "Notas fiscais e sistema de gestão de frota", "Mensal"),
    "Contrato de eletricidade da usina de pirólise": ("Energia contratada e consumida (MWh)",
                                                      "Contrato no mercado livre, medição CCEE", "Mensal"),
    "Eletricidade renovável (certificado I-REC)": ("Certificados aposentados (MWh)",
                                                   "Registro I-REC em nome da empresa", "Anual"),
}


def _tir(fluxos: list[float]) -> float | None:
    """TIR por bisseção; None se não houver troca de sinal."""
    f = lambda r: sum(c / (1 + r) ** t for t, c in enumerate(fluxos))
    lo, hi = -0.99, 5.0
    if f(lo) * f(hi) > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(lo) * f(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def _vpl(fluxos, taxa):
    return sum(c / (1 + taxa) ** t for t, c in enumerate(fluxos))


def fluxo_de_caixa(plano: dict, cond: CondicoesFinanciamento) -> dict:
    medidas = plano["medidas"]
    capex = sum(m["CAPEX (R$)"] for m in medidas)
    n = cond.horizonte_anos
    beneficio = np.zeros(n + 1)
    abatimento = np.zeros(n + 1)
    capex_ano = np.zeros(n + 1)
    for m in medidas:
        # portfólio otimizado: CAPEX distribuído pelos meses de implantação a partir do ano escolhido
        t0 = int(m.get("_ano_inicio", 0))
        prazo = m["Prazo (meses)"]
        if prazo <= 0:
            capex_ano[min(t0, n)] += m["CAPEX (R$)"]
        else:
            for tau in range(n + 1):
                a, b = max(12 * t0, 12 * tau), min(12 * t0 + prazo, 12 * tau + 12)
                if b > a:
                    capex_ano[tau] += m["CAPEX (R$)"] * (b - a) / prazo
        operacao = m.get("Em operação (mês)", prazo)
        inicio = max(1, math.ceil(operacao / 12))
        beneficio[inicio:] += -m["Δ OPEX (R$/ano)"]
        abatimento[inicio:] += m["Abatimento (tCO2e/ano)"]
    sbce = plano["sbce"]
    if cond.incluir_economia_sbce and sbce.get("aplicavel"):
        beneficio[1:] += sbce["sem_acao_r"] - sbce["com_roteiro_r"]

    divida = capex * cond.fracao_financiada
    saldo, servico, juros_l, amort_l = divida, np.zeros(n + 1), np.zeros(n + 1), np.zeros(n + 1)
    anos_amort = max(1, cond.prazo_anos - cond.carencia_anos)
    amort_const = divida / anos_amort
    for t in range(1, n + 1):
        if t > cond.prazo_anos or saldo <= 1e-6:
            break
        juros = saldo * cond.taxa_juros
        amort = 0.0 if t <= cond.carencia_anos else min(amort_const, saldo)
        saldo -= amort
        juros_l[t], amort_l[t], servico[t] = juros, amort, juros + amort

    frac_proprio = 1 - cond.fracao_financiada
    projeto = list(beneficio - capex_ano)
    acionista = list(beneficio - servico - capex_ano * frac_proprio)
    dscr = [beneficio[t] / servico[t] for t in range(1, n + 1) if servico[t] > 0]
    acum, payback = projeto[0], None
    for t in range(1, n + 1):
        acum += projeto[t]
        if acum >= 0 and payback is None:
            payback = t
    linhas = [{"Ano": t, "CAPEX (R$)": float(capex_ano[t]), "Benefício (R$)": float(beneficio[t]),
               "Juros (R$)": float(juros_l[t]), "Amortização (R$)": float(amort_l[t]),
               "Fluxo do projeto (R$)": float(projeto[t]), "Fluxo do acionista (R$)": float(acionista[t]),
               "Abatimento (tCO2e)": float(abatimento[t])} for t in range(n + 1)]
    custo_abat = (_vpl(list(capex_ano - beneficio), cond.taxa_desconto)) / max(
        1e-9, _vpl([0] + list(abatimento[1:]), cond.taxa_desconto))
    return {
        "capex_total": capex, "divida": divida, "linhas": linhas,
        "vpl_projeto": _vpl(projeto, cond.taxa_desconto), "tir_projeto": _tir(projeto),
        "vpl_acionista": _vpl(acionista, cond.taxa_desconto), "tir_acionista": _tir(acionista),
        "payback_anos": payback, "dscr_min": min(dscr) if dscr else None,
        "dscr_medio": float(np.mean(dscr)) if dscr else None,
        "abatimento_acumulado_t": float(abatimento.sum()), "custo_nivelado_abatimento": custo_abat,
    }


def _limpo(obj):
    """Converte para tipos JSON (remove campos internos e NaN)."""
    if isinstance(obj, dict):
        return {k: _limpo(v) for k, v in obj.items() if not str(k).startswith("_")}
    if isinstance(obj, (list, tuple)):
        return [_limpo(v) for v in obj]
    if isinstance(obj, (np.floating, float)):
        return None if (isinstance(obj, float) and math.isnan(obj)) else float(obj)
    if isinstance(obj, np.integer):
        return int(obj)
    return obj


def montar_pacote(perfil, premissas, plano: dict, cond: CondicoesFinanciamento, origem_portfolio: str = "") -> dict:
    fc = fluxo_de_caixa(plano, cond)
    mrv = [{"Medida": m["Medida"], "Parâmetro monitorado": MRV_POR_MEDIDA.get(m["Medida"], ("—", "—", "—"))[0],
            "Fonte de dados": MRV_POR_MEDIDA.get(m["Medida"], ("—", "—", "—"))[1],
            "Frequência": MRV_POR_MEDIDA.get(m["Medida"], ("—", "—", "—"))[2]} for m in plano["medidas"]]
    corpo = {
        "versao_pacote": "1.0", "gerado_em": date.today().isoformat(),
        "empresa": {"nome": perfil.nome, "lat": perfil.lat, "lon": perfil.lon},
        "premissas": {"fator_rede_tco2_mwh": premissas.fator_rede, "taxa_desconto": premissas.taxa_desconto,
                      "vida_util_anos": premissas.vida_util_anos},
        "condicoes_financiamento": asdict(cond),
        "inventario": plano["inventario"]["linhas"],
        "emissoes_totais_tco2e": plano["inventario"]["total_t"],
        "enquadramento_sbce": plano["sbce"]["enquadramento"],
        "medidas": plano["medidas"], "roteiro": plano["fases"], "origem_portfolio": origem_portfolio,
        "compensacao_residual": plano["compensacao"],
        "indicadores": {k: v for k, v in fc.items() if k != "linhas"},
        "fluxo_de_caixa": fc["linhas"], "plano_mrv": mrv,
    }
    corpo = _limpo(corpo)
    texto = json.dumps(corpo, ensure_ascii=False, sort_keys=True)
    corpo["hash_sha256"] = hashlib.sha256(texto.encode("utf-8")).hexdigest()
    return corpo


# --------------------------------------------------------------------------- relatório HTML
def _r(v, casas=0):
    if v is None:
        return "—"
    s = f"{v:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def _pct(v):
    return "—" if v is None else _r(v * 100, 1) + "%"


def _tabela(linhas: list[dict], colunas: list[str], fmt: dict | None = None) -> str:
    fmt = fmt or {}
    th = "".join(f"<th>{html.escape(c)}</th>" for c in colunas)
    trs = []
    for l in linhas:
        tds = []
        for c in colunas:
            v = l.get(c)
            tds.append(f"<td class='n'>{fmt[c](v)}</td>" if c in fmt else f"<td>{html.escape(str(v))}</td>")
        trs.append("<tr>" + "".join(tds) + "</tr>")
    return f"<table><thead><tr>{th}</tr></thead><tbody>{''.join(trs)}</tbody></table>"


def relatorio_html(pacote: dict) -> str:
    ind = pacote["indicadores"]
    cond = pacote["condicoes_financiamento"]
    e = html.escape
    kpis = [("CAPEX total", "R$ " + _r(ind["capex_total"])), ("VPL do projeto", "R$ " + _r(ind["vpl_projeto"])),
            ("TIR do projeto", _pct(ind["tir_projeto"])), ("Payback simples", f"{ind['payback_anos'] or '—'} anos"),
            ("DSCR mínimo", _r(ind["dscr_min"], 2) + "x" if ind["dscr_min"] else "—"),
            ("Redução acumulada", _r(ind["abatimento_acumulado_t"]) + " tCO2e"),
            ("Custo nivelado de abatimento", "R$ " + _r(ind["custo_nivelado_abatimento"]) + "/tCO2e")]
    kpi_html = "".join(f"<div class='kpi'><span>{e(a)}</span><b>{e(b)}</b></div>" for a, b in kpis)
    money = lambda v: _r(v)
    cols = ["Medida", "Abatimento (tCO2e/ano)", "CAPEX (R$)", "Δ OPEX (R$/ano)", "Custo (R$/tCO2e)", "Prazo (meses)"]
    fmts = {"Abatimento (tCO2e/ano)": money, "CAPEX (R$)": money, "Δ OPEX (R$/ano)": money,
            "Custo (R$/tCO2e)": money, "Prazo (meses)": lambda v: _r(v)}
    if pacote["medidas"] and "Início (mês)" in pacote["medidas"][0]:   # portfólio otimizado
        cols += ["Fração implantada", "Início (mês)", "Em operação (mês)"]
        fmts.update({"Fração implantada": _pct, "Início (mês)": lambda v: _r(v), "Em operação (mês)": lambda v: _r(v)})
    medidas = _tabela(pacote["medidas"], cols, fmts)
    inv = _tabela(pacote["inventario"], ["Fonte", "Escopo", "tCO2e/ano"], {"tCO2e/ano": lambda v: _r(v, 1)})
    fc = _tabela(pacote["fluxo_de_caixa"], ["Ano", "CAPEX (R$)", "Benefício (R$)", "Juros (R$)", "Amortização (R$)",
                                           "Fluxo do projeto (R$)", "Fluxo do acionista (R$)", "Abatimento (tCO2e)"],
                 {c: money for c in ["Ano", "CAPEX (R$)", "Benefício (R$)", "Juros (R$)", "Amortização (R$)",
                                     "Fluxo do projeto (R$)", "Fluxo do acionista (R$)", "Abatimento (tCO2e)"]})
    mrv = _tabela(pacote["plano_mrv"], ["Medida", "Parâmetro monitorado", "Fonte de dados", "Frequência"])
    comp = pacote["compensacao_residual"]
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Pacote de financiamento — {e(pacote['empresa']['nome'])}</title>
<style>
 body{{font-family:Inter,Segoe UI,Arial,sans-serif;color:#1d2a24;max-width:1000px;margin:32px auto;padding:0 24px;line-height:1.45}}
 h1{{font-size:26px;margin:0}} h2{{font-size:18px;margin-top:32px;border-bottom:2px solid #046A38;padding-bottom:4px;color:#046A38}}
 .sub{{color:#5b6b63;margin:4px 0 20px}} .kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}}
 .kpi{{background:#f1f6f3;border-radius:8px;padding:10px 12px}} .kpi span{{display:block;font-size:12px;color:#5b6b63}} .kpi b{{font-size:18px}}
 table{{border-collapse:collapse;width:100%;font-size:12.5px;margin-top:8px}} th,td{{border-bottom:1px solid #dfe7e2;padding:5px 6px;text-align:left}}
 th{{background:#f7faf8}} td.n{{text-align:right;font-variant-numeric:tabular-nums}}
 .nota{{font-size:12px;color:#5b6b63;background:#fbf8ee;border-left:3px solid #c9a227;padding:8px 12px;margin-top:24px}}
 code{{font-size:11px;word-break:break-all}}
 @media print{{body{{margin:0}} h2{{break-after:avoid}} table{{break-inside:auto}}}}
</style></head><body>
<h1>Pacote de financiamento — plano de descarbonização</h1>
<p class="sub">{e(pacote['empresa']['nome'])} · gerado em {e(pacote['gerado_em'])} · {e(pacote['enquadramento_sbce'])}</p>
<div class="kpis">{kpi_html}</div>

<h2>1. Inventário de emissões (linha de base)</h2>
<p>Emissões totais: <b>{_r(pacote['emissoes_totais_tco2e'])} tCO2e/ano</b>. Fator do SIN: {_r(pacote['premissas']['fator_rede_tco2_mwh'], 4)} tCO2/MWh.</p>
{inv}

<h2>2. Medidas e investimento</h2>
{"<p>" + e(pacote["origem_portfolio"]) + "</p>" if pacote.get("origem_portfolio") else ""}
{medidas}

<h2>3. Estrutura de financiamento</h2>
<p>Financiado: {_pct(cond['fracao_financiada'])} do CAPEX (R$ {_r(ind['divida'])}), juros de {_pct(cond['taxa_juros'])} a.a.,
prazo de {cond['prazo_anos']} anos com {cond['carencia_anos']} ano(s) de carência, amortização SAC.
Taxa de desconto: {_pct(cond['taxa_desconto'])}. VPL do acionista: R$ {_r(ind['vpl_acionista'])}; TIR do acionista: {_pct(ind['tir_acionista'])};
DSCR médio: {_r(ind['dscr_medio'], 2) if ind['dscr_medio'] else '—'}x.</p>
{fc}

<h2>4. Plano de monitoramento, relato e verificação (MRV)</h2>
{mrv}

<h2>5. Compensação do residual</h2>
<p>Residual após o roteiro: {_r(comp['residual_t'])} tCO2e/ano. Créditos de remoção (biocarvão) disponíveis nas usinas:
{_r(comp['creditos_disponiveis_t'])} tCO2e; compra sugerida: {_r(comp['creditos_comprados_t'])} tCO2e (R$ {_r(comp['custo_r'])}/ano).
A compensação não entra nos indicadores de redução.</p>

<div class="nota">Estudo preliminar com valores indicativos, gerado pela plataforma SMA-SBCE (UDESC/PPGEEL).
Não substitui o estudo de viabilidade, o projeto de engenharia nem a verificação independente do inventário.
Integridade do conteúdo (SHA-256 do JSON): <code>{e(pacote['hash_sha256'])}</code></div>
</body></html>"""
