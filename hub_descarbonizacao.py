# -*- coding: utf-8 -*-
"""
Hub de descarbonização: liga resíduo, indústria, fabricante, pesquisa, governo e banco de fomento.

Para cada indústria o módulo:
  1. compara tecnologias que trocam gás natural por energia de resíduo;
  2. descarta as que não atendem a temperatura do processo ou o resíduo da região;
  3. calcula lucro adicional, retorno, VPL após imposto e CO2 evitado;
  4. monta quem paga o quê (recurso não reembolsável, crédito, capital próprio) e testa se a parcela cabe;
  5. indica fabricantes e soma tudo numa carteira para o Estado.

"Lucro" = ganho líquido da indústria frente a continuar com gás, após 34% de IRPJ/CSLL e depreciação, sem juros.
As indústrias de exemplo são PERFIS ILUSTRATIVOS, não empresas reais. CAPEX, OPEX, eficiência e disponibilidade
de resíduo são HIPÓTESES de pré-viabilidade, salvo fonte citada. Troque por cotações antes de decidir.
"""
from __future__ import annotations

import html
from dataclasses import dataclass

from decarb_module import fator_recuperacao_capital

IR = 0.34
PCI_GAS = 0.0368            # GJ/m³, igual a decarb_module
PCI_BIOMETANO = 0.0345
FE_GAS = 0.0561             # tCO2/GJ (IPCC 2006)

# resíduo: (R$/t posto na fábrica, GJ/t como recebido)
RESIDUOS = {
    "Resíduo de madeira": (250.0, 10.5),
    "Casca de arroz": (150.0, 13.0),
    "Palha de milho e soja": (200.0, 14.0),
    "Dejeto suíno": (0.0, 0.0),            # a conta usa a usina de biometano como um todo
}
SECOS = ("Resíduo de madeira", "Casca de arroz", "Palha de milho e soja")


@dataclass(frozen=True)
class Rota:
    nome: str
    residuos: tuple
    cobre_alta: float           # fração do calor acima de 400 °C que a rota atende
    trl: int
    meses: int
    pesquisa: str               # o que ainda pede P&D em SC
    fabricantes: tuple
    fonte: str


ROTAS = [
    Rota("Caldeira a biomassa", SECOS, 0.0, 9, 12, "Controle de cinza e de emissões por tipo de resíduo",
         ("Engecass", "Icavi", "Benecke"),
         "Investimento de R$ 2.700/kW instalado: hipótese (caldeira, silo, filtro e obra). Eficiência de 80%."),
    Rota("Gaseificador de biomassa", SECOS, 0.7, 8, 18, "Limpeza do gás e qualidade do produto queimado com ele",
         ("Sílex", "RNP Empreendimentos", "Catavolts", "Bioware"),
         "Investimento de R$ 3.500/kW e eficiência de 72%: hipóteses."),
    Rota("Pirólise com venda de calor e biocarvão", SECOS, 0.7, 8, 24, "Uso do biocarvão, certificação da remoção e operação contínua",
         ("Bioware", "Hardrada", "RNP Empreendimentos"),
         "Base: fábrica Atvos/NetZero (R$ 30 milhões, 6,5 mil t de biocarvão e 12 mil tCO2 por ano), mais 20% para levar o calor à indústria."),
    Rota("Biometano com CO2 alimentício", ("Dejeto suíno",), 1.0, 9, 24, "Logística do dejeto e mistura de resíduos",
         ("H2A Bioenergia", "3DI Biogás", "Janus & Pergher", "Geo Biogás"),
         "Base: usina de Campos Novos (R$ 65 milhões, 16 mil m³/dia e 12 t/dia de CO2)."),
]
ROTA = {r.nome: r for r in ROTAS}


@dataclass(frozen=True)
class Industria:
    nome: str
    regiao: str
    gas_m3_dia: float
    frac_alta: float            # fração do calor acima de 400 °C
    residuos: tuple             # resíduos disponíveis na região
    dias: int = 330


