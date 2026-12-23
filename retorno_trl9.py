# -*- coding: utf-8 -*-
"""
Faturamento, lucro e viabilidade de cada tecnologia de baixo carbono DEPOIS de alcançar o TRL 9.

Duas leituras, lado a lado:
  1. conta do projeto em Santa Catarina: receita, EBITDA e lucro líquido em ano de operação plena;
  2. referência de fora: a margem que empresas de outros países de fato publicaram, aplicada à mesma
     receita. Serve para conferir se a conta local é otimista ou pessimista demais.

O que muda ao alcançar o TRL 9: o gasto de P&D já ficou para trás, não há risco técnico e os produtos que hoje
estão abaixo do TRL 8 passam a operar com o OPEX no piso da faixa (ganho de aprendizado). É um cenário de
sucesso, não uma previsão.

Lucro líquido = (EBITDA − depreciação linear) × (1 − 34% de IRPJ/CSLL), sem juros. Prejuízo não gera crédito de imposto.
Volumes, preços locais e investimentos são HIPÓTESES, salvo fonte citada em cada módulo.
"""
from __future__ import annotations

from dataclasses import dataclass

from biochar_products import PRODUTOS, Condicoes, _nucleo, com_parametros
from decarb_module import fator_recuperacao_capital
from tecnologias_eletrico import TECNOLOGIAS, CondicoesTec

IR = 0.34


@dataclass(frozen=True)
class Referencia:
    empresa: str
    pais: str
    margem: float          # fração da receita
    tipo: str              # "antes do imposto" ou "líquida"
    periodo: str
    link: str

    @property
    def liquida(self) -> float:
        return self.margem if self.tipo == "líquida" else self.margem * (1 - IR)


REFERENCIAS = {
    "envitec": Referencia("EnviTec Biogas (usinas próprias)", "Alemanha", 0.163, "antes do imposto", "2025",
                          "https://www.envitec-biogas.com/fileadmin/JavaScript/PDF/GB/GB_EN/2025_Annual_Report_EN.pdf"),
    "siemens": Referencia("Siemens Energy (Grid Technologies)", "Alemanha", 0.189, "antes do imposto", "ano fiscal 2026",
                          "https://mlq.ai/news/siemens-energy-more-than-triples-its-dividend-to-230-after-a-record-fiscal-2026-on-grid-and-gas-turbine-demand/"),
    "yunlu": Referencia("Qingdao Yunlu (ligas amorfas)", "China", 0.156, "líquida", "2025",
                        "https://tickerstat.com/688190-SSE/revenue"),
    "kuraray": Referencia("Kuraray (Functional Materials, inclui carvão ativado)", "Japão", 10.826 / 206.939, "antes do imposto", "2025",
                          "https://www.kuraray.com/content/dam/kuraray/jp/en/sustainability/report/kuraray_en2026_30.pdf"),
    "shengquan": Referencia("Shengquan (grupo todo, inclui carbono duro)", "China", 0.092, "líquida", "2025",
                            "https://tickerstat.com/605589-SSE"),
}

# tecnologia -> referência; quando a empresa é só parecida, fica indicado
_REF = {"Biometano de dejetos suínos": ("envitec", False), "Cubículos de média tensão sem SF6": ("siemens", False),
        "Transformador com núcleo amorfo": ("yunlu", True), "Óleo vegetal isolante em transformadores": ("shengquan", True),
        "Carvão ativado para gases e água": ("kuraray", False), "Carvão ativado para supercapacitores": ("kuraray", False),
        "Carbono duro para baterias de sódio": ("shengquan", False), "Biografite para baterias de lítio": ("shengquan", True),
        "Aditivo condutor para baterias e cabos": ("shengquan", True)}


@dataclass
class CondicoesRetorno:
    transformadores_ano: int = 500
    preco_transformador: float = 108_000.0     # R$ por unidade com núcleo amorfo (hipótese)
    cubiculos_ano: int = 500
    preco_cubiculo: float = 144_000.0          # R$ por cubículo sem SF6 (hipótese)
    oleo_l_ano: float = 1_000_000.0
    preco_oleo_l: float = 25.0                 # R$/L (hipótese)


def _linha(nome, negocio, receita, ebitda, capex, vida, taxa) -> dict:
    lair = ebitda - capex / vida
    lucro = lair * (1 - IR) if lair > 0 else lair
    caixa = lucro + capex / vida
    vpl = caixa / fator_recuperacao_capital(taxa, vida) - capex
    folga = vpl / capex if capex else 0.0
    return {"Tecnologia": nome, "Negócio-tipo": negocio, "Faturamento (R$/ano)": receita, "EBITDA (R$/ano)": ebitda,
            "Lucro líquido (R$/ano)": lucro, "Margem líquida": lucro / receita if receita else None, "Investimento (R$)": capex,
            "Retorno (anos)": capex / caixa if caixa > 0 else None, "VPL após imposto (R$)": vpl,
            "Situação no TRL 9": "Viável" if folga >= 0 else "No limite" if folga > -0.25 and lucro > 0 else "Não fecha"}


def _com_referencia(linha: dict) -> dict:
    chave, parecida = _REF.get(linha["Tecnologia"], (None, False))
    ref = REFERENCIAS.get(chave)
    linha["Referência externa"] = (f"{ref.empresa}, {ref.pais}" + (" — empresa parecida, não igual" if parecida else "")) if ref else "Sem margem pública encontrada"
    linha["Margem líquida lá fora"] = ref.liquida if ref else None
    linha["Lucro com a margem de fora (R$/ano)"] = linha["Faturamento (R$/ano)"] * ref.liquida if ref else None
    return linha


