# -*- coding: utf-8 -*-
"""Testes de consistência do balanço de carbono. Rodar com:  python -m pytest tests"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from decarb_module import FATOR_EMISSAO_REDE, PerfilIndustria, Premissas, plano_completo
from mas_engine_v5 import MultiAgentSystemEngineSBCE


def _engine():
    e = MultiAgentSystemEngineSBCE()
    e.run_simulation()
    return e


def test_creditos_de_remocao_nao_incluem_rede():
    e = _engine()
    for p in e.plants:
        assert abs(p.co2_avoided_grid_t - p.electricity_generated_mwh * FATOR_EMISSAO_REDE) < 1e-6
        # créditos de remoção = carbono do biocarvão (58,92%) que permanece 100 anos (Fperm IPCC 0,80)
        assert abs(p.co2_captured_t - p.biochar_generated_t * 0.5892 * 44 / 12 * 0.80) < 1e-3


def test_usinas_nao_vendem_alem_da_producao():
    e = _engine()
    for p in e.plants:
        assert p.electricity_sold_mwh <= p.electricity_generated_mwh + 1e-6
        assert p.credits_sold_t <= p.co2_captured_t + 1e-6


def test_reducao_e_compensacao_separadas():
    e = _engine()
    for i in e.industries:
        assert abs(i.total_decarbonization_achieved_t - i.contracted_electricity_mwh * FATOR_EMISSAO_REDE) < 1e-6
        assert i.total_decarbonization_achieved_t + i.offsets_t <= i.co2_emissions_target_t + 1e-6


def test_plano_nao_abate_mais_que_o_inventario():
    e = _engine()
    perfil = PerfilIndustria("Teste", -28.67, -49.37, 8000, 680,
                             {"Gás natural (m³)": 12e6, "Carvão mineral (t)": 2000}, 50_000, 6000)
    plano = plano_completo(perfil, Premissas(), e.plants)
    assert plano["abatimento_total_t"] <= plano["inventario"]["total_t"] + 1e-6
    assert plano["residual_t"] >= perfil.emissoes_processo_t - 1e-6  # processo não é abatido pelas medidas
    comp = plano["compensacao"]
    assert comp["creditos_comprados_t"] <= comp["creditos_disponiveis_t"] + 1e-6


# ---------------------------------------------------------------- mercados regionais
def test_mercado_respeita_oferta_e_capacidade():
    from market_sim import LHV_REF, ParametrosMercado, simular
    r = simular(ParametrosMercado(anos=6))
    oferta_t = r["oferta"]["Biomassa (t/ano)"].sum()
    for _, linha in r["anual"].iterrows():
        assert linha["Biomassa processada (t)"] <= oferta_t + 1
        assert linha["Biomassa processada (t)"] <= linha["Capacidade instalada (t/ano)"] * 1.0001 + 1
    cl = r["clusters"]
    assert (cl["Suprido (GJ)"] <= cl["Demanda liberada (GJ)"] + 1).all()
    # preço de equilíbrio nunca acima da disposição a pagar de quem é atendido
    atendidos = cl[cl["Suprido (GJ)"] > 1]
    assert (atendidos["Preço de equilíbrio (R$/GJ)"] <= atendidos["Disposição a pagar (R$/GJ)"] + 1e-3).all()


# ---------------------------------------------------------------- pacote de financiamento
def test_pacote_financiamento_consistente():
    import json
    from finance_pack import CondicoesFinanciamento, montar_pacote, relatorio_html
    e = _engine()
    perfil = PerfilIndustria("Teste", -26.30, -48.84, 8000, 680, {"Gás natural (m³)": 1.5e6}, 50_000, 0)
    prem = Premissas()
    plano = plano_completo(perfil, prem, e.plants)
    cond = CondicoesFinanciamento(fracao_financiada=0.7, prazo_anos=8, carencia_anos=1)
    pk = montar_pacote(perfil, prem, plano, cond)
    fc = pk["fluxo_de_caixa"]
    assert abs(sum(l["Amortização (R$)"] for l in fc) - pk["indicadores"]["divida"]) < 1.0  # dívida quitada
    assert "Pacote de financiamento" in relatorio_html(pk)
    json.dumps(pk)  # serializável


# ---------------------------------------------------------------- portfólio ótimo (MILP)
def _medidas_ceramica():
    e = _engine()
    perfil = PerfilIndustria("Cerâmica", -28.67, -49.37, 8000, 680,
                             {"Gás natural (m³)": 12e6, "Carvão mineral (t)": 2000}, 50_000, 6000)
    return plano_completo(perfil, Premissas(), e.plants)["medidas"]


def test_portfolio_respeita_orcamento_e_prazo():
    from portfolio_opt import RestricoesPortfolio, guloso_macc, otimizar
    md = _medidas_ceramica()
    for modular in (True, False):
        r = RestricoesPortfolio(orcamento_total=20e6, orcamento_por_ano=[8e6, 8e6], prazo_limite_meses=24,
                                permitir_modular=modular)
        o = otimizar(md, r)
        assert o["status"] in ("otimo", "limite_tempo")
        assert o["capex_total"] <= 20e6 + 1
        assert all(v <= 8e6 + 1 for v in o["capex_por_ano"])
        assert all(m["Em operação (mês)"] <= 24 for m in o["escolhidas"])
        # nunca pior que seguir a curva de custo com as mesmas restrições
        g = guloso_macc(md, r)
        assert o["reducao_acumulada_t"] >= g["reducao_acumulada_t"] - 1


def test_portfolio_obrigatoria_e_excluida():
    from portfolio_opt import RestricoesPortfolio, otimizar
    md = _medidas_ceramica()
    r = RestricoesPortfolio(orcamento_total=50e6, prazo_limite_meses=36,
                            obrigatorias=["Diesel renovável (HVO) na frota"], excluidas=["Caldeira a biomassa (100–400 °C)"])
    o = otimizar(md, r)
    nomes = [m["Medida"] for m in o["escolhidas"]]
    assert "Diesel renovável (HVO) na frota" in nomes
    assert "Caldeira a biomassa (100–400 °C)" not in nomes


# ---------------------------------------------------------------- perfil individual e remoção
def test_perfil_planilha_ida_e_volta():
    from perfil_industria import exportar_json, ler_arquivo, perfil_do_setor, planilha_modelo
    p = perfil_do_setor("Cerâmica")
    lido, avisos = ler_arquivo("modelo.xlsx", planilha_modelo(p))
    assert lido["ind_setor"] == "Cerâmica" and lido["comb_Gás natural (m³)"] == p["comb_Gás natural (m³)"]
    de_novo, _ = ler_arquivo("perfil.json", exportar_json(lido))
    assert de_novo == lido
    csv = "Mês;Eletricidade (MWh)\n2025-01;600\n2025-02;600\n2025-03;600\n".encode()
    mensal, avisos = ler_arquivo("faturas.csv", csv)
    assert abs(mensal["energy_demand"] - 7200) < 1e-6 and any("anualizados" in a for a in avisos)


def test_rotas_de_remocao_respeitam_requisitos():
    from carbon_removal import DadosRemocao, avaliar_rotas, portfolio_remocao
    d = DadosRemocao(setor="Cerâmica", residual_t=5000, biocarvao_usinas_t=1000, area_agricola_ha=0)
    av = {r["Rota"]: r for r in avaliar_rotas(d)}
    # sem área agrícola, sem parceiro de construção e sem armazenamento geológico: nada é viável
    assert all(r["Potencial (tCO2/ano)"] == 0 for r in av.values())
    d.area_agricola_ha = 1000
    plano = portfolio_remocao(avaliar_rotas(d), 5000, 0)
    assert abs(sum(p["Remoção (tCO2/ano)"] for p in plano) - 5000) < 1e-6   # o que falta vira compra de terceiros
    # biocarvão no solo: 1000 t × 0,5892 × 44/12 × Fperm 0,80 × 0,95 de ciclo de vida
    assert abs(plano[0]["Remoção (tCO2/ano)"] - 1000 * 0.5892 * 44 / 12 * 0.80 * 0.95) < 1


# ---------------------------------------------------------------- dMRV e financiamento
def test_dmrv_cadeia_detecta_alteracao_e_calcula():
    from dmrv import calcular, novo_registro, verificar_cadeia
    livro = []
    novo_registro(livro, "2027-01", "Gás natural (m³)", 100_000, "Fatura/nota fiscal", "fatura.pdf", b"conteudo")
    novo_registro(livro, "2027-01", "Eletricidade da rede (MWh)", 500, "Fatura/nota fiscal")
    novo_registro(livro, "2027-01", "Biocarvão aplicado em solo ou material (t)", 10, "Laudo de laboratório")
    assert verificar_cadeia(livro) == (True, None)
    r = calcular(livro, 0.0385, 12_000, 0, 0.80)
    e1 = 100_000 * 0.0368 * 0.0561
    assert abs(r.loc[0, "Escopo 1 (tCO2e)"] - e1) < 1e-6
    assert abs(r.loc[0, "Remoção por biocarvão (tCO2)"] - 10 * 0.5892 * 44 / 12 * 0.80) < 1e-6
    assert abs(r.loc[0, "Redução realizada (tCO2e)"] - (1000 - e1 - 500 * 0.0385)) < 1e-6
    livro[0]["valor"] = 1.0                     # adulteração
    assert verificar_cadeia(livro) == (False, 0)


def test_financiamento_aderencia_e_estrutura():
    from funding import Projeto, avaliar_fontes, estrutura_capital
    p = Projeto("X", 10e6, {"Caldeira a biomassa (100–400 °C)": 10e6}, 5000, remocao_t_ano=0, rob_anual=200e6)
    fontes = {f["Fonte"]: f for f in avaliar_fontes(p)}
    assert "rota de remoção" in fontes["Pré-venda de créditos de remoção (offtake)"]["O que falta"]
    cap = estrutura_capital(p, 0.15)
    assert abs(sum(f["Valor (R$)"] for f in cap["faixas"]) - 10e6) < 1


# ---------------------------------------------------------------- produtos do biocarvão
def test_produtos_preco_minimo_zera_vpl_e_fluxo_confere():
    from biochar_products import PRODUTOS, Condicoes, avaliar, com_parametros
    c = Condicoes(cinza=0.12)
    for p in PRODUTOS:
        r = avaliar(p, c, simulacoes=0)
        vpl_fluxo = sum(v / (1 + c.taxa) ** t for t, v in enumerate(r["_fluxo"]))
        assert abs(vpl_fluxo - r["VPL (R$)"]) < 1.0                      # fluxo anual e fórmula fechada coincidem
        if p.so_credito:
            r2 = avaliar(p, Condicoes(cinza=0.12, preco_remocao_usd=r["Preço mínimo (US$/t)"]), simulacoes=0)
        else:
            r2 = avaliar(com_parametros(p, preco=(p.preco[0], r["Preço mínimo (US$/t)"], p.preco[2])), c, simulacoes=0)
        assert abs(r2["VPL (R$)"]) < 1.0
        c3 = Condicoes(cinza=0.12, custo_biocarvao_brl=r["Valor que a rota paga por t de biocarvão (R$)"])
        assert abs(avaliar(p, c3, simulacoes=0)["VPL (R$)"]) < 1.0


def test_so_solo_e_concreto_geram_remocao_e_combinacao_respeita_limites():
    from biochar_products import SO_CARBONO, Condicoes, avaliar_todos, melhor_combinacao
    c = Condicoes(custo_biocarvao_brl=300, cinza=0.12)
    assert all((r["Remoção mantida (tCO2/ano)"] > 0) == (r["Produto"] == SO_CARBONO or r["Produto"].startswith("Concreto")) for r in avaliar_todos(c, simulacoes=0))
    m = melhor_combinacao(c, 20e6)
    assert m["itens"] and m["investimento"] <= 20e6
    assert sum(i["Biocarvão (t/ano)"] for i in m["itens"]) <= c.biocarvao_t + 1e-6


# ---------------------------------------------------------------- tecnologias do setor elétrico
def test_fila_trl_e_carbono_das_tecnologias():
    from tecnologias_eletrico import PAISES, TECNOLOGIAS, CondicoesTec, avaliar_tecnologia, fila_trl
    fila = fila_trl()
    meses = [f["Meses até operar em SC"] for f in fila]
    assert meses == sorted(meses) and len(fila) == 8
    av = {t.nome: avaliar_tecnologia(t, CondicoesTec()) for t in TECNOLOGIAS}
    orc = av["Calor residual em eletricidade (ORC)"]
    assert abs(orc["Carbono evitado no Brasil (tCO2e/ano)"] - 7000 * 0.0385) < 1e-6
    bio = av["Biometano de dejetos suínos"]
    assert abs(bio["Carbono evitado no Brasil (tCO2e/ano)"] - 16000 * 330 * 0.0345 * 0.0561) < 1e-6
    nomes = {f["Tecnologia"] for f in fila}
    assert all(p["Produto"] in nomes and p["Link"].startswith("https://") for p in PAISES)


# ---------------------------------------------------------------- faturamento e lucro no TRL 9
def test_retorno_trl9_contas_fecham():
    from biochar_products import Condicoes
    from retorno_trl9 import IR, avaliar_retorno
    from tecnologias_eletrico import CondicoesTec
    linhas = {l["Tecnologia"]: l for l in avaliar_retorno(Condicoes(cinza=0.12, custo_biocarvao_brl=500), CondicoesTec())}
    assert len(linhas) == 8
    b = linhas["Biometano de dejetos suínos"]
    assert abs(b["Lucro líquido (R$/ano)"] - (b["EBITDA (R$/ano)"] - 65e6 / 20) * (1 - IR)) < 1
    assert abs(b["Lucro com a margem de fora (R$/ano)"] - b["Faturamento (R$/ano)"] * 0.163 * (1 - IR)) < 1
    ref = avaliar_retorno(Condicoes(cinza=0.12), CondicoesTec())          # caso de referência: só ficam as que dão lucro
    for l in list(linhas.values()) + ref:
        assert 0 < l["Lucro líquido (R$/ano)"] <= l["EBITDA (R$/ano)"] < l["Faturamento (R$/ano)"]
    assert all(l["Situação no TRL 9"] != "Não fecha" for l in ref)


# ---------------------------------------------------------------- hub de investimento
def test_hub_lucro_temperatura_e_financiamento():
    import hub_descarbonizacao as hub
    c = hub.CondicoesHub()
    linhas = hub.comparar(hub.INDUSTRIAS, c)
    mel = hub.melhores(linhas)
    assert len(mel) == len(hub.INDUSTRIAS)
    for l in linhas:
        ind = next(i for i in hub.INDUSTRIAS if i.nome == l["Indústria"])
        gj = ind.gas_m3_dia * ind.dias * l["Gás substituído"] * hub.PCI_GAS
        assert abs(l["CO2 fóssil evitado (t/ano)"] - gj * hub.FE_GAS) < 1e-6
        assert l["Resíduo"] in ind.residuos and l["Lucro adicional (R$/ano)"] <= l["EBITDA (R$/ano)"]
        if l["Tecnologia"] == "Caldeira a biomassa":                     # caldeira não atende calor acima de 400 °C
            assert abs(l["Gás substituído"] - (1 - ind.frac_alta)) < 1e-9
        assert hub.avaliar(ind, hub.ROTA[l["Tecnologia"]], hub.CondicoesHub(preco_gas_m3=2.0))["EBITDA (R$/ano)"] < l["EBITDA (R$/ano)"]
    f = hub.financiar(mel[0], c)
    partes = f["Não reembolsável (R$)"] + f["Crédito BRDE/BADESC (R$)"] + f["Capital da indústria (R$)"]
    assert abs(partes - f["Investimento + P&D (R$)"]) < 1e-3
    tir = f["TIR da indústria"]
    assert abs(sum(v / (1 + tir) ** t for t, v in enumerate(f["_fluxo"]))) < 1.0
    k = hub.carteira(mel, c, {l["Indústria"]: 2 for l in mel})
    assert k["plantas"] == 12 and abs(k["nao_reembolsavel"] + k["credito"] + k["proprio"] - k["investimento"]) < 1e-2
