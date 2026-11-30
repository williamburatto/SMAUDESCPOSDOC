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
        # créditos de remoção = só carbono estável do biocarvão (fração de C de 58,92%)
        assert abs(p.co2_captured_t - p.biochar_generated_t * 0.5892 * 44 / 12) < 1e-3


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