# Perfis ilustrativos por setor; consumo e temperatura são hipóteses editáveis
INDUSTRIAS = [
    Industria("Têxtil e tinturaria", "Vale do Itajaí", 10_000, 0.10, ("Resíduo de madeira", "Casca de arroz")),
    Industria("Alimentos e frigorífico", "Oeste", 8_000, 0.0, ("Resíduo de madeira", "Palha de milho e soja", "Dejeto suíno")),
    Industria("Cerâmica de revestimento", "Sul", 40_000, 0.80, ("Resíduo de madeira", "Casca de arroz")),
    Industria("Papel e embalagem", "Planalto Serrano", 15_000, 0.05, ("Resíduo de madeira",)),
    Industria("Fundição e metalmecânica", "Norte", 12_000, 0.85, ("Resíduo de madeira", "Casca de arroz")),
    Industria("Bebidas e laticínios", "Vale do Itajaí e Oeste", 5_000, 0.0, ("Resíduo de madeira", "Dejeto suíno")),
]


@dataclass
class CondicoesHub:
    preco_gas_m3: float = 3.02            # tarifa líquida SCGÁS, faixa de 10 mil m³/dia (set/2026)
    credito_usd: float = 100.0            # US$/tCO2 removida (contrato longo)
    cambio: float = 5.5
    biocarvao_brl: float = 300.0          # R$/t vendida
    co2_brl: float = 900.0                # R$/t de CO2 alimentício
    taxa: float = 0.12
    vida: int = 15
    folga_residuo: float = 1.0            # multiplica o preço do resíduo
    # estrutura financeira
    frac_pd: float = 0.05                 # P&D como fração do CAPEX
    subvencao_pd: float = 1 / 3           # parte do P&D não reembolsável
    frac_credito: float = 0.70            # parte do CAPEX financiada
    juros: float = 0.1014                 # BRDE/Fundo Clima, projetos verdes, a partir de (jun/2026)
    prazo: int = 12
    carencia: int = 2
    # plataforma
    taxa_sucesso: float = 0.015           # sobre o CAPEX contratado
    mensalidade: float = 6_000.0          # R$/mês por planta monitorada


def _melhor_residuo(ind: Industria, rota: Rota):
    opcoes = [r for r in ind.residuos if r in rota.residuos]
    if not opcoes:
        return None
    return min(opcoes, key=lambda r: RESIDUOS[r][0] / RESIDUOS[r][1] if RESIDUOS[r][1] else 0.0)


def avaliar(ind: Industria, rota: Rota, c: CondicoesHub) -> dict | None:
    """Conta anual de uma rota numa indústria. None quando não há resíduo compatível ou a temperatura impede."""
    residuo = _melhor_residuo(ind, rota)
    cobertura = (1 - ind.frac_alta) + ind.frac_alta * rota.cobre_alta
    if residuo is None or cobertura < 0.15 or ind.gas_m3_dia <= 0:
        return None
    m3 = ind.gas_m3_dia * ind.dias * cobertura
    gj = m3 * PCI_GAS
    economia = m3 * c.preco_gas_m3
    preco_r, gj_r = RESIDUOS[residuo]
    preco_r *= c.folga_residuo
    venda = remocao = 0.0
    if rota.nome in ("Caldeira a biomassa", "Gaseificador de biomassa"):
        caldeira = rota.nome.startswith("Caldeira")
        util = gj * 0.85                                                     # calor útil que o gás entregava
        kw = util / (ind.dias * 24 * 0.0036)
        capex = kw * (2700 if caldeira else 3500)
        res_t = util / (0.80 if caldeira else 0.72) / gj_r
        opex = res_t * preco_r + capex * 0.05 + 400_000
    elif rota.nome.startswith("Pirólise"):
        res_t = gj / (0.60 * 0.80) / gj_r                                    # 60% vira combustível; 80% dele chega ao processo
        bc = res_t * gj_r / 15 * 0.30                                        # 0,30 t por t de matéria seca (15 GJ/t)
        remocao = bc * 12_000 / 6_500
        venda = (bc * c.biocarvao_brl + remocao * c.credito_usd * c.cambio) * 0.88
        capex = 36e6 * (bc / 6_500) ** 0.7
        opex = res_t * preco_r + bc * 600 + capex * 0.04
    else:
        escala = gj / PCI_BIOMETANO / (16_000 * 330)
        capex = 65e6 * escala ** 0.7
        venda = 12 * 330 * escala * c.co2_brl * 0.88
        opex = capex * 0.10 + 12 * 330 * escala * 150
        res_t = 350 * 330 * escala                                           # cerca de 350 t/dia de dejeto em Campos Novos
    ebitda = economia + venda - opex
    lair = ebitda - capex / c.vida
    lucro = lair * (1 - IR) if lair > 0 else lair
    caixa = lucro + capex / c.vida
    vpl = caixa / fator_recuperacao_capital(c.taxa, c.vida) - capex
    folga = vpl / capex
    return {"Indústria": ind.nome, "Região": ind.regiao, "Tecnologia": rota.nome, "Resíduo": residuo, "Resíduo (t/ano)": res_t,
            "Gás substituído": cobertura, "Investimento (R$)": capex, "Gás que deixa de comprar (R$/ano)": economia,
            "Vendas extras (R$/ano)": venda, "EBITDA (R$/ano)": ebitda, "Lucro adicional (R$/ano)": lucro, "Retorno (anos)": capex / caixa if caixa > 0 else None,
            "VPL após imposto (R$)": vpl, "CO2 fóssil evitado (t/ano)": gj * FE_GAS, "CO2 removido (t/ano)": remocao,
            "TRL": rota.trl, "Meses": rota.meses, "Fabricantes": ", ".join(rota.fabricantes),
            "Situação": "Viável" if folga >= 0 else "No limite" if folga > -0.25 and lucro > 0 else "Não fecha"}


