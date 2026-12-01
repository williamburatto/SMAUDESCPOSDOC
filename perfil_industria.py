# -*- coding: utf-8 -*-
"""
Perfil individual da indústria: modelos setoriais, planilha-modelo, leitura de arquivos da
empresa (Excel, CSV ou JSON) e exportação do perfil para reaproveitar na próxima visita.

O perfil é um dicionário cujas chaves são as mesmas dos campos da calculadora; a interface
copia esses valores para os campos antes de desenhá-los.
"""
from __future__ import annotations

import io
import json
from datetime import date

import pandas as pd

from carbon_removal import SETORES
from decarb_module import COMBUSTIVEIS

# (chave, rótulo na planilha, unidade, tipo)
CAMPOS = [
    ("ind_name", "Nome da empresa / planta", "", "texto"),
    ("ind_setor", "Setor", f"um de: {', '.join(SETORES)}", "texto"),
    ("ind_city", "Município", "município de SC", "texto"),
    ("energy_demand", "Eletricidade", "MWh/ano", "num"),
    ("preco_elet", "Preço da eletricidade", "R$/MWh", "num"),
    *[(f"comb_{n}", n.split(" (")[0], n.split("(")[1].rstrip(")") + "/ano", "num") for n in COMBUSTIVEIS],
    *[(f"preco_{n}", f"Preço — {n.split(' (')[0]}", "R$/" + n.split("(")[1].rstrip(")"), "num") for n in COMBUSTIVEIS],
    ("diesel_l", "Diesel da frota própria", "L/ano", "num"),
    ("processo_t", "Emissões de processo (não energéticas)", "tCO2e/ano", "num"),
    ("f_baixa", "Calor abaixo de 100 °C", "% do calor de processo", "num"),
    ("f_media", "Calor entre 100 e 400 °C", "% do calor de processo", "num"),
    ("biomassa_propria_t", "Resíduo de biomassa próprio", "t/ano (base seca)", "num"),
    ("area_agricola_ha", "Área agrícola de parceiros para aplicação no solo", "ha", "num"),
    ("parceiro_construcao", "Parceiro em concreto/asfalto/pré-moldados", "sim/não", "bool"),
    ("acesso_geologico", "Acesso a armazenamento geológico de CO2", "sim/não", "bool"),
    ("co2_biogenico_t", "CO2 biogênico concentrado capturável", "t/ano", "num"),
    ("residuo_alcalino_t", "Resíduo alcalino (escória, RCD)", "t/ano", "num"),
]
CHAVES = {c[0] for c in CAMPOS}
ROTULO_PARA_CHAVE = {c[1].lower(): c[0] for c in CAMPOS}

COLUNAS_MENSAIS = ["Mês", "Eletricidade (MWh)", *COMBUSTIVEIS.keys(), "Diesel frota (L)"]

BASE = {"ind_name": "Minha Indústria", "ind_setor": "Outro", "ind_city": "Joinville", "energy_demand": 8000.0,
        "preco_elet": 680.0, **{f"comb_{n}": 0.0 for n in COMBUSTIVEIS},
        **{f"preco_{n}": d["preco"] for n, d in COMBUSTIVEIS.items()}, "diesel_l": 50_000.0, "processo_t": 0.0,
        "f_baixa": 40, "f_media": 40, "biomassa_propria_t": 0.0, "area_agricola_ha": 0.0,
        "parceiro_construcao": False, "acesso_geologico": False, "co2_biogenico_t": 0.0, "residuo_alcalino_t": 0.0}
BASE["comb_Gás natural (m³)"] = 1_500_000.0

