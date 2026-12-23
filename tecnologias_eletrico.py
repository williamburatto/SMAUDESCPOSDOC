# -*- coding: utf-8 -*-
"""
Tecnologias de baixo carbono para o setor elétrico, com e sem pirólise, ordenadas pelo tempo até
operar comercialmente (TRL 9) em Santa Catarina.

  • TECNOLOGIAS: rotas sem pirólise, com conta por projeto-tipo (investimento, resultado anual, carbono evitado);
  • fila_trl(): junta essas rotas com os produtos de biochar_products e ordena pelo prazo;
  • PAISES: o que já existe em outros países e o que falta em SC.

A rede brasileira emite pouco (0,0385 tCO2/MWh). Por isso, economizar eletricidade aqui rende dinheiro e
pouco carbono; o carbono cai de verdade ao substituir gás ou evitar SF6. O módulo mostra as duas coisas e
compara com uma rede mais suja.

Prazos, TRL local, investimento e economia são HIPÓTESES, salvo quando a fonte é citada. Antes do IR.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from biochar_products import PRODUTOS, SO_CARBONO
from decarb_module import FATOR_EMISSAO_REDE, fator_recuperacao_capital

FE_GAS = 0.0561            # tCO2/GJ, gás natural (IPCC 2006)
GWP_SF6 = 23_500.0         # kg CO2e/kg de SF6 (AR5)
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
    capex: float = 0.0         # R$ (ou custo adicional frente à opção comum)
    mwh_poupados: float = 0.0  # MWh/ano poupados ou gerados
    mwh_consumidos: float = 0.0
    gj_gas: float = 0.0        # GJ/ano de gás natural substituídos
    t_direto: float = 0.0      # tCO2e/ano evitadas sem relação com energia
    receita_extra: float = 0.0 # R$/ano
    opex_capex: float = 0.02
    vida: int = 20
    tem_conta: bool = True
    fonte: str = ""


# SF6: 100 cubículos × 2,5 kg; vazamento de 0,5% ao ano + perda de 5% no descarte após 30 anos (hipóteses)
_SF6_T = 100 * 2.5 * (0.005 + 0.05 / 30) * GWP_SF6 / 1000

TECNOLOGIAS = [
    Tecnologia("Biometano de dejetos suínos", "Usina de 16 mil m³/dia", 9, 9, 18,
               "Contrato de compra do gás e volume de dejetos", "Cooperativas, SCGÁS, térmicas e geradores",
               capex=65e6, gj_gas=16_000 * 330 * 0.0345, opex_capex=0.10,
               fonte="Capacidade e investimento da usina H2A/Copercampos, Campos Novos (2026). 330 dias/ano e OPEX são hipóteses."),
    Tecnologia("Óleo vegetal isolante em transformadores", "100 transformadores, 100 mil L", 9, 9, 6,
               "Especificação de compra da distribuidora", "Distribuidoras, fabricantes de transformadores, indústrias de soja",
               capex=1.2e6, t_direto=100 * (1.10 - 0.02) / 25, opex_capex=0.0, vida=25,
               fonte="20 kg contra cerca de 1.100 kg CO2e por 1.000 L: dado de fornecedor (Cargill, com base no BEES/NIST). "
                     "Custo adicional de R$ 12/L é hipótese."),
    Tecnologia("Cubículos de média tensão sem SF6", "100 cubículos", 9, 8, 12,
               "Homologação na distribuidora e preço", "Distribuidoras, fabricantes de painéis",
               capex=2.4e6, t_direto=_SF6_T, opex_capex=0.0, vida=30,
               fonte="GWP de 23.500. Massa de 2,5 kg, vazamento de 0,5% ao ano e custo adicional de R$ 24 mil são hipóteses."),
    Tecnologia("Transformador com núcleo amorfo", "100 transformadores", 9, 8, 12,
               "Oferta nacional de núcleo e critério de compra por custo total", "Distribuidoras, fabricantes de transformadores",
               capex=1.8e6, mwh_poupados=100 * 0.715 * 8.76, opex_capex=0.0, vida=25,
               fonte="Perda total 715 W menor a 50% de carga (FluxCo, 2026). Custo adicional de R$ 18 mil por unidade é hipótese."),
    Tecnologia("Calor residual em eletricidade (ORC)", "1 MW em cerâmica, fundição ou cimento", 9, 8, 24,
               "Fonte de calor contínua acima de 250 °C", "Cerâmicas, fundições, cimenteiras",
               capex=2750 * 1000 * 5.5, mwh_poupados=7000, opex_capex=0.03,
               fonte="US$ 2.000–3.500/kW (Sustainability Awakening, 2026). 7.000 h/ano é hipótese."),
    Tecnologia("Bateria térmica de areia", "1 MW térmico, 100 MWh", 8, 5, 24,
               "Energia barata em horas de sobra e primeiro projeto no Brasil", "Indústrias com vapor, comercializadoras",
               capex=12e6, gj_gas=6000 * 3.6 / 0.85, mwh_consumidos=6000 / 0.90,
               fonte="Porte e eficiência de cerca de 90%: Polar Night Energy, Finlândia. Investimento e 6.000 h/ano são hipóteses."),
    Tecnologia("Torre eólica de madeira", "Torre de 105 m", 8, 4, 60,
               "Certificação e fábrica de madeira engenheirada", "Indústria madeireira, fabricantes de turbinas", tem_conta=False,
               fonte="Modvion, Suécia: torre comercial de 2 MW em operação; fábrica em série em construção."),
]


@dataclass
class CondicoesTec:
    preco_energia: float = 450.0        # R$/MWh evitado ou vendido
    preco_energia_sobra: float = 250.0  # R$/MWh nas horas de sobra (carga da bateria térmica)
    preco_gas_gj: float = 85.0          # R$/GJ de gás substituído
    taxa: float = 0.12
    fator_rede: float = FATOR_EMISSAO_REDE


def carbono_t(t: Tecnologia, fator_rede: float) -> float:
    return t.gj_gas * FE_GAS + t.t_direto + (t.mwh_poupados - t.mwh_consumidos) * fator_rede


def avaliar_tecnologia(t: Tecnologia, c: CondicoesTec, fator_comparacao: float = FATOR_REDE_COMPARACAO) -> dict:
    base = {"Tecnologia": t.nome, "Projeto-tipo": t.projeto, "TRL no mundo": t.trl_mundo, "Meses até operar em SC": t.meses,
            "Fonte": t.fonte}
    if not t.tem_conta:
        return {**base, "Investimento (R$)": None, "Resultado anual (R$)": None, "Payback (anos)": None, "VPL (R$)": None,
                "Carbono evitado no Brasil (tCO2e/ano)": None, "Carbono evitado na rede comparada (tCO2e/ano)": None,
                "Custo do carbono (R$/tCO2e)": None}
    anual = (t.gj_gas * c.preco_gas_gj + t.mwh_poupados * c.preco_energia + t.receita_extra
             - t.mwh_consumidos * c.preco_energia_sobra - t.capex * t.opex_capex)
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


# TRL no mundo das rotas de pirólise, quando já há produto comercial fora do Brasil (ver PAISES)
_TRL_MUNDO = {"Carvão ativado para supercapacitores": 9, "Carbono duro para baterias de sódio": 9,
              "Biocarbono para aciaria e térmicas": 9, "Concreto com biocarvão para obras de energia": 8,
              "Carvão ativado para gases e água": 9, "Biografite para baterias de lítio": 6}


def fila_trl() -> list[dict]:
    """Todas as rotas numa fila só. Pirólise: P&D + 1 ano de implantação, como em biochar_products."""
    out = [{"Tecnologia": t.nome, "Família": "Sem pirólise", "TRL no mundo": t.trl_mundo, "TRL em SC (hipótese)": t.trl_sc,
            "Meses até operar em SC": t.meses, "Gargalo": t.gargalo, "Quem contatar": t.parceiros} for t in TECNOLOGIAS]
    for p in PRODUTOS:
        if p.nome != SO_CARBONO:
            out.append({"Tecnologia": p.nome, "Família": "Pirólise", "TRL no mundo": _TRL_MUNDO.get(p.nome, p.trl),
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
    {"País": "União Europeia", "Produto": "Cubículos de média tensão sem SF6", "Estágio": "Obrigatório",
     "O que existe": "Desde janeiro de 2026, equipamento novo de até 24 kV não pode usar SF6 nem outro gás fluorado",
     "O que falta em SC": "Exigência na compra: não encontrei norma brasileira equivalente",
     "Link": "https://new.abb.com/medium-voltage/switchgear/sf6free"},
    {"País": "Estados Unidos", "Produto": "Óleo vegetal isolante em transformadores", "Estágio": "Comercial",
     "O que existe": "Óleo de soja em uso há mais de 20 anos; o fabricante cita cerca de 3 milhões de transformadores no mundo",
     "O que falta em SC": "Especificação de compra e produção com soja local",
     "Link": "https://www.cargill.com/doc/1432242852210/a-tale-of-two-esters-why-the-natural-one-is-better.pdf"},
    {"País": "Itália", "Produto": "Calor residual em eletricidade (ORC)", "Estágio": "Comercial",
     "O que existe": "A Turboden tem cerca de 400 usinas ORC, 35 delas com calor residual",
     "O que falta em SC": "Mapear fornos com calor contínuo",
     "Link": "https://www.turboden.com/upload/icr-2021-46647-reprint-turbodenhr-2491.pdf"},
    {"País": "Finlândia", "Produto": "Bateria térmica de areia", "Estágio": "Comercial (primeiras unidades)",
     "O que existe": "Unidade de 1 MW e 100 MWh cortou 70% das emissões da rede de calor de Pornainen no primeiro ano",
     "O que falta em SC": "Primeiro projeto em indústria com vapor",
     "Link": "https://polarnightenergy.com/news/worlds-largest-sand-battery-achieves-its-targets-emissions-reduced-by-70/"},
    {"País": "Suécia", "Produto": "Torre eólica de madeira", "Estágio": "Primeira unidade comercial",
     "O que existe": "Torre de 105 m sustenta turbina de 2 MW; a Modvion recebe até € 39,1 milhões da UE para fábrica em série",
     "O que falta em SC": "Certificação e licença; SC já tem indústria madeireira",
     "Link": "https://woodcentral.com.au/wooden-wind-turbine-tower-vattenfall/"},
    {"País": "Japão", "Produto": "Carvão ativado para supercapacitores", "Estágio": "Comercial",
     "O que existe": "A Kuraray fabrica o grau YP, de casca de coco, e quer triplicar a receita até 2031 com centros de dados de IA",
     "O que falta em SC": "Matéria-prima com pouca cinza e um cliente que qualifique o material",
     "Link": "https://eetimes.itmedia.co.jp/ee/spv/2609/17/news086_2.html"},
    {"País": "Japão", "Produto": "Biocarbono para aciaria e térmicas", "Estágio": "Comercial",
     "O que existe": "Pellets torrados são queimados com carvão mineral desde 2019; a fábrica de Ube faz 60 mil t/ano",
     "O que falta em SC": "Remuneração pela energia de biomassa ou custo de carbono para a térmica",
     "Link": "https://www.argusmedia.com/en/news-and-insights/latest-market-news/2440291-biomass-demand-from-new-sectors-welcome-industry"},
    {"País": "China", "Produto": "Carbono duro para baterias de sódio", "Estágio": "Comercial",
     "O que existe": "O Grupo Shengquan tem linha de 10 mil t/ano a partir de palha, com custo perto de 40 mil yuans por tonelada",
     "O que falta em SC": "Escala: o preço chinês já está perto ou abaixo desse custo",
     "Link": "https://doi.org/10.3389/fchem.2026.1978945"},
    {"País": "Áustria, Alemanha e Itália", "Produto": "Eletricidade e calor com biocarvão como coproduto", "Estágio": "Comercial",
     "O que existe": "Os países-membros da IEA somam cerca de 1.700 gaseificadores em operação, a maioria nesses três; parte vende biocarvão",
     "O que falta em SC": "Comprador para o calor, que sustenta a conta europeia",
     "Link": "https://www.ieabioenergy.com/wp-content/uploads/2025/09/Status_Report_final2.pdf"},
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
    {"País": "Nova Zelândia", "Produto": "Biografite para baterias de lítio", "Estágio": "Piloto",
     "O que existe": "A CarbonScape faz biografite de cavaco e fechou parceria com a CATL em julho de 2026",
     "O que falta em SC": "Tecnologia licenciada e cliente de células",
     "Link": "https://biochartoday.com/news/contemporary-amperex-technology-co-limited-and-carbonscape-form-strategic-partnership-to-scale-bio-based-graphite-for-battery-supply-chains/"},
    {"País": "Malásia", "Produto": "Adsorvente para regenerar óleo de transformador", "Estágio": "Pesquisa",
     "O que existe": "Ensaio com carvão de casca de palma superou a terra fuller na rigidez dielétrica",
     "O que falta em SC": "Ensaio com óleo usado de uma distribuidora",
     "Link": "https://eprints.utem.edu.my/id/eprint/20986"},
]