def comparar(industrias, c: CondicoesHub, rotas=None) -> list[dict]:
    linhas = [avaliar(i, r, c) for i in industrias for r in (rotas or ROTAS)]
    return [l for l in linhas if l]


def melhores(linhas: list[dict], criterio: str = "VPL após imposto (R$)") -> list[dict]:
    """A melhor tecnologia de cada indústria; fica de fora a indústria em que nenhuma fecha."""
    out = {}
    for l in linhas:
        if l["Situação"] != "Não fecha" and (l["Indústria"] not in out or l[criterio] > out[l["Indústria"]][criterio]):
            out[l["Indústria"]] = l
    return list(out.values())


def financiar(l: dict, c: CondicoesHub) -> dict:
    """Quem paga o quê e se a parcela cabe no ganho do projeto (SAC, juros anuais)."""
    capex = l["Investimento (R$)"]
    pd = capex * c.frac_pd
    subv = pd * c.subvencao_pd
    credito = capex * c.frac_credito
    proprio = capex + pd - subv - credito
    amort = credito / max(c.prazo - c.carencia, 1)
    saldo, juros_total, fluxo, dscr = credito, 0.0, [-proprio], []
    for ano in range(1, c.vida + 1):
        j = saldo * c.juros
        a = amort if c.carencia < ano <= c.prazo else 0.0
        lair = l["EBITDA (R$/ano)"] - capex / c.vida - j
        caixa_op = l["EBITDA (R$/ano)"] - max(lair, 0.0) * IR
        if a:
            dscr.append(caixa_op / (j + a))
        fluxo.append(caixa_op - j - a)
        saldo -= a
        juros_total += j
    return {"Indústria": l["Indústria"], "Tecnologia": l["Tecnologia"], "Investimento + P&D (R$)": capex + pd,
            "Não reembolsável (R$)": subv, "Crédito BRDE/BADESC (R$)": credito, "Capital da indústria (R$)": proprio,
            "Juros ao banco (R$, total)": juros_total, "Cobertura da parcela (mínimo)": min(dscr) if dscr else None,
            "TIR da indústria": _tir(fluxo), "_fluxo": fluxo}


def _tir(fluxo) -> float | None:
    f = lambda r: sum(v / (1 + r) ** t for t, v in enumerate(fluxo))
    a, b = -0.9, 10.0
    if f(a) * f(b) > 0:
        return None
    for _ in range(100):
        m = (a + b) / 2
        a, b = (m, b) if f(m) > 0 else (a, m)
    return (a + b) / 2


def carteira(melhores_l: list[dict], c: CondicoesHub, plantas: dict | None = None) -> dict:
    """Programa estadual: soma as melhores tecnologias, com o número de plantas por perfil."""
    n = lambda l: (plantas or {}).get(l["Indústria"], 1)
    fin = {l["Indústria"]: financiar(l, c) for l in melhores_l}
    s = lambda k: sum(l[k] * n(l) for l in melhores_l)
    sf = lambda k: sum(fin[l["Indústria"]][k] * n(l) for l in melhores_l)
    capex, subv, fossil = s("Investimento (R$)"), sf("Não reembolsável (R$)"), s("CO2 fóssil evitado (t/ano)")
    qtd = sum(n(l) for l in melhores_l)
    return {"plantas": qtd, "investimento": capex + capex * c.frac_pd, "nao_reembolsavel": subv, "credito": sf("Crédito BRDE/BADESC (R$)"),
            "proprio": sf("Capital da indústria (R$)"), "pd": capex * c.frac_pd, "juros": sf("Juros ao banco (R$, total)"),
            "lucro": s("Lucro adicional (R$/ano)"), "co2_fossil": fossil, "co2_removido": s("CO2 removido (t/ano)"),
            "residuo": s("Resíduo (t/ano)"), "privado_por_publico": (capex * (1 + c.frac_pd) - subv) / subv if subv else None,
            "publico_por_t": subv / (fossil * c.vida) if fossil else None,
            "plataforma_sucesso": capex * c.taxa_sucesso, "plataforma_mensal": qtd * c.mensalidade * 12}


