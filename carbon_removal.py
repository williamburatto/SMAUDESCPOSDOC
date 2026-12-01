# -*- coding: utf-8 -*-
"""
Rotas de remoção de carbono de longo prazo para cobrir o residual de uma indústria.

Para cada rota o módulo estima, a partir dos dados da empresa:
  • potencial físico de remoção (tCO2/ano), descontando a fração que não permanece e as
    emissões do próprio processo (ciclo de vida);
  • custo por tonelada (R$/tCO2) e custo para cobrir o residual;
  • nota multicritério (0–100): permanência, custo, maturidade (TRL), aceitação/MRV,
    aderência ao setor e à região, sinergia com a pirólise — com pesos definidos pelo usuário.

Contabilização (importante para o relato):
  • Remoções NÃO abatem as emissões dos Escopos 1 e 2. Pelo GHG Protocol Land Sector and
    Removals Standard (v1.0, jan/2026, vigência em 2027) são relatadas separadamente, como
    remoções de Escopo 1 (na operação da empresa) ou de Escopo 3 (na cadeia de valor), e
    precisam de monitoramento de reversões (princípio da permanência).
  • No SBCE, remoções viram CRVE por metodologia credenciada; o Plano Nacional de Alocação
    define o limite de CRVEs aceitos na conciliação.
  • Biocarvão usado como redutor ou combustível (ex.: aciaria) é REDUÇÃO por substituição,
    não remoção: o carbono volta à atmosfera.

Valores padrão indicativos (fontes no README e na interface). Todos editáveis.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from decarb_module import FPERM_BIOCARVAO, TEOR_CARBONO_BIOCARVAO

SETORES = ["Cerâmica", "Têxtil", "Alimentos e bebidas", "Metalmecânica", "Papel e celulose",
           "Química", "Siderurgia", "Cimento e concreto", "Etanol e bioenergia", "Outro"]


@dataclass
class Rota:
    nome: str
    descricao: str
    permanencia_anos: int            # horizonte de armazenamento típico declarado pelas metodologias
    fracao_permanente: float         # fração do carbono armazenado que conta como remoção
    trl: int
    custo_usd_t: tuple               # (mín, máx) US$/tCO2 removida
    aceitacao_mrv: int               # 1–5: metodologias credenciadas, volume transacionado
    setores_aderentes: tuple
    usa_coproduto_pirolise: bool
    requisito: str                   # o que precisa existir para a rota funcionar
    metodologias: str
    alerta: str = ""


ROTAS = [
    Rota("Biocarvão no solo agrícola",
         "Biocarvão da pirólise aplicado em lavouras de cooperativas parceiras (condicionador de solo).",
         100, FPERM_BIOCARVAO, 9, (100, 300), 5,
         ("Alimentos e bebidas", "Papel e celulose", "Etanol e bioenergia", "Têxtil", "Outro"), True,
         "Parceria com cooperativas/produtores e área agrícola para aplicação",
         "Puro.earth Biochar (2025), Verra VM0044, Global Biochar C-Sink, IPCC 2019 (Fperm)"),
    Rota("Biocarvão em concreto, argamassa ou asfalto",
         "Biocarvão incorporado a materiais de construção, onde o carbono fica encapsulado.",
         200, 0.95, 7, (120, 300), 4,
         ("Cimento e concreto", "Siderurgia", "Metalmecânica", "Outro"), True,
         "Fábrica de pré-moldados, concreteira ou usina de asfalto como parceira",
         "Puro.earth Biochar (aplicações em materiais), Verra VM0044 (usos fora do solo)",
         "Não serve para cerâmica queimada: o biocarvão queima no forno."),
    Rota("Bio-óleo de pirólise injetado em poço",
         "Bio-óleo da pirólise rápida injetado em formação geológica, onde solidifica.",
         1000, 0.98, 6, (200, 600), 3,
         ("Papel e celulose", "Etanol e bioenergia", "Química", "Outro"), True,
         "Poço licenciado e regulação de armazenamento geológico (ANP)",
         "Protocolos Isometric/Puro para bio-óleo; regulação de CCS em construção no Brasil",
         "O bio-óleo deixa de ser vendido como combustível renovável: troca redução por remoção."),
    Rota("BECCS — captura de CO2 biogênico",
         "Captura do CO2 de caldeiras a biomassa ou da fermentação e armazenamento geológico.",
         1000, 0.95, 7, (120, 250), 4,
         ("Etanol e bioenergia", "Papel e celulose", "Alimentos e bebidas"), False,
         "Fonte concentrada de CO2 biogênico e reservatório geológico acessível",
         "Gold Standard/Puro (CO2 geologicamente armazenado); projeto-piloto da ANP"),
    Rota("Intemperismo aprimorado de rochas (pó de basalto)",
         "Pó de basalto aplicado no solo agrícola; o CO2 vira bicarbonato e é levado ao oceano.",
         10000, 0.80, 6, (250, 450), 3,
         ("Alimentos e bebidas", "Etanol e bioenergia", "Outro"), False,
         "Pedreira de basalto próxima e área agrícola; MRV de solo e água",
         "Isometric e Puro.earth (ERW); remineralizadores regulados pelo MAPA",
         "Incerteza de medição ainda alta; créditos dependem de amostragem de solo."),
    Rota("Mineralização de resíduos industriais",
         "Carbonatação de escória, concreto reciclado ou resíduos alcalinos com CO2 capturado.",
         10000, 0.95, 5, (300, 450), 2,
         ("Siderurgia", "Cimento e concreto", "Metalmecânica"), False,
         "Resíduo alcalino disponível (escória, RCD) e fonte de CO2",
         "Puro.earth (carbonatação em materiais minerais)",
         "Viabilidade depende de vender o produto carbonatado como insumo de cimento."),
]


@dataclass
class DadosRemocao:
    setor: str = "Outro"
    residual_t: float = 0.0                 # tCO2e/ano a cobrir
    biocarvao_proprio_t: float = 0.0        # biocarvão da pirólise da própria empresa (t/ano)
    biocarvao_usinas_t: float = 0.0         # biocarvão disponível nas usinas regionais (t/ano)
    area_agricola_ha: float = 0.0           # área de cooperativas parceiras
    tem_parceiro_construcao: bool = False
    tem_acesso_geologico: bool = False
    tem_co2_biogenico_t: float = 0.0        # CO2 biogênico concentrado capturável (t/ano)
    tem_residuo_alcalino_t: float = 0.0     # escória, RCD etc. (t/ano)
    cambio_brl_usd: float = 5.5
    regiao_basaltica: bool = True           # oeste/planalto de SC (Formação Serra Geral)


PESOS_PADRAO = {"Permanência": 25, "Custo": 25, "Maturidade (TRL)": 15, "Aceitação e MRV": 15,
                "Aderência ao setor e à região": 10, "Sinergia com a pirólise": 10}


def _potencial(rota: Rota, d: DadosRemocao) -> tuple[float, str]:
    """Potencial físico anual (tCO2) e a restrição que o limita."""
    co2_bc = TEOR_CARBONO_BIOCARVAO * 44 / 12          # tCO2 por t de biocarvão antes da permanência
    bc_total = d.biocarvao_proprio_t + d.biocarvao_usinas_t
    if rota.nome.startswith("Biocarvão no solo"):
        # dose típica de 5–10 t/ha; usamos 10 t/ha como teto anual de aplicação
        bc = min(bc_total, d.area_agricola_ha * 10) if d.area_agricola_ha > 0 else 0.0
        lim = "área agrícola parceira" if bc < bc_total else "biocarvão disponível"
        return bc * co2_bc * rota.fracao_permanente * 0.95, lim       # 5% de emissões do ciclo de vida
    if rota.nome.startswith("Biocarvão em concreto"):
        if not d.tem_parceiro_construcao:
            return 0.0, "sem parceiro de construção"
        return bc_total * co2_bc * rota.fracao_permanente * 0.93, "biocarvão disponível"
    if rota.nome.startswith("Bio-óleo"):
        if not d.tem_acesso_geologico:
            return 0.0, "sem acesso a armazenamento geológico"
        # pirólise rápida: ~0,5 t de bio-óleo por t de biomassa e ~0,2 t de biocarvão; usa a mesma biomassa
        bio_oleo = bc_total / 0.2 * 0.5
        return bio_oleo * 1.7, "biomassa da pirólise (1,7 tCO2/t de bio-óleo)"
    if rota.nome.startswith("BECCS"):
        if not d.tem_acesso_geologico or d.tem_co2_biogenico_t <= 0:
            return 0.0, "sem CO2 biogênico concentrado ou sem armazenamento"
        return d.tem_co2_biogenico_t * 0.90 * rota.fracao_permanente, "CO2 biogênico capturável (90%)"
    if rota.nome.startswith("Intemperismo"):
        if d.area_agricola_ha <= 0 or not d.regiao_basaltica:
            return 0.0, "sem área agrícola ou sem basalto próximo"
        # ordem de grandeza conservadora: 0,3–1 tCO2/ha/ano com ~10 t de pó/ha; usamos 0,5
        return d.area_agricola_ha * 0.5 * rota.fracao_permanente, "área agrícola (0,5 tCO2/ha/ano)"
    if rota.nome.startswith("Mineralização"):
        if d.tem_residuo_alcalino_t <= 0:
            return 0.0, "sem resíduo alcalino"
        return d.tem_residuo_alcalino_t * 0.10, "resíduo alcalino (~0,1 tCO2/t)"
    return 0.0, ""


def avaliar_rotas(d: DadosRemocao, pesos: dict | None = None) -> list[dict]:
    pesos = pesos or PESOS_PADRAO
    soma_p = sum(pesos.values()) or 1
    custos_medios = [sum(r.custo_usd_t) / 2 for r in ROTAS]
    cmin, cmax = min(custos_medios), max(custos_medios)
    out = []
    for r, cm in zip(ROTAS, custos_medios):
        pot, limitante = _potencial(r, d)
        notas = {
            # 100 anos → 50; 1.000 → 75; 10.000 → 100; ponderado pela fração que de fato permanece
            "Permanência": 100 * math.log10(max(r.permanencia_anos, 10)) / 4 * r.fracao_permanente,
            "Custo": 100 * (cmax - cm) / (cmax - cmin) if cmax > cmin else 100,
            "Maturidade (TRL)": (r.trl - 1) / 8 * 100,
            "Aceitação e MRV": (r.aceitacao_mrv - 1) / 4 * 100,
            "Aderência ao setor e à região": (100 if d.setor in r.setores_aderentes else 30) * (1.0 if pot > 0 else 0.5),
            "Sinergia com a pirólise": 100 if r.usa_coproduto_pirolise else 20,
        }
        nota = sum(notas[k] * pesos.get(k, 0) for k in notas) / soma_p
        custo_brl = cm * d.cambio_brl_usd
        cobre = min(pot, d.residual_t)
        out.append({
            "Rota": r.nome, "Viável nesta empresa": "Sim" if pot > 0 else "Não", "Nota (0–100)": nota,
            "Potencial (tCO2/ano)": pot, "Limitado por": limitante,
            "Cobre do residual (%)": cobre / d.residual_t if d.residual_t > 0 else 0.0,
            "Custo médio (R$/tCO2)": custo_brl,
            "Faixa de custo (US$/tCO2)": f"{r.custo_usd_t[0]}–{r.custo_usd_t[1]}",
            "Custo para cobrir (R$/ano)": cobre * custo_brl,
            "Permanência (anos)": r.permanencia_anos, "TRL": r.trl,
            "Requisito": r.requisito, "Metodologias": r.metodologias, "Alerta": r.alerta,
            "Descrição": r.descricao, **{f"_nota_{k}": v for k, v in notas.items()},
        })
    # rotas viáveis para os dados desta empresa vêm primeiro; dentro de cada grupo, pela nota
    out.sort(key=lambda x: (x["Potencial (tCO2/ano)"] <= 0, -x["Nota (0–100)"]))
    return out


def portfolio_remocao(avaliacao: list[dict], residual_t: float, nota_minima: float = 50.0) -> list[dict]:
    """Preenche o residual com as rotas de maior nota que passam do corte, respeitando o potencial."""
    falta, plano = residual_t, []
    for r in avaliacao:
        if falta <= 0:
            break
        if r["Nota (0–100)"] < nota_minima or r["Potencial (tCO2/ano)"] <= 0:
            continue
        q = min(falta, r["Potencial (tCO2/ano)"])
        plano.append({"Rota": r["Rota"], "Remoção (tCO2/ano)": q, "Custo (R$/ano)": q * r["Custo médio (R$/tCO2)"]})
        falta -= q
    if falta > 1e-6:
        plano.append({"Rota": "Não coberto — comprar créditos de remoção de terceiros", "Remoção (tCO2/ano)": falta,
                      "Custo (R$/ano)": float("nan")})
    return plano
