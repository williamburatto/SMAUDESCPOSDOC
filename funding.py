# -*- coding: utf-8 -*-
"""
Busca de financiamento e investidores para o plano de descarbonização.

  • Catálogo de fontes (crédito, recursos não reembolsáveis, blended finance, compradores de
    remoção, contratos de performance, mercado de capitais), com o que cada uma financia,
    restrições conhecidas e link oficial. Condições mudam: o app sempre manda conferir no site.
  • Aderência de cada fonte ao projeto da empresa (0–100), com "por que combina" e
    "o que falta", a partir do plano, do portfólio, das rotas de remoção e do dMRV.
  • Estrutura de capital sugerida (quem paga cada parte do CAPEX) e custo médio ponderado.
  • Teaser de uma página para investidores e financiadores.

Catálogo revisado em nov/2026. Nada aqui é oferta de crédito ou recomendação de investimento.
"""
from __future__ import annotations

import html
from dataclasses import dataclass, field
from datetime import date

EFICIENCIA = "Eficiência térmica"
BOMBA = "Bomba de calor industrial (< 100 °C)"
CALDEIRA = "Caldeira a biomassa (100–400 °C)"
SYNGAS = "Syngas/bio-óleo de pirólise (> 400 °C)"
EQUIPAMENTOS = (EFICIENCIA, BOMBA, CALDEIRA, SYNGAS)


@dataclass
class Fonte:
    nome: str
    tipo: str                    # Crédito | Não reembolsável | Blended finance | Offtake de remoção | Performance | Capital
    instituicao: str
    financia: str
    condicoes: str               # o que se sabe (sempre conferir)
    restricoes: str
    link: str
    medidas_alvo: tuple = ()     # medidas do plano que a fonte costuma financiar
    exige_inovacao: bool = False
    exige_ict: bool = False
    exige_remocao: bool = False
    exige_dmrv: bool = False
    rob_min: float = 0.0         # receita operacional bruta mínima (R$/ano) — 0 = sem mínimo conhecido
    ticket_min: float = 0.0
    so_sul: bool = False
    custo_aa: float | None = None   # custo anual indicativo (fração), quando conhecido