# Rede de parceiros. Levantamento público de dez/2026: ninguém aqui foi contatado nem confirmou participação.
PARCEIROS = [
    {"Papel": "Fabricante", "Nome": "Engecass", "Local": "Rio do Sul (SC)", "O que traz": "Caldeiras a cavaco e outras biomassas", "Link": "https://engecasscaldeiras.com.br/"},
    {"Papel": "Fabricante", "Nome": "Icavi", "Local": "Pouso Redondo (SC)", "O que traz": "Caldeiras, aquecedores e movimentação de biomassa", "Link": "http://www.icavi.ind.br/"},
    {"Papel": "Fabricante", "Nome": "Benecke", "Local": "Timbó (SC)", "O que traz": "Caldeiras para a indústria madeireira e o agronegócio", "Link": "https://www.facebook.com/BeneckeCaldeiras/"},
    {"Papel": "Fabricante", "Nome": "Janus & Pergher", "Local": "Brasil, com sistema instalado em SC", "O que traz": "Purificadores de biogás de fabricação nacional", "Link": "https://www.januspergher.com.br/index.php/purificador-de-biogas/"},
    {"Papel": "Fabricante", "Nome": "3DI Biogás", "Local": "Foz do Iguaçu (PR)", "O que traz": "Equipamentos de purificação e biometano", "Link": "https://clickpetroleoegas.com.br/3di-biogas-investe-r-3-milhoes-em-fabrica-de-1-800-m%C2%B2-no-parana-para-produzir-equipamentos-de-biometano-e-podera-criar-50-empregos-para-atender-a-america-latina-nmb91/"},
    {"Papel": "Fabricante", "Nome": "Bioware", "Local": "Brasil", "O que traz": "Unidades de pirólise e gaseificação", "Link": "https://www.bioware.com.br/"},
    {"Papel": "Fabricante", "Nome": "Sílex", "Local": "Brasil", "O que traz": "Gaseificadores modulares de 50 a 2.000 kg/h", "Link": "https://www.silex.com.br/servicos/rta-recuperacao-termica-avancada-silex/gaseificacao-com-tecnologia-de-reversao-molecular/"},
    {"Papel": "Fabricante", "Nome": "RNP Empreendimentos", "Local": "Brasil", "O que traz": "Caldeiras, gaseificadores e reator contínuo de pirólise", "Link": "https://rnpemprendimentos.com.br/"},
    {"Papel": "Fabricante", "Nome": "Catavolts", "Local": "Brasil", "O que traz": "Gaseificador de leito fluidizado circulante", "Link": "https://catavolts.com.br/tecnologia-lfc/pirolise/"},
    {"Papel": "Fabricante", "Nome": "Hardrada", "Local": "Brasil", "O que traz": "Pirólise lenta, em plataforma piloto", "Link": "https://www.hardrada.net/"},
    {"Papel": "Operador", "Nome": "H2A Bioenergia", "Local": "Campos Novos (SC)", "O que traz": "Usina de biometano de dejetos suínos em operação", "Link": "https://upiara.com.br/noticias/santa-catarina-formaliza-entrada-do-biometano-na-rede-de-gas-canalizado/"},
    {"Papel": "Operador", "Nome": "SCGÁS", "Local": "Santa Catarina", "O que traz": "Rede de gás e chamadas públicas de biometano", "Link": "https://www.scgas.com.br/scgas/site/noticias/scgas-lanca-chamada-publica-para-suprimento-de-gas-natural-e-biometano-em-chapeco"},
    {"Papel": "Governo e indústria", "Nome": "Fapesc", "Local": "Santa Catarina", "O que traz": "Subvenção para inovação; transição energética é linha do edital de 2026", "Link": "https://fapesc.sc.gov.br/wp-content/uploads/2026/01/Edital-01-2026-Impulsiona-II-Edicao.pdf"},
    {"Papel": "Governo e indústria", "Nome": "FIESC — Hub de Descarbonização", "Local": "Santa Catarina", "O que traz": "Articulação entre indústria, pesquisa, bancos e governo", "Link": "https://fiesc.com.br/imprensa/vem-ai-energia-suina"},
    {"Papel": "Pesquisa", "Nome": "UniSENAI e Unidades Embrapii do SENAI", "Local": "Santa Catarina", "O que traz": "Ensaio, piloto e parte do P&D não reembolsável", "Link": "https://embrapii.org.br"},
    {"Papel": "Pesquisa", "Nome": "CIBiogás", "Local": "Foz do Iguaçu (PR)", "O que traz": "Projetos e ensaios de biogás; cooperação com a SCGÁS", "Link": "https://www.abegas.org.br/arquivos/77614"},
    {"Papel": "Banco", "Nome": "BRDE", "Local": "PR, SC e RS", "O que traz": "Fundo Clima: a partir de 10,14% a.a. para projetos verdes, até 16 anos", "Link": "https://brde.com.br/noticia/brde-reforca-oferta-de-credito-climatico-com-atendimento-ao-fundo-clima/"},
    {"Papel": "Banco", "Nome": "BADESC", "Local": "Santa Catarina", "O que traz": "Crédito para empresas catarinenses", "Link": "https://www.badesc.gov.br"},
]


