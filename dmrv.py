# -*- coding: utf-8 -*-
"""
dMRV — monitoramento, relato e verificação digitais do que foi efetivamente realizado.

O plano diz o que DEVERIA acontecer; o dMRV mede o que ACONTECEU:
  • registro mensal de cada parâmetro (consumo de combustíveis, eletricidade, produção,
    biocarvão aplicado…) com fonte e evidência (fatura, medidor, CLP, laudo, nota fiscal);
  • cada registro guarda o hash SHA-256 do arquivo de evidência e é encadeado ao anterior
    (cadeia de hashes): qualquer alteração posterior quebra a cadeia e é detectada;
  • cálculo das emissões realizadas (Escopo 1, Escopo 2 por localização e por escolha de
    compra), da redução frente à linha de base ajustada pela produção e das remoções por
    biocarvão (com fator de permanência do IPCC);
  • controle de qualidade: meses faltando, valores fora do padrão, duplicidades, falta de
    evidência e integridade da cadeia;
  • relatório para o verificador independente e arquivo do livro de registros (JSON).

Os arquivos de evidência não são enviados a lugar nenhum: o app guarda apenas o nome e o
hash, que o verificador confere com o arquivo original guardado pela empresa.
"""
from __future__ import annotations

import hashlib
import html
import io
import json
from datetime import date, datetime, timezone

import numpy as np
import pandas as pd

from decarb_module import COMBUSTIVEIS, DIESEL, TEOR_CARBONO_BIOCARVAO

FPERM_POR_TEMPERATURA = {"> 600 °C": 0.89, "450–600 °C": 0.80, "350–450 °C": 0.65}   # IPCC 2019, tab. 4Ap.2

PARAMETROS = {
    "Eletricidade da rede (MWh)": "MWh",
    "Eletricidade renovável contratada (MWh)": "MWh",
    **{f"{n}": n.split("(")[1].rstrip(")") for n in COMBUSTIVEIS},
    "Diesel B15 da frota (L)": "L",
    "HVO da frota (L)": "L",
    "Biomassa consumida em caldeira (t)": "t",
    "Combustível renovável recebido (GJ)": "GJ",
    "Emissões de processo (tCO2e)": "tCO2e",
    "Produção (t de produto)": "t",
    "Biocarvão aplicado em solo ou material (t)": "t",
    "Teor de carbono do biocarvão (%)": "%",
}
FONTES = ["Fatura/nota fiscal", "Medidor dedicado", "CLP/IoT", "Laudo de laboratório", "Planilha interna", "Exemplo (demonstração)"]

CAMPOS_HASH = ("periodo", "parametro", "valor", "unidade", "fonte", "evidencia_nome", "evidencia_sha256",
               "registrado_em", "responsavel")


