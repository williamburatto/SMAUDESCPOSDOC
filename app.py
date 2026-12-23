# -*- coding: utf-8 -*-
import sys
import os

# Adiciona o diretório do app ao sys.path para garantir execução no Streamlit Cloud
app_dir = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
if app_dir not in sys.path:
    sys.path.insert(0, app_dir)

import io
import json
import streamlit as st
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import os
from PIL import Image
from data_sc import CROP_PARAMS, get_sc_dataframe, calculate_potentials
from mas_engine_v5 import MultiAgentSystemEngineSBCE
from decarb_module import (FATOR_EMISSAO_REDE, COMBUSTIVEIS, PerfilIndustria, Premissas, plano_completo)
from finance_pack import CondicoesFinanciamento, montar_pacote, relatorio_html
from portfolio_opt import RestricoesPortfolio, otimizar as otimizar_portfolio, guloso_macc, fronteira_orcamento
from perfil_industria import (perfil_do_setor, ler_arquivo, planilha_modelo, exportar_json,
                              CHAVES as CHAVES_PERFIL, CAMPOS as CAMPOS_PERFIL)
from carbon_removal import SETORES, DadosRemocao, PESOS_PADRAO, avaliar_rotas, portfolio_remocao
from dmrv import (PARAMETROS, FONTES, FPERM_POR_TEMPERATURA, novo_registro, verificar_cadeia, exportar_livro,
                  importar_livro, importar_tabela, importar_clp, calcular, controle_qualidade, dados_exemplo,
                  relatorio_verificador)
from biochar_products import (PRODUTOS as PRODUTOS_BC, MATERIAS_PRIMAS, ETAPAS, FONTES_INOVACAO, SO_CARBONO,
                              Condicoes as CondicoesBC, avaliar_todos, melhor_combinacao, com_parametros,
                              energia_supercapacitor)
from dataclasses import replace as replace_dc
import hub_descarbonizacao as hub
from retorno_trl9 import REFERENCIAS, avaliar_retorno, precos_de_fora
from tecnologias_eletrico import (TECNOLOGIAS, PAISES, CondicoesTec, avaliar_tecnologia, fila_trl,
                                  FATOR_REDE_COMPARACAO)
from funding import Projeto, avaliar_fontes, estrutura_capital, teaser_html
from datetime import date
from decarb_module import custo_conformidade_sbce, CO2_POR_T_BIOCARVAO, FPERM_BIOCARVAO
from market_sim import ParametrosMercado, clusters_padrao, simular as simular_mercados, POLOS


# Idioma e Dicionário de Traduções (PT, EN, ES)
if 'selected_lang' not in st.session_state:
    st.session_state['selected_lang'] = "Português Brasileiro"

selected_lang = st.sidebar.selectbox("Idioma / Language / Idioma:", ["Português Brasileiro", "English", "Español"], index=0, key="lang_selector")
lang_code = "PT" if "Português" in selected_lang else ("EN" if "English" in selected_lang else "ES")

T_dict = {
    "PT": {
        "title": "Sistema Multiagente para Descarbonização e Geração de Eletricidade em Santa Catarina",
        "subtitle": "🏛️ PPGEEL - Laboratório de Inteligência Computacional (LIC) | campus Joinville",
        "intro": "Esta plataforma computacional simula um **Sistema Multiagente (MAS)** que integra dados de produtividade agrícola do IBGE, potencial elétrico, de descarbonização por pirólise de resíduos agrícolas e a regulação do **SBCE (Sistema Brasileiro de Comércio de Emissões)**.",
        "sidebar_params": "⚙️ Parâmetros da Simulação",
        "sidebar_collect_rate": "Taxa de Coleta/Aproveitamento de Resíduos",
        "sidebar_collect_help": "Fração dos resíduos agrícolas que podem ser coletados e transportados para as usinas.",
        "sidebar_prices": "💰 Preços de Mercado",
        "sidebar_biomass_price": "Preço da Biomassa (R$/tonelada)",
        "sidebar_biomass_help": "Preço pago aos agricultores/cooperativas pelos resíduos agrícolas.",
        "sidebar_elec_price": "Preço de Venda da Energia (R$/MWh)",
        "sidebar_elec_help": "Tarifa de venda da energia elétrica renovável gerada pelas usinas.",
        "sidebar_regulation": "🏛️ Regulação do Mercado SBCE",
        "sidebar_sbce_phase": "Fase de Regulação do SBCE",
        "sidebar_sbce_help": "Seleciona as regras e o preço de mercado associados ao Sistema Brasileiro de Comércio de Emissões.",
        "tab_dashboard": "📊 Dashboard Geral SC",
        "tab_mapping": "🗺️ Mapeamento de Potenciais",
        "tab_historical": "📈 Análise Histórica 2020-2024",
        "tab_siting": "📍 Localização Ótima de Usinas",
        "tab_logistics": "🚚 Rotas Logísticas & Escoamento",
        "tab_mas": "🤖 Mercado Multiagente (MAS)",
        "tab_sbce": "🏛️ Regulação SBCE & Leilão",
        "tab_advantages": "💰 Vantagens Financeiras",
        "tab_financing": "🏦 Modelos de Financiamento",
        "tab_pyrolysis": "🔥 Tecnologias de Pirólise",
        "tab_consortium": "🤝 Consórcio Indústria-Cooperativa",
        "tab_calculator": "🏭 Calculadora Industrial",
        "tab_removal": "🪨 Remoção de Carbono",
        "tab_hub": "🤝 Hub de Investimento SC",
        "tab_products": "⚡ Tecnologias para o Setor Elétrico",
        "tab_dmrv": "📡 dMRV",
        "tab_funding": "💼 Financiamento e Investidores",
        "tab_markets": "🌐 Mercados Regionais",
        "tab_articles": "📚 Grounding Científico (Artigos)",
        "map_base_sc_label": "Selecione o Mapa Base de SC",
        "map_base_sc_log_label": "Selecione o Mapa Base de SC (Logística)",
        "map_base_webp": "Mapa Anexado (Local - WebP)",
        "map_base_pdf": "Mapa Rodoviário Anexado (Local - PDF)",
        "map_base_geopandas": "Vetorizado Georreferenciado (GeoPandas Offline)",
        "map_base_wikimedia": "Vetorizado (Wikimedia)",
        "map_base_none": "Sem Mapa de Fundo",
        "pot_elec_title": "⚡ Potencial Elétrico - {} (MWh)",
        "pot_elec_label": "Potencial Elétrico (MWh)",
        "pot_decarb_title": "🍃 Potencial de Descarbonização - {} (tCO2eq)",
        "pot_decarb_label": "Capacidade de Captura (tCO2eq)"
    },
    "EN": {
        "title": "Multi-Agent System for Decarbonization and Electricity Generation in Santa Catarina",
        "subtitle": "🏛️ PPGEEL - Computational Intelligence Laboratory (LIC) | Joinville Campus",
        "intro": "This computational platform simulates a **Multi-Agent System (MAS)** that integrates IBGE agricultural productivity data, electricity potential, pyrolysis-based carbon capture, and **SBCE (Brazilian Carbon Market)** regulations.",
        "sidebar_params": "⚙️ Simulation Parameters",
        "sidebar_collect_rate": "Residue Collection/Utilization Rate",
        "sidebar_collect_help": "Fraction of agricultural residue collected and transported to power plants.",
        "sidebar_prices": "💰 Market Prices",
        "sidebar_biomass_price": "Biomass Price (R$/ton)",
        "sidebar_biomass_help": "Price paid to farmers/cooperatives for agricultural residue.",
        "sidebar_elec_price": "Electricity Sale Price (R$/MWh)",
        "sidebar_elec_help": "Sale tariff of renewable electricity generated by the plants.",
        "sidebar_regulation": "🏛️ SBCE Market Regulation",
        "sidebar_sbce_phase": "SBCE Regulation Phase",
        "sidebar_sbce_help": "Selects market rules and prices associated with the Brazilian Emissions Trading System.",
        "tab_dashboard": "📊 SC General Dashboard",
        "tab_mapping": "🗺️ Potential Mapping",
        "tab_historical": "📈 Historical Analysis 2020-2024",
        "tab_siting": "📍 Optimal Plant Siting",
        "tab_logistics": "🚚 Logistics Routes & Offtake",
        "tab_mas": "🤖 Multi-Agent Market (MAS)",
        "tab_sbce": "🏛️ SBCE Regulation & Auction",
        "tab_advantages": "💰 Financial Advantages",
        "tab_financing": "🏦 Financing Models",
        "tab_pyrolysis": "🔥 Pyrolysis Technologies",
        "tab_consortium": "🤝 Industry-Cooperative Consortium",
        "tab_calculator": "🏭 Industrial Calculator",
        "tab_removal": "🪨 Carbon Removal",
        "tab_hub": "🤝 SC Investment Hub",
        "tab_products": "⚡ Power Sector Technologies",
        "tab_dmrv": "📡 dMRV",
        "tab_funding": "💼 Funding & Investors",
        "tab_markets": "🌐 Regional Markets",
        "tab_articles": "📚 Scientific Grounding (Papers)",
        "map_base_sc_label": "Select SC Base Map",
        "map_base_sc_log_label": "Select SC Base Map (Logistics)",
        "map_base_webp": "Attached Map (Local - WebP)",
        "map_base_pdf": "Attached Road Map (Local - PDF)",
        "map_base_geopandas": "Georeferenced Vector (GeoPandas Offline)",
        "map_base_wikimedia": "Vector Map (Wikimedia)",
        "map_base_none": "No Background Map",
        "pot_elec_title": "⚡ Electrical Potential - {} (MWh)",
        "pot_elec_label": "Electrical Potential (MWh)",
        "pot_decarb_title": "🍃 Decarbonization Potential - {} (tCO2eq)",
        "pot_decarb_label": "Capture Capacity (tCO2eq)"
    },
    "ES": {
        "title": "Sistema Multiagente para la Descarbonización y Generación de Electricidad en Santa Catarina",
        "subtitle": "🏛️ PPGEEL - Laboratorio de Inteligencia Computacional (LIC) | Campus Joinville",
        "intro": "Esta plataforma computacional simula un **Sistema Multiagente (MAS)** que integra datos de productividad agrícola del IBGE, potencial eléctrico, descarbonización por pirólisis de residuos agrícolas y la regulación del **SBCE (Sistema Brasileño de Comercio de Emisiones)**.",
        "sidebar_params": "⚙️ Parámetros de Simulación",
        "sidebar_collect_rate": "Tasa de Recolección/Aprovechamiento de Residuos",
        "sidebar_collect_help": "Fracción de residuos agrícolas recolectados y transportados a las plantas.",
        "sidebar_prices": "💰 Precios de Mercado",
        "sidebar_biomass_price": "Precio de la Biomasa (R$/tonelada)",
        "sidebar_biomass_help": "Precio pagado a los agricultores/cooperativas por los residuos agrícolas.",
        "sidebar_elec_price": "Precio de Venta de la Energía (R$/MWh)",
        "sidebar_elec_help": "Tarifa de venta de la energía eléctrica renovable generada por las plantas.",
        "sidebar_regulation": "🏛️ Regulación del Mercado SBCE",
        "sidebar_sbce_phase": "Fase de Regulación de SBCE",
        "sidebar_sbce_help": "Selecciona las reglas y el precio de mercado asociados al Sistema Brasileño de Comercio de Emisiones.",
        "tab_dashboard": "📊 Tablero General SC",
        "tab_mapping": "🗺️ Mapeo de Potenciales",
        "tab_historical": "📈 Análisis Histórico 2020-2024",
        "tab_siting": "📍 Ubicación Óptima de Plantas",
        "tab_logistics": "🚚 Rutas Logísticas y Escurrimiento",
        "tab_mas": "🤖 Mercado Multiagente (MAS)",
        "tab_sbce": "🏛️ Regulación SBCE y Subasta",
        "tab_advantages": "💰 Ventajas Financieras",
        "tab_financing": "🏦 Modelos de Financiamiento",
        "tab_pyrolysis": "🔥 Tecnologías de Pirólisis",
        "tab_consortium": "🤝 Consorcio Industria-Cooperativa",
        "tab_calculator": "🏭 Calculadora Industrial",
        "tab_removal": "🪨 Remoción de Carbono",
        "tab_hub": "🤝 Hub de Inversión SC",
        "tab_products": "⚡ Tecnologías para el Sector Eléctrico",
        "tab_dmrv": "📡 dMRV",
        "tab_funding": "💼 Financiamiento e Inversores",
        "tab_markets": "🌐 Mercados Regionales",
        "tab_articles": "📚 Grounding Científico (Artículos)",
        "map_base_sc_label": "Seleccione el Mapa Base de SC",
        "map_base_sc_log_label": "Seleccione el Mapa Base de SC (Logística)",
        "map_base_webp": "Mapa Adjunto (Local - WebP)",
        "map_base_pdf": "Mapa de Carreteras Adjunto (Local - PDF)",
        "map_base_geopandas": "Vectorial Georreferenciado (GeoPandas Offline)",
        "map_base_wikimedia": "Mapa Vectorial (Wikimedia)",
        "map_base_none": "Sin Mapa de Fondo",
        "pot_elec_title": "⚡ Potencia Eléctrica - {} (MWh)",
        "pot_elec_label": "Potencia Eléctrica (MWh)",
        "pot_decarb_title": "🍃 Potencia de Descarbonización - {} (tCO2eq)",
        "pot_decarb_label": "Capacidad de Captura (tCO2eq)"
    }
}

def _(key):
    return T_dict[lang_code].get(key, T_dict["PT"].get(key, key))



def add_sc_background_to_fig(fig, fill_color="rgba(240, 240, 240, 0.7)", line_color="rgba(100, 100, 100, 0.5)"):
    # Coordenadas do contorno de Santa Catarina
    sc_coords = [
        (-53.8, -26.2), (-53.0, -26.2), (-52.0, -26.1), (-51.0, -26.1), (-50.0, -26.2), 
        (-49.5, -26.0), (-49.0, -25.9), (-48.5, -26.0), (-48.5, -26.3), (-48.6, -27.0), 
        (-48.4, -27.59), (-48.6, -28.3), (-49.0, -29.3), (-49.7, -29.3), (-50.0, -29.0), 
        (-50.5, -28.2), (-51.2, -27.6), (-51.5, -27.5), (-52.0, -27.3), (-52.5, -27.2), 
        (-53.0, -27.2), (-53.5, -27.2), (-53.8, -27.2), (-53.8, -26.2)
    ]
    xs = [c[0] for c in sc_coords]
    ys = [c[1] for c in sc_coords]
    
    sc_trace = go.Scatter(
        x=xs, y=ys,
        fill="toself",
        fillcolor=fill_color,
        line=dict(color=line_color, width=1.5),
        hoverinfo="none",
        showlegend=False,
        name="Contorno de SC"
    )
    fig.add_trace(sc_trace)
    # Reordenar para colocar o contorno no fundo
    fig.data = (fig.data[-1],) + fig.data[:-1]
    return fig

def clean_layout_and_add_sc_bg(fig, fill_color="rgba(240, 240, 240, 0.7)", line_color="rgba(100, 100, 100, 0.5)"):
    fig.update_layout(
        xaxis=dict(
            showgrid=False,
            zeroline=False,
            showticklabels=False,
            title="",
            range=[-54.2, -48.0]
        ),
        yaxis=dict(
            showgrid=False,
            zeroline=False,
            showticklabels=False,
            title="",
            range=[-29.6, -25.6]
        ),
        margin=dict(l=0, r=0, t=30, b=0)
    )
    return add_sc_background_to_fig(fig, fill_color, line_color)


# Ícone da aba: o símbolo da UDESC (recorte quadrado das duas formas verde e vermelha do logo)
def _icone_udesc():
    from PIL import Image
    base = os.path.dirname(os.path.abspath(__file__))
    for nome in ("assets/udesc_joinville.png", "udesc_joinville.png"):
        caminho = os.path.join(base, nome)
        if os.path.exists(caminho):
            try:
                logo = Image.open(caminho).convert("RGBA")
                rgb = np.asarray(logo.convert("RGB")).astype(int)
                ys, xs = np.where(rgb.max(axis=2) - rgb.min(axis=2) > 60)   # pixels coloridos = símbolo
                if len(xs) == 0:
                    return logo
                cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
                lado = max(xs.max() - xs.min(), ys.max() - ys.min()) * 1.2
                return logo.crop((int(cx - lado / 2), int(cy - lado / 2), int(cx + lado / 2), int(cy + lado / 2)))
            except Exception:
                return None
    return None