def ficha_html(l: dict, fin: dict, c: CondicoesHub) -> str:
    """Uma página para levar ao banco, à agência de fomento e ao fabricante."""
    mi = lambda v: f"R$ {v / 1e6:,.1f} mi".replace(",", "X").replace(".", ",").replace("X", ".")
    num = lambda v: f"{v:,.0f}".replace(",", ".")
    dscr, tir = fin["Cobertura da parcela (mínimo)"], fin["TIR da indústria"]
    linhas = [("Tecnologia", l["Tecnologia"]), ("Resíduo", f"{l['Resíduo']}, {num(l['Resíduo (t/ano)'])} t/ano"),
              ("Investimento e P&D", mi(fin["Investimento + P&D (R$)"])), ("Lucro adicional por ano", mi(l["Lucro adicional (R$/ano)"])),
              ("Retorno", f"{l['Retorno (anos)']:.1f} anos".replace(".", ",") if l["Retorno (anos)"] else "não há"),
              ("CO2 fóssil evitado", f"{num(l['CO2 fóssil evitado (t/ano)'])} t/ano"), ("Crédito solicitado", mi(fin["Crédito BRDE/BADESC (R$)"])),
              ("Recurso não reembolsável (P&D)", mi(fin["Não reembolsável (R$)"])), ("Capital da indústria", mi(fin["Capital da indústria (R$)"])),
              ("Cobertura mínima da parcela", f"{dscr:.1f} vezes".replace(".", ",") if dscr else "—"),
              ("TIR do capital da indústria", f"{tir:.0%}" if tir is not None else "—"), ("Fabricantes a consultar", l["Fabricantes"])]
    corpo = "".join(f"<tr><th>{html.escape(a)}</th><td>{html.escape(str(b))}</td></tr>" for a, b in linhas)
    return ("<!DOCTYPE html><html lang='pt-BR'><meta charset='utf-8'><title>Ficha do projeto</title><style>body{font:16px Arial,sans-serif;max-width:760px;"
            "margin:40px auto;color:#222}th{text-align:left;padding:8px 24px 8px 0;font-weight:600}td{padding:8px 0}tr{border-bottom:1px solid #ddd}"
            "table{border-collapse:collapse;width:100%}</style>"
            f"<h1>{html.escape(l['Indústria'])} — {html.escape(l['Região'])}</h1><table>{corpo}</table>"
            f"<p>Pré-viabilidade com perfil ilustrativo. Gás a R$ {c.preco_gas_m3:.2f}/m³, juros de {c.juros:.2%} a.a., prazo de {c.prazo} anos com {c.carencia} de carência. "
            "Investimento, eficiência e oferta de resíduo são hipóteses, a confirmar com cotação e contrato. Nenhum fabricante, banco ou órgão citado confirmou participação.</p></html>")

