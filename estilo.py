"""Identidade visual do BioCrédito Agro: cores, folha de estilo, cabeçalho ilustrado e componentes visuais.

As ilustrações são desenhos próprios em SVG (sem imagens de terceiros), para não depender de
arquivos externos nem de licenças.
"""

from __future__ import annotations

# ----------------------------------------------------------------------------- paleta
VERDE = "#2E7D4F"
VERDE_ESCURO = "#1B4D33"
VERDE_CLARO = "#E8F2EA"
TERRA = "#8A5A35"
CARVAO = "#2B2B2B"
AMARELO = "#C98A12"
VERMELHO = "#B3261E"
FUNDO = "#FAFAF5"
CINZA = "#6B7280"

COR_SEMAFORO = {"verde": VERDE, "amarelo": AMARELO, "vermelho": VERMELHO}
FUNDO_SEMAFORO = {"verde": "#E6F2EA", "amarelo": "#FBF1DC", "vermelho": "#F8E3E1"}
ICONE_SEMAFORO = {"verde": "✔", "amarelo": "!", "vermelho": "✕"}

CSS = f"""
<style>
/* largura e respiro */
.block-container {{padding-top: 1.2rem; padding-bottom: 3rem; max-width: 1400px;}}
/* abas em forma de pílula */
.stTabs [data-baseweb="tab-list"] {{gap: 6px; flex-wrap: wrap; border-bottom: none;}}
.stTabs [data-baseweb="tab"] {{
  background: #FFFFFF; border: 1px solid #DCE5DC; border-radius: 999px;
  padding: 6px 16px; height: auto; font-weight: 500;
}}
.stTabs [data-baseweb="tab"]:hover {{border-color: {VERDE}; color: {VERDE};}}
.stTabs [aria-selected="true"] {{background: {VERDE}; color: #FFFFFF !important; border-color: {VERDE};}}
.stTabs [aria-selected="true"] p {{color: #FFFFFF !important;}}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{display: none;}}
/* cartões de métricas */
[data-testid="stMetric"] {{
  background: #FFFFFF; border: 1px solid #E3EAE3; border-left: 5px solid {VERDE};
  border-radius: 12px; padding: 14px 16px; box-shadow: 0 1px 3px rgba(0,0,0,.05);
}}
[data-testid="stMetricLabel"] p {{color: {CINZA}; font-size: .85rem;}}
[data-testid="stMetricValue"] {{color: {VERDE_ESCURO}; font-weight: 700;}}
/* barra lateral */
[data-testid="stSidebar"] {{background: linear-gradient(180deg, {VERDE_CLARO} 0%, #F6F8F3 60%);}}
[data-testid="stSidebar"] [data-testid="stExpander"] {{
  background: #FFFFFF; border-radius: 10px; border: 1px solid #DCE5DC; margin-bottom: 8px;
}}
[data-testid="stSidebar"] [data-testid="stExpander"] summary p {{font-weight: 600; color: {VERDE_ESCURO};}}
/* botões */
.stButton button, .stDownloadButton button {{border-radius: 999px; font-weight: 600;}}
.stDownloadButton button {{background: {VERDE}; color: #FFFFFF; border: none;}}
.stDownloadButton button:hover {{background: {VERDE_ESCURO}; color: #FFFFFF;}}
/* tabelas */
[data-testid="stDataFrame"] {{border-radius: 10px; overflow: hidden; border: 1px solid #E3EAE3;}}
/* componentes próprios */
.bc-card {{background: #FFFFFF; border: 1px solid #E3EAE3; border-radius: 14px; padding: 16px 18px;
          box-shadow: 0 1px 3px rgba(0,0,0,.05); height: 100%;}}
.bc-card h4 {{margin: 6px 0 4px 0; color: {VERDE_ESCURO}; font-size: 1rem;}}
.bc-card p {{margin: 0; color: #374151; font-size: .9rem;}}
.bc-semaforo {{border-radius: 16px; padding: 18px 22px; display: flex; gap: 18px; align-items: center;
              margin: 8px 0 14px 0;}}
.bc-semaforo .bc-icone {{width: 58px; height: 58px; border-radius: 50%; color: #FFFFFF; font-size: 30px;
              font-weight: 700; display: flex; align-items: center; justify-content: center; flex: none;}}
.bc-semaforo .bc-titulo {{font-size: 1.35rem; font-weight: 700; margin: 0;}}
.bc-semaforo .bc-texto {{margin: 2px 0 8px 0; color: #374151;}}
.bc-barra {{background: rgba(0,0,0,.08); border-radius: 999px; height: 12px; position: relative; width: 100%;}}
.bc-barra > div {{height: 12px; border-radius: 999px;}}
.bc-barra .bc-marca {{position: absolute; top: -4px; width: 2px; height: 20px; background: {CARVAO};}}
.bc-legenda {{display: flex; gap: 14px; flex-wrap: wrap; font-size: .85rem; color: #374151; margin: 4px 0 10px 0;}}
.bc-legenda span::before {{content: ""; display: inline-block; width: 12px; height: 12px; border-radius: 50%;
              margin-right: 6px; vertical-align: -1px; background: var(--cor);}}
</style>
"""

