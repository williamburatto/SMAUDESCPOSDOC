"""
BioCrédito Agro — entrada única do app, com seletor de idioma na barra lateral.

Rodar localmente:   streamlit run app.py
Interface em português: app_pt.py · Interface em inglês: app_en.py (gerada por gerar_app_en.py).
Link direto para o inglês: acrescente ?lang=en ao endereço do app.
Link direto para um perfil: ?perfil=fintech (geral, produtor, cooperativa, fintech, pesquisador, todas).
"""

import runpy
from pathlib import Path

import streamlit as st

import bdsolos
import estilo
from abas import PERFIS, NOMES_PERFIS, DESCRICOES

# set_page_config só pode valer uma vez por execução: chamamos aqui e neutralizamos
# a chamada que existe dentro de app_pt.py / app_en.py.
_real = getattr(st, "_set_page_config_real", st.set_page_config)
st._set_page_config_real = _real
_real(page_title="BioCrédito Agro", page_icon="🌱", layout="wide")
st.set_page_config = lambda *a, **k: None
# o título agora faz parte do cabeçalho ilustrado (estilo.cabecalho); neutraliza o st.title das interfaces
_titulo_real = getattr(st, "_title_real", st.title)
st._title_real = _titulo_real
st.title = lambda *a, **k: None

IDIOMAS = {"pt": ("Português", "app_pt.py"), "en": ("English", "app_en.py")}
_lang_url = st.query_params.get("lang", "pt")
if _lang_url not in IDIOMAS:
    _lang_url = "pt"

with st.sidebar:
    st.markdown(estilo.marca_lateral(), unsafe_allow_html=True)
    lang = estilo.segmento(st, "Idioma / Language", list(IDIOMAS), format_func=lambda k: IDIOMAS[k][0],
                           key="idioma", default=_lang_url)

    _perfil_url = st.query_params.get("perfil", "geral")
    if _perfil_url not in PERFIS:
        _perfil_url = "geral"
    perfil = st.radio("Perfil" if lang == "pt" else "Profile", list(PERFIS),
                      index=list(PERFIS).index(_perfil_url),
                      format_func=lambda k: NOMES_PERFIS[lang][k], key="perfil")
    st.caption(DESCRICOES[lang][perfil])
    usar_sg = st.checkbox(
        "Completar com SoilGrids" if lang == "pt" else "Fill gaps with SoilGrids", value=True, key="soilgrids",
        on_change=st.cache_data.clear,
        help=("Inclui 389 municípios com menos de 3 perfis no BDsolos, usando o mapa global SoilGrids 2.0 "
              "(5 km, Poggio et al., 2021) ajustado aos dados da Embrapa. Confiança baixa nesses municípios."
              if lang == "pt" else
              "Adds 389 municipalities with fewer than 3 BDsolos profiles, using the global SoilGrids 2.0 map "
              "(5 km, Poggio et al., 2021) adjusted to Embrapa data. Low confidence for these municipalities."))
    bdsolos.USAR_SOILGRIDS = bool(usar_sg)
    st.divider()

if st.query_params.get("lang") != lang:
    st.query_params["lang"] = lang
if st.query_params.get("perfil") != perfil:
    st.query_params["perfil"] = perfil

estilo.aplicar(st, lang)

runpy.run_path(str(Path(__file__).with_name(IDIOMAS[lang][1])), run_name="__main__")
