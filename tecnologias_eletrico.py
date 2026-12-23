# -*- coding: utf-8 -*-
"""
Tecnologias de baixo carbono para o setor elétrico, ordenadas pelo tempo até
operar comercialmente (TRL 9) em Santa Catarina. Só entram tecnologias com conta completa e que dão lucro
no TRL 9 no caso de referência (12% de cinza, biocarvão a R$ 1.200/t).

  • TECNOLOGIAS: equipamentos e energia, com conta por projeto-tipo (investimento, resultado anual, carbono evitado);
  • fila_trl(): junta essas rotas com os produtos de biochar_products e ordena pelo prazo;
  • PAISES: o que já existe em outros países e o que falta em SC.

A rede brasileira emite pouco (0,0385 tCO2/MWh). Por isso, economizar eletricidade aqui rende dinheiro e
pouco carbono; o carbono cai de verdade ao substituir gás. O módulo mostra as duas coisas e
compara com uma rede mais suja.

Prazos, TRL local, investimento e economia são HIPÓTESES, salvo quando a fonte é citada. Antes do IR.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from biochar_products import PRODUTOS, SO_CARBONO
from decarb_module import FATOR_EMISSAO_REDE, fator_recuperacao_capital

FE_GAS = 0.0561            # tCO2/GJ, gás natural (IPCC 2006)
FATOR_REDE_COMPARACAO = 0.405   # tCO2/MWh, Itália, em estudo europeu sobre ORC


@dataclass(frozen=True)
class Tecnologia:
    nome: str
    projeto: str               # projeto-tipo a que os números se referem
    trl_mundo: int
    trl_sc: int                # hipótese
    meses: int                 # até operar em SC (hipótese)
    gargalo: str
    parceiros: str
    capex: float = 0.0         # R$
    mwh_poupados: float = 0.0  # MWh/ano poupados ou gerados
    gj_gas: float = 0.0        # GJ/ano de gás natural substituídos
    opex_capex: float = 0.02
    vida: int = 20
    fonte: str = ""


TECNOLOGIAS = [
    Tecnologia("Biometano de dejetos suínos", "Usina de 16 mil m³/dia", 9, 9, 18,
               "Contrato de compra do gás e volume de dejetos", "Cooperativas, SCGÁS, térmicas e geradores",
               capex=65e6, gj_gas=16_000 * 330 * 0.0345, opex_capex=0.10,
               fonte="Capacidade e investimento da usina H2A/Copercampos, Campos Novos (2026). 330 dias/ano e OPEX são hipóteses."),
    Tecnologia("Calor residual em eletricidade (ORC)", "1 MW em cerâmica, fundição ou cimento", 9, 8, 24,
               "Fonte de calor contínua acima de 250 °C", "Cerâmicas, fundições, cimenteiras",
               capex=2750 * 1000 * 5.5, mwh_poupados=7000, opex_capex=0.03,
               fonte="US$ 2.000–3.500/kW (Sustainability Awakening, 2026). 7.000 h/ano é hipótese."),
]


@dataclass
class CondicoesTec:
    preco_energia: float = 450.0        # R$/MWh evitado ou vendido
    preco_gas_gj: float = 85.0          # R$/GJ de gás substituído
    taxa: float = 0.12
    fator_rede: float = FATOR_EMISSAO_REDE


def carbono_t(t: Tecnologia, fator_rede: float) -> float:
    return t.gj_gas * FE_GAS + t.mwh_poupados * fator_rede


def avaliar_tecnologia(t: Tecnologia, c: CondicoesTec, fator_comparacao: float = FATOR_REDE_COMPARACAO) -> dict:
    base = {"Tecnologia": t.nome, "Projeto-tipo": t.projeto, "TRL no mundo": t.trl_mundo, "Meses até operar em SC": t.meses,
            "Fonte": t.fonte}
    anual = t.gj_gas * c.preco_gas_gj + t.mwh_poupados * c.preco_energia - t.capex * t.opex_capex
    crf = fator_recuperacao_capital(c.taxa, t.vida)
    br = carbono_t(t, c.fator_rede)
    return {**base, "Investimento (R$)": t.capex, "Resultado anual (R$)": anual,
            "Payback (anos)": t.capex / anual if anual > 0 else None, "VPL (R$)": anual / crf - t.capex,
            "Carbono evitado no Brasil (tCO2e/ano)": br,
            "Carbono evitado na rede comparada (tCO2e/ano)": carbono_t(t, fator_comparacao),
            "Custo do carbono (R$/tCO2e)": (t.capex * crf - anual) / br if br > 0 else None}


def com_valores(t: Tecnologia, **kw) -> Tecnologia:
    return replace(t, **kw)


def onda(meses: int) -> str:
    return "1ª onda: até 18 meses" if meses <= 18 else "2ª onda: 19 a 24 meses" if meses <= 24 else "3ª onda: 3 anos ou mais"


# TRL no mundo dos materiais de carbono, quando já há produto comercial fora do Brasil (ver PAISES)
_TRL_MUNDO = {"Carvão ativado para supercapacitores": 9, "Carbono duro para baterias de sódio": 9,
              "Concreto com biocarvão para obras de energia": 8}


def fila_trl() -> list[dict]:
    """Todas as tecnologias numa fila só. Materiais de carbono: P&D + 1 ano de implantação, como em biochar_products."""
    out = [{"Tecnologia": t.nome, "TRL no mundo": t.trl_mundo, "TRL em SC (hipótese)": t.trl_sc,
            "Meses até operar em SC": t.meses, "Gargalo": t.gargalo, "Quem contatar": t.parceiros} for t in TECNOLOGIAS]
    for p in PRODUTOS:
        if p.nome != SO_CARBONO:
            out.append({"Tecnologia": p.nome, "TRL no mundo": _TRL_MUNDO.get(p.nome, p.trl),
                        "TRL em SC (hipótese)": p.trl, "Meses até operar em SC": (p.anos_pd + 1) * 12,
                        "Gargalo": p.alerta, "Quem contatar": p.clientes})
    for o in out:
        o["Onda"] = onda(o["Meses até operar em SC"])
    return sorted(out, key=lambda o: (o["Meses até operar em SC"], -o["TRL em SC (hipótese)"], -o["TRL no mundo"]))


# Situação em outros países (levantamento de dez/2026). "Comercial" = vendido ou em operação; não prova que dá lucro.
PAISES = [
    {"País": "Brasil (SC)", "Produto": "Biometano de dejetos suínos", "Estágio": "Comercial",
     "O que existe": "Usina de Campos Novos produz até 16 mil m³ de biometano por dia, com R$ 65 milhões investidos",
     "O que falta em SC": "Replicar: contratos de gás e reunião de granjas",
     "Link": "https://economiasc.com/2026/03/25/sc-tera-primeira-usina-de-biometano-da-america-latina-a-partir-de-dejetos-suinos/"},
    {"País": "Itália", "Produto": "Calor residual em eletricidade (ORC)", "Estágio": "Comercial",
     "O que existe": "A Turboden tem cerca de 400 usinas ORC, 35 delas com calor residual",
     "O que falta em SC": "Mapear fornos com calor contínuo",
     "Link": "https://www.turboden.com/upload/icr-2021-46647-reprint-turbodenhr-2491.pdf"},
    {"País": "Japão", "Produto": "Carvão ativado para supercapacitores", "Estágio": "Comercial",
     "O que existe": "A Kuraray fabrica o grau YP, de casca de coco, e quer triplicar a receita até 2031 com centros de dados de IA",
     "O que falta em SC": "Matéria-prima com pouca cinza e um cliente que qualifique o material",
     "Link": "https://eetimes.itmedia.co.jp/ee/spv/2609/17/news086_2.html"},
    {"País": "China", "Produto": "Carbono duro para baterias de sódio", "Estágio": "Comercial",
     "O que existe": "O Grupo Shengquan tem linha de 10 mil t/ano a partir de palha, com custo perto de 40 mil yuans por tonelada",
     "O que falta em SC": "Escala: o preço chinês já está perto ou abaixo desse custo",
     "Link": "https://doi.org/10.3389/fchem.2026.1978945"},
    {"País": "Reino Unido", "Produto": "Concreto com biocarvão para obras de energia", "Estágio": "Primeiras obras",
     "O que existe": "A Heidelberg Materials forneceu concreto com agregado de biocarvão para uma obra no rio Tâmisa em 2026",
     "O que falta em SC": "Ensaio do traço local e aceitação pela norma",
     "Link": "https://buildindigital.com/carbon-negative-in-situ-concrete-debuts-at-thames-weir/"},
    {"País": "Dinamarca", "Produto": "Concreto com biocarvão para obras de energia", "Estágio": "Pesquisa",
     "O que existe": "Projeto público desenvolve concreto com biocarvão para fundações de turbinas eólicas",
     "O que falta em SC": "Parceiro de parque eólico ou fabricante de torres",
     "Link": "https://eudp.dk/en/projects/udvikling-klimaforbedret-hojstyrkebeton-til-vindmollefundamenter-baseret-pa-biokul-fra"},
    {"País": "Finlândia", "Produto": "Carbono duro para baterias de sódio", "Estágio": "Piloto",
     "O que existe": "A Stora Enso opera piloto do Lignode, feito de lignina, e planeja linha de demonstração na China",
     "O que falta em SC": "Lignina ou biomassa de composição constante",
     "Link": "https://www.dailynorthern.com/38258/stora-enso-prepares-to-commercialise-wood-based-battery-material/"},
]