# Configurações da página Streamlit
st.set_page_config(
    page_title="Sistema Multiagente - SBCE & Biomassa SC",
    page_icon=_icone_udesc(),
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inicialização segura do session_state para persistência entre abas
if 'linha_selecionada' not in st.session_state:
    st.session_state['linha_selecionada'] = "BNDES Fundo Clima"
if 'capex_financiado' not in st.session_state:
    st.session_state['capex_financiado'] = 3000000
if 'prazo_comercial' not in st.session_state:
    st.session_state['prazo_comercial'] = 15.0


# Função para carregar imagem de forma segura (Local -> URL Fallback -> SVG Fallback)
def get_udesc_logo_image():
    local_paths = ["Udesc_Logo.jpg", "Marca UDESC.jpg", "Marca PPGEEL UDESC.jpg", "Udesc_Logo.png"]
    for path in local_paths:
        if os.path.exists(path):
            try:
                img = Image.open(path)
                target_height = 96
                aspect_ratio = img.width / img.height
                target_width = int(target_height * aspect_ratio)
                img_resized = img.resize((target_width, target_height), Image.Resampling.LANCZOS)
                return img_resized
            except Exception:
                return path
    return "https://upload.wikimedia.org/wikipedia/commons/thumb/b/b8/Logotipo_da_UDESC.svg/320px-Logotipo_da_UDESC.svg.png"

def get_sc_flag_image():
    local_paths = ["Bandeira do Estado de Santa Catarina.jpg", "Bandeira.png"]
    for path in local_paths:
        if os.path.exists(path):
            try:
                img = Image.open(path)
                target_height = 96
                aspect_ratio = img.width / img.height
                target_width = int(target_height * aspect_ratio)
                img_resized = img.resize((target_width, target_height), Image.Resampling.LANCZOS)
                return img_resized
            except Exception:
                return path
    return "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1a/Bandeira_de_Santa_Catarina.svg/320px-Bandeira_de_Santa_Catarina.svg.png"

def get_local_map_base64():
    import base64
    local_filenames = [
        "mapa-municípal-do-estado-de-santa-catarina-nome dos municipios.webp",
        "mapa_municipal_sc.webp",
        "mapa.webp",
        "mapa-municípal-do-estado-de-santa-catarina-nome dos municipios.jpg",
        "mapa_municipal_sc.jpg",
        "mapa.jpg",
        "mapa-municípal-do-estado-de-santa-catarina-nome dos municipios.png"
    ]
    for filename in local_filenames:
        if os.path.exists(filename):
            try:
                with open(filename, "rb") as f:
                    data = f.read()
                encoded = base64.b64encode(data).decode("utf-8")
                ext = os.path.splitext(filename)[1].lower()
                mime = "image/webp" if ext == ".webp" else ("image/png" if ext == ".png" else "image/jpeg")
                return f"data:{mime};base64,{encoded}"
            except Exception:
                pass
    return None

def get_pdf_map_base64():
    import base64
    import subprocess
    local_filenames = [
        "Mapa_Rodoviário_Santa_Catarina.pdf",
        "mapa_rodoviario_santa_catarina.pdf",
        "Mapa_Rodoviario_Santa_Catarina.pdf",
        "mapa_rodoviário_santa_catarina.pdf"
    ]
    for filename in local_filenames:
        if os.path.exists(filename):
            try:
                out_prefix = "temp_pdf_map_page"
                if os.path.exists(out_prefix + "-1.png"):
                    os.remove(out_prefix + "-1.png")
                cmd = ["pdftoppm", "-png", "-r", "150", "-f", "1", "-l", "1", filename, out_prefix]
                subprocess.run(cmd, check=True, capture_output=True)
                png_path = out_prefix + "-1.png"
                if os.path.exists(png_path):
                    with open(png_path, "rb") as f:
                        data = f.read()
                    encoded = base64.b64encode(data).decode("utf-8")
                    try:
                        os.remove(png_path)
                    except Exception:
                        pass
                    return f"data:image/png;base64,{encoded}"
            except Exception:
                pass
    return None





# Imagens embarcadas via Base64 SVG (100% de confiabilidade offline)
UDESC_TEXT_BASE64 = 'data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAxMjAgNDAiIHdpZHRoPSIxMjAiIGhlaWdodD0iNDAiPgogIDx0ZXh0IHg9IjYwIiB5PSIyOCIgZm9udC1mYW1pbHk9IidNb250c2VycmF0JywgJ0hlbHZldGljYScsICdBcmlhbCcsIHNhbnMtc2VyaWYiIGZvbnQtd2VpZ2h0PSI5MDAiIGZvbnQtc2l6ZT0iMjgiIGZpbGw9IiMwNDZBMzgiIHRleHQtYW5jaG9yPSJtaWRkbGUiIGxldHRlci1zcGFjaW5nPSIxIj5VREVTQzwvdGV4dD4KPC9zdmc+'
UDESC_LOGO_BASE64 = UDESC_TEXT_BASE64 # fallback
SC_FLAG_BASE64 = "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAxNTAgMTAwIiB3aWR0aD0iMTUwIiBoZWlnaHQ9IjEwMCI+CiAgPCEtLSBCYWNrZ3JvdW5kIFN0cmlwZXMgKFJlZC1XaGl0ZS1SZWQpIC0tPgogIDxyZWN0IHg9IjAiIHk9IjAiIHdpZHRoPSIxNTAiIGhlaWdodD0iMzMuMyIgZmlsbD0iI0RBMjkxQyIvPgogIDxyZWN0IHg9IjAiIHk9IjMzLjMiIHdpZHRoPSIxNTAiIGhlaWdodD0iMzMuNCIgZmlsbD0iI0ZGRkZGRiIvPgogIDxyZWN0IHg9IjAiIHk9IjY2LjciIHdpZHRoPSIxNTAiIGhlaWdodD0iMzMuMyIgZmlsbD0iI0RBMjkxQyIvPgogIAogIDwhLS0gR3JlZW4gUmhvbWJ1cyBpbiB0aGUgY2VudGVyIC0tPgogIDxwb2x5Z29uIHBvaW50cz0iNzUsMTIgMTM1LDUwIDc1LDg4IDE1LDUwIiBmaWxsPSIjODRCRDAwIi8+CiAgCiAgPCEtLSBTaW1wbGlmaWVkIENvYXQgb2YgQXJtcyBpbiB0aGUgY2VudGVyIC0tPgogIDxwb2x5Z29uIHBvaW50cz0iNzUsMzIgNzgsNDIgODgsNDIgODAsNDggODMsNTggNzUsNTIgNjcsNTggNzAsNDggNjIsNDIgNzIsNDIiIGZpbGw9IiNFQUFBMDAiIHN0cm9rZT0iI0ZGRkZGRiIgc3Ryb2tlLXdpZHRoPSIxIi8+CiAgPHBhdGggZD0iTSA3MywzMSBDIDczLDI2IDc3LDI2IDc3LDMxIFoiIGZpbGw9IiNEQTI5MUMiLz4KICA8Y2lyY2xlIGN4PSI3NSIgY3k9IjUwIiByPSI4IiBmaWxsPSIjNUM3NjhEIiBzdHJva2U9IiNGRkZGRkYiIHN0cm9rZS13aWR0aD0iMC43Ii8+CiAgPHBhdGggZD0iTSA1NSw2MiBRIDc1LDY4IDk1LDYyIEwgOTIsNjYgUSA3NSw3MSA1OCw2NiBaIiBmaWxsPSIjREEyOTFDIi8+CiAgPHRleHQgeD0iNzUiIHk9IjY1LjUiIGZvbnQtZmFtaWx5PSJIZWx2ZXRpY2EsIEFyaWFsLCBzYW5zLXNlcmlmIiBmb250LXdlaWdodD0iYm9sZCIgZm9udC1zaXplPSIzIiBmaWxsPSIjRkZGRkZGIiB0ZXh0LWFuY2hvcj0ibWlkZGxlIj5TQU5UQSBDQVRBUklOQTwvdGV4dD4KPC9zdmc+"

# Cabeçalho Institucional — marcas oficiais, conforme https://www.udesc.br/cct/ppgeel
# Somente duas marcas: UDESC Joinville e PPGEEL. Os arquivos ficam em assets/.
# Caso contrário, as imagens são carregadas diretamente do portal da UDESC.
MARCA_UDESC_URL = "https://www.udesc.br/templates/portal_centro/imagens/assinatura.png"
MARCA_PPGEEL_URL = "https://www.udesc.br/arquivos/cct/imagens/PPGEEL___Banner_17570120522793_709.png"


def _fonte_imagem(arquivos_locais, url):
    """Retorna a imagem local embutida em base64 (se existir) ou a URL oficial."""
    import base64
    for nome in arquivos_locais:
        caminho = os.path.join(app_dir, nome)
        if os.path.exists(caminho):
            ext = os.path.splitext(nome)[1].lower().lstrip(".")
            mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
            with open(caminho, "rb") as f:
                return f"data:{mime};base64," + base64.b64encode(f.read()).decode("utf-8")
    return url


src_udesc = _fonte_imagem(["assets/udesc_joinville.png", "udesc_joinville.png"], MARCA_UDESC_URL)
src_ppgeel = _fonte_imagem(["assets/ppgeel_logo.png", "ppgeel_logo.png"], MARCA_PPGEEL_URL)
img_bandeira_sc = _fonte_imagem(["assets/bandeira_sc.png", "bandeira_sc.png"], SC_FLAG_BASE64)  # bandeira oficial; SVG como reserva

st.markdown(f"""
<div style="display:flex; flex-wrap:wrap; align-items:center; gap:28px; padding:8px 0 12px 0;
            border-bottom:1px solid rgba(128,128,128,0.25); margin-bottom:8px;">
  <a href="https://www.udesc.br/" target="_blank" rel="noopener">
    <img src="{src_udesc}" alt="Universidade do Estado de Santa Catarina — UDESC"
         style="height:90px; width:auto; object-fit:contain;">
  </a>
  <a href="https://www.udesc.br/cct/ppgeel" target="_blank" rel="noopener">
    <img src="{src_ppgeel}" alt="Programa de Pós-Graduação em Engenharia Elétrica — PPGEEL/UDESC"
         style="height:90px; width:auto; max-width:100%; object-fit:contain;">
  </a>
</div>
""", unsafe_allow_html=True)

st.title(_("title"))
st.markdown(f"🏛️ **{_('subtitle')}**")

st.markdown("""
Esta plataforma computacional simula um **Sistema Multiagente (MAS)** que integra dados de produtividade agrícola do IBGE, 
potencial elétrico, de descarbonização por pirólise de resíduos agrícolas e a regulação do **SBCE (Sistema Brasileiro de Comércio de Emissões)**.
""")

# Barra Lateral - Parâmetros da Simulação e do Mercado
st.sidebar.header(_("sidebar_params"))

collect_rate = st.sidebar.slider(
    _("sidebar_collect_rate"),
    min_value=0.05, max_value=1.00, value=0.20, step=0.05,
    help=_("sidebar_collect_help")
)

st.sidebar.header(_("sidebar_prices"))
biomass_price = st.sidebar.slider(
    _("sidebar_biomass_price"),
    min_value=50.0, max_value=300.0, value=150.0, step=10.0,
    help=_("sidebar_biomass_help")
)

electricity_price = st.sidebar.slider(
    _("sidebar_elec_price"),
    min_value=300.0, max_value=800.0, value=550.0, step=25.0,
    help=_("sidebar_elec_help")
)

st.sidebar.header(_("sidebar_regulation"))
sbce_mode = st.sidebar.selectbox(
    _("sidebar_sbce_phase"),
    ["Alocação Gratuita", "Leilão por Consignação", "Leilão Tradicional"],
    index=1,
    help=_("sidebar_sbce_help")
)
aplicar_limiares = st.sidebar.checkbox(
    "Aplicar limiares da Lei 15.042/2024 (cotas só acima de 25 mil tCO2e/ano)", value=True,
    help="Desmarque para o modo ilustrativo, em que todas as indústrias simuladas pagam conformidade."
)

# Inicializa o motor multiagente com o modo SBCE ativo
@st.cache_data
def run_mas_engine(collect_rate, biomass_price, electricity_price, sbce_mode, aplicar_limiares=True):
    engine = MultiAgentSystemEngineSBCE(
        collect_rate=collect_rate,
        biomass_price=biomass_price,
        electricity_price=electricity_price,
        sbce_mode=sbce_mode,
        apply_legal_thresholds=aplicar_limiares
    )
    engine.run_simulation()
    return engine

engine = run_mas_engine(collect_rate, biomass_price, electricity_price, sbce_mode, aplicar_limiares)
df_plants, df_industries = engine.get_summary_df()
# Média residencial considerada: 166 kWh/mês = ~2.0 MWh/ano por residência
df_plants["Residências Abastecidas (Média/ano)"] = df_plants["Eletricidade (MWh)"] / 2.0
cols = list(df_plants.columns)
idx = cols.index("Eletricidade (MWh)")
cols.insert(idx + 1, cols.pop(cols.index("Residências Abastecidas (Média/ano)")))
df_plants = df_plants[cols]

# Preço do carbono dinâmico baseado na regulação selecionada
carbon_price_display = engine.carbon_price

# Obtenção de dados de SC para os mapas
df_sc = get_sc_dataframe()
df_sc_potentials = calculate_potentials(df_sc, collect_rate=collect_rate)

# Layout de Abas principais (Multilingue)
(tab_dashboard, tab_mapping, tab_historical, tab_siting, tab_logistics, tab_mas, 
 tab_sbce, tab_advantages, tab_financing, tab_consortium, tab_pyrolysis, tab_calculator, tab_removal, tab_hub, tab_products, tab_dmrv, tab_funding, tab_markets,
 tab_articles) = st.tabs([
    _("tab_dashboard"), 
    _("tab_mapping"), 
    _("tab_historical"),
    _("tab_siting"),
    _("tab_logistics"),
    _("tab_mas"), 
    _("tab_sbce"),
    _("tab_advantages"),
    _("tab_financing"),
    _("tab_consortium"),
    _("tab_pyrolysis"),
    _("tab_calculator"), 
    _("tab_removal"),
    _("tab_hub"),
    _("tab_products"),
    _("tab_dmrv"),
    _("tab_funding"),
    _("tab_markets"),
    _("tab_articles")
])

# ==================== ABA 1: DASHBOARD GERAL ====================
with tab_dashboard:
    st.header("📈 Panorama Geral de Santa Catarina")
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(
            label="Total de Resíduos Gerados",
            value=f"{df_sc_potentials['Residuo_Total_t'].sum() / 1000:.1f} mil toneladas"
        )
    with col2:
        st.metric(
            label="Resíduos Aproveitados",
            value=f"{df_sc_potentials['Residuo_Coletado_t'].sum() / 1000:.1f} mil toneladas",
            delta=f"{collect_rate*100:.0f}% de taxa de coleta"
        )
    with col3:
        st.metric(
            label="Potencial Elétrico Total",
            value=f"{df_sc_potentials['PE_Total_MWh'].sum() / 1000:.1f} GWh/ano"
        )
    with col4:
        st.metric(
            label="Capacidade de Descarbonização",
            value=f"{df_sc_potentials['PD_Total_tCO2eq'].sum():,.0f} tCO2eq/ano"
        )

    st.subheader("🌾 Distribuição do Potencial de Resíduos por Cultura Agrícola")
    res_crop_totals = {}
    pe_crop_totals = {}
    pd_crop_totals = {}
    
    for crop in CROP_PARAMS:
        res_crop_totals[crop] = df_sc_potentials[f"{crop}_Residuo_Coletado"].sum()
        pe_crop_totals[crop] = df_sc_potentials[f"{crop}_PE_MWh"].sum()
        pd_crop_totals[crop] = df_sc_potentials[f"{crop}_PD_tCO2eq"].sum()
        
    df_totals = pd.DataFrame({
        "Cultura": list(CROP_PARAMS.keys()),
        "Resíduo Coletado (t)": list(res_crop_totals.values()),
        "Potencial Elétrico (MWh)": list(pe_crop_totals.values()),
        "Descarbonização (tCO2eq)": list(pd_crop_totals.values())
    })
    
    fig_res = px.bar(
        df_totals, x="Cultura", y="Resíduo Coletado (t)", 
        title="Volume de Resíduos Disponíveis para Pirólise",
        color="Cultura", color_discrete_sequence=px.colors.qualitative.Pastel
    )
    st.plotly_chart(fig_res, use_container_width=True)
    
    st.subheader("🏆 Maiores Municípios Produtores de Biomassa e Seus Potenciais")
    df_top_sc = df_sc_potentials.sort_values(by="Residuo_Total_t", ascending=False)[
        ["municipio", "regiao", "Residuo_Total_t", "PE_Total_MWh", "PD_Total_tCO2eq"]
    ].rename(columns={
        "municipio": "Município",
        "regiao": "Região",
        "Residuo_Total_t": "Produção de Resíduos (t)",
        "PE_Total_MWh": "Potencial Elétrico (MWh)",
        "PD_Total_tCO2eq": "Descarbonização (tCO2eq)"
    })
    st.dataframe(df_top_sc, use_container_width=True, hide_index=True)


# ==================== ABA 2: MAPEAMENTO DE POTENCIAIS ====================
with tab_mapping:
    st.header("🗺️ Mapeamento Espacial de Santa Catarina")
    st.markdown("""
    Os mapas de calor abaixo mostram a distribuição espacial de produtividade, resíduos, 
    potencial elétrico e potencial de descarbonização em SC por município, condizendo com os mapas de referência anexados.
    """)
    
    selected_crop = st.selectbox("Escolha a Cultura Agrícola para Mapeamento", list(CROP_PARAMS.keys()))
    col_map1, col_map2 = st.columns(2)
    
    with col_map1:
        st.subheader(_("pot_elec_title").format(selected_crop))
        fig_map_pe = px.scatter(
            df_sc_potentials, x="lon", y="lat",
            size=f"{selected_crop}_PE_MWh" if df_sc_potentials[f"{selected_crop}_PE_MWh"].sum() > 0 else None,
            color=f"{selected_crop}_PE_MWh",
            hover_name="municipio",
            hover_data=["regiao", f"{selected_crop}_Residuo_Coletado", f"{selected_crop}_PE_MWh"],
            color_continuous_scale="Viridis",
            labels={f"{selected_crop}_PE_MWh": _("pot_elec_label")}
        )
        fig_map_pe = clean_layout_and_add_sc_bg(fig_map_pe)
        st.plotly_chart(fig_map_pe, use_container_width=True)
        
    with col_map2:
        st.subheader(_("pot_decarb_title").format(selected_crop))
        fig_map_pd = px.scatter(
            df_sc_potentials, x="lon", y="lat",
            size=f"{selected_crop}_PD_tCO2eq" if df_sc_potentials[f"{selected_crop}_PD_tCO2eq"].sum() > 0 else None,
            color=f"{selected_crop}_PD_tCO2eq",
            hover_name="municipio",
            hover_data=["regiao", f"{selected_crop}_Residuo_Coletado", f"{selected_crop}_PD_tCO2eq"],
            color_continuous_scale="Greens",
            labels={f"{selected_crop}_PD_tCO2eq": _("pot_decarb_label")}
        )
        fig_map_pd = clean_layout_and_add_sc_bg(fig_map_pd)
        st.plotly_chart(fig_map_pd, use_container_width=True)


# ==================== ABA 3: LOCALIZAÇÃO ÓTIMA ====================

# ==================== ABA 3: ANÁLISE HISTÓRICA 2020-2024 (NOVA ABA) ====================
with tab_historical:
    st.header("📈 Análise Histórica do Potencial de Descarbonização (2020 - 2024)")
    st.markdown("""
    Esta seção analisa a evolução temporal do potencial de descarbonização em Santa Catarina, 
    de acordo com os mapeamentos secretos de 2020 a 2024 das diferentes culturas agrícolas: **Arroz, Soja, Milho e Trigo** [120, 133].
    Observe como a expansão das culturas e as flutuações anuais impactam diretamente a capacidade de captura estável de carbono.
    """)

    # Banco de dados histórico (PAM/IBGE correspondente aos mapas anexados)
    years = [2020, 2021, 2022, 2023, 2024]
    hist_data = {
        "Ano": years,
        "Arroz": [259000, 270000, 255000, 274000, 248000],
        "Soja": [379000, 402000, 363000, 426000, 450000],
        "Milho": [326000, 307000, 314000, 295000, 264000],
        "Trigo": [32000, 60000, 69000, 62000, 73000]
    }
    df_hist = pd.DataFrame(hist_data)
    df_melted = df_hist.melt(id_vars=["Ano"], var_name="Cultura", value_name="Potencial (tCO2eq/ano)")

    # Layout de Gráficos
    col_hist_chart1, col_hist_chart2 = st.columns(2)
    
    with col_hist_chart1:
        st.subheader("📊 Trajetória Anual do Potencial por Cultura")
        fig_hist_line = px.line(
            df_melted, x="Ano", y="Potencial (tCO2eq/ano)", color="Cultura", markers=True,
            title="Evolução Temporal do Potencial de Descarbonização (tCO2eq/ano)",
            color_discrete_sequence=px.colors.qualitative.Dark2,
            labels={"Ano": "Ano de Safra", "Potencial (tCO2eq/ano)": "Redução (tCO2eq/ano)"}
        )
        fig_hist_line.update_layout(xaxis=dict(type='linear', tickmode='linear', tick0=2020, dtick=1))
        st.plotly_chart(fig_hist_line, use_container_width=True)

    with col_hist_chart2:
        st.subheader("⛰️ Potencial de Descarbonização Acumulado (SC)")
        fig_hist_area = px.area(
            df_melted, x="Ano", y="Potencial (tCO2eq/ano)", color="Cultura",
            title="Capacidade Total de Captura de Carbono em Solo por Ano em SC",
            color_discrete_sequence=px.colors.qualitative.Dark2,
            labels={"Ano": "Ano de Safra", "Potencial (tCO2eq/ano)": "Redução Total (tCO2eq/ano)"}
        )
        fig_hist_area.update_layout(xaxis=dict(type='linear', tickmode='linear', tick0=2020, dtick=1))
        st.plotly_chart(fig_hist_area, use_container_width=True)

    # Painel de Detalhes e Grounding das Culturas
    st.subheader("🔍 Detalhamento Científico por Cultura Agrícola")
    selected_hist_crop = st.selectbox("Selecione uma cultura para análise detalhada", ["Todas", "Arroz", "Soja", "Milho", "Trigo"])

    if selected_hist_crop == "Todas":
        total_captured = df_hist[["Arroz", "Soja", "Milho", "Trigo"]].sum().sum()
        avg_annual = df_hist[["Arroz", "Soja", "Milho", "Trigo"]].sum(axis=1).mean()
        
        st.info(f"""
        - **Total Acumulado Mitigado (2020-2024):** {total_captured:,.0f} tCO2eq evitadas no solo catarinense.
        - **Potencial Médio Anual do Estado:** {avg_annual:,.0f} tCO2eq/ano [133, 139].
        - **Dinâmica Temporal:** A soja consolidou-se como o principal pilar de captura, crescendo de forma expressiva e compensando as quedas do milho causadas por substituição de safra e seca na região Oeste [140].
        """)
    else:
        crop_series = df_hist[selected_hist_crop]
        total_captured = crop_series.sum()
        avg_annual = crop_series.mean()
        max_year = df_hist.loc[crop_series.idxmax(), "Ano"]
        max_val = crop_series.max()
        
        # Grounding text based on the sources
        grounding_text = ""
        if selected_hist_crop == "Arroz":
            grounding_text = "Historicamente concentrado nas regiões Norte e Sul do estado [133, 139]. O biocarvão de arroz possui altíssima estabilidade térmica e teor de silício benéfico para o solo [125]. Os mapas mostram que o potencial permaneceu estável ao redor de 260.000 tCO2eq/ano devido à estabilidade das bacias hidrográficas [125, 133]."
        elif selected_hist_crop == "Soja":
            grounding_text = "Representa o maior volume absoluto de resíduos do estado [140]. Em 2024, atingiu seu pico histórico devido à grande produtividade na região de Campos Novos, onde 73% do peso total da planta no setor agrícola é considerado resíduo energético e processável via pirólise [140]."
        elif selected_hist_crop == "Milho":
            grounding_text = "Concentra-se prioritariamente no Oeste Catarinense [133, 139]. Os resíduos de palha e sabugo representam aproximadamente 58% do peso de grãos produzidos [140]. O declínio observado deve-se ao aumento de rotações de cultura no inverno e clima adverso que reduziu as safras gerais do estado [140]."
        elif selected_hist_crop == "Trigo":
            grounding_text = "Representa a cultura de inverno com maior taxa de crescimento percentual no período, impulsionando a participação de biocombustíveis na entressafra e gerando renda extra para cooperativas agrícolas regionais [109, 114]."

        st.success(f"""
        **Análise de {selected_hist_crop}:**
        - **Total Mitigado (2020-2024):** {total_captured:,.0f} tCO2eq.
        - **Potencial Médio Anual:** {avg_annual:,.0f} tCO2eq/ano.
        - **Ano de Maior Impacto:** {max_year} ({max_val:,.0f} tCO2eq).
        - **Parecer Técnico-Espacial:** {grounding_text}
        """)

with tab_siting:
    st.header("📍 Otimizador de Localização para Novas Usinas de Pirólise")
    
    col_w1, col_w2, col_w3 = st.columns(3)
    with col_w1:
        w_carbon = st.slider("Importância do Potencial de Carbono (Sequestro)", 0.0, 1.0, 0.5, 0.05)
    with col_w2:
        w_finance = st.slider("Importância do Potencial Elétrico (Financeiro)", 0.0, 1.0, 0.3, 0.05)
    with col_w3:
        w_logistics = st.slider("Importância da Proximidade Industrial (Logística)", 0.0, 1.0, 0.2, 0.05)
        
    sum_w = w_carbon + w_finance + w_logistics
    w_carbon_n, w_finance_n, w_logistics_n = (w_carbon/sum_w, w_finance/sum_w, w_logistics/sum_w) if sum_w > 0 else (0.33, 0.33, 0.33)

    INDUSTRIAL_HUBS = [
        {"municipio": "Joinville", "lat": -26.30, "lon": -48.84},
        {"municipio": "Florianópolis", "lat": -27.59, "lon": -48.54},
        {"municipio": "Chapecó", "lat": -27.10, "lon": -52.61},
        {"municipio": "Criciúma", "lat": -28.67, "lon": -49.37}
    ]

    def get_logistics_factor(row):
        min_dist = float('inf')
        for hub in INDUSTRIAL_HUBS:
            dist = ((row["lat"] - hub["lat"])**2 + (row["lon"] - hub["lon"])**2)**0.5
            if dist < min_dist: min_dist = dist
        return 1.0 / (1.0 + min_dist)

    df_siting = df_sc_potentials.copy()
    df_siting["Fator_Logistica"] = df_siting.apply(get_logistics_factor, axis=1)
    
    df_siting["Score_Carbono"] = (df_siting["PD_Total_tCO2eq"] / df_siting["PD_Total_tCO2eq"].max()) * 100
    df_siting["Score_Financeiro"] = (df_siting["PE_Total_MWh"] / df_siting["PE_Total_MWh"].max()) * 100
    df_siting["Score_Logistica"] = (df_siting["Fator_Logistica"] / df_siting["Fator_Logistica"].max()) * 100
    
    df_siting["Siting_Score"] = (
        (df_siting["Score_Carbono"] * w_carbon_n) + 
        (df_siting["Score_Financeiro"] * w_finance_n) + 
        (df_siting["Score_Logistica"] * w_logistics_n)
    )
    
    df_siting_sorted = df_siting.sort_values(by="Siting_Score", ascending=False)
    col_sit_map, col_sit_data = st.columns([3, 2])
    
    with col_sit_map:
        st.markdown("🌐 **Ajustes Geográficos de Alinhamento do Mapa**")
        with st.expander("🛠️ Ajuste Fino de Calibração do Mapa de Santa Catarina"):
            col_adj1, col_adj2, col_adj3 = st.columns(3)
            with col_adj1:
                map_x = st.slider("Alinhamento Horizontal (Longitude Oeste)", -55.5, -52.0, -54.08, 0.01)
                map_y = st.slider("Alinhamento Vertical (Latitude Norte)", -26.5, -24.5, -25.75, 0.01)
            with col_adj2:
                map_w = st.slider("Largura Horizontal do Mapa (Graus)", 4.0, 7.5, 5.75, 0.01)
                map_h = st.slider("Altura Vertical do Mapa (Graus)", 2.5, 5.5, 3.82, 0.01)
            with col_adj3:
                map_opacity = st.slider("Opacidade da Imagem de Fundo", 0.1, 1.0, 0.85, 0.05)
                map_source_type = st.radio(_("map_base_sc_label"), [_("map_base_webp"), _("map_base_geopandas"), _("map_base_wikimedia"), _("map_base_none")], index=1, key="siting_map_source")

        # Determinar imagem de fundo para o Siting Map
        local_map_base64 = get_local_map_base64()
        bg_source = None
        draw_vector_bg = False
        if map_source_type == _("map_base_webp") and local_map_base64:
            bg_source = local_map_base64
        elif map_source_type == _("map_base_geopandas"):
            draw_vector_bg = True
        elif map_source_type == _("map_base_none"):
            bg_source = None
        else:
            bg_source = "https://upload.wikimedia.org/wikipedia/commons/thumb/c/cd/SantaCatarina_MesoMicroMunicip.svg/800px-SantaCatarina_MesoMicroMunicip.svg.png"

        fig_siting_map = px.scatter(
            df_siting_sorted, x="lon", y="lat",
            size="Siting_Score", color="Siting_Score",
            hover_name="municipio",
            hover_data=["regiao", "Residuo_Total_t", "PD_Total_tCO2eq", "PE_Total_MWh", "Siting_Score"],
            color_continuous_scale="Jet",
            labels={"Siting_Score": "Pontuação Ótima (0-100)"},
            range_x=[-54.2, -48.0],
            range_y=[-29.6, -25.6],
            title="Localização Ótima de Usinas no Mapa Municipal de SC"
        )

        if bg_source:
            fig_siting_map.add_layout_image(
                dict(
                    source=bg_source,
                    xref="x",
                    yref="y",
                    x=map_x,
                    y=map_y,
                    sizex=map_w,
                    sizey=map_h,
                    sizing="stretch",
                    opacity=map_opacity,
                    layer="below"
                )
            )

        fig_siting_map.update_layout(
            xaxis=dict(
                showgrid=False,
                zeroline=False,
                showticklabels=False,
                title="",
                range=[-54.2, -48.0]
            ),
            yaxis=dict(
                showgrid=False,
                zeroline=False,
                showticklabels=False,
                title="",
                range=[-29.6, -25.6]
            ),
            margin=dict(l=0, r=0, t=30, b=0)
        )
        if draw_vector_bg:
            fig_siting_map = add_sc_background_to_fig(fig_siting_map, fill_color="rgba(240, 240, 240, 0.7)", line_color="rgba(100, 100, 100, 0.5)")

        st.plotly_chart(fig_siting_map, use_container_width=True)
        
        st.markdown("---")
        st.subheader("🗺️ Visualizador Otimizado de Mapas Municipais (Cores Reais de Alta Resolução)")
        st.markdown("""
        Para uma visualização ultra-fiel dos limites municipais e dos potenciais de Santa Catarina (como os mapas oficiais de referência), 
        utilize o seletor abaixo. Ele renderiza a imagem real mapeada de forma instantânea e otimizada para computadores e celulares:
        """)
        
        col_m1, col_m2 = st.columns(2)
        with col_m1:
            sel_crop = st.selectbox("Selecione a Cultura para o Mapa de Alta Resolução", ["Arroz", "Soja", "Milho", "Trigo"])
        with col_m2:
            sel_year = st.selectbox("Selecione o Ano para o Mapa de Alta Resolução", [2020, 2021, 2022, 2023, 2024], index=4)
            
        # Determina o nome do arquivo com base na cultura e ano
        img_filename = f"analise PD{sel_crop}{sel_year}.png"
        img_fallback_url = f"https://raw.githubusercontent.com/UDESC-Joinville-LIC/biomassa-sc/main/images/analise_PD{sel_crop.lower()}{sel_year}.png"
        
        if os.path.exists(img_filename):
            st.image(img_filename, caption=f"Mapa Municipal Oficial de SC - Potencial de {sel_crop} ({sel_year})", use_container_width=True)
        else:
            st.warning(f"⚠️ Imagem local '{img_filename}' não encontrada no diretório do VS Code.")
            st.markdown(f"""
            **Como visualizar o Mapa Municipal com Cores Reais:**
            1. Baixe o arquivo **`analise PD{sel_crop}{sel_year}.png`** do painel de **Fontes** à esquerda no Gemini Notebook.
            2. Cole-o na **mesma pasta** onde estão salvos o `app-v13.py` e os outros arquivos.
            3. Recarregue esta página no seu navegador para ver o mapa original de alta resolução abrir de forma **100% offline e imediata**!
            """)


        if map_source_type == "Mapa Anexado (Local - WebP)" and not local_map_base64:
            st.warning("⚠️ Arquivo local 'mapa-municípal-do-estado-de-santa-catarina-nome dos municipios.webp' não encontrado no diretório. Carregado o mapa vetorizado como fallback. Baixe a imagem das suas fontes do Notebook e coloque-a na mesma pasta do script para ativação completa.")
        
    with col_sit_data:
        df_ranking_display = df_siting_sorted[
            ["municipio", "regiao", "Score_Carbono", "Score_Financeiro", "Score_Logistica", "Siting_Score"]
        ].head(10).rename(columns={
            "municipio": "Município", "regiao": "Região",
            "Score_Carbono": "Nota Carbono", "Score_Financeiro": "Nota Financeira",
            "Score_Logistica": "Nota Logística", "Siting_Score": "Nota Final"
        })
        st.dataframe(df_ranking_display.style.format("{:.1f}", subset=["Nota Carbono", "Nota Financeira", "Nota Logística", "Nota Final"]), use_container_width=True, hide_index=True)


# ==================== ABA 5: ROTAS LOGÍSTICAS & ESCOAMENTO (NOVA ABA) ====================
with tab_logistics:
    st.header("🚚 Rotas Logísticas e Escoamento de Biocarvão (Biochar)")
    st.markdown("""
    Esta seção apresenta o modelo de **planejamento e simulação logística de escoamento do biocarvão** produzido pelas usinas de pirólise 
    até os polos de solo agrícola em Santa Catarina para sequestro permanente de carbono [RELATORIO_SEMESTRAL_POS_DOUTORADO_28.08.2026_assinado.pdf].
    
    O sistema calcula a distância de transporte pelas rodovias federais e estaduais catarinenses de acordo com o **Mapa Rodoviário de Santa Catarina** [97] 
    e computa os custos financeiros de transporte, pedágios, queima de combustível e as emissões resultantes de CO2 para caminhões tradicionais, 
    bem como para frotas elétricas (EV) e de hidrogênio (H2), em conformidade com as diretrizes metodológicas de **Tang et al. (2025)** [1-s2.0-S0306261925006051-main.pdf] 
    e planejamento multienergético de **Apata (2025)** [1-s2.0-S2352484725002410-main.pdf].
    """)

    import networkx as nx
    import math

    # Criação do Grafo de Rodovias de SC
    G = nx.Graph()
    nodes = {
        "Joinville": (-48.84, -26.30),
        "Massaranduba": (-49.00, -26.61),
        "Itajaí": (-48.66, -26.90),
        "Florianópolis": (-48.54, -27.59),
        "Tubarão": (-48.97, -28.47),
        "Criciúma": (-49.37, -28.67),
        "Turvo": (-49.67, -28.92),
        "Lages": (-50.32, -27.81),
        "Campos Novos": (-51.22, -27.40),
        "Joaçaba": (-51.50, -27.17),
        "Chapecó": (-52.61, -27.10),
        "São Miguel do Oeste": (-53.52, -26.87),
        "Blumenau": (-49.06, -26.91),
        "Rio do Sul": (-49.64, -27.21),
        "Curitibanos": (-50.58, -27.28),
        "Canoinhas": (-50.38, -26.17),
        "Mafra": (-49.80, -26.11),
        "Papanduva": (-50.14, -26.27)
    }

    # Edges representing highway routes with distances in km (based on road map and geographic reality of SC)
    G.add_edge("Joinville", "Massaranduba", weight=35)
    G.add_edge("Massaranduba", "Itajaí", weight=60)
    G.add_edge("Itajaí", "Florianópolis", weight=95)
    G.add_edge("Florianópolis", "Tubarão", weight=135)
    G.add_edge("Tubarão", "Criciúma", weight=50)
    G.add_edge("Criciúma", "Turvo", weight=40)
    
    G.add_edge("Florianópolis", "Lages", weight=220)
    G.add_edge("Lages", "Campos Novos", weight=120)
    G.add_edge("Campos Novos", "Joaçaba", weight=45)
    G.add_edge("Joaçaba", "Chapecó", weight=125)
    G.add_edge("Chapecó", "São Miguel do Oeste", weight=130)
    
    G.add_edge("Itajaí", "Blumenau", weight=55)
    G.add_edge("Blumenau", "Rio do Sul", weight=90)
    G.add_edge("Rio do Sul", "Curitibanos", weight=110)
    G.add_edge("Curitibanos", "Campos Novos", weight=65)
    
    G.add_edge("Mafra", "Papanduva", weight=60)
    G.add_edge("Papanduva", "Curitibanos", weight=140)
    G.add_edge("Curitibanos", "Lages", weight=80)
    G.add_edge("Mafra", "Canoinhas", weight=55)
    G.add_edge("Canoinhas", "Papanduva", weight=45)

    log_col1, log_col2 = st.columns([1.0, 1.2])

    with log_col1:
        # Destaque patriótico com a bandeira de Santa Catarina e subheader unificado
        col_log_h1, col_log_h2 = st.columns([3.2, 1.0])
        with col_log_h1:
            st.subheader("📋 Parâmetros Logísticos")
        with col_log_h2:
            st.image(img_bandeira_sc, width=120, caption="Bandeira de Santa Catarina")
        
        # Origin usina mapping
        plant_names_map = {
            "Usina_Joinville_Pir": "Joinville",
            "Usina_CamposNovos_Pir": "Campos Novos",
            "Usina_Turvo_Pir": "Turvo",
            "Usina_Massaranduba_Pir": "Massaranduba",
            "Usina_Chapeco_Pir": "Chapecó"
        }
        sel_plant_log = st.selectbox("Usina Produtora de Origem (Biocarvão)", list(plant_names_map.keys()))
        origin_node = plant_names_map[sel_plant_log]

        # Destination soil hubs mapping
        dest_names_map = {
            "Planalto Serrano (Lages - Solo Florestal)": "Lages",
            "Oeste (São Miguel do Oeste - Cultivos de Milho/Soja)": "São Miguel do Oeste",
            "Sul (Turvo / Araranguá - Cultivos de Arroz)": "Turvo",
            "Planalto Norte (Canoinhas - Cultivos de Trigo/Soja)": "Canoinhas",
            "Vale do Itajaí (Rio do Sul - Solo Agrícola Diverso)": "Rio do Sul"
        }
        sel_dest_log = st.selectbox("Polo Agrícola de Destino (Solo)", list(dest_names_map.keys()))
        dest_node = dest_names_map[sel_dest_log]

        # Truck configuration
        log_truck = st.selectbox("Tecnologia da Frota de Caminhões", [
            "Caminhão Médio (Diesel - Euro V)", 
            "Caminhão Pesado (Diesel - Euro VI)", 
            "Caminhão Pesado Elétrico (EV - Zero Local)", 
            "Caminhão Pesado Hidrogênio (H2 - Emissão Zero)"
        ], index=1)

        # Biochar amount
        biochar_t = st.slider("Volume de Biocarvão Escoado (Toneladas/ano)", min_value=100, max_value=25000, value=5000, step=100)

        # Calculando Rota
        path = nx.shortest_path(G, source=origin_node, target=dest_node, weight="weight")
        distance = nx.shortest_path_length(G, source=origin_node, target=dest_node, weight="weight")

        # Configurações físicas do tipo de caminhão selecionado
        truck_params = {
            "Caminhão Médio (Diesel - Euro V)": {"payload": 10.0, "consumption": 4.0, "fuel_price": 6.10, "co2_rate": 1.10, "label": "Diesel"},
            "Caminhão Pesado (Diesel - Euro VI)": {"payload": 25.0, "consumption": 2.5, "fuel_price": 6.10, "co2_rate": 1.60, "label": "Diesel"},
            "Caminhão Pesado Elétrico (EV - Zero Local)": {"payload": 20.0, "consumption": 1.4, "fuel_price": 0.55, "co2_rate": 0.14, "label": "Eletricidade"},
            "Caminhão Pesado Hidrogênio (H2 - Emissão Zero)": {"payload": 22.0, "consumption": 0.08, "fuel_price": 32.00, "co2_rate": 0.00, "label": "Hidrogênio"}
        }

        tp = truck_params[log_truck]
        payload = tp["payload"]
        consumption = tp["consumption"]
        fuel_price = tp["fuel_price"]
        co2_rate = tp["co2_rate"]

        num_trips = math.ceil(biochar_t / payload)
        total_dist_km = distance * 2 * num_trips

        # Cálculos de consumo e custos
        if tp["label"] == "Diesel":
            energy_consumed = total_dist_km / consumption
            energy_unit = "litros de Diesel S10"
            fuel_cost = energy_consumed * fuel_price
        elif tp["label"] == "Eletricidade":
            energy_consumed = total_dist_km * consumption
            energy_unit = "kWh de energia limpa"
            fuel_cost = energy_consumed * fuel_price
        else:
            energy_consumed = total_dist_km * consumption
            energy_unit = "kg de Hidrogênio Verde"
            fuel_cost = energy_consumed * fuel_price

        # Pedágios e manutenção
        toll_rate_per_segment = 16.50
        num_segments = len(path) - 1
        total_tolls = num_segments * num_trips * 2 * toll_rate_per_segment
        driver_maint_cost = total_dist_km * 1.35
        total_transport_cost = fuel_cost + total_tolls + driver_maint_cost

        # Emissões e Sequestro Líquido (Baseado no Relatório de Pós-Doutorado [110, 113])
        # 1 t de biocarvão com 58,92% de carbono; só a fração que permanece 100 anos conta (IPCC Fperm = 0,80):
        # CO2eq = biochar_t * 0.5892 * (44/12) * 0.80 = biochar_t * 1.7283 tCO2eq
        gross_captured_t = biochar_t * CO2_POR_T_BIOCARVAO
        transport_emissions_t = (total_dist_km * co2_rate) / 1000.0
        net_captured_t = gross_captured_t - transport_emissions_t
        logistics_efficiency = (net_captured_t / gross_captured_t) * 100 if gross_captured_t > 0 else 0.0

        st.markdown("---")
        st.subheader("📊 Indicadores Físico-Financeiros")
        kpi_l1, kpi_l2 = st.columns(2)
        with kpi_l1:
            st.metric("🛣️ Distância do Trajeto de Ida", f"{distance:.1f} km", help="Distância calculada sobre a malha de estradas reais de Santa Catarina.")
            st.metric("🚛 Total de Viagens Requeridas", f"{num_trips} viagens", delta=f"{payload}t de carga útil/caminhão")
        with kpi_l2:
            st.metric("⚡ Energia Consumida", f"{energy_consumed:,.1f} {energy_unit}")
            st.metric("💸 Custo de Transporte Total", f"R$ {total_transport_cost:,.2f}", delta="Combustível, Pedágios e Mão de obra")

    with log_col2:
        st.subheader("🗺️ Traçado da Rota Logística no Mapa de SC")
        
        st.markdown("🌐 **Ajustes Geográficos de Alinhamento do Mapa**")
        with st.expander("🛠️ Ajuste Fino de Calibração do Mapa de Santa Catarina (Logística)"):
            col_adj_log1, col_adj_log2, col_adj_log3 = st.columns(3)
            with col_adj_log1:
                log_map_x = st.slider("Alinhamento Horizontal (Logística)", -55.5, -52.0, -54.08, 0.01, key="log_slider_x")
                log_map_y = st.slider("Alinhamento Vertical (Logística)", -26.5, -24.5, -25.75, 0.01, key="log_slider_y")
            with col_adj_log2:
                log_map_w = st.slider("Largura Horizontal do Mapa (Logística)", 4.0, 7.5, 5.75, 0.01, key="log_slider_w")
                log_map_h = st.slider("Altura Vertical do Mapa (Logística)", 2.5, 5.5, 3.82, 0.01, key="log_slider_h")
            with col_adj_log3:
                log_map_opacity = st.slider("Opacidade da Imagem de Fundo (Logística)", 0.1, 1.0, 0.85, 0.05, key="log_slider_opacity")
                log_map_source_type = st.radio(_("map_base_sc_log_label"), [_("map_base_webp"), _("map_base_pdf"), _("map_base_geopandas"), _("map_base_wikimedia"), _("map_base_none")], index=0, key="log_radio_source")

        # Plotly Map Visualization
        fig_log_map = go.Figure()

        # 1. Desenhar a malha de rodovias de SC em cinza claro
        for edge in G.edges():
            n1, n2 = edge
            x_coords = [nodes[n1][0], nodes[n2][0]]
            y_coords = [nodes[n1][1], nodes[n2][1]]
            fig_log_map.add_trace(go.Scatter(
                x=x_coords, y=y_coords,
                mode="lines",
                line=dict(color="#D3D3D3", width=2, dash="dash"),
                hoverinfo="none",
                showlegend=False
            ))

        # 2. Destacar a Rota Ativa calculada em azul cobalto
        path_x = [nodes[node][0] for node in path]
        path_y = [nodes[node][1] for node in path]
        fig_log_map.add_trace(go.Scatter(
            x=path_x, y=path_y,
            mode="lines+markers",
            line=dict(color="#0056b3", width=5),
            marker=dict(size=8, color="#003366"),
            name="Rota Rodoviária de Escoamento",
            hoverinfo="text",
            hovertext=" -> ".join(path)
        ))

        # 3. Marcadores de Origem e Destino com ícones e textos
        fig_log_map.add_trace(go.Scatter(
            x=[nodes[origin_node][0]], y=[nodes[origin_node][1]],
            mode="markers+text",
            marker=dict(symbol="star", size=16, color="#DA291C", line=dict(color="white", width=1.5)),
            text=[f"Usina Origem: {origin_node}"],
            textposition="top center",
            name="Usina de Pirólise"
        ))

        fig_log_map.add_trace(go.Scatter(
            x=[nodes[dest_node][0]], y=[nodes[dest_node][1]],
            mode="markers+text",
            marker=dict(symbol="triangle-up", size=16, color="#046A38", line=dict(color="white", width=1.5)),
            text=[f"Solo Sequestro: {dest_node}"],
            textposition="bottom center",
            name="Disposição no Solo"
        ))

        # Configurações do layout do mapa para sobreposição correta
        local_map_base64 = get_local_map_base64()
        pdf_map_base64 = get_pdf_map_base64()
        bg_source_log = None
        draw_log_vector_bg = False
        if log_map_source_type == _("map_base_webp") and local_map_base64:
            bg_source_log = local_map_base64
        elif log_map_source_type == _("map_base_pdf") and pdf_map_base64:
            bg_source_log = pdf_map_base64
        elif log_map_source_type == _("map_base_pdf") and local_map_base64:
            bg_source_log = local_map_base64 # fallback
        elif log_map_source_type == _("map_base_geopandas"):
            draw_log_vector_bg = True
        elif log_map_source_type == "Sem Mapa de Fundo" or log_map_source_type == _("map_base_none"):
            bg_source_log = None
        else:
            bg_source_log = "https://upload.wikimedia.org/wikipedia/commons/thumb/c/cd/SantaCatarina_MesoMicroMunicip.svg/800px-SantaCatarina_MesoMicroMunicip.svg.png"

        # Slider values are dynamically mapped/calibrated for the road network background
        if bg_source_log:
            fig_log_map.add_layout_image(
                dict(
                    source=bg_source_log,
                    xref="x", yref="y",
                    x=log_map_x, y=log_map_y,
                    sizex=log_map_w, sizey=log_map_h,
                    sizing="stretch",
                    opacity=log_map_opacity,
                    layer="below"
                )
            )

        fig_log_map.update_layout(
            xaxis=dict(
                showgrid=False,
                zeroline=False,
                showticklabels=False,
                title="",
                range=[-54.2, -48.0]
            ),
            yaxis=dict(
                showgrid=False,
                zeroline=False,
                showticklabels=False,
                title="",
                range=[-29.6, -25.6]
            ),
            margin=dict(l=0, r=0, t=30, b=0),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        if draw_log_vector_bg:
            fig_log_map = add_sc_background_to_fig(fig_log_map, fill_color="rgba(240, 240, 240, 0.7)", line_color="rgba(100, 100, 100, 0.5)")

        st.plotly_chart(fig_log_map, use_container_width=True)

        # KPIs de Balanço de Carbono Líquido
        st.markdown("#### 🍃 Balanço de Descarbonização Líquida (*Net Carbon Sequestration*)")
        
        col_c1, col_c2, col_c3 = st.columns(3)
        with col_c1:
            st.metric("🌱 Sequestro Bruto (Biochar no Solo)", f"{gross_captured_t:,.1f} tCO2eq", help="Quantidade total de carbono retido fisicamente pelo biocarvão de forma permanente.")
        with col_c2:
            st.metric("🚛 Emissões do Transporte", f"{transport_emissions_t:,.2f} tCO2eq", delta="- Emissões Fiscais do Caminhão" if transport_emissions_t > 0 else "Zero Emissão", delta_color="inverse")
        with col_c3:
            st.metric("🎯 Sequestro Líquido Real", f"{net_captured_t:,.1f} tCO2eq", delta=f"{logistics_efficiency:.2f}% de Ecoeficiência")

        if tp["label"] == "Eletricidade":
            st.success("💡 **Acoplamento Setorial Inteligente (Apata, 2025):** Como você está utilizando frotas elétricas (EV), você pode utilizar a própria eletricidade limpa de cogeração gerada em tempo real pelas usinas para recarregar as baterias dos caminhões, operando um ciclo fechado de descarbonização de 100% de ecoeficiência!")
        elif tp["label"] == "Diesel":
            st.warning("⚠️ **Atenção:** O uso de caminhões a diesel reduz a eficiência líquida do sequestro devido à queima de combustíveis fósseis nas rodovias. Considere apoiar políticas públicas de incentivo a frotas elétricas ou hidrogênio para acelerar o Net Zero 2030 das indústrias.")

    # Seção para o Relatório Técnico Integrado (Download e Leitura)
    st.markdown("---")
    st.subheader("📥 Relatório Técnico de Viabilidade Logística (PDF)")
    st.markdown("""
    Disponibilizamos abaixo o documento científico oficializado de viabilidade e planejamento do projeto de pós-doutorado, 
    focado no escoamento de biocarvão para a **Whirlpool Joinville** e conformidade perante o **SBCE**. 
    Você pode baixá-lo ou ler suas seções diretamente na tela:
    """)
    
    # Busca segura pelo arquivo PDF do relatório nas fontes e no ambiente
    pdf_paths = [
        "relatorio-logistica-biocarvao-v2.pdf",
        "artifacts/relatorio-logistica-biocarvao-v2.pdf",
        "/workspace/artifacts/relatorio-logistica-biocarvao-v2.pdf"
    ]
    pdf_data = None
    for p_path in pdf_paths:
        if os.path.exists(p_path):
            try:
                with open(p_path, "rb") as pdf_file:
                    pdf_data = pdf_file.read()
                break
            except Exception:
                pass
                
    if pdf_data:
        st.download_button(
            label="📥 Baixar Relatório Técnico de Viabilidade Logística Completo (PDF)",
            data=pdf_data,
            file_name="relatorio-logistica-biocarvao-v2.pdf",
            mime="application/pdf"
        )
    else:
        st.warning("⚠️ O arquivo do relatório 'relatorio-logistica-biocarvao-v2.pdf' não foi encontrado localmente. Certifique-se de baixá-lo no painel de Fontes ou Studio e colocá-lo na pasta de execução local.")

    # Exposição das Seções do Relatório para Leitura Rápida
    with st.expander("📖 Ler o Relatório Técnico na Tela (Estrutura Completa Verificada)"):
        st.markdown("""
        ### **PLANEJAMENTO LOGÍSTICO MULTIECOEFICIENTE PARA O ESCOAMENTO DE BIOCARVÃO E SEQUESTRO DE CARBONO EM SANTA CATARINA**
        *Relatório Técnico de Viabilidade das Rotas de Descarbonização e Integração com o SBCE para a Whirlpool Joinville*
        
        ---
        
        #### **1. Fundamentação Científica do Biocarvão no Solo**
        O acoplamento setorial entre o resíduo agrícola e o solo por de pirólise térmica distribuída representa uma solução de vanguarda no contexto de Sistemas Multienergia (MES), conforme proposto por Apata (2025). A conversão de resíduos abundantes no campo (palha, casca e sabugo) em um reator de pirólise gera gás de síntese (para cogeração elétrica) e biocarvão (biochar). O biocarvão produzido apresenta alta estabilidade térmica e um teor de carbono puro em massa de 58,92%, o qual se mantém inalterável e estável por mais de 500 anos quando incorporado ao solo agrícola catarinense, operando como uma tecnologia altamente confiável de remoção direta de dióxido de carbono (CDR).
        
        Além do sequestro físico permanente, a disposição final do biocarvão no solo promove co-benefícios agronômicos indispensáveis à agricultura do estado. O material atua como um condicionador estrutural, aumentando a porosidade, a capacidade de retenção de água (umidade) e a fixação de nutrientes no solo de cultivos. Essa dinâmica eleva o rendimento médio das lavouras das cooperativas fornecedoras de biomassa e reduz a dependência de fertilizantes químicos importados, gerando valor econômico direto e reduzindo custos na cadeia agrícola estadual.
        
        ---
        
        #### **2. Alinhamento de Metas de Descarbonização: Whirlpool Joinville**
        A Whirlpool Corporation estabeleceu em seu Relatório de Sustentabilidade de 2024 o compromisso global de alcançar emissões líquidas zero (Net Zero) nos Escopos 1 e 2 de suas fábricas e operações até 2030. No cenário brasileiro, a unidade fabril de Joinville alcançou um marco histórico em 2024: compensou 100% de seu consumo elétrico (Escopo 2) por meio de Certificados de Energia Renovável (RECs) e geração solar local. Diante disso, o desafio tecnológico e regulatório central para o compliance sob o SBCE (Sistema Brasileiro de Comércio de Emissões) reside no abatimento ou compensação de suas emissões diretas de Escopo 1, originadas predominantemente pela queima de gás natural em fornos de cura de pintura e processos térmicos.
        
        O biocarvão gerado a partir de resíduos de Santa Catarina apresenta um perfil de permanência extrema e risco quase nulo de re-emissão perante alternativas tradicionais como o plantio de árvores, o qual é vulnerável a incêndios e secas (como os incêndios florestais de Coahuila descritos no apêndice do relatório). Para neutralizar a meta residual de Escopo 1 da Whirlpool Joinville, estimada em 10.000 tCO2eq/ano, o sistema multiagente do LIC/UDESC demonstra que o processamento e escoamento planejado de cerca de 46.300 t/ano de resíduos agrícolas locais é fisicamente suficiente para suprir de forma sustentável e barata toda a necessidade de remoção biológica.
        
        ---
        
        #### **3. Metodologia de Mapeamento de Rotas e Resíduos por Região**
        Para calcular o traçado real do escoamento, modelamos a infraestrutura viária de Santa Catarina por meio de um grafo computacional complexo (BR-101, BR-282, BR-470, BR-116). Foram mapeadas quatro rotas estratégicas focando na proximidade e no aproveitamento do resíduo de cultura agrícola dominante de cada região geográfica, em conformidade com os dados municipais de produtividade do IBGE/SIDRA:
        
        *   **3.1. Rota Região Sul (Resíduo Dominante: Arroz):**
            A cultura do arroz irrigado é altamente concentrada no Sul catarinense (regiões de Turvo, Araranguá e Tubarão). Mapeamos o fluxo logístico ligando a bacia agrícola até a usina regional de Turvo (BR-101), escoando o biocarvão produzido diretamente para incorporação nos solos das lavouras de arroz locais. Esta rota caracteriza-se por curtíssimas distâncias médias (40 km ida e volta), minimizando os custos de queima de diesel e o frete por tonelada.
        *   **3.2. Rota Região Norte (Resíduo Dominante: Arroz / Soja):**
            O Norte catarinense (região de Joinville, Guaramirim e Massaranduba) apresenta expressivos volumes de casca de arroz e palha de soja. O escoamento do biocarvão é planejado de Joinville até Massaranduba via BR-101 e SC-108, permitindo o tratamento de resíduos industriais locais e a devolução de nutrientes aos cultivos adjacentes. Distância de trajeto estipulada em 35 km (ida).
        *   **3.3. Rota Região Planalto Serrano (Resíduo Dominante: Soja / Trigo):**
            Campos Novos destaca-se historicamente com o maior volume bruto de resíduos agrícolas do estado (municípios com até 355 mil toneladas anuais no PAM/IBGE de 2024), onde 73% do peso total da colheita de soja é considerado resíduo. Mapeamos a rota de escoamento de Campos Novos a Lages via BR-282 (120 km), aproveitando os resíduos para gerar biocarvão e incorporá-lo na vasta bacia de reflorestamento e solos silviculturais do Planalto Serrano catarinense.
        *   **3.4. Rota Região Oeste (Resíduo Dominante: Milho / Soja):**
            O Oeste de Santa Catarina é o principal cinturão de produção de milho (onde palha e sabugo equivalem a 58% do peso de grãos). Mapeamos a rota logística ligando a Usina de Chapecó aos polos agrícolas de São Miguel do Oeste via BR-282 (130 km). A modelagem foca no uso de frotas de Caminhões Elétricos (EV) para escoamento, acoplando a energia limpa de cogeração gerada pelas usinas para as estações de recarga rápida de baterias, resultando em ecoeficiência logística de 99,73%.
            
        ---
        
        #### **4. Mapeamento das Melhores Rotas Logísticas por Região de Santa Catarina**
        O mapa dinâmico Plotly acima ilustra graficamente os trajetos rodoviários ótimos calculados em tempo real, sobrepondo as rotas sobre a cartografia municipal real e permitindo um ajuste milimétrico para fins de apresentação e relatórios.
        
        ---
        
        #### **5. Resultados das Simulações de Ecoeficiência Logística**
        Para validar e quantificar cientificamente as emissões, o motor multiagente (mas_engine_v5.py) realizou o cálculo do balanço de carbono líquido de cada trajeto rodoviário real. O balanço subtrai as emissões dos escapamentos dos caminhões pesados da carga de sequestro bruto proporcionada pelo biocarvão retido permanentemente no solo:
        
        *   **Rota Norte (Arroz):** Joinville -> Massaranduba | 35.0 km | Sequestro Líquido: **10.795,5 tCO2 | Ecoeficiência: 99,94%**
        *   **Rota Sul (Arroz):** Turvo -> Criciúma | 40.0 km | Sequestro Líquido: **25.485,2 tCO2 | Ecoeficiência: 99,92%**
        *   **Rota Planalto (Soja):** Campos Novos -> Lages | 120.0 km | Sequestro Líquido: **10.539,6 tCO2 | Ecoeficiência: 97,57%**
        *   **Rota Oeste (Milho):** Chapecó -> S.M. Oeste | 130.0 km | Sequestro Líquido: **75.391,3 tCO2 | Ecoeficiência: 99,99%**
        
        ---
        
        #### **6. Discussão e Acoplamento Setorial Inteligente**
        Os resultados provam que a eficiência de sequestro do biocarvão no solo permanece extremamente alta (superior a 97.5% em todas as rotas), inclusive em trajetos de longa distância rodoviária. Isso decorre da alta densidade e do excepcional fator de fixação de carbono do biocarvão por tonelada (1,73 tCO2eq/t após o fator de permanência) perante as baixas emissões dos caminhões de transporte. O fator de 1,73 tCO2eq/t já desconta a fração do carbono que não permanece 100 anos no solo (IPCC, Fperm = 0,80).
        Conforme as premissas de Apata (2025), o acoplamento setorial do sistema elétrico e de transporte atinge seu ótimo ao adotar frotas de Caminhões Elétricos (EV) carregadas diretamente com a eletricidade excedente de cogeração térmica da usina de pirólise. Esse ciclo de realimentação energética circular elimina por completo as emissões de combustível fóssil (elevando a eficiência logística para 99,99%) e blinda os custos operacionais das usinas e cooperativas contra as flutuações de preços internacionais de derivados de petróleo, fornecendo uma transição viável, rentável e segura.
        """)

    st.markdown("---")


# ==================== ABA 4: MERCADO MULTIAGENTE ====================
with tab_mas:
    st.header("🤖 Interação do Sistema Multiagente (MAS)")
    st.markdown(f"**Modo de Regulação Ativo:** `{sbce_mode}` (Preço do crédito de carbono: **R$ {carbon_price_display:.2f}/tCO2eq**)")
    
    st.subheader("🏢 Resultados dos Agentes Usinas de Pirólise")
    st.dataframe(
        df_plants.style.format({
            "Biomassa Processada (t)": "{:,.1f}",
            "Eletricidade (MWh)": "{:,.1f}",
            "Residências Abastecidas (Média/ano)": "{:,.0f}",
            "Créditos Carbono (tCO2eq)": "{:,.1f}",
            "Investimento CAPEX": "R$ {:,.2f}",
            "Lucro Líquido (R$/ano)": "R$ {:,.2f}",
            "Payback (Anos)": lambda x: f"{x:,.2f}" if isinstance(x, (int, float)) else str(x)
        }),
        use_container_width=True, hide_index=True
    )
    
    st.subheader("🏭 Resultados dos Agentes Indústrias")
    st.dataframe(
        df_industries.style.format({
            "Demanda (MWh)": "{:,.0f}",
            "Meta CO2 (tCO2)": "{:,.0f}",
            "Eletricidade Contratada (MWh)": "{:,.1f}",
            "Créditos Comprados (tCO2eq)": "{:,.1f}",
            "Descarbonização (%)": "{:,.1f}%",
            "Custos SBCE (R$)": "R$ {:,.2f}",
            "Reembolso SBCE (R$)": "R$ {:,.2f}",
            "Economia Financeira Líquida (R$/ano)": "R$ {:,.2f}"
        }),
        use_container_width=True, hide_index=True
    )

    st.write("---")
    st.subheader("💡 Análise do Payback Computacional e Integração de Financiamento ESG")
    
    # 1. Explicação técnica de por que o payback é rápido ou longo
    st.markdown("""
    ### ⚡ Por que o Tempo de Retorno (Payback) é Tão Rápido (< 1 Ano)?
    Conforme observado nos resultados computacionais acima, a maioria das usinas de pirólise catarinenses apresenta um tempo de retorno extremamente rápido (frequentemente **menor que 1 ano**). Isso ocorre devido ao efeito sinérgico de várias variáveis macro e microeconômicas modeladas pelo sistema multiagente:
    
    * **Dupla Rota de Monetização (Dual Revenues):** Ao contrário de usinas térmicas tradicionais que vendem apenas eletricidade, o reator de pirólise fatura em duas frentes de alta margem:
        1. **Venda de Eletricidade Limpa (MWh):** Deslocando a energia convencional do grid por uma tarifa de fomento garantida (R$ 550,00/MWh).
        2. **Venda de Créditos de Remoção de Carbono (Biochar):** O biocarvão seco permanente estocado no solo agrícola de Santa Catarina gera créditos valiosos comercializados no mercado secundário do SBCE (variando de **R$ 80,00 a R$ 200,00/tCO2eq**).
    * **Resíduos de Baixo Custo (Baixo OPEX Variável):** A biomassa catarinense é um resíduo agrícola abundante (casca de arroz, palha de soja, palha de milho). Como o preço de compra pago ao produtor é baixo (R$ 150,00/tonelada), o custo operacional de insumos é rapidamente amortizado.
    * **Subsídio Estrutural de CAPEX (Leilão por Consignação):** Sob as regras do **Leilão por Consignação do SBCE** (Guo et al., 2024), 15% do investimento inicial (CAPEX) das usinas de pirólise é subsidiado de forma não reembolsável direto dos fundos de transição climática arrecadados pelo leilão do governo, encolhendo drasticamente o payback técnico.
    * **Altíssimo Volume e Eficiência Física:** Cada tonelada de casca de arroz gera cerca de **0,95 MWh de energia real** (eficiência elétrica de 25% e LHV de 13,75 MJ/kg) e neutraliza **0,2160 tCO2eq** permanentes no solo (teor de carbono de 58,92% em massa), otimizando a escala.
    
    #### ⚠️ Quando o Payback se Torna Longo ou Inviável?
    * **Preço Excessivo de Matéria-Prima:** Se o preço pago aos agricultores/cooperativas pela biomassa ultrapassar R$ 250,00/tonelada, a margem de lucro operacional é comprimida.
    * **Baixa Escala de Operação (Taxa de Coleta Insuficiente):** Se a taxa de aproveitamento e logística de coleta na região for menor que 10%, a usina opera abaixo do ponto de equilíbrio técnico, sendo incapaz de cobrir o OPEX fixo (calculado como 5% do CAPEX anual).
    * **Baixo Preço de Carbono (Alocação Gratuita):** Se a regulação do SBCE for ineficiente e mantiver o preço do carbono abaixo de R$ 80,00/tCO2eq, a rota de créditos voluntários não cobre o custo de transporte intermunicipal.
    """)

    st.markdown("""
    ### 🏦 Simulação de Payback Alavancado por Financiamento
    Nesta seção, integramos de forma dinâmica o **banco escolhido** e a **linha de crédito verde** selecionados na aba **`🏦 Modelos de Financiamento`** para avaliar o payback sob o ponto de vista do proprietário da usina.
    """)
    
    # Dicionário de parâmetros de financiamento
    fin_params_lookup = {
        "BNDES Fundo Clima": {"juros": 5.0, "prazo": 144, "carencia": 36, "banco": "BNDES (Fundo Clima)", "foco": "Aquisição de reatores de pirólise"},
        "Banco do Brasil - Agro Verde": {"juros": 7.5, "prazo": 96, "carencia": 24, "banco": "Banco do Brasil (Agro Verde)", "foco": "Logística e fomento de resíduos agrícolas"},
        "Caixa ESG Infraestrutura": {"juros": 9.25, "prazo": 120, "carencia": 24, "banco": "Caixa Econômica Federal", "foco": "Cogeração e tratamento de lodo/resíduos"},
        "Desenvolve SC Sustentável": {"juros": 8.25, "prazo": 72, "carencia": 18, "banco": "Desenvolve SC (Agência de Fomento SC)", "foco": "Minigeração térmica distribuída"}
    }
    
    # Busca segura dos parâmetros a partir da aba de financiamento
    linha_ativa = st.session_state.get('linha_selecionada', "BNDES Fundo Clima")
    params_ativo = fin_params_lookup[linha_ativa]
    juros_ativo = params_ativo["juros"]
    prazo_meses_ativo = params_ativo["prazo"]
    carencia_meses_ativo = params_ativo["carencia"]
    banco_ativo = params_ativo["banco"]
    
    st.info(f"🏛️ **Linha Ativa do Simulador:** **{linha_ativa}** operada pelo **{banco_ativo}** | Juros: **{juros_ativo:.2f}% a.a.** | Prazo: **{prazo_meses_ativo} meses ({prazo_meses_ativo/12:.1f} anos)** com **{carencia_meses_ativo} meses ({carencia_meses_ativo/12:.1f} anos) de carência**.")
    
    col_mas_f1, col_mas_f2 = st.columns(2)
    with col_mas_f1:
        proprietario_ativo = st.selectbox(
            "Selecione o Perfil do Proprietário (Agente Investidor):",
            ["Investidores Independentes (Foco em Retorno de Capital Próprio / Equity)", 
             "A Própria Indústria (Autoprodução / Descarbonização Integrada de Joinville)"]
        )
    with col_mas_f2:
        fin_pct_slider = st.slider(
            "Proporção do Investimento Financiado (% do CAPEX):",
            min_value=0, max_value=100, value=80, step=5,
            help="Qual a porcentagem do Investimento CAPEX de cada usina que será coberta por financiamento bancário.",
            key="fin_pct_slider_mas"
        )
        
    fin_pct = fin_pct_slider / 100.0
    prazo_anos = prazo_meses_ativo / 12.0
    
    fin_results = []
    for _, row in df_plants.iterrows():
        usina_name = row["Usina"]
        capex_total = row["Investimento CAPEX"]
        lucro_anual = row["Lucro Líquido (R$/ano)"]
        
        # Investimento
        capex_financiado_usina = capex_total * fin_pct
        equity_usina = capex_total * (1.0 - fin_pct)
        
        # Serviço da dívida anual (PMT)
        if capex_financiado_usina > 0:
            if juros_ativo > 0:
                i = juros_ativo / 100.0
                pmt_anual = capex_financiado_usina * (i / (1 - (1 + i) ** (-prazo_anos)))
            else:
                pmt_anual = capex_financiado_usina / prazo_anos if prazo_anos > 0 else 0.0
        else:
            pmt_anual = 0.0
            
        if proprietario_ativo == "Investidores Independentes (Foco em Retorno de Capital Próprio / Equity)":
            # Caixa livre dos acionistas (FCFE)
            fluxo_liquido = lucro_anual - pmt_anual
            
            if equity_usina <= 0:
                payback_fin = 0.0
            elif fluxo_liquido > 0:
                payback_fin = equity_usina / fluxo_liquido
            else:
                payback_fin = "Inviável (FCFE <= 0)"
                
            fin_results.append({
                "Usina": usina_name,
                "CAPEX Total": capex_total,
                "CAPEX Financiado": capex_financiado_usina,
                "Capital Próprio (Equity)": equity_usina,
                "Prestação Anual (Juros+Amort)": pmt_anual,
                "Fluxo de Caixa Livre (FCFE)": fluxo_liquido,
                "Payback Alavancado (Anos)": payback_fin
            })
            
        else: # "A Própria Indústria (Autoprodução / Descarbonização Integrada de Joinville)"
            # Se for a própria indústria, vamos calcular o ganho integrado de Joinville!
            wh_row = df_industries[df_industries["Indústria"] == "Whirlpool_Joinville_Plant"]
            
            if len(wh_row) > 0 and usina_name == "Usina_Joinville_Pir":
                wh_data = wh_row.iloc[0]
                elec_contratada = wh_data["Eletricidade Contratada (MWh)"]
                creditos_comprados = wh_data["Créditos Comprados (tCO2eq)"]
                
                # Ganhos Integrados da Indústria Whirlpool:
                # 1. Economia de Energia: paga electricity_price (R$ 550) vs R$ 680 do grid
                economia_energia = elec_contratada * (680.0 - electricity_price)
                # 2. Economia de Créditos: evita pagar multa do SBCE (auction_price)
                economia_carbono = creditos_comprados * engine.auction_price
                # 3. Lucro Líquido da Usina que agora pertence à Indústria
                lucro_usina = lucro_anual
                
                ganho_integrado_anual = lucro_usina + economia_energia + economia_carbono
                fluxo_liquido = ganho_integrado_anual - pmt_anual
                
                if equity_usina <= 0:
                    payback_fin = 0.0
                elif fluxo_liquido > 0:
                    payback_fin = equity_usina / fluxo_liquido
                else:
                    payback_fin = "Inviável (Fluxo Integrado <= 0)"
                    
                fin_results.append({
                    "Usina": f"{usina_name} (Parceria Whirlpool Joinville)",
                    "CAPEX Total": capex_total,
                    "CAPEX Financiado": capex_financiado_usina,
                    "Capital Próprio (Equity)": equity_usina,
                    "Prestação Anual": pmt_anual,
                    "Ganhos Integrados (R$/ano)": ganho_integrado_anual,
                    "Payback Integrado (Anos)": payback_fin
                })
            else:
                # Outras usinas e indústrias associadas pelo motor
                paired_ind_savings = 0.0
                if usina_name == "Usina_CamposNovos_Pir":
                    paired_ind = df_industries[df_industries["Indústria"] == "Agro_Oeste_Alimentos"]
                elif usina_name == "Usina_Turvo_Pir":
                    paired_ind = df_industries[df_industries["Indústria"] == "Cerâmica_Sul_Revestimentos"]
                elif usina_name == "Usina_Chapeco_Pir":
                    paired_ind = df_industries[df_industries["Indústria"] == "Tech_Floripa_Eletro"]
                else:
                    paired_ind = pd.DataFrame()
                    
                if len(paired_ind) > 0:
                    wh_data = paired_ind.iloc[0]
                    elec_contratada = wh_data["Eletricidade Contratada (MWh)"]
                    creditos_comprados = wh_data["Créditos Comprados (tCO2eq)"]
                    economia_energia = elec_contratada * (680.0 - electricity_price)
                    economia_carbono = creditos_comprados * engine.auction_price
                    lucro_usina = lucro_anual
                    ganho_integrado_anual = lucro_usina + economia_energia + economia_carbono
                else:
                    ganho_integrado_anual = lucro_anual
                    
                fluxo_liquido = ganho_integrado_anual - pmt_anual
                
                if equity_usina <= 0:
                    payback_fin = 0.0
                elif fluxo_liquido > 0:
                    payback_fin = equity_usina / fluxo_liquido
                else:
                    payback_fin = "Inviável"
                    
                fin_results.append({
                    "Usina": usina_name,
                    "CAPEX Total": capex_total,
                    "CAPEX Financiado": capex_financiado_usina,
                    "Capital Próprio (Equity)": equity_usina,
                    "Prestação Anual": pmt_anual,
                    "Ganhos Integrados (R$/ano)": ganho_integrado_anual,
                    "Payback Integrado (Anos)": payback_fin
                })
                
    df_fin = pd.DataFrame(fin_results)
    
    st.markdown("**📊 Detalhamento de Fluxo de Caixa e Retorno Alavancado**")
    if proprietario_ativo == "Investidores Independentes (Foco em Retorno de Capital Próprio / Equity)":
        st.dataframe(
            df_fin.style.format({
                "CAPEX Total": "R$ {:,.2f}",
                "CAPEX Financiado": "R$ {:,.2f}",
                "Capital Próprio (Equity)": "R$ {:,.2f}",
                "Prestação Anual (Juros+Amort)": "R$ {:,.2f}",
                "Fluxo de Caixa Livre (FCFE)": "R$ {:,.2f}",
                "Payback Alavancado (Anos)": lambda x: f"{x:,.2f}" if isinstance(x, (int, float)) else str(x)
            }),
            use_container_width=True, hide_index=True
        )
    else:
        st.dataframe(
            df_fin.style.format({
                "CAPEX Total": "R$ {:,.2f}",
                "CAPEX Financiado": "R$ {:,.2f}",
                "Capital Próprio (Equity)": "R$ {:,.2f}",
                "Prestação Anual": "R$ {:,.2f}",
                "Ganhos Integrados (R$/ano)": "R$ {:,.2f}",
                "Payback Integrado (Anos)": lambda x: f"{x:,.2f}" if isinstance(x, (int, float)) else str(x)
            }),
            use_container_width=True, hide_index=True
        )
        
    st.markdown(f"""
    ### 🎯 Quando é Viável que a Indústria Financie e Adquira a Usina?
    Com base nas simulações integradas acima, a aquisição e o financiamento verticalizado da usina de pirólise por parte da **própria indústria** (como a **Whirlpool** em Joinville) se mostram extremamente viáveis e estratégicos sob as seguintes condições técnicas e regulatórias:
    
    1. **Efeito Alavancagem com Juros Subsidiados (Arbitragem de Juros):**
       Ao utilizar as linhas de crédito verde brasileiras (mapeadas pela *Climate Policy Initiative*), como o **BNDES Fundo Clima (taxa de {juros_ativo:.2f}% a.a.)** em vez de capital comercial tradicional, a indústria capta recursos a um custo de capital significativamente abaixo da Taxa Interna de Retorno (TIR) do reator de pirólise. Isso gera um **efeito alavanca positivo**, reduzindo o payback integrado da indústria para níveis altamente competitivos.
    2. **Mitigação Direta de Custos de Conformidade do SBCE:**
       Com a transição para as fases reguladas de leilão (Leilão por Consignação ou Tradicional), cada tonelada de CO2 de emissões diretas inevitáveis de **Escopo 1** (como a queima de gás natural em Joinville) atrai pesadas multas do governo (R$ 100,00 a R$ 180,00/ton). Ao possuir sua própria usina de biocarvão local, a indústria **evita integralmente estes custos** ao certificar créditos de remoção a um custo interno estável de produção, blindando seu balanço.
    3. **Previsibilidade e Hedge de Custos de Energia:**
       A indústria garante o fornecimento de eletricidade renovável a um preço previsível e contratado (R$ {electricity_price:.2f}/MWh), economizando **R$ {680.0 - electricity_price:.2f} por MWh** em relação às tarifas do grid convencional de mercado livre (PLD / R$ 680,00/MWh). Isso elimina riscos de volatilidade energética e garante estabilidade operacional de longo prazo.
    4. **Aproveitamento de Períodos de Carência:**
       A carência oferecida pelas linhas verdes (ex: **{carencia_meses_ativo} meses no {banco_ativo}**) permite que a indústria instale o reator, comece a processar a biomassa agrícola, e fature receitas antes de pagar o principal da dívida, aliviando integralmente a pressão sobre o fluxo de caixa inicial.
    """)

# ==================== ABA 5: REGULAÇÃO SBCE & LEILÃO ====================
with tab_sbce:
    st.header("🏛️ Avaliação do Sistema Brasileiro de Comércio de Emissões (SBCE)")
    st.markdown(f"""
    O **SBCE** estabelecerá limites de emissões (cap-and-trade) para grandes indústrias no Brasil. 
    Esta simulação avalia o comportamento de agentes e mercado sob **três modos de alocação de quotas de carbono** extraídos da literatura hibridizada de IA (*Guo et al., 2024*):
    """)
    
    sbce_cols = st.columns(3)
    with sbce_cols[0]:
        st.info("""
        **1. Alocação Gratuita (Compliance Suave)**
        - **Quotas Gratuitas:** 90% das metas históricas.
        - **Preço de Leilão:** R$ 0,00/ton.
        - **Preço do Crédito de Biocarvão:** R$ 80,00/tCO2eq.
        - **Objetivo:** Evitar vazamento de carbono e choques de custo iniciais na indústria catarinense.
        """)
    with sbce_cols[1]:
        st.warning("""
        **2. Leilão por Consignação (Fase de Transição)**
        - **Quotas Gratuitas:** 50% das metas.
        - **Preço de Leilão:** R$ 100,00/ton.
        - **Preço do Crédito de Biocarvão:** R$ 120,00/tCO2eq.
        - **Reembolso:** 50% da receita arrecadada retorna para as indústrias como fomento, e usinas recebem 15% de subsídio no CAPEX.
        """)
    with sbce_cols[2]:
        st.error("""
        **3. Leilão Tradicional (Fase Neutra Estrita)**
        - **Quotas Gratuitas:** 0% (compra total).
        - **Preço de Leilão:** R$ 180,00/ton.
        - **Preço do Crédito de Biocarvão:** R$ 200,00/tCO2eq.
        - **Objetivo:** Garantir a descarbonização profunda em longo prazo, gerando receita governamental para políticas macro ambientais.
        """)

    st.subheader("📊 Análise de Impacto das Fases do SBCE nos Agentes")
    
    # Gerar dados dos 3 cenários para exibir gráficos comparativos
    modes = ["Alocação Gratuita", "Leilão por Consignação", "Leilão Tradicional"]
    payback_comparison = []
    savings_comparison = []
    compliance_comparison = []
    
    for m in modes:
        sim_engine = MultiAgentSystemEngineSBCE(
            collect_rate=collect_rate, 
            biomass_price=biomass_price, 
            electricity_price=electricity_price, 
            sbce_mode=m,
            apply_legal_thresholds=aplicar_limiares
        )
        sim_engine.run_simulation()
        p_df, i_df = sim_engine.get_summary_df()
        
        for _, row in p_df.iterrows():
            payback_comparison.append({"Cenário SBCE": m, "Usina": row["Usina"], "Payback (Anos)": row["Payback (Anos)"]})
        for _, row in i_df.iterrows():
            savings_comparison.append({"Cenário SBCE": m, "Indústria": row["Indústria"], "Economia Líquida (R$)": row["Economia Financeira Líquida (R$/ano)"]})
            compliance_comparison.append({"Cenário SBCE": m, "Indústria": row["Indústria"], "Custo SBCE (R$)": row["Custos SBCE (R$)"]})
            
    df_pay_comp = pd.DataFrame(payback_comparison)
    df_sav_comp = pd.DataFrame(savings_comparison)
    df_com_comp = pd.DataFrame(compliance_comparison)
    
    fig_cols = st.columns(2)
    with fig_cols[0]:
        fig_pay = px.bar(
            df_pay_comp, x="Usina", y="Payback (Anos)", color="Cenário SBCE", barmode="group",
            title="Tempo de Retorno (Payback) das Usinas por Fase do SBCE",
            color_discrete_sequence=px.colors.qualitative.T10
        )
        st.plotly_chart(fig_pay, use_container_width=True)
    with fig_cols[1]:
        fig_sav = px.bar(
            df_sav_comp, x="Indústria", y="Economia Líquida (R$)", color="Cenário SBCE", barmode="group",
            title="Economia Financeira Líquida das Indústrias por Fase do SBCE",
            color_discrete_sequence=px.colors.qualitative.T10
        )
        st.plotly_chart(fig_sav, use_container_width=True)
        
    st.info("""
    💡 **Análise de Jogo e Políticas Públicas (Grounding Científico):**
    - **A Consignação como Sucesso:** Observe que o **Leilão por Consignação** atinge o menor tempo de payback para as usinas (cerca de 0,41 a 0,49 anos) porque reverte 15% de subsídio de CAPEX direto das receitas tributárias do carbono. 
    - **O Custo de Transição:** Sob o **Leilão Tradicional**, a economia líquida das indústrias cai por conta da alta despesa de leilão, porém a valorização do biocarvão para **R$ 200,00/tCO2eq** impede a insolvência das usinas de pirólise catarinenses, mantendo-as estáveis e lucrativas.
    """)

    st.write("---")
    st.subheader("🛒 Como e Quando os Créditos de Carbono da Usina de Pirólise são Comercializados?")
    
    col_sbce_info1, col_sbce_info2 = st.columns(2)
    with col_sbce_info1:
        st.markdown("""
        ### ⏳ QUANDO os créditos são vendidos?
        A comercialização do biocarvão (*biochar*) como ativo ambiental sob o arcabouço do **SBCE** e dos mercados voluntários ocorre sob dois gatilhos temporais e regulatórios estruturados:
        
        1. **Janela de Conformidade Anual do SBCE (Mercado Regulado):**
           As indústrias reguladas (geralmente aquelas com emissões anuais acima de 25.000 tCO2eq) devem declarar suas emissões reais ao fim de cada ciclo de conformidade regulatória. Se as emissões reais ($Q_{ca,actual}$) excederem as quotas gratuitas ($Q_{ca,initial}$) e as quotas compradas em leilão primário ($Q_{ca,pri-win}$), as empresas são legalmente obrigadas a adquirir créditos de conformidade ou remoção (*offsets*) no **mercado secundário** para evitar multas severas ($T_{cet,penalty}$). Assim, a usina de pirólise vende seus créditos no encerramento de cada ciclo anual de compensação.
           
        2. **Demanda Contínua por Metas ESG Corporativas (Mercado Voluntário):**
           Indústrias líderes comprometidas com metas globais rígidas de descarbonização (como a **Whirlpool Corporation**, que tem a meta global de zerar suas emissões líquidas de Escopo 1 e 2 até **2030**) adquirem créditos de remoção de alta qualidade de forma contínua e plurianual via contratos de entrega futura, independentemente de janelas regulatórias, para neutralizar suas emissões residuais inevitáveis de Escopo 1 (queima de gás natural para cura de tinta e processos térmicos).
        """)
        
    with col_sbce_info2:
        st.markdown("""
        ### ⚙️ COMO os créditos são comercializados?
        A usina de pirólise catarinense monetiza seu biocarvão e o transforma em créditos comercializáveis através de três canais principais:
        
        1. **Contratos Bilaterais Diretos (Over-The-Counter - OTC):**
           Representa o canal mais estável de receita, modelado em nosso **Sistema Multiagente**. A usina de pirólise (ex: Massaranduba ou Joinville) e a indústria consumidora local (ex: Whirlpool Joinville) firmam um contrato direto de longo prazo (*offtake agreement*). A usina fornece eletricidade renovável contratada a preços competitivos (R$ 550,00/MWh vs R$ 680,00/MWh do grid) e acopla a entrega dos créditos de biochar certificados por um valor fixo em Reais, eliminando volatilidades de mercado para ambas as partes.
           
        2. **Plataformas de Registro e Mercado Secundário Regulado:**
           A usina registra seu projeto tecnológico de pirólise lenta em uma certificadora internacional ou nacional autorizada pelo SBCE (como Puro.earth, Verra ou o futuro Registro do SBCE). Após auditoria independente, a usina emite certificados de remoção de carbono premium (CDRs). Esses CDRs são listados em bolsas de comércio secundárias, onde indústrias de todo o país competem para arrematar os créditos disponíveis para fins de conformidade ou neutralização.
           
        3. **Mecanismo de Acoplamento TGC-Carbono (Mecanismo Integrado):**
           De acordo com o referencial teórico de **Guo et al. (2024)**, em fases maduras do mercado integrado, os créditos de carbono da usina de pirólise podem ser acoplados a Certificados de Energia Verde (TGC), potencializando o prêmio ambiental da energia limpa gerada e permitindo transações mais líquidas e de larga escala entre usinas térmicas de biomassa, indústrias e comercializadores.
        """)
        
    st.info("""
    💡 **Rigor Físico-Químico do Ativo (Biochar):**
    O biocarvão produzido pela pirólise lenta de resíduos agrícolas em SC gera um sumidouro de carbono inigualável. Cada tonelada de biomassa seca gera 10% de biocarvão com **58,92% de teor de carbono puro em massa**, que se mantém estável no solo por **mais de 500 anos**. Isso equivale a **0,2160 tCO2eq de sequestro estável por tonelada** de resíduo processada, o que confere a esse crédito um valor de prêmio muito superior ao de projetos baseados em florestamento tradicional (sujeitos a incêndios e reversão de CO2).
    """)


# ==================== ABA 6: VANTAGENS FINANCEIRAS DAS INDÚSTRIAS ====================
with tab_advantages:
    st.header("💰 Análise de Viabilidade & Vantagens Financeiras para Indústrias em SC")
    st.markdown("""
    A transição para matrizes energéticas limpas, como a energia gerada a partir da **pirólise de resíduos de biomassa**, 
    não é apenas um imperativo ecológico, mas uma decisão de **alta rentabilidade e resiliência estratégica** para as indústrias de Santa Catarina.
    """)
    
    # Grid de KPIs principais das Vantagens
    adv_col1, adv_col2, adv_col3 = st.columns(3)
    with adv_col1:
        st.metric(
            label="⚡ Redução de Custos de Energia",
            value="R$ 130,00/MWh Economizados",
            delta="Tarifa de R$ 550 vs R$ 680 do Grid"
        )
    with adv_col2:
        st.metric(
            label="🏛️ Isenção e Blindagem de Multas SBCE",
            value="Até R$ 180,00/tCO2 Evitado",
            delta="Evitação de Imposto/Quota Carbono"
        )
    with adv_col3:
        st.metric(
            label="💵 Retorno via Reembolso por Consignação",
            value="50% de Repasse de Carbono",
            delta="Mecanismo de Fomento Industrial"
        )
        
    st.write("---")
    
    # Seção Interativa de Demonstração de Economia
    st.subheader("🧮 Simulador Dinâmico de Economia e Payback Corporativo")
    st.markdown("Ajuste os parâmetros abaixo para ver em tempo real a diferença de custos e o ganho anual da sua empresa:")
    
    sim_col1, sim_col2 = st.columns(2)
    with sim_col1:
        demanda_usuario = st.slider("Sua Demanda de Energia Elétrica (MWh/ano)", min_value=1000, max_value=50000, value=10000, step=1000)
        emissoes_usuario = st.slider("Emissões Associadas de Carbono (tCO2eq/ano)", min_value=500, max_value=20000, value=3000, step=500)
        preco_grid_val = st.number_input("Preço Médio da Energia Convencional/Grid (R$/MWh)", value=680.0, step=10.0)
    
    # Cálculos
    custo_energia_conv = demanda_usuario * preco_grid_val
    custo_compliance_conv = emissoes_usuario * 180.0
    custo_total_conv = custo_energia_conv + custo_compliance_conv
    
    co2_evitado_grid = demanda_usuario * FATOR_EMISSAO_REDE
    co2_restante = max(0.0, emissoes_usuario - co2_evitado_grid)
    
    custo_energia_renov = demanda_usuario * electricity_price
    custo_creditos_carbono = co2_restante * carbon_price_display
    custo_total_renov = custo_energia_renov + custo_creditos_carbono
    
    economia_anual = custo_total_conv - custo_total_renov
    percentual_reducao_custo = (economia_anual / custo_total_conv) * 100 if custo_total_conv > 0 else 0.0
    
    with sim_col2:
        st.markdown("**Comparativo Econômico de Custos Operacionais**")
        df_comp_chart = pd.DataFrame({
            "Categoria": ["Energia", "Carbono / Conformidade", "Total Geral", "Energia", "Carbono / Conformidade", "Total Geral"],
            "Custo Anual (R$)": [custo_energia_conv, custo_compliance_conv, custo_total_conv, custo_energia_renov, custo_creditos_carbono, custo_total_renov],
            "Modelo": ["Matriz Convencional (Cinza)", "Matriz Convencional (Cinza)", "Matriz Convencional (Cinza)", "Matriz Renovável (Biomassa)", "Matriz Renovável (Biomassa)", "Matriz Renovável (Biomassa)"]
        })
        
        fig_adv_comp = px.bar(
            df_comp_chart, x="Categoria", y="Custo Anual (R$)", color="Modelo", barmode="group",
            title="Comparativo de Custos: Convencional vs. Renovável de SC",
            color_discrete_sequence=["#8B0000", "#2E8B57"]
        )
        st.plotly_chart(fig_adv_comp, use_container_width=True)
        
    col_metric1, col_metric2 = st.columns(2)
    with col_metric1:
        st.success(f"🚀 **Economia Anual Estimada para sua Indústria:** R$ {economia_anual:,.2f}/ano")
    with col_metric2:
        st.info(f"📈 **Redução Total de Custos de Energia & Carbono:** {percentual_reducao_custo:.1f}%")
        
    st.markdown("""
    ### 🛡️ Os 4 Pilares da Vantagem Financeira da Biomassa de Pirólise em SC
    
    1. **Arbitragem e Redução de Tarifa de Energia**:
       A energia convencional proveniente de fontes fósseis marginais ou adquirida no mercado livre apresenta custos elevados (R$ 680,00/MWh). A energia termoelétrica renovável gerada a partir da **pirólise distribuída** utiliza resíduos abundantes locais de Santa Catarina, permitindo contratos bilaterais previsíveis de longo prazo fora da volatilidade do mercado de curto prazo (PLD).
       
    2. **Evitação do Custo de Conformidade do Carbono (SBCE)**:
       Com o mercado regulado de cap-and-trade no Brasil, cada tonelada de CO2eq emitida sem abatimento incorrerá em penalidades significativas ou na obrigação de adquirir quotas caras. A pirólise de resíduos agrícolas gera eletricidade (reduzindo Escopo 2 ao deslocar 0,1 tCO2eq/MWh do grid) e produz **biocarvão (biochar)**, um sumidouro permanente de carbono. Adquirir esses créditos de biochar de usinas locais de Santa Catarina sai **até 55% mais barato** do que disputar quotas em leilões tradicionais do governo.
       
    3. **Aproveitamento de Incentivos e Isenção de Custos SBCE**:
       Sob o modelo de **Leilão por Consignação** que o simulador avalia, as indústrias recebem restituição de 50% das receitas arrecadadas pelo leilão do governo como fomento de transição, enquanto as usinas recebem 15% de subsídio direto em seu CAPEX, estabilizando as tarifas.
       
    4. **Segurança e Estabilidade de Preços (Hedge Fóssil)**:
       A flutuação de combustíveis fósseis como diesel e gás natural importados afeta severamente a indústria de processos (cerâmico, metalúrgico, alimentos). A biomassa de Santa Catarina (como casca de arroz e palha de soja) é um recurso **local, renovável e descorrelacionado** de instabilidades geopolíticas externas, reduzindo custos de transporte e logística.
    """)



# ==================== ABA 7: ESTUDO DE CASO WHIRLPOOL & COMPARAÇÃO DE CAPTURA ====================

# ==================== ABA 8: MODELOS DE FINANCIAMENTO ESG (CPI) ====================
with tab_financing:
    st.header("🏦 Modelos de Financiamento Sustentável no Brasil (CPI)")
    st.markdown("""
    Esta seção apresenta as principais **linhas de crédito verde e sustentável** mapeadas de acordo com a 
    **Plataforma de Linhas de Crédito Sustentável no Brasil** da *Climate Policy Initiative (CPI)*. 
    
    Indústrias catarinenses podem utilizar estes mecanismos para financiar a transição para a biomassa de pirólise com taxas subsidiadas,
    maximizando as vantagens financeiras e garantindo o compliance sob o SBCE.
    """ )
    
    # Cards de Linhas de Crédito
    card_cols = st.columns(4)
    with card_cols[0]:
        st.info("""
        **🏛️ BNDES Fundo Clima**
        * **Taxa de Juros:** 4,0% a 6,15% ao ano (Taxa Verde)
        * **Prazo Total:** Até 144 meses (12 anos)
        * **Carência:** Até 36 meses (3 anos)
        * **Foco:** Aquisição de reatores de pirólise e equipamentos termoelétricos de biomassa.
        """)
    with card_cols[1]:
        st.warning("""
        **🌾 Banco do Brasil - Agro Verde**
        * **Taxa de Juros:** 6,5% a 8,5% ao ano
        * **Prazo Total:** Até 96 meses (8 anos)
        * **Carência:** Até 24 meses (2 anos)
        * **Foco:** Logística, fomento e colheita de resíduos de arroz e soja junto a cooperativas agrícolas de SC.
        """)
    with card_cols[2]:
        st.success("""
        **🏢 Caixa ESG Infraestrutura**
        * **Taxa de Juros:** 8,5% a 10,0% ao ano
        * **Prazo Total:** Até 120 meses (10 anos)
        * **Carência:** Até 24 meses (2 anos)
        * **Foco:** Cogeração térmica e tratamento térmico acoplado de lodo de esgoto (SS).
        """)
    with card_cols[3]:
        st.error("""
        **🗺️ Desenvolve SC Sustentável**
        * **Taxa de Juros:** 7,0% a 9,5% ao ano
        * **Prazo Total:** Até 72 meses (6 anos)
        * **Carência:** Até 18 meses (1,5 ano)
        * **Foco:** Agência de Fomento Estadual para projetos de micro/minigeração térmica distribuída em Santa Catarina.
        """)
        
    st.write("---")
    
    # Novo simulador dinâmico de juros e ganhos
    st.subheader("🧮 Simulador Dinâmico de Linhas de Crédito Verde (CPI)")
    st.markdown("Selecione uma das linhas de crédito verde brasileiras para simular o financiamento do CAPEX da sua usina:")
    
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        linha_selecionada = st.selectbox(
            "Selecione a Linha de Crédito Verde",
            ["BNDES Fundo Clima", "Banco do Brasil - Agro Verde", "Caixa ESG Infraestrutura", "Desenvolve SC Sustentável"],
            key="linha_selecionada"
        )
        capex_financiado = st.slider("Valor do Investimento a Financiar (R$)", min_value=500000, max_value=25000000, value=st.session_state['capex_financiado'], step=500000, key="capex_financiado")
        prazo_comercial = st.number_input("Taxa de Juros de Linhas Comerciais Tradicionais (% a.a.)", value=st.session_state['prazo_comercial'], step=0.5, key="prazo_comercial")
        
    fin_params = {
        "BNDES Fundo Clima": {"juros": 5.0, "prazo": 144, "carencia": 36, "foco": "Aquisição de reatores de pirólise"},
        "Banco do Brasil - Agro Verde": {"juros": 7.5, "prazo": 96, "carencia": 24, "foco": "Logística e fomento de resíduos agrícolas"},
        "Caixa ESG Infraestrutura": {"juros": 9.25, "prazo": 120, "carencia": 24, "foco": "Cogeração e tratamento de resíduos urbanos/lodo"},
        "Desenvolve SC Sustentável": {"juros": 8.25, "prazo": 72, "carencia": 18, "foco": "Projetos estaduais de geração distribuída"}
    }
    
    p_sel = fin_params[linha_selecionada]
    juros_linha = p_sel["juros"]
    prazo_meses = p_sel["prazo"]
    carencia_meses = p_sel["carencia"]
    
    custo_juros_sust = capex_financiado * (juros_linha / 100.0)
    custo_juros_com = capex_financiado * (prazo_comercial / 100.0)
    economia_juros_anual = custo_juros_com - custo_juros_sust
    
    capacidade_estimada_t = (capex_financiado / 2500000.0) * 10000.0
    co2_evitado_estimado = capacidade_estimada_t * 0.2160 + (capacidade_estimada_t * 0.9548 * FATOR_EMISSAO_REDE)
    
    with col_f2:
        st.markdown(f"### 📊 Relatório Financeiro e Ambiental: **{linha_selecionada}**")
        st.write(f"🎯 **Foco Principal:** {p_sel['foco']}.")
        st.write(f"⏳ **Prazo de Amortização:** {prazo_meses} meses ({prazo_meses/12:.1f} anos) com **{carencia_meses} meses de carência**.")
        
        f_cols = st.columns(2)
        with f_cols[0]:
            st.metric(
                label="📉 Economia Anual de Juros",
                value=f"R$ {economia_juros_anual:,.2f}/ano",
                delta=f"Taxa de {juros_linha:.2f}% a.a."
            )
        with f_cols[1]:
            st.metric(
                label="🌿 Descarbonização Estimada Viabilizada",
                value=f"{co2_evitado_estimado:,.0f} tCO2eq/ano",
                delta="Sequestro via Biocarvão no Solo"
            )
            
        st.markdown(f"""
        * **Custo de Juros Anual Sustentável:** R$ {custo_juros_sust:,.2f}/ano  
        * **Custo de Juros Anual Comercial:** R$ {custo_juros_com:,.2f}/ano  
        * **Prazo de Carência:** Durante os primeiros {carencia_meses/12:.1f} anos, a usina já opera faturando energia elétrica e créditos de carbono antes do início do pagamento do principal!
        """)
        
    st.write("---")
    
    # Ganhos Econômicos e Ambientais detalhados
    st.subheader("📈 Análise Comparativa de Ganhos Econômicos e Ambientais")
    
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        st.markdown("""
        ### 💵 Ganhos Financeiros da Indústria
        * **Redução no Custo de Capital (Arbitragem de Juros):**
          Financiar com o **Fundo Clima** ou linhas ESG a juros de **4% a 8% a.a.** em vez de linhas comerciais tradicionais (taxas de **15% a 20% a.a.** no mercado brasileiro) economiza milhões em despesas financeiras ao longo do projeto.
        * **Amortização e Caixa Flexível:**
          A carência de até 3 anos permite que o reator de pirólise local seja instalado, comece a gerar energia elétrica (MWh) e gere biocarvão para créditos de carbono antes do pagamento da primeira parcela do financiamento.
        * **CAPEX 100% Financiável:**
          Possibilidade de cobrir até 100% do investimento inicial em equipamentos sustentáveis de bioenergia.
        """)
    with col_g2:
        st.markdown("""
        ### 🍃 Ganhos Ambientais da Indústria
        * **Abatimento Imediato de Escopo 1 e 2:**
          O financiamento viabiliza a substituição do gás natural fóssil por gás de síntese e calor renovável da pirólise (Escopo 1), reduzindo a dependência da rede elétrica fóssil (Escopo 2).
        * **Geração de Créditos de Remoção de Alta Permanência (CDR):**
          Garante a posse de créditos de biocarvão (biochar) que retêm o carbono no solo por **mais de 500 anos**, o que atesta conformidade científica sólida perante o mercado e agências regulatórias.
        * **Proteção contra Mudanças de Regulação:**
          Blindagem financeira completa contra a escalada de preços de quotas de leilões tradicionais do SBCE.
        """)
        
    st.write("---")
    st.subheader("🎯 Alinhamento de Metas de Descarbonização: Whirlpool Corporation (NetZero 2030)")
    
    col_wh1, col_wh2 = st.columns(2)
    with col_wh1:
        st.markdown("""
        #### 📈 Metas Globais e Nível Brasil (Whirlpool)
        Com base no **Relatório de Sustentabilidade 2024 da Whirlpool**:
        * **Meta Net Zero 2030 (Escopos 1 e 2):** Compromisso global de zerar emissões em todas as fábricas e operações.
        * **Sucesso Elétrico no Brasil:** A Whirlpool atingiu **100% de correspondência renovável (Escopo 2)** no Brasil em 2024 via RECs e usina solar própria na fábrica de Joinville.
        * **A Meta Brasil para Net Zero 2030:** Com a eletricidade (Escopo 2) já 100% renovável, o desafio central do Brasil é **eliminar ou compensar o Escopo 1 (Direct Emissions)**, associado à queima de gás natural em processos térmicos e cura de pintura.
        """)
    with col_wh2:
        st.markdown("""
        #### 💎 Demanda de Créditos de Carbono Necessários para Net Zero
        Para compensar emissões diretas inevitáveis de Escopo 1 até 2030:
        * **Meta Global de Créditos:** A Whirlpool necessita neutralizar **121.002 tCO₂eq/ano** (emissão total de Escopo 1 de 2024).
        * **Meta Brasil (Unidade Joinville):** A fábrica de Joinville requer cerca de **10.000 tCO₂eq/ano** de créditos de remoção duráveis para atingir o Net Zero 2030 de forma local.
        * **Viabilidade Física da Rota de Biocarvão de SC:** O sequestro de biocarvão gerado nas usinas próximas neutraliza **0,2160 tCO₂eq por tonelada de resíduo**. Para suprir 100% da necessidade de créditos da Whirlpool Joinville, basta processar **~46.300 t/ano** de resíduos agrícolas de arroz, soja e milho da região, gerando um equilíbrio de mercado perfeito via sistema multiagente!
        """)



# ==================== ABA 10: CONSÓRCIO INDÚSTRIA-COOPERATIVA (NOVA ABA) ====================
with tab_consortium:
    st.header("🤝 Consórcio de Investimento: Indústrias & Cooperativas Agrícolas")
    st.markdown("""
    Esta seção analisa a **viabilidade técnica, econômica e estratégica** da formação de **consórcios de co-investimento** entre as indústrias consumidoras de energia/carbono e as cooperativas agrícolas fornecedoras de biomassa em Santa Catarina [Plano de Trabalho].
    
    A governança colaborativa e a partilha de riscos em Sistemas Multienergia (MES) são pilares fundamentais para a aceleração de investimentos em infraestruturas sustentáveis de descarbonização, conforme as formulações metodológicas de **Apata (2025)** [Apata, 2025] e os incentivos de co-trading do **SBCE** estabelecidos por **Guo et al. (2024)** [Guo et al., 2024].
    """)

    # 1. Quando o Consórcio é Viável? (Justificativa Teórica e Acadêmica)
    col_v1, col_v2 = st.columns(2)
    with col_v1:
        st.subheader("🎯 Quando o Consórcio torna-se Viável?")
        st.markdown("""
        O consórcio entre **Indústrias** (demanda) e **Cooperativas** (oferta de biomassa) é altamente viável e resolve o maior gargalo dos projetos de bioenergia: o **risco de desabastecimento e volatilidade operacional** [RELATORIO_SEMESTRAL_POS_DOUTORADO_28.08.2026_assinado.pdf]. Ele se torna viável sob os seguintes fatores de acoplamento setorial [Apata, 2025]:
        
        * **Sinergia Logística e Combustível Estável:** As Cooperativas controlam a colheita, transporte e agregação dos resíduos agrícolas locais de soja, arroz, milho e trigo, possuindo controle direto sobre a cadeia de suprimentos [RELATORIO_SEMESTRAL_POS_DOUTORADO_28.08.2026_assinado.pdf]. Ao participarem como co-investidoras, eliminam o risco de inflação de insumos para a usina de pirólise.
        * **Anchor Offtake (Garantia de Compra):** A Indústria consumidora (ex: **Whirlpool em Joinville**) atua como compradora âncora de longo prazo, garantindo a aquisição de toda a eletricidade cogerada renovável e de 100% dos créditos de carbono premium (*biochar*) para cumprir suas metas de **Net Zero 2030** [Relatório de Sustentabilidade 2024 Whirlpool]. Isso remove o risco de preço e mercado para a cooperativa.
        * **Economia Circular Direta (Co-benefícios Agronômicos):** O biocarvão gerado pela pirólise é devolvido para a própria cooperativa agrícola parceira [RELATORIO_SEMESTRAL_POS_DOUTORADO_28.08.2026_assinado.pdf]. A sua aplicação no solo melhora a retenção de água, fixação de nutrientes e aumenta o rendimento das lavouras de arroz e trigo do estado, gerando valor que supera a mera venda de energia [RELATORIO_SEMESTRAL_POS_DOUTORADO_28.08.2026_assinado.pdf].
        """)
    with col_v2:
        st.subheader("⚖️ Alinhamento de Riscos e Governança (Apata, 2025)")
        st.markdown("""
        Em conformidade com a teoria de sistemas complexos adaptativos aplicados ao planejamento de redes multienergéticas [Apata, 2025], a aliança entre os produtores agrícolas e o setor industrial mitiga o atrito regulatório e as falhas de informação de mercado [Guo et al., 2024]:
        
        * **Compartilhamento de Risco Financeiro:** Ao combinar o capital de ambos os lados e alavancar com as linhas de crédito sustentável brasileiras mapeadas pela *Climate Policy Initiative* (como o **BNDES Fundo Clima** ou o **Agro Verde**), o custo médio ponderado de capital (WACC) é minimizado [Plano de Trabalho].
        * **Soberania e Descarbonização Regional:** Evita-se o vazamento de recursos financeiros do estado e estimula-se a criação de empregos verdes em Santa Catarina [Plano de Trabalho].
        * **Ativos Duplos Certificados (Synergy Co-trading):** O projeto une a monetização em mercados de eletricidade tradicionais com a comercialização de certificados de remoção duráveis perante o mercado do **SBCE**, gerando fluxo de caixa estável e de alta atratividade [Guo et al., 2024].
        """)

    st.write("---")
    
    # 2. Simulador Interativo do Consórcio
    st.subheader("🧮 Simulador Dinâmico de Consórcio e Payback Alavancado")
    st.markdown("Estime os impactos financeiros e os tempos de payback individuais do capital próprio (Equity) de acordo com o modelo de divisão do investimento:")

    col_cons1, col_cons2 = st.columns([1.0, 1.2])
    with col_cons1:
        st.markdown("**1. Configuração do Modelo de Negócio**")
        
        # Seleção de Usina
        sel_plant_cons = st.selectbox(
            "Selecione a Usina para o Consórcio:",
            ["Usina_Joinville_Pir", "Usina_CamposNovos_Pir", "Usina_Turvo_Pir", "Usina_Massaranduba_Pir", "Usina_Chapeco_Pir"],
            key="sel_plant_cons"
        )
        
        # Seleção de Arquétipo de Consórcio
        sel_cons_model = st.selectbox(
            "Selecione o Modelo de Partilha de Investimento:",
            [
                "Parceria Simétrica (50% Indústria / 50% Cooperativa)",
                "Liderança Industrial (70% Indústria / 30% Cooperativa)",
                "Liderança Cooperativa (30% Indústria / 70% Cooperativa)",
                "Consórcio Customizado (Definido pelos Sliders)"
            ],
            key="sel_cons_model"
        )
        
        # Definir as proporções de capital
        if sel_cons_model == "Parceria Simétrica (50% Indústria / 50% Cooperativa)":
            p_ind = 50.0
            p_coop = 50.0
        elif sel_cons_model == "Liderança Industrial (70% Indústria / 30% Cooperativa)":
            p_ind = 70.0
            p_coop = 30.0
        elif sel_cons_model == "Liderança Cooperativa (30% Indústria / 70% Cooperativa)":
            p_ind = 30.0
            p_coop = 70.0
        else:
            p_ind = st.slider("% Participação da Indústria no Equity:", 0, 100, 50, step=5, key="p_ind_cons_slider")
            p_coop = 100.0 - p_ind
            st.write(f"🚜 Participação da Cooperativa no Equity: **{p_coop:.0f}%**")

        # Configurações do financiamento capturadas de session_state ou fallback
        linha_ativa = st.session_state.get('linha_selecionada', "BNDES Fundo Clima")
        # Lookup de juros
        fin_params_lookup = {
            "BNDES Fundo Clima": {"juros": 5.0, "prazo": 144, "carencia": 36, "banco": "BNDES (Fundo Clima)"},
            "Banco do Brasil - Agro Verde": {"juros": 7.5, "prazo": 96, "carencia": 24, "banco": "Banco do Brasil (Agro Verde)"},
            "Caixa ESG Infraestrutura": {"juros": 9.25, "prazo": 120, "carencia": 24, "banco": "Caixa Econômica Federal"},
            "Desenvolve SC Sustentável": {"juros": 8.25, "prazo": 72, "carencia": 18, "banco": "Desenvolve SC"}
        }
        p_sel = fin_params_lookup[linha_ativa]
        juros_ativo = p_sel["juros"] / 100.0
        prazo_meses_ativo = p_sel["prazo"]
        banco_ativo = p_sel["banco"]
        
        fin_pct = st.session_state.get('fin_pct_slider_mas', 80) / 100.0
        st.write(f"🏦 *Alavancagem Bancária Integrada:* **{fin_pct*100:.0f}%** via **{linha_ativa} ({banco_ativo})** a juros de **{juros_ativo*100:.2f}% a.a.**")

    # Recupera dados reais da usina simulada pelo MAS
    usina_row = df_plants[df_plants["Usina"] == sel_plant_cons]
    if len(usina_row) > 0:
        row_data = usina_row.iloc[0]
        capex_total = row_data["Investimento CAPEX"]
        lucro_usina_base = row_data["Lucro Líquido (R$/ano)"]
        biomassa_t = row_data["Biomassa Processada (t)"]
        elec_generated = row_data["Eletricidade (MWh)"]
        co2_captured = row_data["Créditos Carbono (tCO2eq)"]
    else:
        capex_total = 3000000.0
        lucro_usina_base = 5368000.0 if "Joinville" in sel_plant_cons else 22713000.0
        biomassa_t = 12000.0
        elec_generated = 12428.0
        co2_captured = 3835.0

    # Cálculos de Capital e Financiamento
    capex_financiado = capex_total * fin_pct
    equity_total = capex_total * (1.0 - fin_pct)
    
    equity_ind = equity_total * (p_ind / 100.0)
    equity_coop = equity_total * (p_coop / 100.0)
    
    # Serviço anual da dívida (PMT)
    prazo_anos = prazo_meses_ativo / 12.0
    if capex_financiado > 0:
        if juros_ativo > 0:
            pmt_anual = capex_financiado * (juros_ativo / (1 - (1 + juros_ativo) ** (-prazo_anos)))
        else:
            pmt_anual = capex_financiado / prazo_anos
    else:
        pmt_anual = 0.0

    # Lucro livre do consórcio pós-dívida (FCFE)
    fcfe = max(0.0, lucro_usina_base - pmt_anual)
    
    # Ganhos operacionais individuais
    # 1. Indústria: Economias operacionais do offtaker pela sua participação (energia mais barata + carbono evitado)
    economia_energia_ind = elec_generated * (680.0 - electricity_price)
    economia_carbono_ind = co2_captured * engine.auction_price
    ganhos_operacionais_ind_total = (economia_energia_ind + economia_carbono_ind) * (p_ind / 100.0)
    
    lucro_equity_ind = (fcfe * (p_ind / 100.0)) + ganhos_operacionais_ind_total
    payback_ind_cons = equity_ind / lucro_equity_ind if lucro_equity_ind > 0 else float('inf')
    
    # 2. Cooperativa: Ganhos na venda de biomassa + co-benefícios do biochar no solo
    # Margem de biomassa: assume que coletar custa R$ 80/t e vendem a biomass_price (R$ 150/t)
    margem_biomassa_coop = biomassa_t * (biomass_price - 80.0)
    # Co-benefício de biochar: assume que os membros usam o biochar e ganham R$ 85/t em aumento de safra/fertilizante evitado
    ganhos_adicionais_solo_coop = (co2_captured / CO2_POR_T_BIOCARVAO) * 85.0
    
    ganhos_coop_extra = (margem_biomassa_coop + ganhos_adicionais_solo_coop) * (p_coop / 100.0)
    lucro_equity_coop = (fcfe * (p_coop / 100.0)) + ganhos_coop_extra
    payback_coop_cons = equity_coop / lucro_equity_coop if lucro_equity_coop > 0 else float('inf')

    with col_cons2:
        st.markdown(f"**2. Projeções de Viabilidade e Retorno do Consórcio**")
        st.write(f"🏢 **Usina Avaliada:** `{sel_plant_cons}` | CAPEX Total: **R$ {capex_total:,.2f}**")
        
        # Tabela resumo de divisão do consórcio
        df_cons_results = pd.DataFrame({
            "Métrica de Partilha": [
                "Porcentagem de Participação (%)",
                "Aporte de Capital Próprio (Equity)",
                "Divisão do Caixa Livre da Usina (FCFE/ano)",
                "Ganhos Extras e Co-benefícios (R$/ano)",
                "Ganhos Integrados Totais (R$/ano)",
                "Tempo de Retorno (Payback de Equity)"
            ],
            "🏭 Indústria Consumidora": [
                f"{p_ind:.1f}%",
                f"R$ {equity_ind:,.2f}",
                f"R$ {fcfe * (p_ind / 100.0):,.2f}",
                f"R$ {ganhos_operacionais_ind_total:,.2f}",
                f"R$ {lucro_equity_ind:,.2f}",
                f"{payback_ind_cons:.2f} anos" if payback_ind_cons != float('inf') else "Inviável"
            ],
            "🚜 Cooperativa Agrícola": [
                f"{p_coop:.1f}%",
                f"R$ {equity_coop:,.2f}",
                f"R$ {fcfe * (p_coop / 100.0):,.2f}",
                f"R$ {ganhos_coop_extra:,.2f}",
                f"R$ {lucro_equity_coop:,.2f}",
                f"{payback_coop_cons:.2f} anos" if payback_coop_cons != float('inf') else "Inviável"
            ]
        })
        st.dataframe(df_cons_results, use_container_width=True, hide_index=True)
        
        st.markdown(f"""
        * **Valor Financiado pela Linha Verde:** R$ {capex_financiado:,.2f}  
        * **Prestação Anual de Financiamento (PMT):** R$ {pmt_anual:,.2f}/ano  
        * **Caixa Livre Total da Usina após Financiamento (FCFE):** R$ {fcfe:,.2f}/ano
        """)

    # 3. Parecer Técnico dos Melhores Modelos de Consórcios (Otimizado contra Sobreposições)
    st.subheader("💡 Recomendações Técnicas e Melhores Modelos de Consórcios")
    
    rec_col1, rec_col2, rec_col3 = st.columns(3)
    with rec_col1:
        with st.container():
            st.info("""
            #### **1. O Modelo Ideal para Joinville: Liderança Industrial (70/30)**
            Para regiões com intensa presença industrial manufatureira e menores bacias agrícolas adjacentes (como o hub metal-mecânico de **Joinville**), o consórcio ideal consiste em **70% de aporte pela Indústria (ex: Whirlpool)** e **30% pela Cooperativa parceira** [Plano de Trabalho].
            
            * **Por que é viável?** A Whirlpool possui urgência no compliance regulatório de seu Escopo 1 e capacidade de capital para assumir a maior fatia do CAPEX próprio [Relatório de Sustentabilidade 2024 Whirlpool]. A cooperativa agrícola entra com uma cota menor (30%) garantindo o fornecimento exclusivo da casca de arroz e palha, minimizando sua barreira de investimento e acelerando seu retorno para patamares extremamente curtos [RELATORIO_SEMESTRAL_POS_DOUTORADO_28.08.2026_assinado.pdf].
            """)
    with rec_col2:
        with st.container():
            st.success("""
            #### **2. O Modelo para o Meio-Oeste: Liderança Cooperativa (30/70)**
            Em bacias agrícolas gigantescas e com cooperativas extremamente robustas e capitalizadas (como o hub de soja de **Campos Novos**), o modelo sugerido inverte-se para **70% de investimento pela Cooperativa** e **30% pela Indústria offtaker** [RELATORIO_SEMESTRAL_POS_DOUTORADO_28.08.2026_assinado.pdf].
            
            * **Por que é viável?** Cooperativas de grande escala de SC possuem alta capacidade financeira e bacias de resíduos massivas (até 355 mil t/ano) [RELATORIO_SEMESTRAL_POS_DOUTORADO_28.08.2026_assinado.pdf]. Ao controlarem 70% do reator de pirólise rápida ou lenta, elas se tornam as principais beneficiárias das receitas de venda de eletricidade e créditos de biochar, agregando valor à atividade dos seus agricultores cooperados e devolvendo o biochar aos seus solos de plantio [RELATORIO_SEMESTRAL_POS_DOUTORADO_28.08.2026_assinado.pdf, 316].
            """)
    with rec_col3:
        with st.container():
            st.warning("""
            #### **3. Parceria Simétrica (50/50) - O Modelo de Equilíbrio**
            Indicado para regiões de colonização e bacias agrícolas consolidadas com indústrias de processos de porte médio (como no Sul, em **Turvo** e **Criciúma** focando na indústria cerâmica e resíduos de arroz) [RELATORIO_SEMESTRAL_POS_DOUTORADO_28.08.2026_assinado.pdf].
            
            * **Por que é viável?** Equilibra perfeitamente a tomada de decisão (governança compartilhada) e divide os riscos de financiamento de forma idêntica [Apata, 2025]. Ambos os lados capturam ganhos operacionais integrados equivalentes e reduzem seus paybacks de capital próprio de forma alavancada por juros baixos, mitigando o atrito de agência [Apata, 2025, Guo et al., 2024].
            """)

# ==================== ABA 10: TECNOLOGIAS DE PIRÓLISE (NOVA ABA) ====================
with tab_pyrolysis:
    st.header("🔥 Avaliação e Seleção de Tecnologias de Tratamento Térmico no Brasil")
    st.markdown("""
    Esta seção apresenta as diferentes rotas tecnológicas de tratamento térmico de resíduos agrícolas viáveis para implementação no Brasil.
    Ela explica a origem científica do **CAPEX básico** e da **Potência Instalada (MWh)** utilizados no motor de simulação multiagente,
    comparando as características técnicas, operacionais, estimativas de rendimento de produtos e tempo de implantação de cada reator [Plano de Trabalho, 128; RELATORIO_SEMESTRAL_POS_DOUTORADO_28.08.2026_assinado.pdf; Calcular Potencial Elétrico de Resíduos Agrícolas.pdf].
    """ )
    
    # 1. Explicação detalhada de onde veio a Potência Instalada (MWh) e CAPEX
    st.info("""
    💡 **Grounding Científico: Origem da Potência Instalada (MWh) e do CAPEX Básico**
    
    * **Origem da Estimativa de Potência Gerada (MWh/t):**
      A potência instalada das usinas de pirólise expressa em MWh por tonelada de resíduo foi extraída diretamente das equações físicas e empíricas do documento **'Calcular Potencial Elétrico de Resíduos Agrícolas.pdf'** [Calcular Potencial Elétrico de Resíduos Agrícolas.pdf]. 
      A modelagem de conversão física segue as seguintes etapas:
      1. **Energia Térmica Bruta ($E_{térmica}$):** Multiplica-se a massa seca do resíduo (kg) pelo seu Poder Calorífico Inferior (LHV). Para o arroz catarinense, o LHV é de **13,75 MJ/kg** [Calcular Potencial Elétrico de Resíduos Agrícolas.pdf].
      2. **Conversão de MJ para MWh:** Aplica-se a relação fixa de conversão física onde **1 MWh = 3.600 MJ**. Portanto, 1 tonelada de resíduo de arroz contém $1000 \times 13,75 \div 3600 \approx 3,819\text{ MWh}$ de energia térmica bruta [Calcular Potencial Elétrico de Resíduos Agrícolas.pdf].
      3. **Cálculo do Potencial Elétrico Real ($E_{elétrica}$):** Multiplica-se a energia térmica pela eficiência elétrica ($\eta$) do módulo de cogeração (turbina a vapor - Ciclo Rankine ou motor a gás), estabelecida conservadoramente em **25%** ($\eta = 0,25$) para plantas de pequena e média escala de geração distribuída [Calcular Potencial Elétrico de Resíduos Agrícolas.pdf].
      4. **Constante Multiplicadora Direta (QGIS/GIS):** A hibridização resulta na constante direta utilizada na tabela de atributos do GIS e no simulador multiagente:
         $$\text{Potencial Elétrico (MWh)} = \text{Toneladas} \times 0,9548\text{ MWh/t}$$
         Isso significa que cada tonelada de resíduo processada gera na prática cerca de **0,95 MWh de eletricidade líquida** na rede [Calcular Potencial Elétrico de Resíduos Agrícolas.pdf].
         
    * **Origem do Investimento CAPEX:**
      O CAPEX de referência de **R$ 2.500.000,00 para cada 10.000 t/ano** de capacidade de biomassa processável foi retirado de dados históricos e de fomento para a instalação de usinas descentralizadas de pirólise lenta (*Slow Pyrolysis*) no Brasil [RELATORIO_SEMESTRAL_POS_DOUTORADO_28.08.2026_assinado.pdf]. Ele cobre o reator rotativo, selagens de vácuo, queimadores para autossustentação térmica do syngas, trocadores térmicos, caldeira de vapor e o grupo gerador associado de 25% de eficiência [Calcular Potencial Elétrico de Resíduos Agrícolas.pdf, RELATORIO_SEMESTRAL_POS_DOUTORADO_28.08.2026_assinado.pdf].
    """)

    # Tabela comparativa de tecnologias
    st.subheader("📊 Comparativo das Tecnologias de Tratamento Térmico")
    
    df_pyro_tech = pd.DataFrame({
        "Tecnologia": [
            "Pirólise Lenta (Slow Pyrolysis - Padrão MAS)",
            "Pirólise Rápida (Fast Pyrolysis)",
            "Gaseificação de Biomassa (Gasification)",
            "Copirólise (Co-pyrolysis com Lodo de Esgoto/SS)",
            "Incineração / Combustão Direta",
            "Digestão Anaeróbia (Anaerobic Digestion - Rota Biológica)"
        ],
        "Foco de Produto": [
            "Biocarvão Premium (Biochar) & Energia Elétrica",
            "Bio-óleo Líquido (Biocombustível / Biorrefinaria)",
            "Gás de Síntese (Syngas) para Máxima Eletricidade",
            "Biocarvão de Baixa Toxicidade & Gestão de Resíduos",
            "Energia Elétrica (Vapor de Alta Pressão) & Cinzas",
            "Biogás (Metano), Biofertilizante & Digestato"
        ],
        "Rendimento Biochar (%)": ["10% a 35% [191]", "10% a 15%", "5% a 10%", "10% [191]", "~0% (Cinzas)", "~0% (Digestato)"],
        "Rendimento Bio-óleo (%)": ["30% [191]", "60% a 70%", "~0%", "47% [191]", "~0%", "~0%"],
        "Rendimento Gás (%)": ["35% a 40%", "15% a 20%", "85% a 90%", "43% [191]", "~0% (Combustão direta)", "60% a 70% Biogás"],
        "CAPEX (por 10k t/ano)": ["R$ 2.500.000,00", "R$ 4.500.000,00", "R$ 3.500.000,00", "R$ 3.000.000,00", "R$ 5.000.000,00", "R$ 4.000.000,00"],
        "Tempo de Implantação": ["Curto (12-18 meses)", "Longo (18-24 meses)", "Moderado (15-20 meses)", "Mod-Curto (14-18 meses)", "Longo (18-24 meses)", "Mod-Longo (16-22 meses)"],
        "Complexidade Técnica": ["Baixa (Operação robusta)", "Muito Alta (Leito fluidizado)", "Alta (Filtros de tar)", "Média-Alta (Metais pesados)", "Média (Filtros de chaminé)", "Média-Alta (Controle biológico)"],
        "Fabricantes no Sul / Nacional": [
            "Lippel (Agrolândia-SC), BIOWARE, Secamaq (Salete-SC)",
            "BIOWARE (Campinas), Dynamis, Lippel (Agrolândia-SC)",
            "Lippel (Agrolândia-SC), Secamaq (Salete-SC), Bermal",
            "BIOWARE (Campinas), Centrofer (SC)",
            "Caldema, HPB Engenharia, Zanini Renk, CBC",
            "Sebigas Cótica (Curitiba-PR), Sulbiogás (RS), GEO Biogás & Tech, CHP Brasil"
        ],
        "Fabricantes Internacionais (Importação)": [
            "Pyreg (Alemanha), Pyroex (Alemanha), Biogreen (França), Carboof (Holanda)",
            "BTG Bioliquids (Holanda), Pyrocell (Suécia)",
            "Spanner Re² (Alemanha - mini-cogeradores), Cortus Energy (Suécia), Ankur Scientific (Índia)",
            "Pyreg (Alemanha - líder em lodos de ETE), Biochar.co (EUA)",
            "Steinmüller Babcock (Alemanha), Keppel Seghers (Cingapura), Hitachi Zosen Inova (Suíça)",
            "Weltec Biopower (Alemanha - biodigestores em aço inox), Planet Biogas (Alemanha), EnviTec Biogas (Alemanha)"
        ]
    })
    
    st.dataframe(df_pyro_tech, use_container_width=True, hide_index=True)
    
    st.write("---")
    st.subheader("🎛️ Simulador de Seleção Tecnológica e Estimativa de Produtos Gerados")
    st.markdown("Ajuste a escala operacional e escolha a tecnologia para ver as estimativas físicas de produtos (Balanço de Massa) e as projeções econômicas calculadas:")
    
    col_p1, col_f_p = st.columns(2)
    with col_p1:
        sel_tech = st.selectbox(
            "Selecione a Tecnologia de Tratamento Térmico:",
            [
                "Pirólise Lenta (Slow Pyrolysis)", 
                "Pirólise Rápida (Fast Pyrolysis)", 
                "Gaseificação de Biomassa (Gasification)", 
                "Copirólise (Co-pyrolysis)",
                "Incineração / Combustão Direta",
                "Digestão Anaeróbia (Rota Biológica)"
            ],
            key="sel_tech_pyro_tab"
        )
        escala_t = st.slider("Escala Operacional de Processamento (Toneladas de Biomassa/ano):", min_value=1000, max_value=200000, value=15000, step=5000, key="escala_t_pyro_tab")
    
    if sel_tech == "Pirólise Lenta (Slow Pyrolysis)":
        fator_capex = 2500000.0 / 10000.0
        yield_biochar = 0.10
        yield_biooil = 0.47
        yield_syngas = 0.43
        yield_elec = 0.9548
        implement_time = "12-18 meses"
        viability_rank = "★ ★ ★ ★ ★ (Máxima Viabilidade para Créditos de Carbono)"
        explanation_tech = "A pirólise lenta opera em temperaturas moderadas e longos tempos de residência de sólidos, ideal para maximizar a fixação permanente de carbono estável no biocarvão sólido (que retém o carbono por mais de 500 anos no solo) [191]. De acordo com os experimentos práticos em laboratório com fatias tropicais, o processamento de 540 kg ao longo de 8 horas confirmou o rendimento de 10% de biocarvão seco contendo 58,92% de carbono puro em massa, indicando alta estabilidade térmica e segurança para reutilização [191]. Apresenta o menor custo de implantação, menor risco técnico de engenharia e menor tempo de execução operacional, sendo a rota ideal para descentralização."
    elif sel_tech == "Pirólise Rápida (Fast Pyrolysis)":
        fator_capex = 4500000.0 / 10000.0
        yield_biochar = 0.12
        yield_biooil = 0.65
        yield_syngas = 0.23
        yield_elec = 0.40
        implement_time = "18-24 meses"
        viability_rank = "★ ★ ★ ☆ ☆ (Foco em Biorrefinaria / OPEX de Refino Alto)"
        explanation_tech = "A pirólise rápida prioriza a geração de bio-óleo líquido através de taxas de aquecimento ultrarrápidas de milissegundos. Embora gere bio-óleo rico em energia, o bio-óleo é ácido e instável, exigindo etapas de refino e hidrotratamento de alto CAPEX. Tem longo tempo de execução e menor viabilidade para o mercado de créditos de carbono do SBCE devido ao menor rendimento de biochar estável."
    elif sel_tech == "Gaseificação de Biomassa (Gasification)":
        fator_capex = 3500000.0 / 10000.0
        yield_biochar = 0.05
        yield_biooil = 0.05
        yield_syngas = 0.90
        yield_elec = 1.30
        implement_time = "15-20 meses"
        viability_rank = "★ ★ ★ ★ ☆ (Foco em Autoprodução Elétrica de Alta Escala)"
        explanation_tech = "A gaseificação opera em temperaturas extremamente altas para transformar quase toda a biomassa em syngas rico em CO e H2. Ideal para usinas focadas em alta demanda elétrica convencional de indústrias parceiras. Contudo, gera pouco biocarvão para créditos de solo e tem OPEX de limpeza de gás (tar) moderadamente complexo."
    elif sel_tech == "Copirólise (Co-pyrolysis)":
        fator_capex = 3000000.0 / 10000.0
        yield_biochar = 0.10
        yield_biooil = 0.47
        yield_syngas = 0.43
        yield_elec = 0.85
        implement_time = "14-18 meses"
        viability_rank = "★ ★ ★ ★ ☆ (Excelente para Gestão de Lodo de Esgoto/SS)"
        explanation_tech = "A copirólise integra lodo de esgoto (SS) com resíduos de poda urbana ou casca de arroz [191]. O biocarvão gerado apresenta alta concentração de nutrientes como potássio (12.917 mg/kg) [191]. Esta tecnologia permite que grandes polos de tratamento de efluentes sanitários reduzam o uso de aterros, produzindo energia limpa local e biochar de baixa toxicidade de acordo com as normas europeias EBC [191]."
    elif sel_tech == "Incineração / Combustão Direta":
        fator_capex = 5000000.0 / 10000.0
        yield_biochar = 0.0
        yield_biooil = 0.0
        yield_syngas = 0.0
        yield_elec = 1.10
        implement_time = "18-24 meses"
        viability_rank = "★ ★ ☆ ☆ ☆ (Sem Biochar para CDR / Alto Custo de Caldeira)"
        explanation_tech = "A incineração de grelha móvel é uma tecnologia madura de combustão direta para geração de vapor de alta pressão expandido em turbinas de condensação. Apesar de possuir alta confiabilidade e boa geração elétrica por tonelada (1,10 MWh/t), não gera biocarvão para créditos de remoção estável (CDR). Além disso, apresenta alto custo de investimento (CAPEX) em tratamento de efluentes atmosféricos e longo tempo de implantação, limitando o compliance premium sob o SBCE."
    else: # Digestão Anaeróbia
        fator_capex = 4000000.0 / 10000.0
        yield_biochar = 0.0
        yield_biooil = 0.0
        yield_syngas = 0.65
        yield_elec = 0.80
        implement_time = "16-22 meses"
        viability_rank = "★ ★ ★ ☆ ☆ (Foco Agronômico / Carbono Biológico de Curta Duração)"
        explanation_tech = "A digestão anaeróbia (AD) é uma rota biológica que decompõe a biomassa úmida por meio de consórcios bacterianos na ausência de oxigênio, gerando biogás (rico em metano) e digestato. O biogás é queimado em motogeradores de cogeração (CHP) com rendimento de 0,80 MWh/t. Embora o digestato seja um excelente fertilizante nitrogenado para os cultivos catarinenses, o carbono orgânico retorna rapidamente à atmosfera por degradação biológica no solo, resultando em permanência de curto prazo e baixa viabilidade para créditos de remoção estável (CDR) perante o SBCE."

    calculated_capex = escala_t * fator_capex
    calculated_biochar = escala_t * yield_biochar
    calculated_biooil = escala_t * yield_biooil
    calculated_syngas = escala_t * yield_syngas
    calculated_elec = escala_t * yield_elec
    
    carbon_removed_t = calculated_biochar * CO2_POR_T_BIOCARVAO
    carbon_displaced_t = calculated_elec * FATOR_EMISSAO_REDE
    net_carbon_sequestration_t = carbon_removed_t + carbon_displaced_t
    
    calc_opex = (calculated_capex * 0.07) + (escala_t * biomass_price)
    
    rev_elec = calculated_elec * electricity_price
    rev_carbon = net_carbon_sequestration_t * carbon_price_display
    tot_rev_pyro = rev_elec + rev_carbon
    
    calc_profit = tot_rev_pyro - calc_opex
    calc_profit_display = calc_profit if calc_profit > 0 else 0.0
    calc_payback = calculated_capex / calc_profit if calc_profit > 0 else float('inf')

    with col_f_p:
        st.markdown(f"### ⚙️ Projeções Técnicas e Econômicas")
        st.write(f"🏆 **Classificação de Viabilidade:** **{viability_rank}**")
        st.write(f"⏱️ **Tempo Estimado de Execução/Implantação:** **{implement_time}**")
        
        pk_cols = st.columns(2)
        with pk_cols[0]:
            st.metric("🏗️ CAPEX Estimado da Planta", f"R$ {calculated_capex:,.2f}")
            st.metric("🌱 Sequestro Líquido Potencial", f"{net_carbon_sequestration_t:,.1f} tCO2eq/ano")
        with pk_cols[1]:
            st.metric("Lucro Líquido Operacional", f"R$ {calc_profit_display:,.2f}/ano")
            st.metric("⏳ Tempo de Retorno (Payback)", f"{calc_payback:.2f} anos" if calc_payback != float('inf') else "Inviável")
            
        st.write(f"⚡ **Geração de Energia:** **{calculated_elec:,.1f} MWh/ano**")
        st.write(f"🏠 **Casas Abastecidas (Equivalente):** **{calculated_elec / 2.0:,.0f} residências/ano**")

    # 2. Estimativa física detalhada dos produtos gerados (Balanço de Massa)
    st.subheader("⚖️ Balanço de Massa Estimado (Produtos Gerados)")
    st.markdown(f"Com base em uma capacidade de processamento anual de **{escala_t:,.0f} toneladas** de resíduos, a tecnologia selecionada produzirá as seguintes frações físicas estimadas anualmente:")
    
    prod_cols = st.columns(3)
    with prod_cols[0]:
        st.info(f"""
        **🖤 Fração Sólida: Biocarvão / Digestato / Cinzas**
        * **Rendimento:** {yield_biochar*100:.1f}% em massa
        * **Produção:** **{calculated_biochar:,.1f} toneladas/ano**
        * **Fator de Fixação:** {'1.7283 tCO2eq/t (Fperm IPCC 0,80) [191]' if yield_biochar > 0 else '0 (Sem fixação de carbono estável)'}
        * **Sequestro Estável:** {carbon_removed_t:,.1f} tCO2eq/ano
        """)
    with prod_cols[1]:
        st.warning(f"""
        **🛢️ Fração Líquida: Bio-óleo & Aquoso**
        * **Rendimento:** {yield_biooil*100:.1f}% em massa
        * **Produção:** **{calculated_biooil:,.1f} toneladas/ano**
        * **Características:** Rico em compostos químicos ou nulo dependendo do tratamento [191]
        """)
    with prod_cols[2]:
        st.success(f"""
        **💨 Fração Gasosa: Gás de Síntese / Biogás**
        * **Rendimento:** {yield_syngas*100:.1f}% em massa
        * **Produção:** **{calculated_syngas:,.1f} toneladas/ano**
        * **Uso principal:** Reintroduzido para autossustentação térmica ou motores de cogeração elétrica (CHP) [191]
        """)

    st.markdown(f"""
    #### 🔍 Parecer Científico-Tecnológico e Justificativa de Potência
    {explanation_tech}
    
    * **Justificativa da Potência Estimada Gerada:**
      A potência gerada de **{calculated_elec:,.1f} MWh/ano** para a escala selecionada baseia-se na eficiência térmica e fatores de conversão estabelecidos pelo PPGEEL/UDESC [191]. Ao assumir eficiência de 25% acoplada ao LHV típico da biomassa padrão (13,75 MJ/kg), cada tonelada processada fornece **0,9548 MWh** de eletricidade injetada diretamente na rede [Calcular Potencial Elétrico de Resíduos Agrícolas.pdf]. Esse modelo híbrido de previsão e dimensionamento garante rigor para as usinas catarinenses [184, 191].
      
    * **Modularidade e Escalabilidade (Módulos Menores em Paralelo):**
      Para alcançar a potência total estimada sem sobrecarregar a cadeia logística, recomenda-se a utilização de **módulos menores acoplados em paralelo** (múltiplos reatores com capacidade de 2.000 a 5.000 t/ano). Esta configuração permite escalar a geração elétrica de forma flexível de acordo com a sazonalidade, simplifica a manutenção programada e otimiza a eficiência térmica.
      
    * **Maior Viabilidade com Menor Tempo de Execução:** Conclui-se que a **Pirólise Lenta (Slow Pyrolysis)** apresenta a maior viabilidade financeira e o menor tempo de execução física no Brasil para fins de descarbonização do solo catarinense. Ela minimiza o custo de capital inicial (CAPEX), maximiza a estabilidade e o teor de carbono no biocarvão (>500 anos no solo) e permite uma implantação descentralizada ágil (12 a 18 meses) conectando cooperativas agrícolas regionais ao polo industrial de Joinville [Plano de Trabalho, 128; relatorio-logistica-biocarvao-v2.pdf].
    """)


with tab_calculator:
    st.header("🏭 Plano de Descarbonização para Sua Indústria")
    st.markdown("""
    Informe o consumo de energia da sua planta. A ferramenta monta o inventário de **Escopo 1 e 2**,
    avalia medidas de redução com custo por tonelada e prazo, e propõe um **roteiro de 36 meses**.
    A compensação com créditos de remoção (biocarvão) aparece **separada** da redução própria e cobre apenas o residual.
    O saldo das usinas de pirólise já desconta o que foi contratado pelas indústrias do sistema multiagente.
    """)

    # ---------------- Dados individuais da indústria ----------------
    municipios = df_sc["municipio"].tolist()
    for _k, _v in perfil_do_setor("Outro").items():          # valores iniciais dos campos (uma vez por sessão)
        st.session_state.setdefault(_k, _v)
    st.session_state.setdefault("rend_biocarvao", 10)

    def _aplicar_perfil(p_novo: dict, avisos=()):
        if p_novo.get("ind_city") not in municipios:
            avisos = list(avisos) + [f"Município '{p_novo.get('ind_city')}' fora da base: usei Joinville."]
            p_novo["ind_city"] = "Joinville"
        tipos = {c[0]: c[3] for c in CAMPOS_PERFIL}
        for _k, _v in p_novo.items():
            if _k in ("f_baixa", "f_media"):
                _v = int(_v)
            elif tipos.get(_k) == "num":
                _v = float(_v or 0.0)          # number_input exige o mesmo tipo do min_value
            elif tipos.get(_k) == "bool":
                _v = bool(_v)
            st.session_state[_k] = _v
        st.session_state["perfil_avisos"] = list(avisos)

    def _carregar_modelo():
        _aplicar_perfil(perfil_do_setor(st.session_state["modelo_setor"]))
        st.session_state["perfil_origem"] = f"Modelo setorial ilustrativo: {st.session_state['modelo_setor']}"

    def _carregar_arquivo():
        arq = st.session_state.get("arquivo_perfil")
        if arq is None:
            st.session_state["perfil_avisos"] = ["Escolha um arquivo antes de aplicar."]
            return
        try:
            p_lido, avisos_lidos = ler_arquivo(arq.name, arq.getvalue())
            _aplicar_perfil(p_lido, avisos_lidos)
            st.session_state["perfil_origem"] = f"Arquivo da empresa: {arq.name}"
        except Exception as exc:
            st.session_state["perfil_avisos"] = [f"Não consegui ler o arquivo: {exc}"]

    with st.container(border=True):
        st.markdown("**📁 Dados da sua indústria** — comece por um modelo do setor ou envie as faturas da planta.")
        dcol1, dcol2, dcol3 = st.columns([1.2, 1.6, 1.2])
        with dcol1:
            st.selectbox("Modelo setorial (ilustrativo)", SETORES, key="modelo_setor")
            st.button("Carregar modelo do setor", on_click=_carregar_modelo, use_container_width=True)
        with dcol2:
            st.file_uploader("Arquivo da empresa (.xlsx, .csv ou .json)", type=["xlsx", "csv", "json"], key="arquivo_perfil",
                             help="Excel da planilha-modelo (abas Perfil e Consumo mensal), CSV com consumo mensal "
                                  "ou o perfil .json salvo aqui antes. Os dados ficam só na sua sessão.")
            st.button("Aplicar dados do arquivo", on_click=_carregar_arquivo, use_container_width=True)
        with dcol3:
            st.download_button("⬇️ Planilha-modelo (Excel)", data=planilha_modelo(),
                               file_name="perfil_industria_modelo.xlsx", use_container_width=True,
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            st.caption(st.session_state.get("perfil_origem", "Valores padrão — substitua pelos dados da planta."))
        for _a in st.session_state.get("perfil_avisos", []):
            st.warning(_a)

    col_ind1, col_ind2 = st.columns([1, 2])
    with col_ind1:
        st.subheader("📋 Dados da planta")
        ind_name = st.text_input("Nome da indústria", key="ind_name")
        ind_setor = st.selectbox("Setor", SETORES, key="ind_setor")
        ind_city = st.selectbox("Município da operação", municipios, key="ind_city")
        city_coords = df_sc[df_sc["municipio"] == ind_city].iloc[0]

        energy_demand = st.number_input("Eletricidade (MWh/ano)", min_value=0.0, step=500.0, key="energy_demand")
        preco_elet_atual = st.number_input("Preço atual da eletricidade (R$/MWh)", min_value=0.0, step=10.0, key="preco_elet")

        st.markdown("**Combustíveis de processo (por ano)**")
        consumo_comb = {}
        for nome_c in COMBUSTIVEIS:
            consumo_comb[nome_c] = st.number_input(nome_c, min_value=0.0, step=1000.0 if "(t)" not in nome_c else 10.0,
                                                   key=f"comb_{nome_c}")
        diesel_l = st.number_input("Diesel da frota própria (L/ano)", min_value=0.0, step=5000.0, key="diesel_l")
        processo_t = st.number_input("Emissões de processo, não energéticas (tCO2e/ano)", min_value=0.0, step=100.0,
                                     key="processo_t", help="Ex.: descarbonatação de argila/calcário em cerâmica e vidro.")

        st.markdown("**Perfil de temperatura do calor de processo (%)**")
        f_baixa = st.slider("Baixa (< 100 °C): lavagem, secagem, água quente", 0, 100, key="f_baixa")
        if st.session_state.get("f_media", 0) > 100 - f_baixa:
            st.session_state["f_media"] = 100 - f_baixa
        f_media = (st.slider("Média (100–400 °C): vapor, estufas, cura", 0, 100 - f_baixa, key="f_media")
                   if f_baixa < 100 else 0)
        f_alta = 100 - f_baixa - f_media
        st.caption(f"Alta (> 400 °C): fornos e fusão — {f_alta}%")

        with st.expander("🌱 Dados para remoção de carbono"):
            st.number_input("Resíduo de biomassa próprio (t/ano, base seca)", min_value=0.0, step=500.0, key="biomassa_propria_t")
            st.slider("Rendimento de biocarvão da pirólise (% da biomassa)", 5, 40, key="rend_biocarvao",
                      help="10% é o rendimento usado no relatório do pós-doutorado; pirólise lenta otimizada chega a 25–35%.")
            st.number_input("Área agrícola de parceiros para aplicação no solo (ha)", min_value=0.0, step=100.0, key="area_agricola_ha")
            st.checkbox("Há parceiro em concreto, asfalto ou pré-moldados", key="parceiro_construcao")
            st.checkbox("Há acesso a armazenamento geológico de CO2", key="acesso_geologico")
            st.number_input("CO2 biogênico concentrado capturável (t/ano)", min_value=0.0, step=1000.0, key="co2_biogenico_t",
                            help="Ex.: CO2 da fermentação ou de caldeira a biomassa com captura.")
            st.number_input("Resíduo alcalino disponível — escória, RCD (t/ano)", min_value=0.0, step=1000.0, key="residuo_alcalino_t")

        with st.expander("⚙️ Premissas (editáveis)"):
            fator_rede = st.number_input("Fator de emissão do SIN (tCO2/MWh, MCTI)", min_value=0.0, value=FATOR_EMISSAO_REDE,
                                         step=0.001, format="%.4f")
            precos_c = {nome_c: st.number_input(f"Preço — {nome_c} (R$)", min_value=0.0, key=f"preco_{nome_c}")
                        for nome_c in COMBUSTIVEIS}
            taxa = st.number_input("Taxa de desconto (% a.a.)", min_value=0.0, value=12.0, step=0.5) / 100
            vida = st.number_input("Vida útil dos equipamentos (anos)", min_value=1, value=15, step=1)
            ganho_ef = st.slider("Ganho de eficiência térmica (%)", 0, 30, 10) / 100
            cop = st.number_input("COP da bomba de calor", min_value=1.0, value=3.0, step=0.1)
            preco_bio = st.number_input("Preço da biomassa (R$/GJ)", min_value=0.0, value=25.0)
            preco_pir = st.number_input("Preço do syngas/bio-óleo (R$/GJ)", min_value=0.0, value=60.0)
            dist_max = st.number_input("Distância máxima para combustível de pirólise (km)", min_value=0.0, value=200.0)
            premio_hvo = st.number_input("Sobrepreço do HVO sobre o diesel (R$/L)", min_value=0.0, value=2.0)
            limite_crve = st.slider("Limite de uso de créditos (CRVE) na conciliação SBCE (%) — hipótese", 0, 100, 15) / 100

    with col_ind1:
        st.download_button("💾 Salvar perfil desta planta (.json)",
                           data=exportar_json({k: st.session_state.get(k) for k in CHAVES_PERFIL}),
                           file_name=f"perfil_{''.join(c if c.isalnum() else '_' for c in ind_name)}.json",
                           mime="application/json", use_container_width=True,
                           help="Guarde o arquivo e envie-o na próxima visita para recuperar todos os dados.")

    perfil = PerfilIndustria(
        nome=ind_name, lat=float(city_coords["lat"]), lon=float(city_coords["lon"]),
        eletricidade_mwh=energy_demand, preco_eletricidade=preco_elet_atual,
        combustiveis=consumo_comb, diesel_frota_l=diesel_l, emissoes_processo_t=processo_t,
        frac_baixa=f_baixa / 100, frac_media=f_media / 100, frac_alta=f_alta / 100,
    )
    premissas = Premissas(
        fator_rede=fator_rede, precos_combustiveis=precos_c, taxa_desconto=taxa, vida_util_anos=int(vida),
        ganho_eficiencia=ganho_ef, cop_bomba_calor=cop, preco_biomassa_gj=preco_bio,
        preco_combustivel_pirolise_gj=preco_pir, distancia_max_combustivel_km=dist_max, premio_hvo_l=premio_hvo,
        preco_eletricidade_pirolise=electricity_price, preco_credito_remocao=carbon_price_display,
        preco_cota_sbce=engine.auction_price if engine.auction_price > 0 else 100.0,
        fracao_alocacao_gratuita={"Alocação Gratuita": 0.9, "Leilão por Consignação": 0.5}.get(sbce_mode, 0.0),
        limite_uso_crve=limite_crve,
    )
    plano = plano_completo(perfil, premissas, engine.plants)
    inv = plano["inventario"]
    portfolio_escolhido, res_port, pacote = None, {}, None   # preenchidos abaixo quando há plano

    with col_ind2:
        st.subheader(f"📊 Resultado — {ind_name}")
        if inv["total_t"] <= 0:
            st.info("Informe ao menos um consumo de energia para gerar o plano.")
        else:
            reducao = plano["abatimento_total_t"]
            comp = plano["compensacao"]
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Emissões atuais", f"{inv['total_t']:,.0f} tCO2e/ano")
            m2.metric("Redução própria", f"{reducao / inv['total_t']:.0%}", f"-{reducao:,.0f} tCO2e/ano", delta_color="inverse")
            m3.metric("Residual", f"{plano['residual_t']:,.0f} tCO2e/ano")
            m4.metric("Compensação disponível", f"{comp['creditos_comprados_t']:,.0f} tCO2e",
                      help="Créditos de remoção (biocarvão) ainda não vendidos pelas usinas.")

            st.markdown(f"**Enquadramento no SBCE:** {plano['sbce']['enquadramento']} "
                        f"— Escopo 1 estacionário: {inv['escopo1_estacionario_t']:,.0f} tCO2e/ano.")
            st.caption("O SBCE regula emissões diretas de instalações e fontes; o Escopo 2 não entra na conciliação. "
                       "Calendário (art. 50): regulamentação em 2025–2026, instrumentos de relato em 2027, "
                       "somente monitoramento e relato em 2028–2029, implementação plena depois.")

            st.markdown("#### 🧾 Inventário")
            df_inv = pd.DataFrame(inv["linhas"])
            df_inv["Participação"] = df_inv["tCO2e/ano"] / inv["total_t"]
            st.dataframe(df_inv.style.format({"Energia (GJ/ano)": "{:,.0f}", "tCO2e/ano": "{:,.1f}", "Participação": "{:.0%}"}),
                         use_container_width=True, hide_index=True)

            portfolio_escolhido = None
            if plano["medidas"]:
                st.markdown("#### 📉 Curva de custo marginal de abatimento (MACC)")
                df_m = pd.DataFrame(plano["medidas"]).drop(columns=["_red_e1_est"])
                df_macc = df_m[df_m["Abatimento (tCO2e/ano)"] > 0].sort_values("Custo (R$/tCO2e)").reset_index(drop=True)
                larguras = df_macc["Abatimento (tCO2e/ano)"]
                inicio = larguras.cumsum() - larguras
                fig_macc = go.Figure(go.Bar(
                    x=inicio + larguras / 2, y=df_macc["Custo (R$/tCO2e)"], width=larguras,
                    marker_color=["#2e7d32" if c < 0 else "#f9a825" for c in df_macc["Custo (R$/tCO2e)"]],
                    marker_line_color="white", marker_line_width=1,
                    customdata=df_macc[["Medida", "Abatimento (tCO2e/ano)", "Prazo (meses)"]],
                    hovertemplate="<b>%{customdata[0]}</b><br>%{y:,.0f} R$/tCO2e<br>%{customdata[1]:,.0f} tCO2e/ano"
                                  "<br>Prazo: %{customdata[2]} meses<extra></extra>",
                ))
                fig_macc.update_layout(xaxis_title="Abatimento acumulado (tCO2e/ano)", yaxis_title="Custo (R$/tCO2e)",
                                       height=380, margin=dict(t=20, b=40), showlegend=False)
                st.plotly_chart(fig_macc, use_container_width=True)
                st.caption("Barras verdes têm custo negativo: a economia de combustível paga o investimento ao longo da vida útil.")

                st.markdown("#### 🗓️ Roteiro de implantação")
                df_f = pd.DataFrame(plano["fases"]).drop(columns=["_red_e1_est", "Escopo"])
                st.dataframe(df_f.style.format({
                    "Abatimento (tCO2e/ano)": "{:,.0f}", "CAPEX (R$)": "R$ {:,.0f}", "Δ OPEX (R$/ano)": "R$ {:,.0f}",
                    "Custo anualizado (R$/ano)": "R$ {:,.0f}", "Custo (R$/tCO2e)": "{:,.0f}"}),
                    use_container_width=True, hide_index=True)

                df_traj = pd.DataFrame(plano["trajetoria"])
                fig_traj = px.line(df_traj, x="Mês", y=["Sem ação", "Com roteiro"], line_shape="hv",
                                   labels={"value": "tCO2e/ano", "variable": ""},
                                   color_discrete_map={"Sem ação": "#9e9e9e", "Com roteiro": "#2e7d32"})
                fig_traj.update_layout(height=320, margin=dict(t=20, b=40), legend=dict(orientation="h", y=1.1))
                st.plotly_chart(fig_traj, use_container_width=True)

                capex_total = df_m["CAPEX (R$)"].sum()
                opex_total = df_m["Δ OPEX (R$/ano)"].sum()
                c1, c2 = st.columns(2)
                c1.metric("CAPEX total do roteiro", f"R$ {capex_total:,.0f}")
                c2.metric("Variação de custo operacional", f"R$ {opex_total:,.0f}/ano",
                          help="Negativo = economia anual (combustível evitado menos novos insumos).")
                if plano["eletricidade_extra_mwh"] > 0:
                    st.caption(f"A eletrificação acrescenta {plano['eletricidade_extra_mwh']:,.0f} MWh/ano, já incluídos nas medidas de eletricidade renovável.")

                # ---------------- Portfólio ótimo (MILP) ----------------
                st.markdown("#### 🎯 Portfólio ótimo de medidas (MILP)")
                st.caption("A curva acima ordena as medidas por custo por tonelada. Aqui o otimizador escolhe **quais medidas, "
                           "em que ano e em que escala** reduzem mais emissões dentro do orçamento de cada ano e do prazo da empresa. "
                           "O CAPEX é distribuído pelos meses de implantação. A comparação mostra o que se perderia seguindo só a curva de custo.")
                capex_todas = float(sum(m["CAPEX (R$)"] for m in plano["medidas"]))
                po1, po2, po3 = st.columns(3)
                with po1:
                    orc_total = st.number_input("Orçamento total de CAPEX (R$)", min_value=0.0,
                                                value=float(round(capex_todas * 0.5, -5)), step=500_000.0, key="po_orc")
                    prazo_lim = st.select_slider("Prazo-limite (meses)", options=[12, 18, 24, 30, 36, 48, 60], value=36, key="po_prazo")
                with po2:
                    objetivo_txt = st.radio("Objetivo", ["Mais redução acumulada (agir cedo)", "Mais redução anual no prazo"], key="po_obj")
                    modular = st.checkbox("Permitir implantação em módulos", value=True, key="po_mod",
                                          help="Eficiência, bomba de calor, caldeira a biomassa e syngas podem ser feitos em partes, em anos diferentes.")
                with po3:
                    limitar_opex = st.checkbox("Limitar aumento de OPEX", value=False, key="po_lopex")
                    opex_max = st.number_input("Aumento máximo de OPEX (R$/ano)", value=0.0, step=100_000.0, key="po_opex",
                                               disabled=not limitar_opex)
                n_anos_po = max(1, -(-int(prazo_lim) // 12))
                st.markdown("**Orçamento por ano (R$)**")
                cols_ano = st.columns(n_anos_po)
                orc_anos = [c.number_input(f"Ano {k + 1}", min_value=0.0, value=float(round(orc_total / n_anos_po, -5)),
                                           step=500_000.0, key=f"po_ano_{k}") for k, c in enumerate(cols_ano)]
                nomes_medidas = [m["Medida"] for m in plano["medidas"]]
                pm1, pm2 = st.columns(2)
                obrig = pm1.multiselect("Medidas obrigatórias", nomes_medidas, key="po_obrig")
                exclu = pm2.multiselect("Medidas excluídas", [n for n in nomes_medidas if n not in obrig], key="po_excl")
                restr = RestricoesPortfolio(orcamento_total=orc_total, orcamento_por_ano=orc_anos, prazo_limite_meses=int(prazo_lim),
                                            objetivo="acumulada" if objetivo_txt.startswith("Mais redução acumulada") else "no prazo",
                                            opex_adicional_max=opex_max if limitar_opex else None,
                                            obrigatorias=obrig, excluidas=exclu, permitir_modular=modular)
                res_port = otimizar_portfolio(plano["medidas"], restr, premissas.fator_rede)
                ref_macc = guloso_macc(plano["medidas"], restr, premissas.fator_rede)
                if res_port.get("status") not in ("otimo", "limite_tempo"):
                    st.warning(res_port.get("mensagem", "Não foi possível otimizar com essas restrições."))
                else:
                    portfolio_escolhido = res_port["escolhidas"]
                    pq1, pq2, pq3 = st.columns(3)
                    pq1.metric(f"Redução anual no mês {prazo_lim}", f"{res_port['reducao_no_prazo_t']:,.0f} tCO2e",
                               f"{res_port['reducao_no_prazo_t'] - ref_macc['reducao_no_prazo_t']:+,.0f} vs. seguir a curva de custo")
                    pq2.metric(f"Redução acumulada até o mês {prazo_lim}", f"{res_port['reducao_acumulada_t']:,.0f} tCO2e",
                               f"{res_port['reducao_acumulada_t'] - ref_macc['reducao_acumulada_t']:+,.0f} vs. curva de custo")
                    pq3.metric("CAPEX usado", f"R$ {res_port['capex_total']:,.0f}",
                               f"de R$ {orc_total:,.0f} disponíveis", delta_color="off")

                    # Cronograma (Gantt)
                    fig_g = go.Figure()
                    for m in portfolio_escolhido:
                        rot = m["Medida"] + (f" ({m['Fração implantada']:.0%})" if m["Fração implantada"] < 0.999 else "")
                        fig_g.add_bar(y=[rot], x=[max(m["Prazo (meses)"], 0.5)], base=[m["Início (mês)"]], orientation="h",
                                      marker_color="#2e7d32", showlegend=False,
                                      hovertemplate=f"{rot}<br>Implantação: mês {m['Início (mês)']}–{m['Em operação (mês)']}"
                                                    f"<br>{m['Abatimento (tCO2e/ano)']:,.0f} tCO2e/ano<extra></extra>")
                    fig_g.add_vline(x=prazo_lim, line_dash="dash", line_color="#c62828",
                                    annotation_text="prazo-limite", annotation_position="top")
                    fig_g.update_layout(height=80 + 46 * max(1, len(portfolio_escolhido)), margin=dict(t=30, b=30, l=10),
                                        xaxis_title="Mês (barra = implantação)", barmode="overlay")
                    st.plotly_chart(fig_g, use_container_width=True)

                    meses_po = list(range(int(prazo_lim) + 13))
                    df_cmp = pd.DataFrame({
                        "Mês": meses_po,
                        "Sem ação": [inv["total_t"]] * len(meses_po),
                        "Seguindo a curva de custo": [inv["total_t"] - v for v in ref_macc["abatimento_mensal"]],
                        "Portfólio ótimo": [inv["total_t"] - v for v in res_port["abatimento_mensal"]]})
                    fig_cmp = px.line(df_cmp, x="Mês", y=["Sem ação", "Seguindo a curva de custo", "Portfólio ótimo"],
                                      line_shape="hv", labels={"value": "tCO2e/ano", "variable": ""},
                                      color_discrete_map={"Sem ação": "#9e9e9e", "Seguindo a curva de custo": "#f9a825",
                                                          "Portfólio ótimo": "#2e7d32"})
                    fig_cmp.update_layout(height=320, margin=dict(t=20, b=30), legend=dict(orientation="h", y=1.12))
                    st.plotly_chart(fig_cmp, use_container_width=True)

                    df_po = pd.DataFrame(portfolio_escolhido)[["Medida", "Fração implantada", "Início (mês)", "Em operação (mês)",
                                                               "Abatimento (tCO2e/ano)", "CAPEX (R$)", "Δ OPEX (R$/ano)"]]
                    st.dataframe(df_po.style.format({"Fração implantada": "{:.0%}", "Abatimento (tCO2e/ano)": "{:,.0f}",
                                                     "CAPEX (R$)": "R$ {:,.0f}", "Δ OPEX (R$/ano)": "R$ {:,.0f}"}),
                                 use_container_width=True, hide_index=True)
                    st.caption("CAPEX por ano: " + " · ".join(f"Ano {k + 1}: R$ {v:,.0f}" for k, v in enumerate(res_port["capex_por_ano"])))

                    with st.expander("📈 Quanto cada real de orçamento compra de redução (fronteira)"):
                        df_fr = pd.DataFrame(fronteira_orcamento(plano["medidas"], restr, 9, premissas.fator_rede))
                        fig_fr = px.line(df_fr, x="Orçamento (R$)", y=["Ótimo — redução no prazo (tCO2e/ano)",
                                                                       "MACC — redução no prazo (tCO2e/ano)"],
                                         markers=True, labels={"value": "tCO2e/ano no prazo", "variable": ""},
                                         color_discrete_sequence=["#2e7d32", "#f9a825"])
                        fig_fr.update_layout(height=320, margin=dict(t=20, b=30), legend=dict(orientation="h", y=1.12))
                        st.plotly_chart(fig_fr, use_container_width=True)
                        st.caption("Os orçamentos anuais são escalados na mesma proporção. Obrigatórias são ignoradas na fronteira.")

            st.markdown("#### 🌱 Compensação do residual (separada da redução)")
            st.write(f"Residual após o roteiro: **{comp['residual_t']:,.0f} tCO2e/ano**. "
                     f"Créditos de remoção disponíveis nas usinas: **{comp['creditos_disponiveis_t']:,.0f} tCO2e**. "
                     f"Compra sugerida: **{comp['creditos_comprados_t']:,.0f} tCO2e** a R$ {premissas.preco_credito_remocao:,.0f}/t "
                     f"(**R$ {comp['custo_r']:,.0f}/ano**).")
            if comp["nao_coberto_t"] > 0:
                st.warning(f"{comp['nao_coberto_t']:,.0f} tCO2e/ano ficam sem cobertura pelas usinas simuladas.")

            sb = plano["sbce"]
            if sb["aplicavel"]:
                st.markdown("#### ⚖️ Cenário de conformidade SBCE (após implementação plena)")
                s1, s2 = st.columns(2)
                s1.metric("Custo de cotas sem ação", f"R$ {sb['sem_acao_r']:,.0f}/ano")
                s2.metric("Custo de cotas com roteiro", f"R$ {sb['com_roteiro_r']:,.0f}/ano",
                          f"R$ {sb['com_roteiro_r'] - sb['sem_acao_r']:,.0f}", delta_color="inverse")
                st.caption(f"Hipóteses: modo {sbce_mode}, cotas gratuitas de {sb['cotas_gratuitas_t']:,.0f} tCO2e, "
                           f"preço de R$ {premissas.preco_cota_sbce:,.0f}/cota. Os parâmetros reais dependem do Plano Nacional de Alocação.")

            st.markdown("#### 🏦 Pacote de financiamento")
            st.caption("Gera o fluxo de caixa com financiamento, os indicadores pedidos por bancos (VPL, TIR, payback, DSCR) "
                       "e o plano de MRV de cada medida. O relatório HTML pode ser impresso em PDF (Ctrl+P).")
            fcol1, fcol2, fcol3 = st.columns(3)
            with fcol1:
                fin_frac = st.slider("Parcela financiada (%)", 0, 100, 70, key="fin_frac") / 100
                fin_juros = st.number_input("Juros do financiamento (% a.a.)", min_value=0.0, value=11.0, step=0.5, key="fin_juros") / 100
            with fcol2:
                fin_prazo = st.number_input("Prazo total (anos)", min_value=1, value=8, step=1, key="fin_prazo")
                fin_carencia = st.number_input("Carência (anos)", min_value=0, value=1, step=1, key="fin_carencia")
            with fcol3:
                fin_horiz = st.number_input("Horizonte de análise (anos)", min_value=3, value=15, step=1, key="fin_horiz")
                fin_sbce = st.checkbox("Incluir economia de cotas SBCE", value=True, key="fin_sbce")
            cond_fin = CondicoesFinanciamento(fracao_financiada=fin_frac, taxa_juros=fin_juros, prazo_anos=int(fin_prazo),
                                              carencia_anos=int(min(fin_carencia, fin_prazo - 1)), taxa_desconto=premissas.taxa_desconto,
                                              horizonte_anos=int(fin_horiz), incluir_economia_sbce=fin_sbce)
            usar_port = portfolio_escolhido is not None and st.checkbox(
                "Usar o portfólio ótimo (medidas, escala e cronograma) no pacote", value=True, key="fin_usar_port")
            if usar_port:
                red_e1 = sum(m.get("_red_e1_est", 0.0) for m in portfolio_escolhido)
                sbce_port = custo_conformidade_sbce(inv["escopo1_estacionario_t"],
                                                    max(0.0, inv["escopo1_estacionario_t"] - red_e1),
                                                    plano["compensacao"]["creditos_comprados_t"], premissas)
                sbce_port["enquadramento"] = plano["sbce"]["enquadramento"]
                plano_fin = dict(plano, medidas=portfolio_escolhido, sbce=sbce_port)
                origem = (f"Portfólio otimizado (MILP): orçamento de R$ {orc_total:,.0f}, prazo-limite de {prazo_lim} meses, "
                          f"objetivo '{objetivo_txt}'.")
            else:
                plano_fin, origem = plano, "Todas as medidas avaliadas, implantadas a partir do ano 0."
            pacote = montar_pacote(perfil, premissas, plano_fin, cond_fin, origem)
            ind_fin = pacote["indicadores"]
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("VPL do projeto", f"R$ {ind_fin['vpl_projeto']:,.0f}")
            k2.metric("TIR do projeto", f"{ind_fin['tir_projeto']:.1%}" if ind_fin["tir_projeto"] is not None else "—")
            k3.metric("Payback simples", f"{ind_fin['payback_anos']} anos" if ind_fin["payback_anos"] else "> horizonte")
            k4.metric("DSCR mínimo", f"{ind_fin['dscr_min']:.2f}x" if ind_fin["dscr_min"] else "—",
                      help="Benefício anual ÷ serviço da dívida. Bancos costumam exigir pelo menos 1,2–1,3x.")
            df_fc = pd.DataFrame(pacote["fluxo_de_caixa"])
            fig_fc = go.Figure()
            fig_fc.add_bar(x=df_fc["Ano"], y=df_fc["Fluxo do acionista (R$)"], name="Fluxo do acionista",
                           marker_color=["#c62828" if v < 0 else "#2e7d32" for v in df_fc["Fluxo do acionista (R$)"]])
            fig_fc.add_scatter(x=df_fc["Ano"], y=df_fc["Fluxo do projeto (R$)"].cumsum(), name="Projeto acumulado",
                               mode="lines+markers", line=dict(color="#046A38"))
            fig_fc.update_layout(height=300, margin=dict(t=20, b=30), yaxis_title="R$", legend=dict(orientation="h", y=1.12))
            st.plotly_chart(fig_fc, use_container_width=True)
            nome_arq = "".join(ch if ch.isalnum() else "_" for ch in ind_name).strip("_") or "industria"
            d1, d2 = st.columns(2)
            d1.download_button("📄 Relatório para o banco (HTML → PDF)", data=relatorio_html(pacote).encode("utf-8"),
                               file_name=f"pacote_financiamento_{nome_arq}.html", mime="text/html", use_container_width=True)
            d2.download_button("🧾 Dados do pacote (JSON com hash)", data=json.dumps(pacote, ensure_ascii=False, indent=2).encode("utf-8"),
                               file_name=f"pacote_financiamento_{nome_arq}.json", mime="application/json", use_container_width=True)
            st.caption(f"Hash SHA-256: `{pacote['hash_sha256'][:16]}…` — qualquer alteração no JSON muda o hash.")

            st.markdown("#### 🏭 Usinas de pirólise — saldo disponível")
            df_u = pd.DataFrame(plano["usinas"])
            st.dataframe(df_u.rename(columns={
                "usina": "Usina", "municipio": "Município", "distancia_km": "Distância rodoviária (km)",
                "eletricidade_disp_mwh": "Eletricidade disponível (MWh/ano)",
                "creditos_remocao_disp_t": "Créditos de remoção disponíveis (tCO2e)",
                "combustivel_equiv_gj": "Equivalente em syngas/bio-óleo (GJ/ano)"}).style.format(precision=0, thousands="."),
                use_container_width=True, hide_index=True)


with tab_removal:
    st.header("🪨 Rotas de Remoção de Carbono de Longo Prazo")
    st.markdown(f"""
    Depois de reduzir o que for possível, sobra um **residual de {plano['residual_t']:,.0f} tCO2e/ano** para
    **{st.session_state.get('ind_name', 'a planta')}** (setor: {st.session_state.get('ind_setor', 'Outro')}).
    Esta aba compara rotas que **retiram CO2 da atmosfera e o armazenam por séculos ou mais** e mostra quais
    fazem sentido com os dados desta empresa.
    """)
    with st.expander("📐 Como as remoções entram no relato (leia antes de usar os números)", expanded=False):
        st.markdown("""
        - **Remoção não abate o Escopo 1 ou 2.** No GHG Protocol (Land Sector and Removals Standard, versão 1.0 de
          janeiro de 2026, em vigor a partir de 2027), remoções são relatadas **separadamente**: Escopo 1 quando
          acontecem na operação da empresa (ex.: pirólise própria com biocarvão aplicado em área própria) e Escopo 3
          quando acontecem na cadeia de valor. Também é preciso monitorar e contabilizar reversões (permanência).
        - **No SBCE**, remoções certificadas por metodologia credenciada viram **CRVE**, que pode ser entregue na
          conciliação até o limite definido no Plano Nacional de Alocação.
        - **Biocarvão como redutor ou combustível** (ex.: aciaria, caldeira) é **redução por substituição**, não
          remoção: o carbono volta à atmosfera.
        - **Permanência do biocarvão:** só conta o carbono que permanece 100 anos. O app usa o fator do IPCC
          (2019 Refinement) de **0,80** para pirólise a 450–600 °C (0,89 acima de 600 °C; 0,65 entre 350 e 450 °C).
        """)

    rend = st.session_state.get("rend_biocarvao", 10) / 100
    bc_proprio = st.session_state.get("biomassa_propria_t", 0.0) * rend
    bc_usinas = plano["compensacao"]["creditos_disponiveis_t"] / CO2_POR_T_BIOCARVAO
    rc1, rc2, rc3 = st.columns(3)
    rc1.metric("Residual a cobrir", f"{plano['residual_t']:,.0f} tCO2e/ano")
    rc2.metric("Biocarvão próprio", f"{bc_proprio:,.0f} t/ano",
               help="Resíduo de biomassa próprio × rendimento de biocarvão (dados da calculadora).")
    rc3.metric("Biocarvão disponível nas usinas", f"{bc_usinas:,.0f} t/ano",
               help="Saldo de biocarvão ainda não vendido pelas usinas do sistema multiagente.")

    with st.expander("⚖️ Pesos dos critérios e câmbio", expanded=False):
        pcols = st.columns(3)
        pesos = {k: pcols[i % 3].slider(k, 0, 50, v, key=f"peso_{i}") for i, (k, v) in enumerate(PESOS_PADRAO.items())}
        cambio = st.number_input("Câmbio (R$ por US$) para converter custos de referência", min_value=1.0, value=5.5,
                                 step=0.1, key="rem_cambio")
        regiao_bas = st.checkbox("Há basalto (pó de rocha) a distância econômica", value=ind_city in (
            "Chapecó", "Xanxerê", "Concórdia", "Campos Novos", "Lages", "Canoinhas", "Itaiópolis"), key="rem_basalto",
            help="Oeste e planalto catarinenses estão sobre a Formação Serra Geral (basalto).")
        nota_corte = st.slider("Nota mínima para entrar no plano de remoção", 0, 100, 50, key="rem_corte")

    dados_rem = DadosRemocao(
        setor=st.session_state.get("ind_setor", "Outro"), residual_t=plano["residual_t"],
        biocarvao_proprio_t=bc_proprio, biocarvao_usinas_t=bc_usinas,
        area_agricola_ha=st.session_state.get("area_agricola_ha", 0.0),
        tem_parceiro_construcao=st.session_state.get("parceiro_construcao", False),
        tem_acesso_geologico=st.session_state.get("acesso_geologico", False),
        tem_co2_biogenico_t=st.session_state.get("co2_biogenico_t", 0.0),
        tem_residuo_alcalino_t=st.session_state.get("residuo_alcalino_t", 0.0),
        cambio_brl_usd=cambio, regiao_basaltica=regiao_bas)
    aval = avaliar_rotas(dados_rem, pesos)
    df_av = pd.DataFrame(aval)

    st.markdown("#### 🏅 Ranking das rotas para esta empresa")
    fig_rk = px.bar(df_av.iloc[::-1], x="Nota (0–100)", y="Rota", orientation="h", color="Viável nesta empresa",
                    color_discrete_map={"Sim": "#2e7d32", "Não": "#b0bec5"}, text=df_av.iloc[::-1]["Nota (0–100)"].round(0))
    fig_rk.update_layout(height=360, margin=dict(t=10, b=30, l=10), legend_title_text="Viável com os dados desta empresa")
    st.plotly_chart(fig_rk, use_container_width=True)

    st.dataframe(df_av[["Rota", "Viável nesta empresa", "Nota (0–100)", "Potencial (tCO2/ano)", "Limitado por",
                        "Cobre do residual (%)", "Faixa de custo (US$/tCO2)", "Custo médio (R$/tCO2)",
                        "Permanência (anos)", "TRL", "Requisito", "Metodologias"]].style.format({
        "Nota (0–100)": "{:.0f}", "Potencial (tCO2/ano)": "{:,.0f}", "Cobre do residual (%)": "{:.0%}",
        "Custo médio (R$/tCO2)": "R$ {:,.0f}"}), use_container_width=True, hide_index=True)

    st.markdown("#### 🧩 Plano de remoção para o residual")
    plano_rem = pd.DataFrame(portfolio_remocao(aval, plano["residual_t"], nota_corte))
    if plano_rem.empty:
        st.success("Não há residual a cobrir.")
    else:
        st.dataframe(plano_rem.style.format({"Remoção (tCO2/ano)": "{:,.0f}", "Custo (R$/ano)": "R$ {:,.0f}"}, na_rep="a cotar"),
                     use_container_width=True, hide_index=True)
        coberto = plano_rem[~plano_rem["Rota"].str.startswith("Não coberto")]
        if not coberto.empty:
            st.caption(f"Rotas próprias cobrem {coberto['Remoção (tCO2/ano)'].sum():,.0f} tCO2/ano a "
                       f"R$ {coberto['Custo (R$/ano)'].sum():,.0f}/ano (custo de referência de mercado, não orçamento).")

    st.markdown("#### 🔍 Permanência × custo")
    fig_pc = px.scatter(df_av, x="Custo médio (R$/tCO2)", y="Permanência (anos)", log_y=True, text="Rota",
                        size=df_av["Potencial (tCO2/ano)"].clip(lower=1) ** 0.5 + 5, color="Viável nesta empresa",
                        color_discrete_map={"Sim": "#2e7d32", "Não": "#b0bec5"})
    fig_pc.update_traces(textposition="top center")
    fig_pc.update_layout(height=420, margin=dict(t=10, b=30), showlegend=False)
    st.plotly_chart(fig_pc, use_container_width=True)

    alertas = [f"**{r['Rota']}:** {r['Alerta']}" for r in aval if r["Alerta"]]
    if alertas:
        st.markdown("**Cuidados por rota**\n\n" + "\n".join(f"- {a}" for a in alertas))
    st.caption("Faixas de custo de referência: biocarvão US$ 100–300/t (IETA, 2026); BECCS a US$ 150/t em contrato "
               "brasileiro (FS, 2025); bio-óleo com meta abaixo de US$ 200/t; mineralização de escória cerca de 369 €/t "
               "(estudo técnico-econômico de 2026). Potenciais de intemperismo e mineralização são ordens de grandeza: "
               "confirme com medição de campo. Edite os pesos para refletir as prioridades da empresa.")


with tab_hub:
    st.header("🤝 Hub de Investimento: resíduo, indústria, fabricante, governo e banco")
    st.markdown("""
    Escolhe a tecnologia que troca gás por energia de resíduo em cada tipo de indústria e mostra **quanto ela lucra**, **quanto CO₂ deixa
    de emitir**, **quem fabrica** e **quem financia**. Use para reunir a indústria, os fabricantes, a pesquisa, o governo de Santa Catarina
    e os bancos regionais em torno do mesmo projeto.
    """)
    hb1, hb2, hb3, hb4, hb5 = st.columns(5)
    c_hub = hub.CondicoesHub(
        preco_gas_m3=hb1.number_input("Gás natural (R$/m³)", min_value=0.0, value=3.02, step=0.05, key="hb_gas",
                                      help="Tarifa líquida da SCGÁS na faixa de 10 mil m³/dia, set/2026."),
        folga_residuo=hb2.number_input("Preço do resíduo (1 = base)", min_value=0.0, value=1.0, step=0.1, key="hb_res",
                                       help="Base: madeira R$ 250/t, casca de arroz R$ 150/t, palha R$ 200/t, posto na fábrica (hipóteses)."),
        credito_usd=hb3.number_input("Crédito de remoção (US$/t)", min_value=0.0, value=100.0, step=10.0, key="hb_cred"),
        juros=hb4.number_input("Juros do crédito (% a.a.)", min_value=0.0, value=10.14, step=0.25, key="hb_jur") / 100,
        frac_credito=hb5.slider("Parte financiada (%)", 0, 90, 70, key="hb_fin") / 100,
        cambio=cambio, taxa=premissas.taxa_desconto)

    hs1, hs2, hs3, hs4 = st.tabs(["📊 Lucro e CO₂ por indústria", "🏦 Quem paga o quê", "🗺️ Programa para o Estado", "🔗 Rede de parceiros"])
    with hs1:
        with st.expander("🏭 Indústrias analisadas (edite consumo, temperatura, resíduos e número de plantas)"):
            ed_hub = st.data_editor(pd.DataFrame([{
                "Indústria": i.nome, "Região": i.regiao, "Gás (m³/dia)": float(i.gas_m3_dia), "Calor acima de 400 °C (%)": i.frac_alta * 100,
                "Plantas no programa": 5, **{r: r in i.residuos for r in hub.RESIDUOS}} for i in hub.INDUSTRIAS]),
                hide_index=True, use_container_width=True, num_rows="dynamic", key="hb_editor")
            st.caption("São perfis ilustrativos por setor, não empresas reais. Acrescente uma linha com os dados da sua empresa.")
        inds, plantas_hub = [], {}
        for l in ed_hub.to_dict("records"):
            if not isinstance(l["Indústria"], str) or not l["Indústria"].strip() or pd.isna(l["Gás (m³/dia)"]):
                continue
            alta = l["Calor acima de 400 °C (%)"]
            inds.append(hub.Industria(l["Indústria"].strip(), l["Região"] if isinstance(l["Região"], str) else "—", float(l["Gás (m³/dia)"]),
                                      0.0 if pd.isna(alta) else min(max(alta / 100, 0.0), 1.0), tuple(r for r in hub.RESIDUOS if l[r] is True)))
            plantas_hub[l["Indústria"].strip()] = 0 if pd.isna(l["Plantas no programa"]) else max(int(l["Plantas no programa"]), 0)
        linhas_hub = hub.comparar(inds, c_hub)
        melhores_hub = hub.melhores(linhas_hub)
        if melhores_hub:
            df_mel = pd.DataFrame(melhores_hub).sort_values("Lucro adicional (R$/ano)", ascending=False)
            st.markdown("#### Melhor tecnologia para cada indústria")
            hg1, hg2 = st.columns(2)
            for col, campo, div, titulo, cor in ((hg1, "Lucro adicional (R$/ano)", 1e6, "Lucro a mais por ano (R$ milhões)", "#2e7d32"),
                                                 (hg2, "CO2 fóssil evitado (t/ano)", 1e3, "CO₂ evitado por ano (mil t)", "#1565c0")):
                fig_h = px.bar(df_mel.assign(v=df_mel[campo] / div).iloc[::-1], x="v", y="Indústria", orientation="h", text_auto=".1f",
                               color_discrete_sequence=[cor], title=titulo)
                fig_h.update_traces(textposition="outside", cliponaxis=False)
                fig_h.update_layout(height=340, margin=dict(t=45, b=20, l=10, r=40), xaxis_title="", yaxis_title="")
                col.plotly_chart(fig_h, use_container_width=True)
            fmt_hub = {"Resíduo (t/ano)": "{:,.0f}", "Gás substituído": "{:.0%}", "Investimento (R$)": "R$ {:,.0f}",
                       "Gás que deixa de comprar (R$/ano)": "R$ {:,.0f}", "Vendas extras (R$/ano)": "R$ {:,.0f}", "Lucro adicional (R$/ano)": "R$ {:,.0f}",
                       "Retorno (anos)": "{:.1f}", "VPL após imposto (R$)": "R$ {:,.0f}", "CO2 fóssil evitado (t/ano)": "{:,.0f}", "CO2 removido (t/ano)": "{:,.0f}"}
            cols_hub = ["Indústria", "Tecnologia", "Lucro adicional (R$/ano)", "Retorno (anos)", "Investimento (R$)", "CO2 fóssil evitado (t/ano)",
                        "Resíduo", "Resíduo (t/ano)", "Gás substituído", "Situação", "Fabricantes"]
            st.dataframe(df_mel[cols_hub].style.format(fmt_hub, na_rep="—"), use_container_width=True, hide_index=True)
            st.markdown("#### E se o cenário piorar?")
            piora = [("Cenário atual", 1.0, 1.0), ("Resíduo 50% mais caro", 1.5, 1.0), ("Gás 20% mais barato", 1.0, 0.8), ("Os dois juntos", 1.5, 0.8)]
            tab_piora = {"Indústria": df_mel["Indústria"].tolist()}
            por_nome = {i.nome: i for i in inds}
            for nome_c, fr, fg in piora:
                c_p = replace_dc(c_hub, folga_residuo=c_hub.folga_residuo * fr, preco_gas_m3=c_hub.preco_gas_m3 * fg)
                tab_piora[nome_c] = [hub.avaliar(por_nome[i], hub.ROTA[t], c_p)["Lucro adicional (R$/ano)"] / 1e6
                                     for i, t in zip(df_mel["Indústria"], df_mel["Tecnologia"])]
            st.dataframe(pd.DataFrame(tab_piora).style.format({n: "R$ {:.1f} mi" for n, _r, _g in piora}), use_container_width=True, hide_index=True)
            with st.expander("Todas as combinações de indústria e tecnologia"):
                st.dataframe(pd.DataFrame(linhas_hub)[cols_hub + ["Vendas extras (R$/ano)", "VPL após imposto (R$)", "CO2 removido (t/ano)", "TRL", "Meses"]]
                             .style.format(fmt_hub, na_rep="—"), use_container_width=True, hide_index=True)
                st.markdown("\n".join(f"- **{r.nome}** (TRL {r.trl}, {r.meses} meses): {r.fonte} Pesquisa: {r.pesquisa.lower()}." for r in hub.ROTAS).replace("R$", "R\\$"))
        else:
            st.info("Nenhuma tecnologia fecha a conta com estes dados. Confira o preço do gás, o resíduo disponível e a temperatura do processo.")
        st.caption("Lucro adicional: ganho frente a continuar com gás, após 34% de imposto e depreciação, sem juros. A tecnologia sugerida é a de maior VPL. "
                   "Indústria que já usa biomassa não tem esse ganho. Investimentos, eficiência e oferta de resíduo são hipóteses.")

    with hs2:
        if melhores_hub:
            fins = [hub.financiar(l, c_hub) for l in melhores_hub]
            df_fin = pd.DataFrame(fins).drop(columns="_fluxo")
            partes = {"Não reembolsável (R$)": "Fapesc, Embrapii, Finep (P&D)", "Crédito BRDE/BADESC (R$)": "Crédito BRDE/BADESC", "Capital da indústria (R$)": "Capital próprio da indústria"}
            g_fin = df_fin.rename(columns=partes).melt(id_vars="Indústria", value_vars=list(partes.values()), var_name="Quem paga", value_name="v")
            g_fin["v"] /= 1e6
            fig_fin = px.bar(g_fin, x="v", y="Indústria", color="Quem paga", orientation="h", color_discrete_sequence=["#f9a825", "#1565c0", "#90a4ae"])
            fig_fin.update_layout(height=340, margin=dict(t=30, b=20, l=10), xaxis_title="R$ milhões", yaxis_title="", legend_title_text="",
                                  legend=dict(orientation="h", y=1.15))
            st.plotly_chart(fig_fin, use_container_width=True)
            st.dataframe(df_fin.style.format({c: "R$ {:,.0f}" for c in df_fin.columns if "(R$" in c} | {"Cobertura da parcela (mínimo)": "{:.1f}x", "TIR da indústria": "{:.0%}"},
                                             na_rep="—"), use_container_width=True, hide_index=True)
            st.caption("Cobertura da parcela: caixa do projeto dividido pela parcela no pior ano; bancos costumam pedir folga acima de 1. A TIR é alta porque a "
                       "indústria põe pouco capital próprio; olhe também o lucro e o retorno. P&D: 5% do investimento, um terço não reembolsável (hipóteses).")
            sel_h = st.selectbox("Gerar ficha do projeto para", [l["Indústria"] for l in melhores_hub], key="hb_sel")
            i_h = next(k for k, l in enumerate(melhores_hub) if l["Indústria"] == sel_h)
            st.download_button("⬇️ Baixar ficha de uma página (HTML)", hub.ficha_html(melhores_hub[i_h], fins[i_h], c_hub).encode("utf-8"),
                               file_name="ficha_projeto_hub.html", mime="text/html", key="hb_ficha")

    with hs3:
        if melhores_hub and sum(plantas_hub.get(l["Indústria"], 0) for l in melhores_hub):
            cart = hub.carteira(melhores_hub, c_hub, plantas_hub)
            st.markdown(f"Programa com **{cart['plantas']} plantas**, usando a melhor tecnologia de cada perfil. Mude o número de plantas na primeira aba.")
            hm = st.columns(4)
            hm[0].metric("Investimento total", f"R$ {cart['investimento'] / 1e6:,.0f} mi")
            hm[1].metric("Lucro adicional por ano", f"R$ {cart['lucro'] / 1e6:,.0f} mi")
            hm[2].metric("CO₂ fóssil evitado por ano", f"{cart['co2_fossil']:,.0f} t")
            hm[3].metric("Resíduo aproveitado por ano", f"{cart['residuo']:,.0f} t")
            st.dataframe(pd.DataFrame([
                {"Quem": "Indústrias", "Coloca": f"R$ {cart['proprio'] / 1e6:,.1f} mi", "Recebe": f"R$ {cart['lucro'] / 1e6:,.1f} mi de lucro a mais por ano, antes dos juros"},
                {"Quem": "Fabricantes e montadores", "Coloca": "Equipamento, garantia e assistência", "Recebe": f"R$ {(cart['investimento'] - cart['pd']) / 1e6:,.1f} mi em vendas e obras"},
                {"Quem": "BRDE e BADESC", "Coloca": f"R$ {cart['credito'] / 1e6:,.1f} mi em crédito", "Recebe": f"R$ {cart['juros'] / 1e6:,.1f} mi em juros ao longo do contrato"},
                {"Quem": "Governo e agências (P&D)", "Coloca": f"R$ {cart['nao_reembolsavel'] / 1e6:,.1f} mi não reembolsáveis",
                 "Recebe": f"R$ {cart['privado_por_publico'] or 0:,.0f} de outros recursos por R$ 1 público e {cart['co2_fossil']:,.0f} t de CO₂ a menos por ano"},
                {"Quem": "Universidades e institutos", "Coloca": "Ensaios, piloto e formação", "Recebe": f"R$ {cart['pd'] / 1e6:,.1f} mi em projetos de P&D"},
                {"Quem": "Plataforma (este software)", "Coloca": "Projeto, conexão e medição do CO₂",
                 "Recebe": f"R$ {cart['plataforma_sucesso'] / 1e6:,.1f} mi por contratos fechados e R$ {cart['plataforma_mensal'] / 1e6:,.1f} mi por ano de monitoramento"}]),
                use_container_width=True, hide_index=True)
            st.caption("Receita da plataforma: 1,5% do investimento contratado e R$ 6 mil por mês por planta (hipóteses). O efeito na arrecadação do gás não está "
                       "calculado. A oferta de resíduo perto de cada planta precisa ser confirmada antes de anunciar um programa.")

    with hs4:
        st.dataframe(pd.DataFrame(hub.PARCEIROS), use_container_width=True, hide_index=True, height=670,
                     column_config={"Link": st.column_config.LinkColumn("Fonte", display_text="abrir")})
        st.warning("Levantamento público de dezembro de 2026. Nenhuma destas empresas, bancos ou órgãos foi contatado nem confirmou participação.")

with tab_products:
    st.header("⚡ Tecnologias de Baixo Carbono para o Setor Elétrico")
    st.markdown("""
    Reúne tecnologias de baixo carbono e coloca na frente as que podem operar antes em Santa Catarina. Mostra quanto cada
    uma pode faturar e lucrar depois de chegar ao TRL 9, a conta detalhada e o que já funciona em outros países.
    """)
    sub_fila, sub_ret, sub_equip, sub_mat, sub_pais = st.tabs(["🏁 Quem chega antes ao TRL 9", "💰 Faturamento e lucro no TRL 9",
                                                               "🔌 Equipamentos e energia", "🧱 Materiais de carbono", "🌍 Outros países"])

    with sub_fila:
        df_fila = pd.DataFrame(fila_trl())
        fig_fila = px.bar(df_fila.iloc[::-1], x="Meses até operar em SC", y="Tecnologia", orientation="h",
                          text="Meses até operar em SC", color_discrete_sequence=["#1565c0"])
        fig_fila.update_yaxes(categoryorder="array", categoryarray=df_fila.iloc[::-1]["Tecnologia"].tolist())
        fig_fila.update_layout(height=560, margin=dict(t=10, b=30, l=10), yaxis_title="")
        st.plotly_chart(fig_fila, use_container_width=True)
        st.dataframe(df_fila[["Onda", "Tecnologia", "TRL no mundo", "TRL em SC (hipótese)",
                     "Meses até operar em SC", "Gargalo", "Quem contatar"]], use_container_width=True, hide_index=True)
        st.caption("Prazos e TRL em SC são hipóteses de planejamento. TRL alto no mundo encurta o caminho, mas não elimina "
                   "homologação, fornecedor local e contrato. Chegar antes também não garante retorno: veja as contas ao lado.")

    with sub_equip:
        ts1, ts3, ts4 = st.columns(3)
        c_tec = CondicoesTec(
            preco_energia=ts1.number_input("Energia evitada (R$/MWh)", min_value=0.0, value=450.0, step=10.0, key="tec_pe"),
            preco_gas_gj=ts3.number_input("Gás substituído (R$/GJ)", min_value=0.0, value=85.0, step=5.0, key="tec_pg"),
            taxa=premissas.taxa_desconto, fator_rede=premissas.fator_rede)
        f_comp = ts4.number_input("Rede para comparar (tCO2/MWh)", min_value=0.0, value=FATOR_REDE_COMPARACAO, step=0.05, key="tec_fc",
                                  help="0,405 é o valor da Itália em um estudo europeu sobre ORC.")
        df_tec = pd.DataFrame([avaliar_tecnologia(t, c_tec, f_comp) for t in TECNOLOGIAS])
        num = ["Investimento (R$)", "Resultado anual (R$)", "Payback (anos)", "VPL (R$)", "Carbono evitado no Brasil (tCO2e/ano)",
               "Carbono evitado na rede comparada (tCO2e/ano)", "Custo do carbono (R$/tCO2e)"]
        df_tec[num] = df_tec[num].astype(float)
        st.dataframe(df_tec[["Tecnologia", "Projeto-tipo", *num, "Fonte"]].style.format({
            "Investimento (R$)": "R$ {:,.0f}", "Resultado anual (R$)": "R$ {:,.0f}", "Payback (anos)": "{:.1f}", "VPL (R$)": "R$ {:,.0f}",
            "Carbono evitado no Brasil (tCO2e/ano)": "{:,.0f}", "Carbono evitado na rede comparada (tCO2e/ano)": "{:,.0f}",
            "Custo do carbono (R$/tCO2e)": "R$ {:,.0f}"}, na_rep="—"), use_container_width=True, hide_index=True)
        st.info("**Por que a rede importa:** a eletricidade brasileira emite pouco. Poupar energia aqui rende dinheiro e quase nenhum "
                "carbono; numa rede mais suja, o mesmo projeto evita cerca de dez vezes mais. "
                "Já trocar gás fóssil por biometano evita a mesma quantidade em qualquer país.")
        st.caption("Custo do carbono negativo: o projeto se paga sozinho. O biometano conta só o gás fóssil substituído; o metano que "
                   "deixa de sair das lagoas seria um ganho adicional, a medir. Investimentos, preços e horas são hipóteses, salvo fonte citada.")

    with sub_mat:
        st.warning("Pré-viabilidade. Preços têm fonte pública quando indicado; CAPEX, OPEX, rendimentos, TRL e chance técnica "
                   "são hipóteses. Troque pelos seus ensaios e cotações na tabela de parâmetros antes de decidir.")

        bc_regional = sum(p.biochar_generated_t for p in engine.plants)
        pc1, pc2, pc3 = st.columns(3)
        with pc1:
            bp_qtd = st.number_input("Biocarvão destinado a produtos (t/ano)", min_value=100.0, value=3000.0, step=500.0, key="bp_qtd",
                                     help=f"Própria: {bc_proprio:,.0f} t/ano. Produção simulada das usinas regionais: {bc_regional:,.0f} t/ano.")
            bp_mat = st.selectbox("Matéria-prima predominante", list(MATERIAS_PRIMAS),
                                  index=list(MATERIAS_PRIMAS).index("Palha e sabugo de milho"), key="bp_mat",
                                  help="Define o teor de cinza. Cinza alta (casca de arroz) prejudica eletrodos e carvão ativado.")
        with pc2:
            bp_custo = st.number_input("Custo do biocarvão (R$/t)", min_value=0.0, value=1200.0, step=100.0, key="bp_custo")
            bp_rem = st.number_input("Preço da remoção (US$/tCO2)", min_value=0.0, value=150.0, step=10.0, key="bp_rem")
        with pc3:
            bp_orc = st.number_input("Orçamento de P&D + fábrica (R$ milhões)", min_value=0.0, value=40.0, step=5.0, key="bp_orc") * 1e6
            bp_sub = st.slider("P&D pago com recurso não reembolsável (%)", 0, 90, 33, key="bp_sub") / 100
        if bp_qtd > bc_proprio + bc_regional:
            st.error(f"A quantidade supera o biocarvão próprio mais o regional ({bc_proprio + bc_regional:,.0f} t/ano).")

        with st.expander("🔧 Parâmetros de cada produto (edite com seus ensaios e cotações)"):
            base_ed = pd.DataFrame([{"Produto": p.nome, "Preço (US$/t)": float(p.preco[1]), "Rendimento (t/t biocarvão)": float(p.rendimento[1]),
                                     "OPEX (US$/t)": float(p.opex[1]), "CAPEX de referência (US$ mi)": p.capex_ref / 1e6,
                                     "Capacidade de referência (t/ano)": float(p.cap_ref), "Mercado máximo (t/ano)": float(p.mercado_t)}
                                    for p in PRODUTOS_BC])
            ed = st.data_editor(base_ed, hide_index=True, use_container_width=True, disabled=["Produto"], key="bp_editor")
            st.caption("Na rota de carbono o preço vem do campo acima. O câmbio é o da aba 🪨 "
                       f"(R$ {cambio:.2f}/US$). Mudar um valor central desloca a faixa de incerteza na mesma proporção.")

        def _faixa(t, novo):
            return tuple(v * novo / t[1] for v in t) if t[1] else t

        produtos_ed = []
        for p, (_i, l) in zip(PRODUTOS_BC, ed.iterrows()):
            l = l.where(l.notna(), base_ed.loc[_i])
            produtos_ed.append(com_parametros(
                p, preco=_faixa(p.preco, l["Preço (US$/t)"]), opex=_faixa(p.opex, l["OPEX (US$/t)"]),
                rendimento=_faixa(p.rendimento, max(l["Rendimento (t/t biocarvão)"], 0.01)),
                capex_ref=max(l["CAPEX de referência (US$ mi)"], 0.0) * 1e6, cap_ref=max(l["Capacidade de referência (t/ano)"], 1.0),
                mercado_t=max(l["Mercado máximo (t/ano)"], 1.0)))
        cond_bc = CondicoesBC(biocarvao_t=bp_qtd, custo_biocarvao_brl=bp_custo, preco_remocao_usd=bp_rem, cambio=cambio,
                              taxa=premissas.taxa_desconto, subvencao_pd=bp_sub, cinza=MATERIAS_PRIMAS[bp_mat])
        aval_bc = avaliar_todos(cond_bc, produtos_ed)
        df_bc = pd.DataFrame(aval_bc)
        COL_VAL = "Valor que a rota paga por t de biocarvão (R$)"

        st.markdown("#### 🏅 Quanto cada rota consegue pagar pela tonelada de biocarvão")
        df_bc["Situação"] = np.where(df_bc[COL_VAL] >= bp_custo, "Cobre o custo", "Não cobre o custo")
        df_bc["_barra"] = df_bc[COL_VAL].clip(lower=-1500)      # rotas muito negativas estourariam a escala; o rótulo traz o valor real
        fig_bc = px.bar(df_bc.iloc[::-1], x="_barra", y="Produto", orientation="h", color="Situação",
                        text=df_bc.iloc[::-1][COL_VAL].map(lambda v: f"R$ {v:,.0f}"),
                        color_discrete_map={"Cobre o custo": "#2e7d32", "Não cobre o custo": "#b0bec5"})
        fig_bc.add_vline(x=bp_custo, line_dash="dash", line_color="#37474f", annotation_text="custo do biocarvão")
        fig_bc.update_layout(height=420, margin=dict(t=30, b=30, l=10), xaxis_title="R$ por tonelada de biocarvão", yaxis_title="",
                             legend_title_text="")
        fig_bc.update_yaxes(categoryorder="array", categoryarray=df_bc.iloc[::-1]["Produto"].tolist())
        st.plotly_chart(fig_bc, use_container_width=True)
        st.caption("Valor negativo: a rota perde dinheiro mesmo com biocarvão de graça. Barras cortadas em −R$ 1.500; o rótulo mostra o valor real. "
                   "Esta conta é a de hoje: inclui P&D e custo de operação médio. A aba 💰 mostra o cenário depois do TRL 9.")
        _viaveis = df_bc[df_bc["Situação"] == "Cobre o custo"]["Produto"].tolist()
        if _viaveis:
            st.success("Com estes dados, cobrem o custo do biocarvão e a taxa de desconto: **" + "; ".join(_viaveis) + "**.")
        else:
            st.info(f"Com estes dados nenhuma rota rende {premissas.taxa_desconto:.0%} ao ano. A mais próxima é "
                    f"**{df_bc.iloc[0]['Produto']}**. Veja abaixo o preço mínimo a negociar ou reduza o custo do biocarvão.")

        st.dataframe(df_bc[["Produto", "TRL", "Uso no setor elétrico", "Produção (t/ano)", "CAPEX (R$)", "P&D líquido (R$)", "VPL (R$)", "TIR",
                            "Payback (ano)", "Preço base (US$/t)", "Preço mínimo (US$/t)", "Unidade do preço", "Chance de VPL > 0",
                            "Chance técnica (hipótese)", "Remoção mantida (tCO2/ano)"]].style.format({
            "Produção (t/ano)": "{:,.0f}", "CAPEX (R$)": "R$ {:,.0f}", "P&D líquido (R$)": "R$ {:,.0f}", "VPL (R$)": "R$ {:,.0f}",
            "TIR": "{:.1%}", "Payback (ano)": "{:.0f}", "Preço base (US$/t)": "{:,.0f}", "Preço mínimo (US$/t)": "{:,.0f}", "Chance de VPL > 0": "{:.0%}",
            "Chance técnica (hipótese)": "{:.0%}", "Remoção mantida (tCO2/ano)": "{:,.0f}"}, na_rep="—"),
            use_container_width=True, hide_index=True)
        st.caption("Preço mínimo: o que zera o VPL. Chance de VPL > 0: 4.000 sorteios de preço, rendimento, OPEX e CAPEX, supondo que a "
                   "tecnologia funcione. A chance técnica é tratada à parte. Valores antes do imposto de renda.")

        st.markdown("#### 🧮 Combinação sugerida dentro do orçamento")
        mix = melhor_combinacao(cond_bc, bp_orc, produtos_ed)
        if mix["itens"]:
            st.dataframe(pd.DataFrame(mix["itens"]).style.format({"Biocarvão (t/ano)": "{:,.0f}", "Investimento (R$)": "R$ {:,.0f}",
                         "VPL ajustado ao risco (R$)": "R$ {:,.0f}"}), use_container_width=True, hide_index=True)
            mx1, mx2, mx3 = st.columns(3)
            mx1.metric("Investimento total", f"R$ {mix['investimento'] / 1e6:,.1f} mi")
            mx2.metric("VPL ajustado ao risco", f"R$ {mix['vpl_risco'] / 1e6:,.1f} mi")
            mx3.metric("Remoção que deixa de ser vendida", f"{mix['remocao_desviada_t']:,.0f} tCO2/ano")
        else:
            st.info("Nenhuma combinação gera valor com estes parâmetros. O próximo passo é baixar o custo do biocarvão, fechar "
                    "preço com um comprador ou obter recurso não reembolsável, e não construir a fábrica.")
        st.warning("Biocarvão que vira produto não pode ser contado como remoção, exceto no concreto, onde o carbono fica preso. Se usar esta aba, desconte a mesma quantidade do "
                   "plano da aba 🪨, que continua supondo todo o biocarvão disponível.")

        st.markdown("#### 🔎 Ficha da rota")
        sel_bc = st.selectbox("Produto", df_bc["Produto"].tolist(), key="bp_sel")
        fic = next(r for r in aval_bc if r["Produto"] == sel_bc)
        fc1, fc2 = st.columns([1, 1.3])
        with fc1:
            st.markdown(f"- **Processo:** {fic['Processo']}\n- **Quem compra:** {fic['Clientes']}\n- **Fonte dos dados:** {fic['Fonte']}\n"
                        f"- **Cuidado:** {fic['Alerta']}\n- **Faixa do VPL (P10–P90):** R$ {fic['P10 (R$)'] / 1e6:,.1f} a "
                        f"{fic['P90 (R$)'] / 1e6:,.1f} mi".replace("US$", "US\\$").replace("R$", "R\\$"))
        with fc2:
            ac = np.cumsum(fic["_fluxo"]) / 1e6
            fig_fl = px.line(x=list(range(len(ac))), y=ac, markers=True, labels={"x": "Ano", "y": "Caixa acumulado (R$ mi)"})
            fig_fl.add_hline(y=0, line_color="#90a4ae")
            fig_fl.update_layout(height=300, margin=dict(t=10, b=30))
            st.plotly_chart(fig_fl, use_container_width=True)

        st.markdown("#### 🔋 Do ensaio ao supercapacitor")
        s1, s2, s3, s4 = st.columns(4)
        cap_e = s1.number_input("Capacitância de um eletrodo (F/g)", min_value=1.0, value=150.0, step=10.0, key="bp_cap",
                                help="150,8 F/g foi medido com carbono de casca de arroz em KOH (Polymers, 2021).")
        ten = s2.number_input("Tensão da célula (V)", min_value=0.5, max_value=4.0, value=1.0, step=0.1, key="bp_v",
                              help="Cerca de 1 V em eletrólito aquoso e 2,7 V em orgânico. A capacitância muda com o eletrólito: meça no mesmo.")
        mas = s3.number_input("Carvão ativado (kg)", min_value=1.0, value=1000.0, step=100.0, key="bp_m")
        en = energia_supercapacitor(cap_e, ten, mas)
        s4.metric("Energia armazenada", f"{en['energia_kwh']:,.1f} kWh", f"{en['wh_por_kg_ativo']:.1f} Wh/kg de carvão ativado", delta_color="off")
        st.caption("Supercapacitor entrega potência por segundos e aguenta muitos ciclos; não substitui bateria de várias horas.")

        st.markdown("#### 🧪 Investimento em inovação por etapas")
        st.dataframe(pd.DataFrame(ETAPAS), use_container_width=True, hide_index=True)
        st.markdown("**Quem pode financiar**")
        st.dataframe(pd.DataFrame(FONTES_INOVACAO), use_container_width=True, hide_index=True)

    with sub_ret:      # fica depois das outras no código porque usa os preços e produtos editados nelas
        st.markdown("Cenário de sucesso: a tecnologia já chegou ao TRL 9, o P&D ficou para trás e a fábrica opera cheia. "
                    "Os preços e custos vêm das abas 🔌 e 🧱; mude lá e esta conta acompanha.")
        df_ret = pd.DataFrame(avaliar_retorno(cond_bc, c_tec, produtos_ed))
        graf = df_ret.rename(columns={"Faturamento (R$/ano)": "Faturamento", "Lucro líquido (R$/ano)": "Lucro líquido"}).melt(
            id_vars="Tecnologia", value_vars=["Faturamento", "Lucro líquido"], var_name="Medida", value_name="valor")
        graf["valor"] /= 1e6
        fig_ret = px.bar(graf, x="valor", y="Tecnologia", color="Medida", orientation="h", barmode="group", text_auto=".1f",
                         color_discrete_map={"Faturamento": "#90a4ae", "Lucro líquido": "#2e7d32"})
        fig_ret.update_yaxes(categoryorder="array", categoryarray=df_ret.iloc[::-1]["Tecnologia"].tolist())
        fig_ret.update_traces(textposition="outside", textangle=0, textfont_size=12, cliponaxis=False)
        fig_ret.update_layout(height=460, margin=dict(t=30, b=30, l=10), xaxis_title="R$ milhões por ano", yaxis_title="",
                              legend_title_text="", legend=dict(orientation="h", y=1.05))
        st.plotly_chart(fig_ret, use_container_width=True)
        num_ret = ["Faturamento (R$/ano)", "EBITDA (R$/ano)", "Lucro líquido (R$/ano)", "Margem líquida", "Investimento (R$)", "Retorno (anos)",
                   "VPL após imposto (R$)", "Margem líquida lá fora", "Lucro com a margem de fora (R$/ano)"]
        df_ret[num_ret] = df_ret[num_ret].astype(float)
        fmt_ret = {c: "{:.1%}" if "Margem" in c else "{:.1f}" if "anos" in c else "R$ {:,.0f}" for c in num_ret}
        st.dataframe(df_ret[["Tecnologia", "Negócio-tipo", "Faturamento (R$/ano)", "Lucro líquido (R$/ano)",
                             "Lucro com a margem de fora (R$/ano)", "Situação no TRL 9", "Retorno (anos)", "Investimento (R$)", "EBITDA (R$/ano)",
                             "Margem líquida", "Margem líquida lá fora", "VPL após imposto (R$)", "Referência externa"]]
                     .style.format(fmt_ret, na_rep="—"), use_container_width=True, hide_index=True)
        st.caption("Lucro líquido após 34% de IRPJ/CSLL e depreciação, sem juros. Materiais ainda "
                   " abaixo do TRL 8 usam o OPEX no piso da faixa. "
                   "“No limite”: dá lucro, mas não rende toda a taxa de desconto. Volumes, preços locais e investimentos são hipóteses.")

        st.markdown("#### 🌍 Margens publicadas por empresas de outros países")
        st.dataframe(pd.DataFrame([{"Empresa": r.empresa, "País": r.pais, "Margem publicada": f"{r.margem:.1%} ({r.tipo})", "Período": r.periodo,
                                    "Margem líquida usada": f"{r.liquida:.1%}", "Link": r.link} for r in REFERENCIAS.values()]),
                     use_container_width=True, hide_index=True, column_config={"Link": st.column_config.LinkColumn("Fonte", display_text="abrir")})
        st.caption("São empresas maduras e de grande escala, muitas com outros produtos no mesmo resultado. Margem antes do imposto foi "
                   "convertida com a alíquota brasileira de 34%. Onde a conta local passa muito dessa margem, desconfie da conta local.")

        st.markdown("#### 💶 O mesmo projeto com os preços de energia de outro país")
        eur = st.number_input("Câmbio do euro (R$/€)", min_value=1.0, value=6.30, step=0.05, key="rt_eur")
        df_fora = pd.DataFrame(precos_de_fora(eur))[["Tecnologia", "Negócio-tipo", *num_ret[:7], "Situação no TRL 9"]]
        st.dataframe(df_fora.style.format({c: fmt_ret[c] for c in num_ret[:7]}, na_rep="—"), use_container_width=True, hide_index=True)
        st.caption("Preço de eletricidade para empresas: Eurostat, 1º semestre de 2026, com impostos. Investimento igual ao de Santa "
                   "Catarina e imposto brasileiro, para isolar o efeito do preço da energia.")

    with sub_pais:
        df_pais = pd.DataFrame(PAISES)
        st.dataframe(df_pais, use_container_width=True, hide_index=True,
                     column_config={"Link": st.column_config.LinkColumn("Fonte", display_text="abrir")})
        st.caption("Levantamento de dezembro de 2026, não exaustivo. “Comercial” quer dizer vendido ou em operação; não prova que dá "
                   "lucro nem que as mesmas condições existem em Santa Catarina.")

with tab_dmrv:
    st.header("📡 dMRV — Medir, Relatar e Verificar o que foi Realizado")
    st.markdown("""
    O plano diz o que **deveria** acontecer; aqui a empresa registra o que **aconteceu**, mês a mês, com a evidência de
    cada número (fatura, medidor, CLP, laudo). Cada registro guarda o **hash SHA-256 do arquivo** e é **encadeado ao
    anterior**: qualquer alteração posterior é detectada. O resultado é comparado com a linha de base e com o plano, e
    sai um relatório pronto para o verificador independente.
    """)
    st.session_state.setdefault("dmrv_livro", [])
    livro = st.session_state["dmrv_livro"]

    with st.expander("⚙️ Configuração do monitoramento", expanded=not livro):
        dm1, dm2, dm3 = st.columns(3)
        dm_inicio = dm1.text_input("Mês de início do plano (AAAA-MM)", value=f"{date.today().year}-01", key="dm_inicio")
        dm_prod = dm2.number_input("Produção do ano-base (t de produto/ano)", min_value=0.0, value=0.0, step=1000.0,
                                   key="dm_prod", help="Com produção, a linha de base é ajustada pela intensidade (tCO2e/t).")
        dm_temp = dm3.selectbox("Temperatura da pirólise (permanência do biocarvão)", list(FPERM_POR_TEMPERATURA), index=1,
                                key="dm_temp")
        dm_resp = st.text_input("Responsável pelos registros", value=st.session_state.get("ind_name", ""), key="dm_resp")
    fperm_dm = FPERM_POR_TEMPERATURA[dm_temp]

    ent1, ent2 = st.columns([1.3, 1])
    with ent1:
        with st.form("dmrv_form", clear_on_submit=True):
            st.markdown("**➕ Novo registro**")
            f1, f2 = st.columns(2)
            reg_per = f1.text_input("Período (AAAA-MM)", value=date.today().strftime("%Y-%m"))
            reg_par = f2.selectbox("Parâmetro", list(PARAMETROS))
            f3, f4 = st.columns(2)
            reg_val = f3.number_input("Valor", min_value=0.0, step=1.0)
            reg_fonte = f4.selectbox("Fonte", FONTES[:-1])
            reg_arq = st.file_uploader("Evidência (fatura, laudo, export do medidor)", key="dm_evid")
            if st.form_submit_button("Registrar"):
                try:
                    pd.Period(reg_per, freq="M")
                    novo_registro(livro, reg_per, reg_par, reg_val, reg_fonte,
                                  reg_arq.name if reg_arq else "", reg_arq.getvalue() if reg_arq else None, dm_resp)
                    st.success(f"Registrado: {reg_par} = {reg_val:,.2f} em {reg_per}.")
                except Exception as exc:
                    st.error(f"Registro não aceito: {exc}")
    with ent2:
        st.markdown("**📥 Importar dados**")
        arq_tab = st.file_uploader("Planilha de registros (colunas: periodo, parametro, valor, fonte)",
                                   type=["csv", "xlsx"], key="dm_tab")
        if arq_tab is not None and st.button("Importar planilha", key="dm_bt_tab"):
            av = importar_tabela(livro, arq_tab.name, arq_tab.getvalue(), dm_resp)
            st.info(f"Importação concluída. {len(av)} linha(s) ignorada(s).")
        arq_clp = st.file_uploader("Export do CLP/supervisório (timestamp, tag, valor)", type=["csv"], key="dm_clp")
        mapa = st.data_editor(pd.DataFrame({"tag": ["FT101"], "parametro": ["Gás natural (m³)"]}), num_rows="dynamic",
                              key="dm_mapa", use_container_width=True,
                              column_config={"parametro": st.column_config.SelectboxColumn(options=list(PARAMETROS))})
        if arq_clp is not None and st.button("Importar do CLP", key="dm_bt_clp"):
            av = importar_clp(livro, arq_clp.getvalue(), dict(zip(mapa["tag"].astype(str), mapa["parametro"])), dm_resp)
            for a in av:
                st.warning(a)
        arq_livro = st.file_uploader("Livro de registros salvo (.json)", type=["json"], key="dm_livro_up")
        if arq_livro is not None and st.button("Carregar livro", key="dm_bt_livro"):
            novo, ok_l, idx_l = importar_livro(arq_livro.getvalue())
            st.session_state["dmrv_livro"] = novo
            livro = novo
            (st.success if ok_l else st.error)("Cadeia íntegra." if ok_l else f"Cadeia quebrada no registro {idx_l + 1}.")
        if st.button("Gerar 12 meses de exemplo (demonstração)", key="dm_exemplo"):
            traj_ex = (portfolio_escolhido and res_port.get("abatimento_mensal")) or [0.0] * 40
            dados_exemplo(livro, dm_inicio, 12, perfil, traj_ex, dm_prod / 12 if dm_prod else 0.0)
            st.info("Registros de exemplo criados (fonte marcada como demonstração).")

    if not livro:
        st.info("Nenhum registro ainda. Registre o primeiro mês, importe as faturas ou gere dados de exemplo.")
    else:
        traj_plano = res_port["abatimento_mensal"] if portfolio_escolhido else [
            sum(m["Abatimento (tCO2e/ano)"] for m in plano["medidas"] if m["Prazo (meses)"] <= k) for k in range(61)]
        resultado_dm = calcular(livro, premissas.fator_rede, inv["total_t"], dm_prod, fperm_dm, traj_plano, dm_inicio)
        esperados = ([n for n, q in perfil.combustiveis.items() if q > 0]
                     + (["Eletricidade da rede (MWh)"] if perfil.eletricidade_mwh > 0 else [])
                     + (["Diesel B15 da frota (L)"] if perfil.diesel_frota_l > 0 else [])
                     + (["Produção (t de produto)"] if dm_prod > 0 else []))
        qc_dm = controle_qualidade(livro, esperados)
        cadeia_ok, _ = verificar_cadeia(livro)
        st.session_state["dmrv_resumo"] = {"periodos": len(resultado_dm), "cadeia_ok": cadeia_ok,
                                           "reducao_t": float(resultado_dm["Redução realizada (tCO2e)"].sum())}

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Meses monitorados", len(resultado_dm))
        k2.metric("Redução realizada", f"{resultado_dm['Redução realizada (tCO2e)'].sum():,.0f} tCO2e")
        if "Redução prevista no plano (tCO2e)" in resultado_dm:
            prev = resultado_dm["Redução prevista no plano (tCO2e)"].sum()
            k3.metric("Realizado vs. plano", f"{resultado_dm['Redução realizada (tCO2e)'].sum() / prev:.0%}" if prev > 0 else "—")
        k4.metric("Cadeia de evidências", "Íntegra" if cadeia_ok else "QUEBRADA",
                  f"{(qc_dm['Gravidade'] != 'Crítico').sum()} alerta(s)" if not qc_dm.empty else "sem alertas",
                  delta_color="off")

        fig_dm = go.Figure()
        fig_dm.add_bar(x=resultado_dm["Período"], y=resultado_dm["Emissões realizadas (tCO2e)"], name="Emissões realizadas",
                       marker_color="#546e7a")
        fig_dm.add_scatter(x=resultado_dm["Período"], y=resultado_dm["Linha de base ajustada (tCO2e)"], name="Linha de base",
                           mode="lines", line=dict(color="#9e9e9e", dash="dash"))
        if "Redução prevista no plano (tCO2e)" in resultado_dm:
            fig_dm.add_scatter(x=resultado_dm["Período"],
                               y=resultado_dm["Linha de base ajustada (tCO2e)"] - resultado_dm["Redução prevista no plano (tCO2e)"],
                               name="Meta do plano", mode="lines+markers", line=dict(color="#2e7d32"))
        fig_dm.update_layout(height=340, margin=dict(t=20, b=30), yaxis_title="tCO2e/mês", legend=dict(orientation="h", y=1.12))
        st.plotly_chart(fig_dm, use_container_width=True)

        st.dataframe(resultado_dm.style.format({c: "{:,.1f}" for c in resultado_dm.columns if c != "Período"}),
                     use_container_width=True, hide_index=True)
        if not qc_dm.empty:
            with st.expander(f"🔎 Controle de qualidade — {len(qc_dm)} item(ns)", expanded=not cadeia_ok):
                st.dataframe(qc_dm, use_container_width=True, hide_index=True)
        with st.expander(f"📒 Livro de registros ({len(livro)})"):
            st.dataframe(pd.DataFrame(livro)[["periodo", "parametro", "valor", "unidade", "fonte", "evidencia_nome",
                                              "registrado_em", "hash"]], use_container_width=True, hide_index=True)
        b1, b2, b3 = st.columns(3)
        nome_emp = st.session_state.get("ind_name", "empresa")
        b1.download_button("💾 Salvar livro de registros (.json)", data=exportar_livro(livro, nome_emp),
                           file_name="dmrv_livro.json", mime="application/json", use_container_width=True)
        b2.download_button("📄 Relatório para o verificador (HTML → PDF)",
                           data=relatorio_verificador(nome_emp, resultado_dm, qc_dm, livro, fperm_dm,
                                                      premissas.fator_rede).encode("utf-8"),
                           file_name="dmrv_relatorio_verificador.html", mime="text/html", use_container_width=True)
        if b3.button("🗑️ Limpar registros da sessão", use_container_width=True, key="dm_limpar"):
            st.session_state["dmrv_livro"] = []
            st.rerun()
    st.caption("Os arquivos de evidência não saem do seu computador: o app guarda só o nome e o hash, que o verificador "
               "confere com o original. Na versão completa, o livro fica em banco de dados com usuários e leitura "
               "automática de medidores (Modbus/MQTT) e CLPs.")


with tab_funding:
    st.header("💼 Financiamento e Investidores")
    st.markdown("""
    Cruza o seu plano (medidas, CAPEX, retorno), as remoções que a empresa pode vender e o status do dMRV com as
    principais fontes de financiamento e investimento para descarbonização industrial no Brasil. Mostra a aderência de
    cada fonte, o que falta para acessá-la e uma estrutura de capital sugerida, e gera um teaser para investidores.
    """)
    st.warning("Condições de crédito e editais mudam: confirme sempre no site oficial de cada instituição. "
               "Este módulo não é oferta de crédito nem recomendação de investimento.")

    medidas_fin = portfolio_escolhido if portfolio_escolhido else plano["medidas"]
    capex_med = {}
    for m in medidas_fin:
        capex_med[m["Medida"]] = capex_med.get(m["Medida"], 0.0) + m["CAPEX (R$)"]
    reducao_fin = sum(m["Abatimento (tCO2e/ano)"] for m in medidas_fin)
    plano_rem_df = globals().get("plano_rem")
    remocao_fin = 0.0
    if plano_rem_df is not None and not plano_rem_df.empty:
        remocao_fin = float(plano_rem_df[~plano_rem_df["Rota"].str.startswith("Não coberto")]["Remoção (tCO2/ano)"].sum())
    pacote_atual = globals().get("pacote")
    ind_fin_atual = pacote_atual["indicadores"] if pacote_atual else {}

    fi1, fi2, fi3 = st.columns(3)
    with fi1:
        rob = st.number_input("Receita operacional bruta da empresa (R$/ano)", min_value=0.0, value=300e6,
                              step=10e6, key="fin_rob")
        fracao_pd = st.slider("Parte do projeto que é P&D (%)", 0, 50, 10, key="fin_pd") / 100
    with fi2:
        tem_inov = st.checkbox("O projeto tem desenvolvimento tecnológico com risco", value=True, key="fin_inov")
        tem_ict = st.checkbox("Há (ou haverá) parceria com Unidade Embrapii/ICT", value=True, key="fin_ict")
        usar_esco = st.checkbox("Considerar ESCO para eficiência e bomba de calor", value=False, key="fin_esco")
    with fi3:
        taxa_prop = st.number_input("Custo do capital próprio (% a.a.)", min_value=0.0, value=15.0, step=0.5, key="fin_ke") / 100
        preco_rem = st.number_input("Preço da remoção para pré-venda (R$/tCO2)", min_value=0.0, value=700.0, step=50.0,
                                    key="fin_prem")
        anos_pv = st.slider("Anos de remoção vendidos antecipadamente", 1, 10, 3, key="fin_anospv")
    dm_res = st.session_state.get("dmrv_resumo", {})
    proj = Projeto(empresa=st.session_state.get("ind_name", "Empresa"), capex_total=sum(capex_med.values()),
                   capex_por_medida=capex_med, reducao_t_ano=reducao_fin, remocao_t_ano=remocao_fin, rob_anual=rob,
                   em_sc=True, tem_inovacao=tem_inov, tem_parceria_ict=tem_ict,
                   dmrv_ativo=bool(dm_res.get("periodos")) and bool(dm_res.get("cadeia_ok")), fracao_pd=fracao_pd,
                   vpl=ind_fin_atual.get("vpl_projeto"), tir=ind_fin_atual.get("tir_projeto"),
                   payback=ind_fin_atual.get("payback_anos"))
    st.caption(f"Base: {'portfólio ótimo' if portfolio_escolhido else 'todas as medidas do plano'} — CAPEX de "
               f"R$ {proj.capex_total:,.0f}, redução de {proj.reducao_t_ano:,.0f} tCO2e/ano, "
               f"remoção vendável de {proj.remocao_t_ano:,.0f} tCO2/ano, dMRV {'ativo' if proj.dmrv_ativo else 'não iniciado'}.")

    fontes_av = avaliar_fontes(proj)
    df_f = pd.DataFrame(fontes_av).drop(columns=["_custo"])
    fig_f = px.bar(df_f.iloc[::-1], x="Aderência (0–100)", y="Fonte", color="Tipo", orientation="h",
                   color_discrete_sequence=px.colors.qualitative.Safe)
    fig_f.update_layout(height=460, margin=dict(t=10, b=30, l=10), legend=dict(orientation="h", y=-0.15))
    st.plotly_chart(fig_f, use_container_width=True)
    st.dataframe(df_f[["Fonte", "Tipo", "Aderência (0–100)", "Por que combina", "O que falta", "Condições conhecidas",
                       "Restrições", "Link oficial"]].style.format({"Aderência (0–100)": "{:.0f}"}),
                 use_container_width=True, hide_index=True,
                 column_config={"Link oficial": st.column_config.LinkColumn("Link oficial")})

    st.markdown("#### 🧱 Estrutura de capital sugerida")
    cap = estrutura_capital(proj, taxa_prop, preco_rem, anos_pv, 0.5, usar_esco)
    df_cap = pd.DataFrame(cap["faixas"])
    if not df_cap.empty and proj.capex_total > 0:
        fig_cap2 = px.bar(df_cap, x="Valor (R$)", y=["Estrutura"] * len(df_cap), color="Fonte", orientation="h",
                          text=df_cap["Participação"].map(lambda v: f"{v:.0%}"))
        fig_cap2.update_layout(height=170, margin=dict(t=10, b=10), yaxis_title="", barmode="stack",
                               legend=dict(orientation="h", y=-0.6))
        st.plotly_chart(fig_cap2, use_container_width=True)
        st.dataframe(df_cap.style.format({"Valor (R$)": "R$ {:,.0f}", "Participação": "{:.0%}",
                                          "Custo anual indicativo": "{:.1%}"}), use_container_width=True, hide_index=True)
        st.metric("Custo médio ponderado indicativo", f"{cap['custo_medio_ponderado']:.1%} a.a.")
        st.caption("Ordem de preenchimento: não reembolsável para a parte de P&D → pré-venda de remoções (metade do volume "
                   "dos anos escolhidos) → ESCO (se marcado) → crédito Fundo Clima até 80% do restante → capital próprio.")
    else:
        st.info("Monte o plano na calculadora para gerar a estrutura de capital.")

    st.markdown("#### 📨 Material para investidores e financiadores")
    contato_fin = st.text_input("Contato no teaser", value="William Gouvea Buratto · william.buratto@sc.senai.br",
                                key="fin_contato")
    st.download_button("📄 Teaser de uma página (HTML → PDF)",
                       data=teaser_html(proj, fontes_av, cap, dm_res, contato_fin).encode("utf-8"),
                       file_name="teaser_investidores.html", mime="text/html")
    st.caption("Para a conversa com o banco, anexe também o pacote de financiamento (aba Calculadora) e o relatório do dMRV.")


with tab_markets:
    st.header("🌐 Mercados Regionais de Biomassa, Energia e Carbono")
    st.markdown("""
    Simulação dinâmica dos **mercados regionais de Santa Catarina**. A cada ano, um equilíbrio espacial de mercado
    (programa linear) define **quanto resíduo cada município vende a cada polo de usinas, quanto vira eletricidade ou
    syngas/bio-óleo e para qual cluster industrial ele vai**. Os preços de equilíbrio saem dos multiplicadores duais.
    Entre um ano e outro, **agentes investidores** ampliam usinas onde a renda de capacidade supera o custo do investimento
    (e há biomassa na bacia de captação), e **agentes industriais** ampliam a adoção quando o combustível renovável é competitivo.
    """)
    st.info("Os clusters industriais abaixo são um **cenário ilustrativo**. Substitua pelos dados reais das empresas "
            "(Registro Público de Emissões, inventários, FIESC) para usar o resultado em decisões.")

    with st.expander("⚙️ Clusters industriais e parâmetros de mercado", expanded=False):
        clusters_edit = st.data_editor(
            clusters_padrao(), num_rows="dynamic", use_container_width=True, key="clusters_editor",
            column_config={"Região": st.column_config.SelectboxColumn(options=list(POLOS.keys()), required=True)})
        mc1, mc2, mc3 = st.columns(3)
        with mc1:
            mk_anos = st.slider("Horizonte (anos a partir de 2027)", 5, 15, 10, key="mk_anos")
            mk_custo_campo = st.number_input("Custo de coleta e enfardamento (R$/t)", 0.0, value=90.0, step=5.0, key="mk_cc")
            mk_frete = st.number_input("Frete da biomassa (R$/t·km)", 0.0, value=0.30, step=0.05, key="mk_frete")
            mk_frete_comb = st.number_input("Frete do bio-óleo (R$/GJ·km)", 0.0, value=0.02, step=0.005, format="%.3f", key="mk_fc")
        with mc2:
            mk_capex = st.number_input("CAPEX da usina (R$ por t/ano)", 0.0, value=2500.0, step=100.0, key="mk_capex")
            mk_modulo = st.number_input("Módulo de expansão (t/ano)", 1000.0, value=30000.0, step=5000.0, key="mk_mod")
            mk_max_inv = st.slider("Máximo de decisões de investimento por ano", 1, 8, 2, key="mk_maxinv")
            mk_raio = st.number_input("Raio da bacia de captação (km)", 50.0, value=200.0, step=25.0, key="mk_raio")
        with mc3:
            mk_ano_sbce = st.slider("Início da cobrança de cotas SBCE", 2027, 2035, 2030, key="mk_sbce")
            mk_cota = st.number_input("Preço inicial da cota (R$/tCO2e)", 0.0, value=100.0, step=10.0, key="mk_cota")
            mk_cresc_cota = st.slider("Crescimento anual do preço da cota (%)", 0, 30, 10, key="mk_cc_cota") / 100
            mk_adocao = st.slider("Adoção máxima pelos clusters (%)", 10, 100, 70, key="mk_adoc") / 100

    prm_mk = ParametrosMercado(
        anos=mk_anos, taxa_coleta=collect_rate, custo_campo_t=mk_custo_campo, frete_biomassa_t_km=mk_frete,
        frete_combustivel_gj_km=mk_frete_comb, capex_usina_t_ano=mk_capex, modulo_expansao_t=mk_modulo,
        max_investimentos_ano=mk_max_inv, raio_captacao_km=mk_raio, preco_eletricidade=electricity_price,
        preco_credito_inicial=carbon_price_display, ano_inicio_sbce=mk_ano_sbce, preco_cota_inicial=mk_cota,
        crescimento_cota=mk_cresc_cota, adocao_maxima=mk_adocao)
    clusters_validos = clusters_edit.dropna(subset=["Cluster", "Região"])
    clusters_validos = clusters_validos[clusters_validos["Região"].isin(POLOS.keys())]

    @st.cache_data(show_spinner="Resolvendo os equilíbrios de mercado ano a ano...")
    def _rodar_mercados(prm_dict, clusters_json):
        return simular_mercados(ParametrosMercado(**prm_dict), pd.read_json(io.StringIO(clusters_json)))

    try:
        from dataclasses import asdict as _asdict
        res_mk = _rodar_mercados(_asdict(prm_mk), clusters_validos.to_json())
    except Exception as exc:  # parâmetros inviáveis editados pelo usuário
        st.error(f"Não foi possível resolver o mercado com esses parâmetros: {exc}")
        res_mk = None

    if res_mk is not None:
        an = res_mk["anual"]
        ult = an.iloc[-1]
        red_total = ult["Redução — combustível (tCO2e)"] + ult["Redução — eletricidade (tCO2e)"]
        q1, q2, q3, q4 = st.columns(4)
        q1.metric(f"Capacidade em {int(ult['Ano'])}", f"{ult['Capacidade instalada (t/ano)']:,.0f} t/ano",
                  f"+{ult['Capacidade instalada (t/ano)'] - an.iloc[0]['Capacidade instalada (t/ano)']:,.0f}")
        q2.metric("Redução industrial anual", f"{red_total:,.0f} tCO2e")
        q3.metric("Remoção por biocarvão", f"{ult['Remoção — biocarvão (tCO2)']:,.0f} tCO2/ano")
        q4.metric("Investimento total", f"R$ {res_mk['investimentos']['CAPEX (R$)'].sum() / 1e6:,.0f} mi"
                  if not res_mk["investimentos"].empty else "R$ 0")

        g1, g2 = st.columns(2)
        with g1:
            st.markdown("**Capacidade das usinas por polo (t/ano)**")
            fig_cap = px.area(res_mk["polos"], x="Ano", y="Capacidade (t/ano)", color="Polo")
            fig_cap.update_layout(height=340, margin=dict(t=10, b=30), legend=dict(orientation="h", y=-0.25))
            st.plotly_chart(fig_cap, use_container_width=True)
        with g2:
            st.markdown("**Redução e remoção de CO₂ (t/ano)**")
            df_abat = an.melt(id_vars="Ano", value_vars=["Redução — combustível (tCO2e)", "Redução — eletricidade (tCO2e)",
                                                         "Remoção — biocarvão (tCO2)"], var_name="Tipo", value_name="tCO2")
            fig_ab = px.bar(df_abat, x="Ano", y="tCO2", color="Tipo",
                            color_discrete_sequence=["#2e7d32", "#81c784", "#8d6e63"])
            fig_ab.update_layout(height=340, margin=dict(t=10, b=30), legend=dict(orientation="h", y=-0.25))
            st.plotly_chart(fig_ab, use_container_width=True)

        g3, g4 = st.columns(2)
        with g3:
            st.markdown("**Preço de equilíbrio do combustível renovável por cluster (R$/GJ)**")
            fig_pc = px.line(res_mk["clusters"], x="Ano", y="Preço de equilíbrio (R$/GJ)", color="Cluster", markers=True)
            fig_pc.update_layout(height=340, margin=dict(t=10, b=30), legend=dict(orientation="h", y=-0.3))
            st.plotly_chart(fig_pc, use_container_width=True)
        with g4:
            st.markdown("**Preço sombra da biomassa por polo (R$/t, líquido do crédito)**")
            fig_pb = px.line(res_mk["polos"][res_mk["polos"]["Capacidade (t/ano)"] > 0], x="Ano",
                             y="Preço da biomassa (R$/t)", color="Polo", markers=True)
            fig_pb.update_layout(height=340, margin=dict(t=10, b=30), legend=dict(orientation="h", y=-0.3))
            st.plotly_chart(fig_pb, use_container_width=True)

        st.markdown(f"**Fluxos no último ano ({int(ult['Ano'])}): municípios → usinas → clusters industriais**")
        fb, fcb = res_mk["fluxos_biomassa"], res_mk["fluxos_combustivel"]
        if not fb.empty:
            nos = list(dict.fromkeys(list(fb["Origem"]) + list(fb["Destino"]) + list(fcb["Origem"]) + list(fcb["Destino"])))
            idx = {n: i for i, n in enumerate(nos)}
            # biomassa em GJ equivalente para manter a escala do diagrama
            fontes = [idx[o] for o in fb["Origem"]] + [idx[o] for o in fcb["Origem"]]
            alvos = [idx[d] for d in fb["Destino"]] + [idx[d] for d in fcb["Destino"]]
            valores = list(fb["t"] * 15.0 * 0.6) + list(fcb["GJ"])
            fig_sk = go.Figure(go.Sankey(node=dict(label=nos, pad=12, thickness=14),
                                         link=dict(source=fontes, target=alvos, value=valores)))
            fig_sk.update_layout(height=520, margin=dict(t=10, b=10))
            st.plotly_chart(fig_sk, use_container_width=True)
            st.caption("Largura das ligações em GJ de combustível renovável equivalente.")

        st.markdown("**Decisões dos agentes investidores**")
        if res_mk["investimentos"].empty:
            st.write("Nenhum investimento foi viável com esses parâmetros.")
        else:
            st.dataframe(res_mk["investimentos"].style.format({
                "Módulo (t/ano)": "{:,.0f}", "CAPEX (R$)": "R$ {:,.0f}",
                "Renda observada (R$/t·ano)": "{:,.0f}", "Custo anualizado (R$/t·ano)": "{:,.0f}"}),
                use_container_width=True, hide_index=True)

        st.markdown(f"**Situação dos clusters industriais em {int(ult['Ano'])}**")
        cl_ult = res_mk["clusters"][res_mk["clusters"]["Ano"] == ult["Ano"]].drop(columns=["Ano"])
        st.dataframe(cl_ult.style.format({
            "Adoção (%)": "{:.0%}", "Demanda liberada (GJ)": "{:,.0f}", "Suprido (GJ)": "{:,.0f}",
            "Preço de equilíbrio (R$/GJ)": "{:,.1f}", "Disposição a pagar (R$/GJ)": "{:,.1f}",
            "Economia vs. fóssil (R$)": "R$ {:,.0f}", "Redução (tCO2e)": "{:,.0f}"}),
            use_container_width=True, hide_index=True)
        st.caption("Quando o preço de equilíbrio iguala a disposição a pagar, o cluster está no limite: a biomassa "
                   "da região é disputada e só os clusters que pagam mais são atendidos. Clusters não regulados pelo "
                   "SBCE perdem a disputa quando a cota encarece o fóssil dos regulados.")
        st.download_button("⬇️ Baixar resultados da simulação (CSV)",
                           data=res_mk["clusters"].merge(an, on="Ano").to_csv(index=False).encode("utf-8"),
                           file_name="simulacao_mercados_regionais.csv", mime="text/csv")


# ==================== ABA 7: GROUNDING CIENTÍFICO ====================
with tab_articles:
    st.header("📚 Referências Científicas e Fórmulas Verificadas")
    st.markdown("""
    Todo o modelo matemático de simulação multiagente, o de potenciais de descarbonização em Santa Catarina, e a regulação de leilão de carbono 
    estão fundamentados de forma estrita nas referências de artigos anexadas ao projeto de pós-doutorado:
    """)
    
    st.markdown("""
    1. **Mecanismos de Leilão de Carbono Regulado**  
       *Fonte: Guo, Zhang & Zhang (2024) - Applied Energy 357*  
       - **Leilão por Consignação (Consignment Auction):** Mecanismo de transição onde o governo estabelece uma taxa de devolução para as indústrias de modo a manter a estabilidade do mercado e do preço da eletricidade.
       - **Leilão Tradicional:** Recomendado sob metas de longo prazo (neutralidade) para aumentar o custo explícito das emissões e acelerar o investimento em descarbonização profunda.
       
    2. **Parâmetros da Pirólise e Rendimento do Biocarvão**  
       *Fonte: RELATORIO_SEMESTRAL_POS_DOUTORADO_28.08.2026_assinado.pdf*  
       - O reator gera **10% em massa de biocarvão** e 47% de bio-óleo.  
       - O biocarvão seco apresenta **58,92% de teor de carbono em massa**.  
       - Fórmula de Sequestro Estável de CO2eq no solo: $\\text{CO2eq} = \\text{Resíduo} \\times 0.10 \\times 0.5892 \\times \\frac{44}{12} \\times 0.80 = \\text{Resíduo} \\times 0.1728$ tCO2eq por tonelada (0,80 = fração que permanece 100 anos, IPCC).

    3. **Abordagem Integrada de Planejamento de Sistemas Multienergia (MES)**  
       *Fonte: Apata (2025) - Energy Reports 13*  
       - Estudo sobre integração multivetorial de energia e políticas adaptativas para a modelagem dinâmica de resiliência e descarbonização em longo prazo.
    """)