# --------------------------------------------------------------------------- livro de registros
def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _hash_registro(reg: dict, anterior: str) -> str:
    corpo = {k: reg.get(k) for k in CAMPOS_HASH}
    corpo["hash_anterior"] = anterior
    return hashlib.sha256(json.dumps(corpo, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def novo_registro(livro: list, periodo: str, parametro: str, valor: float, fonte: str,
                  evidencia_nome: str = "", evidencia_bytes: bytes | None = None, responsavel: str = "") -> dict:
    if parametro not in PARAMETROS:
        raise ValueError(f"Parâmetro desconhecido: {parametro}")
    anterior = livro[-1]["hash"] if livro else "0" * 64
    reg = {"periodo": periodo, "parametro": parametro, "valor": float(valor), "unidade": PARAMETROS[parametro],
           "fonte": fonte, "evidencia_nome": evidencia_nome or "",
           "evidencia_sha256": sha256_bytes(evidencia_bytes) if evidencia_bytes else "",
           "registrado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"), "responsavel": responsavel,
           "hash_anterior": anterior}
    reg["hash"] = _hash_registro(reg, anterior)
    livro.append(reg)
    return reg


def verificar_cadeia(livro: list) -> tuple[bool, int | None]:
    """Recalcula a cadeia. Retorna (íntegra?, índice do primeiro registro adulterado)."""
    anterior = "0" * 64
    for i, reg in enumerate(livro):
        if reg.get("hash_anterior") != anterior or _hash_registro(reg, anterior) != reg.get("hash"):
            return False, i
        anterior = reg["hash"]
    return True, None


def exportar_livro(livro: list, empresa: str) -> bytes:
    ok, _ = verificar_cadeia(livro)
    dados = {"versao": 1, "empresa": empresa, "exportado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "registros": livro, "hash_raiz": livro[-1]["hash"] if livro else None, "cadeia_integra": ok}
    return json.dumps(dados, ensure_ascii=False, indent=2).encode("utf-8")


def importar_livro(conteudo: bytes) -> tuple[list, bool, int | None]:
    dados = json.loads(conteudo.decode("utf-8"))
    livro = dados.get("registros", dados if isinstance(dados, list) else [])
    ok, idx = verificar_cadeia(livro)
    return livro, ok, idx


def importar_tabela(livro: list, nome: str, conteudo: bytes, responsavel: str = "") -> list:
    """CSV/Excel com colunas periodo, parametro, valor, fonte (uma linha por registro)."""
    if nome.lower().endswith((".xlsx", ".xlsm")):
        df = pd.read_excel(io.BytesIO(conteudo))
    else:
        texto = conteudo.decode("utf-8-sig")
        sep = ";" if texto.count(";") > texto.count(",") else ","
        df = pd.read_csv(io.StringIO(texto), sep=sep, decimal="," if sep == ";" else ".")
    df.columns = [c.strip().lower() for c in df.columns]
    avisos = []
    for _, l in df.iterrows():
        try:
            novo_registro(livro, str(l["periodo"])[:7], str(l["parametro"]).strip(), float(l["valor"]),
                          str(l.get("fonte", "Planilha interna")), responsavel=responsavel)
        except Exception as exc:
            avisos.append(f"Linha ignorada ({l.to_dict()}): {exc}")
    return avisos


def importar_clp(livro: list, conteudo: bytes, mapa_tags: dict, responsavel: str = "") -> list:
    """CSV exportado do CLP/supervisório (colunas timestamp, tag, valor): soma por mês e por tag."""
    texto = conteudo.decode("utf-8-sig")
    sep = ";" if texto.count(";") > texto.count(",") else ","
    df = pd.read_csv(io.StringIO(texto), sep=sep, decimal="," if sep == ";" else ".")
    df.columns = [c.strip().lower() for c in df.columns]
    df["periodo"] = pd.to_datetime(df["timestamp"]).dt.strftime("%Y-%m")
    avisos = []
    for (per, tag), grupo in df.groupby(["periodo", "tag"]):
        par = mapa_tags.get(str(tag))
        if not par:
            avisos.append(f"Tag '{tag}' sem parâmetro associado: ignorada.")
            continue
        novo_registro(livro, per, par, float(grupo["valor"].sum()), "CLP/IoT",
                      evidencia_nome=f"export CLP {per} {tag}", evidencia_bytes=grupo.to_csv(index=False).encode(),
                      responsavel=responsavel)
    return avisos


# --------------------------------------------------------------------------- cálculos
def tabela_periodos(livro: list) -> pd.DataFrame:
    """Uma linha por período, uma coluna por parâmetro (último registro vale, como correção)."""
    if not livro:
        return pd.DataFrame()
    df = pd.DataFrame(livro)
    df = df.sort_values("registrado_em").drop_duplicates(["periodo", "parametro"], keep="last")
    return df.pivot(index="periodo", columns="parametro", values="valor").sort_index()


def calcular(livro: list, fator_rede: float, linha_base_anual_t: float, producao_base_anual_t: float,
             fperm: float, trajetoria_plano_t: list | None = None, inicio_plano: str | None = None) -> pd.DataFrame:
    tab = tabela_periodos(livro)
    if tab.empty:
        return tab
    g = lambda col: tab[col].fillna(0.0) if col in tab.columns else pd.Series(0.0, index=tab.index)
    e1 = sum(g(n) * d["pci"] * d["fe"] for n, d in COMBUSTIVEIS.items())
    e1 = e1 + g("Diesel B15 da frota (L)") * DIESEL["pci"] * DIESEL["fe"] * DIESEL["fracao_fossil"]
    e1 = e1 + g("Emissões de processo (tCO2e)")
    rede = g("Eletricidade da rede (MWh)")
    renov = g("Eletricidade renovável contratada (MWh)")
    e2_loc = rede * fator_rede
    e2_mkt = (rede - renov).clip(lower=0) * fator_rede
    # linha de base ajustada à produção do mês (intensidade); sem produção, 1/12 da base anual
    if producao_base_anual_t > 0 and "Produção (t de produto)" in tab.columns:
        prod = tab["Produção (t de produto)"]
        base = np.where(prod.notna(), linha_base_anual_t / producao_base_anual_t * prod.fillna(0), linha_base_anual_t / 12)
    else:
        base = np.full(len(tab), linha_base_anual_t / 12)
    teor = (tab["Teor de carbono do biocarvão (%)"].ffill() / 100).fillna(TEOR_CARBONO_BIOCARVAO) \
        if "Teor de carbono do biocarvão (%)" in tab.columns else pd.Series(TEOR_CARBONO_BIOCARVAO, index=tab.index)
    remocao = g("Biocarvão aplicado em solo ou material (t)") * teor * 44 / 12 * fperm
    out = pd.DataFrame({
        "Período": tab.index,
        "Escopo 1 (tCO2e)": e1.values,
        "Escopo 2 localização (tCO2e)": e2_loc.values,
        "Escopo 2 escolha de compra (tCO2e)": e2_mkt.values,
        "Emissões realizadas (tCO2e)": (e1 + e2_mkt).values,
        "Linha de base ajustada (tCO2e)": base,
        "Remoção por biocarvão (tCO2)": remocao.values,
    })
    out["Redução realizada (tCO2e)"] = out["Linha de base ajustada (tCO2e)"] - out["Emissões realizadas (tCO2e)"]
    if trajetoria_plano_t and inicio_plano:
        ini = pd.Period(inicio_plano, freq="M")
        esperado = []
        for per in out["Período"]:
            mes = (pd.Period(per, freq="M") - ini).n
            esperado.append(trajetoria_plano_t[min(max(mes, 0), len(trajetoria_plano_t) - 1)] / 12 if mes >= 0 else 0.0)
        out["Redução prevista no plano (tCO2e)"] = esperado
    return out.reset_index(drop=True)


def controle_qualidade(livro: list, parametros_esperados: list) -> pd.DataFrame:
    problemas = []
    ok, idx = verificar_cadeia(livro)
    if not ok:
        problemas.append({"Gravidade": "Crítico", "Período": livro[idx]["periodo"], "Parâmetro": livro[idx]["parametro"],
                          "Problema": f"Cadeia de hashes quebrada no registro {idx + 1}: dado alterado após o registro."})
    colunas = ["Gravidade", "Período", "Parâmetro", "Problema"]
    if not livro:
        return pd.DataFrame(problemas, columns=colunas)
    df = pd.DataFrame(livro)
    for (per, par), n in df.groupby(["periodo", "parametro"]).size().items():
        if n > 1:
            problemas.append({"Gravidade": "Atenção", "Período": per, "Parâmetro": par,
                              "Problema": f"{n} registros no mesmo mês: vale o último (correção). Documente o motivo."})
    for _, r in df[df["evidencia_sha256"] == ""].iterrows():
        if r["fonte"] != "Exemplo (demonstração)":
            problemas.append({"Gravidade": "Atenção", "Período": r["periodo"], "Parâmetro": r["parametro"],
                              "Problema": "Registro sem arquivo de evidência."})
    tab = tabela_periodos(livro)
    if len(tab) >= 1:
        todos = pd.period_range(min(tab.index), max(tab.index), freq="M").strftime("%Y-%m")
        for per in todos:
            for par in parametros_esperados:
                if per not in tab.index or par not in tab.columns or pd.isna(tab.loc[per, par]):
                    problemas.append({"Gravidade": "Atenção", "Período": per, "Parâmetro": par,
                                      "Problema": "Mês sem registro deste parâmetro."})
    for par in tab.columns:
        s = tab[par].dropna()
        if len(s) >= 4 and par != "Teor de carbono do biocarvão (%)":
            med = s.median()
            for per, v in s.items():
                if med > 0 and (v > 2 * med or v < 0.5 * med):
                    problemas.append({"Gravidade": "Verificar", "Período": per, "Parâmetro": par,
                                      "Problema": f"Valor {v:,.1f} fora do padrão (mediana {med:,.1f})."})
    return pd.DataFrame(problemas, columns=colunas)


def dados_exemplo(livro: list, inicio: str, meses: int, perfil, abatimento_mensal: list, producao_mensal_t: float) -> None:
    """Gera registros de demonstração coerentes com o plano (marcados como exemplo)."""
    rng = np.random.default_rng(42)
    total_base = sum(q * COMBUSTIVEIS[n]["pci"] * COMBUSTIVEIS[n]["fe"] for n, q in perfil.combustiveis.items() if q > 0)
    ini = pd.Period(inicio, freq="M")
    for k in range(meses):
        per = str(ini + k)
        frac_abat = (abatimento_mensal[min(k, len(abatimento_mensal) - 1)] / max(total_base + 1e-9, 1)) if abatimento_mensal else 0
        frac_abat = min(frac_abat, 0.9)
        ruido = rng.normal(1, 0.04)
        for n, q in perfil.combustiveis.items():
            if q > 0:
                novo_registro(livro, per, n, q / 12 * (1 - frac_abat) * ruido, "Exemplo (demonstração)")
        novo_registro(livro, per, "Eletricidade da rede (MWh)", perfil.eletricidade_mwh / 12 * ruido, "Exemplo (demonstração)")
        if k >= 6:
            novo_registro(livro, per, "Eletricidade renovável contratada (MWh)", perfil.eletricidade_mwh / 12 * 0.8,
                          "Exemplo (demonstração)")
        if perfil.diesel_frota_l > 0:
            novo_registro(livro, per, "Diesel B15 da frota (L)", perfil.diesel_frota_l / 12 * ruido, "Exemplo (demonstração)")
        if perfil.emissoes_processo_t > 0:
            novo_registro(livro, per, "Emissões de processo (tCO2e)", perfil.emissoes_processo_t / 12, "Exemplo (demonstração)")
        if producao_mensal_t > 0:
            novo_registro(livro, per, "Produção (t de produto)", producao_mensal_t * rng.normal(1, 0.03), "Exemplo (demonstração)")


# --------------------------------------------------------------------------- relatório para o verificador
def relatorio_verificador(empresa: str, resultado: pd.DataFrame, qc: pd.DataFrame, livro: list, fperm: float,
                          fator_rede: float) -> str:
    ok, _ = verificar_cadeia(livro)
    e = html.escape
    fmt = lambda v: f"{v:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")
    tot = resultado.sum(numeric_only=True) if not resultado.empty else {}
    linhas = "".join(
        "<tr>" + "".join(f"<td>{e(str(r['Período']))}</td>" if c == "Período" else f"<td class='n'>{fmt(r[c])}</td>"
                         for c in resultado.columns) + "</tr>" for _, r in resultado.iterrows())
    cab = "".join(f"<th>{e(c)}</th>" for c in resultado.columns)
    qc_html = ("<p>Nenhum problema encontrado.</p>" if qc.empty else
               "<table><tr>" + "".join(f"<th>{e(c)}</th>" for c in qc.columns) + "</tr>" +
               "".join("<tr>" + "".join(f"<td>{e(str(v))}</td>" for v in r) + "</tr>" for r in qc.values) + "</table>")
    evid = [r for r in livro if r["evidencia_sha256"]]
    ev_html = "".join(f"<tr><td>{e(r['periodo'])}</td><td>{e(r['parametro'])}</td><td>{e(r['evidencia_nome'])}</td>"
                      f"<td><code>{r['evidencia_sha256']}</code></td></tr>" for r in evid[:300])
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>dMRV — {e(empresa)}</title>
<style>body{{font-family:Inter,Arial,sans-serif;max-width:1100px;margin:32px auto;padding:0 24px;color:#1d2a24}}
h1{{font-size:24px}} h2{{font-size:18px;color:#046A38;border-bottom:2px solid #046A38;padding-bottom:4px;margin-top:28px}}
table{{border-collapse:collapse;width:100%;font-size:12px}} th,td{{border-bottom:1px solid #dfe7e2;padding:4px 6px;text-align:left}}
th{{background:#f1f6f3}} td.n{{text-align:right}} code{{font-size:10px;word-break:break-all}}
.ok{{color:#2e7d32;font-weight:600}} .ruim{{color:#c62828;font-weight:600}}</style></head><body>
<h1>Relatório de monitoramento (dMRV) — {e(empresa)}</h1>
<p>Gerado em {date.today().isoformat()} · {len(livro)} registros · cadeia de hashes:
<span class="{'ok' if ok else 'ruim'}">{'íntegra' if ok else 'QUEBRADA'}</span> · hash raiz: <code>{livro[-1]['hash'] if livro else '—'}</code></p>
<h2>1. Resultado consolidado</h2>
<p>Redução realizada no período: <b>{fmt(tot.get('Redução realizada (tCO2e)', 0))} tCO2e</b>.
Remoção por biocarvão: <b>{fmt(tot.get('Remoção por biocarvão (tCO2)', 0))} tCO2</b> (relatada separadamente das emissões).
Fator do SIN: {fator_rede:.4f} tCO2/MWh; fator de permanência do biocarvão: {fperm:.2f} (IPCC 2019).</p>
<h2>2. Resultado por período</h2><table><tr>{cab}</tr>{linhas}</table>
<h2>3. Controle de qualidade</h2>{qc_html}
<h2>4. Evidências (nome e SHA-256)</h2>
<p>O verificador confere o hash de cada arquivo original guardado pela empresa.</p>
<table><tr><th>Período</th><th>Parâmetro</th><th>Arquivo</th><th>SHA-256</th></tr>{ev_html}</table>
<p style="font-size:12px;color:#5b6b63;margin-top:24px">Metodologia: Escopo 1 por fatores do IPCC 2006 (CO2 fóssil); Escopo 2 pela
abordagem de localização (fator médio do SIN) e de escolha de compra (descontando energia renovável contratada);
linha de base ajustada pela intensidade de produção; remoções conforme GHG Protocol Land Sector and Removals Standard
(relato separado). Documento preliminar para a verificação independente.</p></body></html>"""