# ----------------------------------------------------------------------------- cabeçalho ilustrado
TEXTOS = {
    "pt": {"titulo": "BioCrédito Agro",
           "sub": "Biocarvão no solo, crédito para o produtor e carbono certificado",
           "selos": ["Solo real da Embrapa", "Crédito P2P", "Mercados de carbono"]},
    "en": {"titulo": "BioCrédito Agro",
           "sub": "Biochar in the soil, credit for farmers and certified carbon",
           "selos": ["Real Embrapa soil data", "P2P credit", "Carbon markets"]},
}

_ILUSTRACAO = f"""
<svg viewBox="0 0 520 200" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="ilustração" style="width:100%;height:auto;display:block">
  <defs>
    <linearGradient id="bcCeu" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#DFF0E3"/><stop offset="1" stop-color="#F7FBF5"/></linearGradient>
  </defs>
  <rect x="0" y="0" width="520" height="200" fill="url(#bcCeu)"/>
  <circle cx="440" cy="42" r="22" fill="#F3C969"/>
  <path d="M0 92 C 120 70, 260 78, 520 88 L520 112 L0 112 Z" fill="#A9CF8F"/>
  <g stroke="#3F7D3A" stroke-width="2.2" stroke-linecap="round" fill="#5FA34F">
    <path d="M60 110 V84" fill="none"/><ellipse cx="54" cy="88" rx="7" ry="4"/><ellipse cx="66" cy="83" rx="7" ry="4"/><ellipse cx="57" cy="78" rx="6" ry="3.5"/>
    <path d="M120 110 V80" fill="none"/><ellipse cx="114" cy="85" rx="7" ry="4"/><ellipse cx="126" cy="80" rx="7" ry="4"/><ellipse cx="117" cy="74" rx="6" ry="3.5"/>
    <path d="M180 110 V82" fill="none"/><ellipse cx="174" cy="87" rx="7" ry="4"/><ellipse cx="186" cy="82" rx="7" ry="4"/><ellipse cx="177" cy="76" rx="6" ry="3.5"/>
    <path d="M240 110 V79" fill="none"/><ellipse cx="234" cy="84" rx="7" ry="4"/><ellipse cx="246" cy="79" rx="7" ry="4"/><ellipse cx="237" cy="73" rx="6" ry="3.5"/>
    <path d="M300 110 V83" fill="none"/><ellipse cx="294" cy="88" rx="7" ry="4"/><ellipse cx="306" cy="83" rx="7" ry="4"/><ellipse cx="297" cy="77" rx="6" ry="3.5"/>
  </g>
  <rect x="0" y="110" width="520" height="34" fill="#8A5A35"/>
  <rect x="0" y="144" width="520" height="56" fill="#6E4527"/>
  <g fill="#2B2B2B">
    <circle cx="40" cy="122" r="3"/><circle cx="95" cy="130" r="2.5"/><circle cx="150" cy="120" r="3.2"/><circle cx="205" cy="133" r="2.4"/>
    <circle cx="262" cy="124" r="3"/><circle cx="318" cy="135" r="2.6"/><circle cx="72" cy="138" r="2.2"/><circle cx="182" cy="139" r="2.6"/>
    <circle cx="288" cy="140" r="2.2"/><circle cx="125" cy="126" r="2"/><circle cx="235" cy="120" r="2"/>
  </g>
  <g fill="none" stroke="#C4A27F" stroke-width="1.4" stroke-linecap="round">
    <path d="M60 112 q-6 14 -2 26"/><path d="M60 112 q6 12 3 22"/><path d="M180 112 q-5 13 -1 24"/><path d="M180 112 q7 10 4 20"/>
    <path d="M300 112 q-6 14 -2 26"/><path d="M300 112 q6 12 3 22"/>
  </g>
  <g>
    <circle cx="420" cy="104" r="30" fill="#FFFFFF" stroke="{VERDE}" stroke-width="2.5"/>
    <text x="420" y="110" text-anchor="middle" font-family="sans-serif" font-size="17" font-weight="700" fill="{VERDE_ESCURO}">CO₂</text>
    <path d="M420 136 V168" stroke="{VERDE}" stroke-width="4" stroke-linecap="round"/>
    <path d="M410 158 L420 172 L430 158" fill="none" stroke="{VERDE}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
  </g>
  <g>
    <rect x="352" y="20" width="56" height="34" rx="8" fill="#FFFFFF" stroke="{TERRA}" stroke-width="2"/>
    <text x="380" y="42" text-anchor="middle" font-family="sans-serif" font-size="14" font-weight="700" fill="{TERRA}">R$</text>
  </g>
</svg>
"""


