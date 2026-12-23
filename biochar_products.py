# -*- coding: utf-8 -*-
"""
Produtos de maior valor a partir do biocarvão, com foco no setor elétrico.

Vender só a remoção de carbono deixa o projeto dependente de um único preço. Este módulo compara,
para a mesma tonelada de biocarvão, o crédito de remoção com produtos industriais e calcula:
  • o valor máximo que cada rota paga pela tonelada de biocarvão (critério do ranking);
  • VPL, TIR, payback e preço mínimo de venda de cada produto;
  • VPL ajustado ao risco: o P&D é gasto antes, e a fábrica só é construída se a tecnologia funcionar;
  • chance de VPL positivo com preço, rendimento, OPEX e CAPEX incertos (Monte Carlo);
  • combinação de produtos que mais gera valor dentro do orçamento;
  • remoção de carbono que se perde ao desviar biocarvão do solo para outros produtos.

Regras de contabilização
  • Eletrodos, carvão ativado e combustível NÃO geram crédito de remoção aqui: a ativação queima parte
    do carbono e o produto tem vida curta. Só o biocarvão no solo ou preso no concreto recebe crédito.
  • Todos os produtos pagam o mesmo preço pelo biocarvão, para a comparação ser justa.

Origem dos parâmetros: "preço" tem fonte pública citada em cada produto, salvo quando indicado como
hipótese. CAPEX, OPEX, rendimento, TRL, prazo e chance técnica são HIPÓTESES de pré-viabilidade
(ordem de grandeza) quando a fonte não diz o contrário. Troque por cotações e ensaios antes de decidir.
Valores antes do imposto de renda.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, replace

import numpy as np

from decarb_module import CO2_POR_T_BIOCARVAO, TEOR_CARBONO_BIOCARVAO

CICLO_VIDA = 0.95          # desconto de 5% por emissões do ciclo de vida, igual a carbon_removal
REMOCAO_SOLO = CO2_POR_T_BIOCARVAO * CICLO_VIDA                       # tCO2 por t de biocarvão no solo
REMOCAO_CONCRETO = TEOR_CARBONO_BIOCARVAO * 44 / 12 * 0.95 * 0.93     # mesmos fatores da rota de concreto em carbon_removal
CINZA_REF = 0.25           # teor de cinza em que os rendimentos do catálogo valem
EXPOENTE_ESCALA = 0.65     # CAPEX = ref × (capacidade / capacidade ref) ^ 0,65
RAMPA = (0.5, 0.8)         # utilização no 1º e no 2º ano de operação
SO_CARBONO = "Biocarvão no solo (só carbono)"

# teor de cinza do biocarvão por matéria-prima (hipótese; confirmar por análise imediata)
MATERIAS_PRIMAS = {"Mistura regional": 0.25, "Casca de arroz": 0.40, "Palha e sabugo de milho": 0.12,
                   "Palha de soja": 0.15, "Palha de trigo": 0.20, "Resíduo de madeira": 0.05}


@dataclass(frozen=True)
class Produto:
    nome: str
    uso: str                    # uso no setor elétrico
    processo: str
    trl: int
    rendimento: tuple           # t de produto / t de biocarvão (mín, base, máx)
    preco: tuple                # US$/t de produto
    opex: tuple                 # US$/t de produto, sem o biocarvão
    capex_ref: float            # US$ na capacidade de referência
    cap_ref: float              # t de produto/ano
    pd_usd: float               # P&D antes da fábrica (US$)
    anos_pd: int
    chance_tecnica: float
    sensivel_cinza: bool
    clientes: str
    fonte: str
    alerta: str
    mercado_t: float = 1e9      # teto de venda adotado (t/ano)
    remocao: float = 0.0        # tCO2 creditável por t de biocarvão (0 = sem crédito)

    @property
    def credito(self) -> bool:
        return self.remocao > 0

    @property
    def so_credito(self) -> bool:   # rota sem venda de produto: o preço de equilíbrio é o do crédito
        return self.remocao > 0 and self.preco[1] == 0


PRODUTOS = [
    Produto(SO_CARBONO, "Referência: receita só do crédito de remoção",
            "Aplicação no solo + certificação e MRV", 9, (1.0, 1.0, 1.0), (0, 0, 0), (40, 60, 90),
            300_000, 3000, 0, 0, 0.95, False, "Compradores de remoção (Puro, Verra, Isometric)",
            "Remoção de biocarvão a US$ 100–300/tCO2 (faixa já usada na aba 🪨).",
            "Receita depende de um único preço e de contrato de compra.", remocao=REMOCAO_SOLO),
    Produto("Composto condutivo para aterramento",
            "Malhas de aterramento de subestações, torres, usinas solares e eólicas",
            "Moagem, mistura com ligante mineral, ensaio de resistividade e corrosão", 6,
            (0.90, 0.95, 1.0), (350, 600, 900), (120, 180, 280), 1_500_000, 3000, 400_000, 1, 0.70, False,
            "Distribuidoras, transmissoras, fabricantes de aterramento",
            "Desempenho: estudo com biocarvões agrícolas, inclusive casca de arroz (Waste Disposal & Sustainable "
            "Energy, 2025) e patente US 12.683.305. Preço: hipótese, sem fonte pública.",
            "Chuva e solo arenoso lixiviam o material; é preciso ligante e ensaio de longa duração.", mercado_t=3000),
    Produto("Concreto com biocarvão para obras de energia",
            "Fundações de torres eólicas, bases de subestação, postes e canaletas de cabos",
            "Moagem, dosagem no traço e ensaio de resistência e durabilidade", 7,
            (0.95, 0.98, 1.0), (60, 150, 280), (60, 90, 150), 800_000, 3000, 150_000, 1, 0.80, False,
            "Concreteiras, fabricantes de postes e pré-moldados, construtoras de parques eólicos",
            "Preço: biocarvão para construção até US$ 150/t (Sans Carbon, 2026); grau cimento na UE a US$ 180–300/t "
            "(GreenChar, 2026). Remoção: 1,9 tCO2/t, como na rota de concreto da aba 🪨.",
            "Precisa cumprir as normas de concreto estrutural; comece por peças sem função estrutural.",
            mercado_t=5000, remocao=REMOCAO_CONCRETO),
    Produto("Carvão ativado para gases e água",
            "Purificação de biogás e biometano, controle de mercúrio em térmicas, água de caldeira",
            "Ativação física com vapor a 800–900 °C", 8,
            (0.40, 0.50, 0.60), (1000, 1800, 2645), (450, 650, 900), 6_000_000, 2000, 250_000, 1, 0.85, True,
            "Térmicas, usinas de biometano, saneamento, fabricantes de carvão ativado",
            "Preço: US$ 1.543–2.645/t (Fuel Communications, 2024); fornecedor chinês cita US$ 800–1.500/t.",
            "Concorre com carvão ativado importado; cinza alta reduz a área superficial.", mercado_t=5000),
    Produto("Aditivo condutor para baterias e cabos",
            "Baterias chumbo-carbono, compostos semicondutivos e antiestáticos",
            "Tratamento térmico acima de 1.000 °C e micronização", 5,
            (0.60, 0.75, 0.85), (1170, 1400, 2200), (450, 650, 950), 5_000_000, 2000, 1_000_000, 2, 0.50, True,
            "Fabricantes de baterias, cabos e compostos plásticos",
            "Preço: negro de fumo a US$ 1.170–2.200/t (Intratec, maio/2026). Desempenho: Kane et al. (2022).",
            "No estudo de Kane et al. funcionou em ânodo de grafite, mas não em cátodo LFP.", mercado_t=3000),
    Produto("Carbono duro para baterias de sódio",
            "Ânodo de baterias de íon-sódio para armazenamento estacionário",
            "Desmineralização, carbonização a 1.200–1.500 °C e classificação", 5,
            (0.50, 0.60, 0.70), (3140, 4400, 5880), (1700, 2300, 3300), 12_000_000, 2000, 2_500_000, 3, 0.40, True,
            "Fabricantes de células e sistemas de armazenamento",
            "Preço: SMM, 18/nov/2026. Custo de referência em escala chinesa: 14,5–18,2 mil CNY/t (Appl. Sci., 2025).",
            "Preço em queda: carvão mineral já é usado como precursor na China. Não há fabricante de célula "
            "de sódio em escala no Brasil confirmado neste levantamento.", mercado_t=5000),
    Produto("Biografite para baterias de lítio",
            "Ânodo de baterias de lítio para armazenamento estacionário e veículos",
            "Desmineralização, grafitização catalítica, moagem e classificação", 5,
            (0.40, 0.50, 0.60), (4278, 4900, 5583), (2200, 3000, 4500), 20_000_000, 2000, 3_000_000, 4, 0.30, True,
            "Fabricantes de células de lítio (hoje quase todos fora do Brasil)",
            "Preço: grafite sintético chinês a US$ 4.278–5.583/t (NAGA/Benchmark, mar/2026).",
            "A China tem sobra de grafite e a tecnologia de biomassa ainda está em demonstração.", mercado_t=5000),
    Produto("Carvão ativado para supercapacitores",
            "Eletrodo de supercapacitor: resposta rápida de frequência, inversores, partida, pitch eólico",
            "Desmineralização, ativação com KOH ou vapor/CO2, lavagem ácida", 5,
            (0.25, 0.35, 0.45), (3000, 8000, 15000), (4000, 6500, 13000), 6_660_000, 1000, 2_000_000, 3, 0.40, True,
            "Fabricantes de supercapacitores (hoje fora do Brasil) e integradores de eletrônica de potência",
            "Preço: US$ 15/kg e meta abaixo de US$ 10/kg (DOE, 2023); US$ 3–8/kg FOB China (fornecedor, 2026). "
            "Custo: preço requerido de US$ 16,79/kg (Wang et al., 2022) e US$ 6,67–8,49/kg em biorrefinaria "
            "(Yu et al., 2022).",
            "O custo publicado com KOH supera a meta de preço do setor: como insumo a granel, não fecha.", mercado_t=300),
    Produto("Módulo de supercapacitor (piloto)",
            "Módulo para inversores, microrredes, qualidade de energia e estabilização de renováveis",
            "Eletrodo, célula, módulo e balanceamento, com parceiro de eletrônica de potência", 4,
            (0.25, 0.35, 0.45), (40_000, 95_000, 130_000), (35_000, 60_000, 95_000), 15_000_000, 60, 3_500_000, 4, 0.25,
            True, "Fabricantes de inversores e conversores, distribuidoras via PDI",
            "Preço por t de carvão ativado: hipótese derivada de US$ 19.200/kWh do bloco (DOE, 2023) e cerca de "
            "5 Wh por kg de carvão ativado. Custo: hipótese.",
            "Exige linha de célula que não existe hoje no projeto; é aposta de P&D, não receita de curto prazo.",
            mercado_t=60),
    Produto("Biocarbono para aciaria e térmicas",
            "Substitui coque ou carvão mineral em aciaria elétrica e cocombustão",
            "Peletização ou briquetagem", 8,
            (0.90, 0.95, 1.0), (180, 300, 420), (50, 80, 120), 2_000_000, 5000, 200_000, 1, 0.85, False,
            "Siderúrgicas e térmicas a carvão",
            "Preço: hipótese, acima do pellet torrado entregue (US$ 230–280/t em 2026) por ter mais energia por tonelada.",
            "É redução por substituição, não remoção: o carbono volta à atmosfera."),
]
POR_NOME = {p.nome: p for p in PRODUTOS}

RADAR = [
    {"Tecnologia": "Adsorvente para regenerar óleo de transformador", "TRL (hipótese)": 4,
     "Aplicação elétrica": "Manutenção de transformadores de distribuidoras e transmissoras",
     "O que provar": "Que o pó de carvão não fica no óleo, porque aumenta a condutividade",
     "Evidência": "Carvão de casca de palma elevou a rigidez dielétrica em 57% após 5 ciclos (Ab Ghani et al., 2015, Malásia)"},
    {"Tecnologia": "Blindagem eletromagnética em compósitos e cimento", "TRL (hipótese)": 3,
     "Aplicação elétrica": "Salas de controle, painéis e gabinetes de eletrônica de potência",
     "O que provar": "Blindagem medida em peça pronta",
     "Evidência": "Blindagem calculada, não medida, com biocarvão tratado a 1.500 °C (Torsello et al., 2021)"},
    {"Tecnologia": "Carbono poroso para ânodo silício–carbono", "TRL (hipótese)": 4,
     "Aplicação elétrica": "Baterias de lítio de maior energia", "O que provar": "Pureza e distribuição de poros",
     "Evidência": "Grupo Shengquan, China: linha de 2.000 t/ano (Mordor Intelligence, 2026)"},
    {"Tecnologia": "Capacitor híbrido (lítio, sódio ou zinco)", "TRL (hipótese)": 4,
     "Aplicação elétrica": "Regulação de frequência com mais energia que o supercapacitor comum",
     "O que provar": "Vida em ciclos com eletrodo de biocarvão", "Evidência": "Citado como rota pelo DOE (2023)"},
    {"Tecnologia": "Material de mudança de fase com biocarvão", "TRL (hipótese)": 4,
     "Aplicação elétrica": "Resfriamento de baterias, módulos solares e eletrônica", "O que provar": "Vazamento e ciclos térmicos",
     "Evidência": "Condutividade térmica 44% maior que a do ácido palmítico puro (Wan et al., 2019)"},
    {"Tecnologia": "Catalisador Fe–N–C ou eletrodo para bateria de fluxo", "TRL (hipótese)": 3,
     "Aplicação elétrica": "Células a combustível e armazenamento de longa duração", "O que provar": "Durabilidade",
     "Evidência": "Não levantada nesta revisão"},
]

@dataclass
class Condicoes:
    biocarvao_t: float = 3000.0
    custo_biocarvao_brl: float = 1200.0
    preco_remocao_usd: float = 150.0
    cambio: float = 5.5
    taxa: float = 0.12
    anos_operacao: int = 15
    deducoes: float = 0.12           # impostos sobre venda e comercialização (hipótese)
    opex_fixo_capex: float = 0.04    # manutenção e seguros, fração do CAPEX por ano (hipótese)
    subvencao_pd: float = 0.33       # parte do P&D paga com recurso não reembolsável
    cinza: float = CINZA_REF
    custo_desmin_usd: float = 500.0  # US$ por t de cinza removida (hipótese)


def _fator_vp(p: Produto, c: Condicoes) -> tuple[float, float, float]:
    """Fatores de valor presente: produção com rampa, custo anual cheio e desconto do CAPEX."""
    t0 = p.anos_pd + 1               # CAPEX no fim do P&D; operação começa no ano seguinte
    util = np.r_[RAMPA, np.ones(max(0, c.anos_operacao - 2))][: c.anos_operacao]
    d = (1 + c.taxa) ** -np.arange(t0, t0 + c.anos_operacao, dtype=float)
    return float((util * d).sum()), float(d.sum()), (1 + c.taxa) ** -p.anos_pd


def _nucleo(p: Produto, c: Condicoes, bc, rend, preco, opex, mult_capex=1.0, credito=None) -> dict:
    """Conta central em US$; aceita escalares ou vetores (Monte Carlo)."""
    fc = (1 - c.cinza) / (1 - CINZA_REF) if p.sensivel_cinza else 1.0
    rend = np.minimum(rend * fc, 1.0)
    desmin = c.custo_desmin_usd * c.cinza if p.sensivel_cinza else 0.0
    bc = np.minimum(bc, p.mercado_t / rend)                 # não produz além do mercado adotado
    prod = bc * rend
    preco_rem = c.preco_remocao_usd if credito is None else credito
    rec_cred = bc * p.remocao * preco_rem
    receita = (prod * preco + rec_cred) * (1 - c.deducoes)
    var = prod * opex + bc * (c.custo_biocarvao_brl / c.cambio + desmin)
    capex = p.capex_ref * (np.maximum(prod, 1e-9) / p.cap_ref) ** EXPOENTE_ESCALA * mult_capex
    fixo = capex * c.opex_fixo_capex
    f_prod, f_ano, f_capex = _fator_vp(p, c)
    vpl_fabrica = (receita - var) * f_prod - fixo * f_ano - capex * f_capex
    pd_liq = p.pd_usd * (1 - c.subvencao_pd)
    pd_vp = pd_liq * sum((1 + c.taxa) ** -t for t in range(p.anos_pd)) / p.anos_pd if p.anos_pd else pd_liq
    return {"bc": bc, "prod": prod, "receita": receita, "var": var, "fixo": fixo, "capex": capex, "pd_liq": pd_liq,
            "pd_vp": pd_vp, "vpl": vpl_fabrica - pd_vp, "vpl_fabrica": vpl_fabrica,
            "vpl_risco": p.chance_tecnica * np.maximum(vpl_fabrica, 0) - pd_vp if p.anos_pd
            else p.chance_tecnica * vpl_fabrica, "f": (f_prod, f_ano, f_capex)}


def fluxo(p: Produto, c: Condicoes, k: dict) -> np.ndarray:
    """Fluxo anual em US$ (ano 0 = decisão), coerente com o VPL do _nucleo."""
    fl = np.zeros(p.anos_pd + 1 + c.anos_operacao)
    if p.anos_pd:
        fl[: p.anos_pd] -= k["pd_liq"] / p.anos_pd
    else:
        fl[0] -= k["pd_liq"]
    fl[p.anos_pd] -= k["capex"]
    for i in range(c.anos_operacao):
        u = RAMPA[i] if i < len(RAMPA) else 1.0
        fl[p.anos_pd + 1 + i] += u * (k["receita"] - k["var"]) - k["fixo"]
    return fl


def _tir(fl: np.ndarray):
    f = lambda r: float((fl / (1 + r) ** np.arange(len(fl))).sum())
    lo, hi = -0.9, 5.0
    if fl.sum() <= 0 or f(lo) * f(hi) > 0:
        return None
    for _ in range(100):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if f(m) > 0 else (lo, m)
    return (lo + hi) / 2


def avaliar(p: Produto, c: Condicoes, bc: float | None = None, simulacoes: int = 4000) -> dict:
    bc = c.biocarvao_t if bc is None else bc
    k = _nucleo(p, c, bc, p.rendimento[1], p.preco[1], p.opex[1])
    fl = fluxo(p, c, k)
    acum = np.cumsum(fl)
    pay = next((t for t in range(1, len(fl)) if acum[t] >= 0 and t > p.anos_pd), None)
    f_prod = k["f"][0]
    # preço que zera o VPL: por t de produto ou, na rota de carbono, por tCO2
    unid = k["bc"] * p.remocao if p.so_credito else k["prod"]
    preco_ref = c.preco_remocao_usd if p.so_credito else p.preco[1]
    preco_min = preco_ref - k["vpl"] / (unid * (1 - c.deducoes) * f_prod)
    chance = p10 = p90 = None
    if simulacoes:
        r = np.random.default_rng(42)
        tri = lambda t: r.triangular(*t, simulacoes) if t[0] < t[2] else np.full(simulacoes, float(t[1]))
        s = _nucleo(p, c, np.full(simulacoes, float(bc)), tri(p.rendimento), tri(p.preco), tri(p.opex),
                    tri((0.7, 1.0, 1.6)), tri(tuple(c.preco_remocao_usd * m for m in (0.67, 1.0, 1.6))))["vpl"]
        chance = float((s > 0).mean())
        p10, p90 = (float(v) * c.cambio for v in np.percentile(s, [10, 90]))
    x = c.cambio
    return {"Produto": p.nome, "TRL": p.trl, "Uso no setor elétrico": p.uso,
            "Biocarvão usado (t/ano)": float(k["bc"]), "Produção (t/ano)": float(k["prod"]),
            "Receita líquida (R$/ano)": float(k["receita"]) * x, "CAPEX (R$)": float(k["capex"]) * x,
            "P&D líquido (R$)": k["pd_liq"] * x, "Anos até operar": p.anos_pd + 1,
            "VPL (R$)": float(k["vpl"]) * x, # quanto a rota pode pagar pela t de biocarvão e ainda render a taxa de desconto (não depende do custo suposto)
            "Valor que a rota paga por t de biocarvão (R$)": c.custo_biocarvao_brl + float(k["vpl"] / (k["bc"] * f_prod)) * x,
            "VPL ajustado ao risco (R$)": float(k["vpl_risco"]) * x, "Chance técnica (hipótese)": p.chance_tecnica,
            "Chance de VPL > 0": chance, "P10 (R$)": p10, "P90 (R$)": p90, "TIR": _tir(fl), "Payback (ano)": pay,
            "Preço base (US$/t)": preco_ref, "Preço mínimo (US$/t)": float(preco_min),
            "Unidade do preço": "US$/tCO2" if p.so_credito else "US$/t de produto",
            "Remoção mantida (tCO2/ano)": float(k["bc"]) * p.remocao,
            "Clientes": p.clientes, "Processo": p.processo, "Fonte": p.fonte, "Alerta": p.alerta,
            "_fluxo": fl * x}


def avaliar_todos(c: Condicoes, produtos=None, simulacoes: int = 4000) -> list[dict]:
    return sorted((avaliar(p, c, simulacoes=simulacoes) for p in (produtos or PRODUTOS)),
                  key=lambda r: -r["Valor que a rota paga por t de biocarvão (R$)"])


def melhor_combinacao(c: Condicoes, orcamento_brl: float, produtos=None, passo: float = 0.1,
                      max_produtos: int = 3) -> dict:
    """Busca exaustiva da divisão do biocarvão que maximiza o VPL ajustado ao risco dentro do orçamento
    (CAPEX + P&D líquido). Cada fábrica tem economia de escala própria, por isso não é um problema linear."""
    produtos = produtos or PRODUTOS
    n = round(1 / passo)
    tab = {}
    for p in produtos:
        for i in range(1, n + 1):
            k = _nucleo(p, c, c.biocarvao_t * i * passo, p.rendimento[1], p.preco[1], p.opex[1])
            tab[p.nome, i] = (float(k["vpl_risco"]) * c.cambio, float(k["capex"] + k["pd_liq"]) * c.cambio, float(k["bc"]))
    melhor = {"vpl_risco": 0.0, "investimento": 0.0, "itens": []}
    for m in range(1, max_produtos + 1):
        for grupo in itertools.combinations(produtos, m):
            for partes in itertools.product(range(1, n + 1), repeat=m):
                if sum(partes) > n:
                    continue
                v = [tab[p.nome, i] for p, i in zip(grupo, partes)]
                inv, val = sum(a[1] for a in v), sum(a[0] for a in v)
                if inv <= orcamento_brl and val > melhor["vpl_risco"] + 1e-6:
                    melhor = {"vpl_risco": val, "investimento": inv,
                              "itens": [{"Produto": p.nome, "Biocarvão (t/ano)": a[2], "Investimento (R$)": a[1],
                                         "VPL ajustado ao risco (R$)": a[0]} for p, a in zip(grupo, v)]}
    usado = sum(i["Biocarvão (t/ano)"] for i in melhor["itens"])
    por_nome = {p.nome: p for p in produtos}
    mantida = sum(i["Biocarvão (t/ano)"] * por_nome[i["Produto"]].remocao for i in melhor["itens"])
    melhor.update(biocarvao_livre_t=c.biocarvao_t - usado,
                  remocao_desviada_t=max(0.0, usado * REMOCAO_SOLO - mantida))
    return melhor


def energia_supercapacitor(cap_f_g: float, tensao_v: float, massa_ativa_kg: float) -> dict:
    """Energia de um EDLC simétrico. cap_f_g = capacitância de UM eletrodo (ensaio de três eletrodos);
    na célula, C = C_eletrodo/4 por massa total de carvão ativado dos dois eletrodos."""
    wh_kg = 0.5 * (cap_f_g / 4) * tensao_v ** 2 / 3.6
    return {"wh_por_kg_ativo": wh_kg, "energia_kwh": wh_kg * massa_ativa_kg / 1000}


def com_parametros(p: Produto, **kw) -> Produto:
    return replace(p, **kw)


ETAPAS = [
    {"Etapa": "1. Caracterizar", "Prazo": "0–3 meses", "O que fazer": "Cinza, carbono fixo, área BET, resistividade e metais "
     "em 3 biocarvões", "Decisão": "Escolher a matéria-prima; descartar rotas de eletrodo se a cinza não cair abaixo de 1%"},
    {"Etapa": "2. Provar em bancada", "Prazo": "3–8 meses", "O que fazer": "Aterramento em campo; ativação a vapor; eletrodos "
     "em célula de bolso", "Decisão": "Seguir se o desempenho empatar com a amostra comercial"},
    {"Etapa": "3. Piloto com cliente", "Prazo": "8–12 meses", "O que fazer": "Lotes de 1–10 t avaliados pelo comprador",
     "Decisão": "Carta de intenção com volume e preço"},
    {"Etapa": "4. Fábrica modular", "Prazo": "12–24 meses", "O que fazer": "Primeira linha do produto aprovado",
     "Decisão": "Investir só com contrato que cubra o preço mínimo"},
]
FONTES_INOVACAO = [
    {"Fonte": "Embrapii com Unidade SENAI", "Serve para": "Bancada e piloto (TRL 3–6)",
     "Atenção": "Não paga equipamento permanente nem obra"},
    {"Fonte": "PDI ANEEL (Celesc, Engie, transmissoras)", "Serve para": "Aterramento, supercapacitor e baterias em campo",
     "Atenção": "Depende de chamada ou de proposta aceita pela empresa de energia"},
    {"Fonte": "Finep — subvenção e crédito", "Serve para": "Escala piloto e componentes de armazenamento",
     "Atenção": "Conferir edital aberto e contrapartida"},
    {"Fonte": "BNDES Fundo Clima", "Serve para": "Fábrica modular", "Atenção": "Exige garantia e projeto maduro"},
]