# Modelos setoriais ILUSTRATIVOS de uma planta de porte médio — ponto de partida, não dado real
MODELOS_SETORIAIS = {
    "Cerâmica": {"ind_city": "Criciúma", "energy_demand": 8000.0, "comb_Gás natural (m³)": 12e6,
                 "processo_t": 6000.0, "f_baixa": 10, "f_media": 30, "area_agricola_ha": 500.0},
    "Têxtil": {"ind_city": "Jaraguá do Sul", "energy_demand": 15000.0,
               "comb_Gás natural (m³)": 3e6, "comb_Óleo combustível (kg)": 500_000.0, "f_baixa": 50, "f_media": 50},
    "Alimentos e bebidas": {"ind_city": "Chapecó", "energy_demand": 20000.0, "comb_Gás natural (m³)": 0.0,
                            "comb_GLP (kg)": 800_000.0, "comb_Óleo combustível (kg)": 1e6, "f_baixa": 60, "f_media": 40,
                            "biomassa_propria_t": 5000.0, "area_agricola_ha": 3000.0},
    "Metalmecânica": {"ind_city": "Joinville", "energy_demand": 30000.0, "comb_Gás natural (m³)": 4e6,
                      "f_baixa": 20, "f_media": 30, "parceiro_construcao": True},
    "Papel e celulose": {"ind_city": "Lages", "energy_demand": 60000.0, "comb_Gás natural (m³)": 0.0,
                         "comb_Óleo combustível (kg)": 3e6, "f_baixa": 30, "f_media": 70,
                         "biomassa_propria_t": 20000.0, "co2_biogenico_t": 100_000.0, "area_agricola_ha": 2000.0},
    "Química": {"ind_city": "Joinville", "energy_demand": 25000.0, "comb_Gás natural (m³)": 6e6,
                "f_baixa": 20, "f_media": 60},
    "Siderurgia": {"ind_city": "Joinville", "energy_demand": 80000.0, "comb_Gás natural (m³)": 10e6,
                   "comb_Coque de petróleo (t)": 20000.0, "f_baixa": 5, "f_media": 15, "residuo_alcalino_t": 30000.0,
                   "parceiro_construcao": True},
    "Cimento e concreto": {"ind_city": "Joinville", "energy_demand": 50000.0, "comb_Gás natural (m³)": 0.0,
                           "comb_Coque de petróleo (t)": 40000.0, "processo_t": 300_000.0, "f_baixa": 0, "f_media": 10,
                           "parceiro_construcao": True, "residuo_alcalino_t": 20000.0},
    "Etanol e bioenergia": {"ind_city": "Campos Novos", "energy_demand": 5000.0, "comb_Gás natural (m³)": 0.0,
                            "comb_GLP (kg)": 50_000.0, "f_baixa": 40, "f_media": 60, "biomassa_propria_t": 30000.0,
                            "co2_biogenico_t": 100_000.0, "area_agricola_ha": 5000.0},
    "Outro": {},
}


def perfil_do_setor(setor: str) -> dict:
    p = dict(BASE)
    p.update(MODELOS_SETORIAIS.get(setor, {}))
    p["ind_setor"] = setor
    p["ind_name"] = f"Planta modelo — {setor}" if setor != "Outro" else BASE["ind_name"]
    return p


# --------------------------------------------------------------------------- planilha-modelo
def planilha_modelo(perfil: dict | None = None) -> bytes:
    perfil = perfil or BASE
    linhas = [{"Campo": rot, "Valor": ("sim" if perfil.get(k) else "não") if tipo == "bool" else perfil.get(k, ""),
               "Unidade": un} for k, rot, un, tipo in CAMPOS]
    meses = pd.DataFrame({"Mês": [f"{date.today().year - 1}-{m:02d}" for m in range(1, 13)],
                          "Eletricidade (MWh)": [None] * 12, **{n: [None] * 12 for n in COMBUSTIVEIS},
                          "Diesel frota (L)": [None] * 12})
    instr = pd.DataFrame({"Instruções": [
        "1. Preencha a aba Perfil (dados fixos da planta e preços pagos).",
        "2. Opcional: preencha a aba Consumo mensal com as faturas dos últimos 12 meses.",
        "   Se houver consumo mensal, ele substitui os totais anuais da aba Perfil.",
        "   Com menos de 12 meses, o total é anualizado proporcionalmente.",
        "3. Envie o arquivo na calculadora (aba Calculadora Industrial).",
        "Os dados ficam só na sua sessão; nada é guardado no servidor."]})
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        pd.DataFrame(linhas).to_excel(w, sheet_name="Perfil", index=False)
        meses.to_excel(w, sheet_name="Consumo mensal", index=False)
        instr.to_excel(w, sheet_name="Instruções", index=False)
    return buf.getvalue()


# --------------------------------------------------------------------------- leitura
def _valor(tipo, v):
    if tipo == "bool":
        return str(v).strip().lower() in ("sim", "s", "yes", "true", "1", "x")
    if tipo == "num":
        if v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() == "":
            return None
        if isinstance(v, str):
            v = v.strip().replace(".", "").replace(",", ".") if "," in v else v.strip()
        return float(v)
    return None if v is None or (isinstance(v, float) and pd.isna(v)) else str(v).strip()