def cabecalho(lang: str = "pt") -> str:
    t = TEXTOS[lang]
    selos = "".join(
        f'<span style="background:#FFFFFF;border:1px solid #CFE0D2;color:{VERDE_ESCURO};border-radius:999px;'
        f'padding:4px 12px;font-size:.82rem;font-weight:600">{s}</span>' for s in t["selos"])
    return f"""
<div style="display:flex;flex-wrap:wrap;align-items:center;gap:18px;background:linear-gradient(120deg,{VERDE_ESCURO},{VERDE});
            border-radius:18px;padding:18px 22px;margin-bottom:14px;color:#FFFFFF">
  <div style="flex:1 1 320px;min-width:280px">
    <div style="font-size:2.0rem;font-weight:800;letter-spacing:.3px;line-height:1.1">{t['titulo']}</div>
    <div style="font-size:1.05rem;opacity:.92;margin:6px 0 12px 0">{t['sub']}</div>
    <div style="display:flex;gap:8px;flex-wrap:wrap">{selos}</div>
  </div>
  <div style="flex:1 1 360px;max-width:560px;border-radius:14px;overflow:hidden;border:2px solid rgba(255,255,255,.35)">
    {_ILUSTRACAO}
  </div>
</div>
"""


def marca_lateral(lang: str = "pt") -> str:
    return f"""
<div style="display:flex;align-items:center;gap:10px;margin:-6px 0 10px 0">
  <svg width="38" height="38" viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg">
    <circle cx="20" cy="20" r="19" fill="{VERDE}"/>
    <path d="M20 30 V15" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round"/>
    <path d="M20 19 C 13 18, 11 12, 12 9 C 17 9, 21 13, 20 19 Z" fill="#CDE8C8"/>
    <path d="M20 22 C 27 21, 29 15, 28 12 C 23 12, 19 16, 20 22 Z" fill="#FFFFFF"/>
    <rect x="9" y="29" width="22" height="4" rx="2" fill="{CARVAO}"/>
  </svg>
  <div style="font-weight:800;color:{VERDE_ESCURO};font-size:1.1rem">BioCrédito Agro</div>
</div>
"""