FONTES = [
    Fonte("BNDES Fundo Clima — Indústria Verde (direto)", "Crédito", "BNDES",
          "Investimentos que reduzem emissões na indústria: eficiência energética, combustíveis alternativos, biomassa.",
          "Custo financeiro de 6,5% a.a. + remuneração do BNDES a partir de 1,3% a.a. (pessoa jurídica privada, operação direta).",
          "Operação direta com o BNDES: indicada para projetos maiores; exige análise de crédito e garantias.",
          "https://www.bndes.gov.br/wps/portal/site/home/financiamento/produto/fundo-clima/fundo-clima-industria-verde",
          EQUIPAMENTOS, ticket_min=10e6, custo_aa=0.078),
    Fonte("BNDES Fundo Clima via BRDE", "Crédito", "BRDE (repasse BNDES)",
          "Indústria verde, transição energética, eficiência energética e inovação verde no Sul.",
          "A partir de 10,14% a.a. para projetos verdes; até 16 anos com até 6 de carência (BRDE, jun/2026; conferir taxa vigente).",
          "Atende PR, SC e RS; análise de crédito pelo BRDE.",
          "https://www.brde.com.br", EQUIPAMENTOS, so_sul=True, custo_aa=0.1014),
    Fonte("BNDES Fundo Clima Automático — máquinas e equipamentos", "Crédito", "Bancos credenciados (repasse BNDES)",
          "Compra de máquinas e equipamentos eficientes ou de baixo carbono (bombas de calor, caldeiras, queimadores).",
          "Operado por cerca de 80 instituições credenciadas; condições definidas em circulares do BNDES.",
          "Equipamento precisa estar credenciado; peça ao seu banco a linha Fundo Clima Automático.",
          "https://www.bndes.gov.br/wps/portal/site/home/financiamento/produto/fundo-clima/fundo-clima-automatico-maquinas-equipamentos/",
          (BOMBA, CALDEIRA, SYNGAS), custo_aa=0.09),
    Fonte("BNDES Mais Inovação — bens de capital verdes e indústria 4.0", "Crédito", "BNDES",
          "Digitalização (sensores, medição, sistemas de dMRV) e bens de capital para a economia verde.",
          "Linha de R$ 10 bilhões; a parte de indústria 4.0 tem taxa média anual de 6,5%.",
          "Foco em inovação e digitalização; conferir enquadramento do projeto.",
          "https://www.bndes.gov.br", (EFICIENCIA,), exige_dmrv=True, custo_aa=0.065),
    Fonte("Finep — crédito para inovação (direto e Inovacred)", "Crédito", "Finep",
          "Projetos com desenvolvimento tecnológico: integração da pirólise ao processo, novos queimadores, dMRV próprio.",
          "Taxas abaixo do mercado; o Inovacred é operado por agentes financeiros regionais (confira os agentes em SC).",
          "Exige plano de inovação; o equipamento de prateleira sozinho não se enquadra.",
          "https://www.finep.gov.br", (SYNGAS, CALDEIRA), exige_inovacao=True, custo_aa=0.08),
    Fonte("Finep Mais Inovação Brasil — subvenção econômica", "Não reembolsável", "Finep / MCTI",
          "Desenvolvimento de produtos e processos com risco tecnológico alinhados à Nova Indústria Brasil.",
          "13 chamadas em 2026 somando R$ 3,3 bilhões; prazos e temas por edital.",
          "Só por chamada pública aberta; concorrencial; contrapartida da empresa.",
          "https://www.finep.gov.br/chamadas-publicas", (SYNGAS,), exige_inovacao=True),
    Fonte("Embrapii — projeto com Unidade Embrapii (SENAI SC, entre outras)", "Não reembolsável", "Embrapii",
          "P&D aplicado com uma Unidade Embrapii: adaptação de processo, testes de combustível renovável, dMRV.",
          "Até 1/3 do projeto não reembolsável (ROB ≥ R$ 90 mi) ou até 50% em projetos cooperativos com empresa menor.",
          "Não paga equipamento, material permanente nem obras: só a parte de P&D.",
          "https://embrapii.org.br", (SYNGAS, CALDEIRA, BOMBA), exige_inovacao=True, exige_ict=True),
    Fonte("Eco Invest Brasil — fundos de inovação e blended finance", "Blended finance", "Ministério da Fazenda / BID, via bancos",
          "Capital privado com proteção cambial e capital catalítico público, por meio de bancos e fundos vencedores dos leilões.",
          "5º leilão (2026) cria fundos de inovação em setores estratégicos, como combustíveis sustentáveis e química verde.",
          "Acesso pelos bancos e gestores participantes; tickets maiores; exige estruturação.",
          "https://www.gov.br/fazenda", (SYNGAS, CALDEIRA), ticket_min=20e6),
    Fonte("Pré-venda de créditos de remoção (offtake)", "Offtake de remoção", "Compradores corporativos e plataformas",
          "Compra antecipada de remoções (biocarvão, intemperismo): o contrato de longo prazo vira garantia para financiar a usina.",
          "Biocarvão negociado na faixa de US$ 100–300/t; compradores como Microsoft e Frontier fecham contratos plurianuais.",
          "Exige metodologia certificada (Puro, Verra, Isometric), MRV robusto e histórico de entrega.",
          "https://www.cdr.fyi", (), exige_remocao=True, exige_dmrv=True),
    Fonte("Contrato de performance com ESCO", "Performance", "Empresas de serviços de energia (ESCO)",
          "A ESCO investe na eficiência ou na bomba de calor e é paga com parte da economia medida.",
          "Sem dívida no balanço da indústria; prazo típico de 3 a 8 anos.",
          "Exige medição da economia (M&V): o dMRV do app serve de base.",
          "https://www.abesco.com.br", (EFICIENCIA, BOMBA), exige_dmrv=True, custo_aa=0.14),
    Fonte("BADESC — agência de fomento de SC", "Crédito", "BADESC",
          "Crédito para empresas catarinenses, inclusive repasses de BNDES e Finep.",
          "Condições por linha; consultar linhas vigentes de sustentabilidade e inovação.",
          "Só empresas de SC.", "https://www.badesc.gov.br", EQUIPAMENTOS, so_sul=True, custo_aa=0.09),
    Fonte("Debêntures e títulos verdes", "Capital", "Mercado de capitais",
          "Captação de longo prazo para grandes programas de investimento com uso de recursos verdes.",
          "Exige estrutura de emissão, rating e relatório de uso dos recursos e de impacto.",
          "Viável para empresas grandes; o relatório de impacto pede os dados do dMRV.",
          "https://www.anbima.com.br", EQUIPAMENTOS, rob_min=500e6, ticket_min=50e6, exige_dmrv=True, custo_aa=0.11),
]


