"""Organização das abas do app: as do perfil escolhido no topo e as demais agrupadas numa aba só.

O perfil é escolhido na barra lateral (app.py) e guardado em st.session_state["perfil"].
Para mudar as abas de um perfil, edite PERFIS (posições na lista de rótulos de app_pt.py):
 0 Início rápido · 1 Meu município · 2 Ranking PR e SC · 3 Brasil — áreas degradadas · 4 Duas vantagens
 5 Mercados de carbono · 6 Resumo da operação · 7 Crédito embutido e fundo · 8 Validação (literatura)
 9 Framework (artigo GCB) · 10 Distribuição do VPL · 11 Fluxo do empréstimo · 12 Sensibilidade
 13 Solos (BDsolos) · 14 Dados · 15 Painel da cooperativa
"""

ROTULO_TECNICO = "Análises técnicas"
ROTULO_TECNICO_EN = "Technical analyses"

PERFIS = {
    "geral": (0, 1, 3, 5, 6, 7, 15),
    "produtor": (0, 1, 4, 6),
    "cooperativa": (15, 0, 2, 3, 1, 5),
    "fintech": (6, 7, 11, 10, 12, 5, 15),
    "pesquisador": (9, 8, 3, 12, 13, 14),
    "todas": tuple(range(16)),
}

NOMES_PERFIS = {
    "pt": {"geral": "Visão geral", "produtor": "Produtor rural", "cooperativa": "Cooperativa",
           "fintech": "Fintech / investidor", "pesquisador": "Pesquisador", "todas": "Todas as abas"},
    "en": {"geral": "Overview", "produtor": "Farmer", "cooperativa": "Cooperative",
           "fintech": "Fintech / investor", "pesquisador": "Researcher", "todas": "All tabs"},
}

DESCRICOES = {
    "pt": {"geral": "As abas principais para conhecer o app.",
           "produtor": "Vale a pena aplicar biocarvão na minha área?",
           "cooperativa": "Quais cooperados podem usar biocarvão, quanto comprar em conjunto e quem enviar à fintech.",
           "fintech": "Risco, fluxo do empréstimo, fundo e mercados de carbono.",
           "pesquisador": "Método, validação, sensibilidade e dados.",
           "todas": "Todas as 16 abas, sem agrupamento."},
    "en": {"geral": "The main tabs to get to know the app.",
           "produtor": "Is biochar worth it on my land?",
           "cooperativa": "Which members can use biochar, how much to buy jointly and whom to send to the fintech.",
           "fintech": "Risk, loan cash flow, fund and carbon markets.",
           "pesquisador": "Method, validation, sensitivity and data.",
           "todas": "All 16 tabs, ungrouped."},
}

# ícones das abas (mesma ordem da lista de rótulos) e da aba que agrupa as demais
ICONES = ("🧭", "📍", "🏆", "🗺️", "⚖️", "💱", "📋", "🏦", "🔬", "📄", "📊", "💸", "🎚️", "🌱", "🗂️", "🤝")
ICONE_TECNICO = "🛠️"

# compatibilidade: abas da visão geral
ESSENCIAIS = PERFIS["geral"]


def perfil_atual(st):
    estado = getattr(st, "session_state", {}) or {}
    try:
        p = estado.get("perfil", "geral")
    except Exception:
        p = "geral"
    return p if p in PERFIS else "geral"


def criar_abas(st, rotulos, rotulo_tecnico=ROTULO_TECNICO, perfil=None):
    """Cria as abas e devolve uma por rótulo, na ordem original da lista."""
    perfil = perfil or perfil_atual(st)
    ess = [i for i in PERFIS[perfil] if i < len(rotulos)]
    tec = [i for i in range(len(rotulos)) if i not in ess]
    ic = lambda i: f"{ICONES[i]} {rotulos[i]}" if i < len(ICONES) else rotulos[i]  # noqa: E731
    topo = st.tabs([ic(i) for i in ess] + ([f"{ICONE_TECNICO} {rotulo_tecnico}"] if tec else []))
    saida = [None] * len(rotulos)
    for k, i in enumerate(ess):
        saida[i] = topo[k]
    if tec:
        with topo[-1]:
            internas = st.tabs([ic(i) for i in tec])
        for k, i in enumerate(tec):
            saida[i] = internas[k]
    return saida