# ----------------------------------------------------------------------------- componentes
def cartao_semaforo(sem: str, titulo: str, texto: str, prob: float | None = None, limiar: float = 0.70,
                    rotulo_barra: str = "") -> str:
    cor, fundo, icone = COR_SEMAFORO[sem], FUNDO_SEMAFORO[sem], ICONE_SEMAFORO[sem]
    barra = ""
    if prob is not None:
        p = max(0.0, min(1.0, float(prob)))
        barra = (f'<div class="bc-barra"><div style="width:{100 * p:.0f}%;background:{cor}"></div>'
                 f'<div class="bc-marca" style="left:{100 * limiar:.0f}%"></div></div>'
                 f'<div style="font-size:.8rem;color:#4B5563;margin-top:4px">{rotulo_barra}</div>')
    return (f'<div class="bc-semaforo" style="background:{fundo};border:1px solid {cor}33">'
            f'<div class="bc-icone" style="background:{cor}">{icone}</div>'
            f'<div style="flex:1"><p class="bc-titulo" style="color:{cor}">{titulo}</p>'
            f'<p class="bc-texto">{texto}</p>{barra}</div></div>')


ICONES_PASSOS = {
    "solo": f"""<svg width="44" height="44" viewBox="0 0 44 44"><rect x="2" y="18" width="40" height="10" rx="3" fill="{TERRA}"/>
<rect x="2" y="28" width="40" height="12" rx="3" fill="#6E4527"/><circle cx="12" cy="23" r="2" fill="{CARVAO}"/>
<circle cx="26" cy="25" r="2" fill="{CARVAO}"/><path d="M22 18 V6" stroke="#3F7D3A" stroke-width="2.5"/>
<ellipse cx="17" cy="9" rx="5" ry="3" fill="#5FA34F"/><ellipse cx="27" cy="11" rx="5" ry="3" fill="#5FA34F"/></svg>""",
    "credito": f"""<svg width="44" height="44" viewBox="0 0 44 44"><rect x="4" y="10" width="36" height="24" rx="5" fill="#FFFFFF"
stroke="{VERDE}" stroke-width="2.5"/><rect x="4" y="16" width="36" height="5" fill="{VERDE}"/>
<text x="22" y="31" text-anchor="middle" font-family="sans-serif" font-size="9" font-weight="700" fill="{VERDE_ESCURO}">R$</text></svg>""",
    "carbono": f"""<svg width="44" height="44" viewBox="0 0 44 44"><circle cx="22" cy="17" r="13" fill="#FFFFFF" stroke="{VERDE}"
stroke-width="2.5"/><text x="22" y="21" text-anchor="middle" font-family="sans-serif" font-size="10" font-weight="700"
fill="{VERDE_ESCURO}">CO₂</text><path d="M22 31 V41 M17 36 L22 42 L27 36" stroke="{VERDE}" stroke-width="2.5" fill="none"
stroke-linecap="round"/></svg>""",
}


def cartoes_passos(passos: list[tuple[str, str, str]]) -> list[str]:
    """passos = [(icone, titulo, texto), ...] → lista de HTML, um por coluna."""
    return [f'<div class="bc-card">{ICONES_PASSOS[i]}<h4>{tit}</h4><p>{txt}</p></div>' for i, tit, txt in passos]


def legenda(itens: list[tuple[str, str]]) -> str:
    return '<div class="bc-legenda">' + "".join(f'<span style="--cor:{c}">{r}</span>' for c, r in itens) + "</div>"


def cor_probabilidade(p: float, limiar: float = 0.70) -> list[int]:
    """Cor RGB para mapas: vermelho → amarelo → verde, com o verde a partir do limiar."""
    if p >= limiar:
        return [46, 125, 79]
    if p >= limiar - 0.15:
        return [201, 138, 18]
    if p >= limiar - 0.30:
        return [224, 112, 60]
    return [179, 38, 30]


def segmento(st, rotulo, opcoes, format_func=lambda x: x, key=None, default=None):
    """Botões de escolha única (segmented control); cai para rádio horizontal em versões antigas."""
    default = opcoes[0] if default is None else default
    if hasattr(st, "segmented_control"):
        v = st.segmented_control(rotulo, opcoes, format_func=format_func, key=key, default=default,
                                 selection_mode="single")
        return default if v is None else v
    return st.radio(rotulo, opcoes, format_func=format_func, key=key, horizontal=True,
                    index=list(opcoes).index(default))


def aplicar(st, lang: str = "pt"):
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(cabecalho(lang), unsafe_allow_html=True)