def _aplicar_mensal(perfil: dict, df: pd.DataFrame, avisos: list) -> None:
    df = df.dropna(how="all", subset=[c for c in df.columns if c != "Mês"])
    if df.empty:
        return
    n = len(df)
    fator = 12 / n
    if n < 12:
        avisos.append(f"Consumo mensal com {n} meses: totais anualizados (×{fator:.2f}).")
    mapa = {"Eletricidade (MWh)": "energy_demand", "Diesel frota (L)": "diesel_l",
            **{nome: f"comb_{nome}" for nome in COMBUSTIVEIS}}
    for col, chave in mapa.items():
        if col in df.columns:
            serie = pd.to_numeric(df[col], errors="coerce")
            if serie.notna().any():
                perfil[chave] = float(serie.fillna(0).sum() * fator)


def ler_arquivo(nome: str, conteudo: bytes) -> tuple[dict, list]:
    """Lê .xlsx (abas Perfil e Consumo mensal), .csv (consumo mensal) ou .json (perfil exportado)."""
    perfil, avisos = dict(BASE), []
    ext = nome.lower().rsplit(".", 1)[-1]
    if ext == "json":
        dados = json.loads(conteudo.decode("utf-8"))
        dados = dados.get("perfil", dados)
        desconhecidas = [k for k in dados if k not in CHAVES]
        perfil.update({k: v for k, v in dados.items() if k in CHAVES})
        if desconhecidas:
            avisos.append(f"Campos ignorados: {', '.join(desconhecidas[:8])}")
    elif ext in ("xlsx", "xlsm"):
        abas = pd.read_excel(io.BytesIO(conteudo), sheet_name=None)
        if "Perfil" in abas:
            tipos = {c[0]: c[3] for c in CAMPOS}
            for _, l in abas["Perfil"].iterrows():
                chave = ROTULO_PARA_CHAVE.get(str(l.get("Campo", "")).strip().lower())
                if chave:
                    v = _valor(tipos[chave], l.get("Valor"))
                    if v is not None:
                        perfil[chave] = v
        else:
            avisos.append("Aba 'Perfil' não encontrada: usei os valores padrão para os dados fixos.")
        if "Consumo mensal" in abas:
            _aplicar_mensal(perfil, abas["Consumo mensal"], avisos)
    elif ext == "csv":
        texto = conteudo.decode("utf-8-sig")
        sep = ";" if texto.count(";") > texto.count(",") else ","
        df = pd.read_csv(io.StringIO(texto), sep=sep, decimal="," if sep == ";" else ".")
        _aplicar_mensal(perfil, df, avisos)
        avisos.append("CSV lido como consumo mensal; os demais dados seguem o padrão.")
    else:
        raise ValueError("Formato não suportado. Use .xlsx, .csv ou .json.")
    return validar(perfil, avisos)


def validar(perfil: dict, avisos: list | None = None) -> tuple[dict, list]:
    avisos = list(avisos or [])
    if perfil.get("ind_setor") not in SETORES:
        avisos.append(f"Setor '{perfil.get('ind_setor')}' desconhecido: usei 'Outro'.")
        perfil["ind_setor"] = "Outro"
    for k in ("f_baixa", "f_media"):
        perfil[k] = int(max(0, min(100, round(float(perfil.get(k, 0) or 0)))))
    if perfil["f_baixa"] + perfil["f_media"] > 100:
        perfil["f_media"] = 100 - perfil["f_baixa"]
        avisos.append("Frações de temperatura somavam mais de 100%: ajustei a média temperatura.")
    for k, _, _, tipo in CAMPOS:
        if tipo == "num" and k not in ("f_baixa", "f_media"):
            v = perfil.get(k)
            perfil[k] = max(0.0, float(v)) if v not in (None, "") else 0.0
    return perfil, avisos


def exportar_json(perfil: dict) -> bytes:
    dados = {"versao": 1, "exportado_em": date.today().isoformat(),
             "perfil": {k: perfil.get(k) for k in [c[0] for c in CAMPOS]}}
    return json.dumps(dados, ensure_ascii=False, indent=2).encode("utf-8")