@dataclass
class Projeto:
    empresa: str
    capex_total: float
    capex_por_medida: dict               # medida -> CAPEX
    reducao_t_ano: float
    remocao_t_ano: float = 0.0
    rob_anual: float = 0.0               # receita operacional bruta
    em_sc: bool = True
    tem_inovacao: bool = False
    tem_parceria_ict: bool = False
    dmrv_ativo: bool = False
    fracao_pd: float = 0.10              # parte do projeto que é P&D (elegível a não reembolsável)
    vpl: float | None = None
    tir: float | None = None
    payback: int | None = None


def avaliar_fontes(p: Projeto) -> list[dict]:
    out = []
    for f in FONTES:
        nota, por_que, falta = 40.0, [], []
        alvo = sum(v for m, v in p.capex_por_medida.items() if m in f.medidas_alvo)
        if f.medidas_alvo:
            if alvo > 0:
                nota += 25 * min(1, alvo / max(p.capex_total, 1)) + 5
                por_que.append(f"financia medidas do seu plano (R$ {alvo:,.0f} de CAPEX)")
            else:
                nota -= 25
                falta.append("o plano não tem as medidas que esta fonte costuma financiar")
        if f.exige_inovacao:
            if p.tem_inovacao:
                nota += 15; por_que.append("há componente de inovação")
            else:
                nota -= 25; falta.append("declarar e estruturar um componente de P&D com risco tecnológico")
        if f.exige_ict:
            if p.tem_parceria_ict:
                nota += 10; por_que.append("há parceria com ICT/Unidade Embrapii")
            else:
                nota -= 15; falta.append("firmar parceria com uma Unidade Embrapii (ex.: SENAI SC)")
        if f.exige_remocao:
            if p.remocao_t_ano > 0:
                nota += 20; por_que.append(f"{p.remocao_t_ano:,.0f} tCO2/ano de remoção para vender")
            else:
                nota -= 35; falta.append("ter uma rota de remoção viável (aba 🪨)")
        if f.exige_dmrv:
            if p.dmrv_ativo:
                nota += 10; por_que.append("monitoramento dMRV ativo com cadeia íntegra")
            else:
                nota -= 10; falta.append("iniciar o dMRV (aba 📡) para comprovar resultados")
        if f.rob_min and p.rob_anual and p.rob_anual < f.rob_min:
            nota -= 30; falta.append(f"porte mínimo indicativo de R$ {f.rob_min:,.0f} de receita")
        if f.ticket_min and p.capex_total < f.ticket_min:
            nota -= 15; falta.append(f"projeto abaixo do porte usual indicativo (R$ {f.ticket_min:,.0f})")
        if f.so_sul and not p.em_sc:
            nota -= 40; falta.append("atende só a região Sul")
        elif f.so_sul:
            nota += 5; por_que.append("atua em SC")
        out.append({"Fonte": f.nome, "Tipo": f.tipo, "Aderência (0–100)": max(0.0, min(100.0, nota)),
                    "Por que combina": "; ".join(por_que) or "—", "O que falta": "; ".join(falta) or "—",
                    "O que financia": f.financia, "Condições conhecidas": f.condicoes, "Restrições": f.restricoes,
                    "Link oficial": f.link, "_custo": f.custo_aa})
    out.sort(key=lambda r: -r["Aderência (0–100)"])
    return out


def estrutura_capital(p: Projeto, taxa_capital_proprio: float, preco_remocao_brl: float = 0.0,
                      anos_prevenda: int = 3, fracao_prevenda: float = 0.5, usar_esco: bool = False) -> dict:
    """Divide o CAPEX entre fontes, das mais baratas às mais caras, respeitando restrições simples."""
    faixas = []
    restante = p.capex_total
    # 1) não reembolsável para a parte de P&D (Embrapii paga até 1/3 do projeto de P&D)
    if p.tem_inovacao and p.tem_parceria_ict and restante > 0:
        pd_valor = p.capex_total * p.fracao_pd
        nr = min(restante, pd_valor / 3 if p.rob_anual >= 90e6 or p.rob_anual == 0 else pd_valor / 2)
        faixas.append(("Embrapii (não reembolsável, P&D)", nr, 0.0)); restante -= nr
    # 2) pré-venda de remoções
    if p.remocao_t_ano > 0 and preco_remocao_brl > 0 and restante > 0:
        pv = min(restante, p.remocao_t_ano * preco_remocao_brl * anos_prevenda * fracao_prevenda)
        faixas.append(("Pré-venda de créditos de remoção", pv, 0.0)); restante -= pv
    # 3) ESCO para eficiência e bomba de calor (opcional)
    if usar_esco and restante > 0:
        esco = min(restante, sum(v for m, v in p.capex_por_medida.items() if m in (EFICIENCIA, BOMBA)))
        if esco > 0:
            faixas.append(("Contrato de performance (ESCO)", esco, 0.14)); restante -= esco
    # 4) Fundo Clima para equipamentos (até 80% do restante, o resto é capital próprio)
    if restante > 0:
        divida = restante * 0.8
        nome = "BNDES Fundo Clima (direto)" if p.capex_total >= 10e6 else "BNDES Fundo Clima via BRDE/BADESC"
        faixas.append((nome, divida, 0.078 if p.capex_total >= 10e6 else 0.085)); restante -= divida
    if restante > 0:
        faixas.append(("Capital próprio", restante, taxa_capital_proprio))
    total = sum(v for _, v, _ in faixas) or 1
    custo_medio = sum(v * c for _, v, c in faixas) / total
    return {"faixas": [{"Fonte": n, "Valor (R$)": v, "Participação": v / total, "Custo anual indicativo": c}
                       for n, v, c in faixas], "custo_medio_ponderado": custo_medio}