def avaliar_retorno(c_bc: Condicoes, c_tec: CondicoesTec, c: CondicoesRetorno | None = None, produtos=None) -> list[dict]:
    c = c or CondicoesRetorno()
    out = []
    tec = {t.nome: t for t in TECNOLOGIAS}
    # operação de energia: a receita é o gás ou a eletricidade vendidos ou evitados
    for nome in ("Biometano de dejetos suínos", "Calor residual em eletricidade (ORC)", "Bateria térmica de areia"):
        t = tec[nome]
        rec = t.gj_gas * c_tec.preco_gas_gj + t.mwh_poupados * c_tec.preco_energia
        ebitda = rec - t.mwh_consumidos * c_tec.preco_energia_sobra - t.capex * t.opex_capex
        out.append(_com_referencia(_linha(nome, t.projeto, rec, ebitda, t.capex, t.vida, c_tec.taxa)))
    # equipamentos e fluido: sem estrutura de custo local, o lucro vem da margem publicada fora
    for nome, neg, rec in (
            ("Transformador com núcleo amorfo", f"{c.transformadores_ano:,} unidades/ano".replace(",", "."), c.transformadores_ano * c.preco_transformador),
            ("Cubículos de média tensão sem SF6", f"{c.cubiculos_ano:,} unidades/ano".replace(",", "."), c.cubiculos_ano * c.preco_cubiculo),
            ("Óleo vegetal isolante em transformadores", f"{c.oleo_l_ano / 1e6:.1f} milhão de L/ano".replace(".", ","), c.oleo_l_ano * c.preco_oleo_l)):
        l = _com_referencia({"Tecnologia": nome, "Negócio-tipo": neg, "Faturamento (R$/ano)": rec, "EBITDA (R$/ano)": None,
                             "Lucro líquido (R$/ano)": None, "Margem líquida": None, "Investimento (R$)": None, "Retorno (anos)": None,
                             "VPL após imposto (R$)": None, "Situação no TRL 9": "Lucro pela margem de fora; falta orçar a linha"})
        out.append(l)
    # materiais de carbono: P&D já gasto; abaixo do TRL 8, OPEX no piso da faixa
    for p in (produtos or PRODUTOS):
        if p.so_credito:
            continue
        if p.trl < 8:
            p = com_parametros(p, opex=(p.opex[0], p.opex[0], p.opex[2]))
        k = _nucleo(p, c_bc, c_bc.biocarvao_t, p.rendimento[1], p.preco[1], p.opex[1])
        x = c_bc.cambio
        neg = f"{float(k['prod']):,.0f} t/ano".replace(",", ".")
        out.append(_com_referencia(_linha(p.nome, neg, float(k["receita"]) * x, float(k["receita"] - k["var"] - k["fixo"]) * x,
                                          float(k["capex"]) * x, c_bc.anos_operacao, c_bc.taxa)))
    chave = lambda l: l["Lucro líquido (R$/ano)"] if l["Lucro líquido (R$/ano)"] is not None else l["Lucro com a margem de fora (R$/ano)"]
    return sorted(out, key=lambda l: -chave(l))


def lucro_adotado(l: dict) -> float:
    """Lucro da conta local quando existe; senão, o da margem publicada fora."""
    v = l["Lucro líquido (R$/ano)"]
    return v if v is not None else l["Lucro com a margem de fora (R$/ano)"]


def biocarvao_para_escala(produto, c_bc: Condicoes, produto_t: float) -> float:
    """Biocarvão (t/ano) necessário para produzir produto_t, com a cinza informada."""
    k = _nucleo(com_parametros(produto, mercado_t=1e12), c_bc, 1000.0, produto.rendimento[1], produto.preco[1], produto.opex[1])
    return produto_t / (float(k["prod"]) / 1000.0)


def precos_de_fora(eur_brl: float, energia_barata_eur: float = 40.0) -> list[dict]:
    """Mesmo projeto e mesmo investimento, com os preços de energia do país onde a tecnologia já opera (Eurostat, 1º semestre de 2026)."""
    tec = {t.nome: t for t in TECNOLOGIAS}
    orc, areia = tec["Calor residual em eletricidade (ORC)"], tec["Bateria térmica de areia"]
    it = 225.3 * eur_brl                      # Itália, eletricidade não residencial, R$/MWh
    fi_gas = 94.5 * eur_brl / 3.6             # Finlândia, gás não residencial, R$/GJ
    fi_spot = energia_barata_eur * eur_brl    # HIPÓTESE: energia comprada só nas horas baratas, sem tarifa de rede
    return [{**_linha(orc.nome, "Itália: eletricidade a € 225/MWh", orc.mwh_poupados * it,
                      orc.mwh_poupados * it - orc.capex * orc.opex_capex, orc.capex, orc.vida, 0.12)},
            {**_linha(areia.nome, f"Finlândia: gás a € 94,5/MWh; energia em horas baratas a € {energia_barata_eur:.0f}/MWh (hipótese)", areia.gj_gas * fi_gas,
                      areia.gj_gas * fi_gas - areia.mwh_consumidos * fi_spot - areia.capex * areia.opex_capex, areia.capex, areia.vida, 0.12)}]