def teaser_html(p: Projeto, fontes: list[dict], capital: dict, dmrv_resumo: dict, contato: str) -> str:
    e = html.escape
    br = lambda v: f"{v:,.0f}".replace(",", ".")
    pct = lambda v: "—" if v is None else f"{v * 100:.1f}%".replace(".", ",")
    top = "".join(f"<li><b>{e(f['Fonte'])}</b> — {e(f['Por que combina'])}</li>" for f in fontes[:4])
    stack = "".join(f"<tr><td>{e(f['Fonte'])}</td><td class='n'>R$ {br(f['Valor (R$)'])}</td>"
                    f"<td class='n'>{f['Participação'] * 100:.0f}%</td></tr>" for f in capital["faixas"])
    dm = (f"{dmrv_resumo.get('periodos', 0)} meses monitorados · redução comprovada de "
          f"{br(dmrv_resumo.get('reducao_t', 0))} tCO2e · cadeia de evidências "
          f"{'íntegra' if dmrv_resumo.get('cadeia_ok') else 'não verificada'}") if dmrv_resumo.get("periodos") else \
        "dMRV pronto para iniciar com a implantação."
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>Teaser — {e(p.empresa)}</title>
<style>body{{font-family:Inter,Arial,sans-serif;max-width:880px;margin:32px auto;padding:0 24px;color:#1d2a24;line-height:1.45}}
h1{{font-size:26px;margin:0}} h2{{font-size:17px;color:#046A38;margin:24px 0 6px}} .sub{{color:#5b6b63}}
.kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:16px}} .k{{background:#f1f6f3;border-radius:8px;padding:10px}}
.k span{{display:block;font-size:12px;color:#5b6b63}} .k b{{font-size:19px}}
table{{border-collapse:collapse;width:100%;font-size:13px}} td{{border-bottom:1px solid #dfe7e2;padding:5px}} td.n{{text-align:right}}
.nota{{font-size:11px;color:#5b6b63;margin-top:24px}}</style></head><body>
<h1>{e(p.empresa)} — projeto de descarbonização</h1>
<p class="sub">Oportunidade de financiamento e investimento · {date.today().isoformat()}</p>
<div class="kpis"><div class="k"><span>CAPEX</span><b>R$ {br(p.capex_total)}</b></div>
<div class="k"><span>Redução</span><b>{br(p.reducao_t_ano)} tCO2e/ano</b></div>
<div class="k"><span>TIR do projeto</span><b>{pct(p.tir)}</b></div>
<div class="k"><span>Payback</span><b>{p.payback or '—'} anos</b></div></div>
<h2>Remoções disponíveis para venda</h2><p>{br(p.remocao_t_ano)} tCO2/ano de remoção de longo prazo
{'(pré-venda possível)' if p.remocao_t_ano > 0 else '(não previstas nesta fase)'}.</p>
<h2>Estrutura de capital proposta</h2><table>{stack}</table>
<p>Custo médio ponderado indicativo: {pct(capital['custo_medio_ponderado'])} a.a.</p>
<h2>Fontes com maior aderência</h2><ul>{top}</ul>
<h2>Comprovação de resultados (dMRV)</h2><p>{e(dm)}</p>
<h2>Contato</h2><p>{e(contato)}</p>
<p class="nota">Estimativas preliminares geradas pela plataforma SMA-SBCE (UDESC/PPGEEL). Não constituem oferta de
valores mobiliários nem promessa de retorno. Condições das fontes de financiamento devem ser confirmadas com cada instituição.</p>
</body></html>"""
