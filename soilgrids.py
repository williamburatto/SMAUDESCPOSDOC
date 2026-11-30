"""Leitura dos mapas agregados do SoilGrids 2.0 (5 km, Goode Homolosine) sem GDAL.

Fonte: Poggio, L. et al. (2021). SoilGrids 2.0: producing soil information for the globe with
quantified spatial uncertainty. SOIL 7, 217–240. https://doi.org/10.5194/soil-7-217-2021 (CC BY 4.0).
Arquivos: https://files.isric.org/soilgrids/latest/data_aggregated/5000m/

Projeção: Interrupted Goode Homolosine (opção 1, como o PROJ "igh"). No Brasil (|lat| < 40,7°) vale a
parte sinusoidal, com meridiano central -100° no hemisfério norte (lon < -40°) e -60° no hemisfério sul
(-100° < lon < -20°), esfera de raio 6.378.137 m.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np

PASTA = Path(__file__).parent / "dados_soilgrids"
R = 6378137.0
X0, Y0, PIX = -19949750.0, 8361000.0, 5000.0     # canto superior esquerdo e tamanho do pixel (m)
NODATA = -32768
CAMADAS = (("0-5cm", 5.0), ("5-15cm", 10.0), ("15-30cm", 5.0))   # pesos para a média 0–20 cm
FATOR = {"phh2o": 10.0, "clay": 10.0, "soc": 10.0}               # pH×10 → pH; g/kg → %; dg/kg → g/kg


def _meridiano_central(lat, lon):
    lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    norte = lat >= 0
    lon0 = np.where(norte,
                    np.where(lon < -40, -100.0, 30.0),
                    np.select([lon < -100, lon < -20, lon < 80], [-160.0, -60.0, 20.0], 140.0))
    return lon0


def projetar(lat, lon):
    """(lat, lon) em graus → (x, y) em metros na Goode Homolosine (faixa sinusoidal)."""
    lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    lon0 = _meridiano_central(lat, lon)
    fi, la, la0 = np.radians(lat), np.radians(lon), np.radians(lon0)
    x = R * ((la - la0) * np.cos(fi) + la0)
    y = R * fi
    return x, y


@lru_cache(maxsize=None)
def _ler(var: str, camada: str) -> np.ndarray:
    import tifffile
    arq = PASTA / f"{var}_{camada}_mean_5000.tif"
    a = tifffile.imread(arq).astype(float)
    a[a == NODATA] = np.nan
    return a


def disponivel() -> bool:
    return all((PASTA / f"{v}_{c}_mean_5000.tif").exists() for v in FATOR for c, _ in CAMADAS)


def valor_0_20(var: str, lat, lon, janela: int = 0) -> np.ndarray:
    """Média ponderada 0–20 cm no pixel do ponto (janela=0) ou lista dos pixels de uma janela
    (2*janela+1)² em torno dele. Devolve array (n_pontos, n_pixels)."""
    x, y = projetar(lat, lon)
    col = np.floor((x - X0) / PIX).astype(int)
    lin = np.floor((Y0 - y) / PIX).astype(int)
    desl = np.arange(-janela, janela + 1)
    dl, dc = np.meshgrid(desl, desl, indexing="ij")
    L = lin[:, None] + dl.ravel()[None, :]
    C = col[:, None] + dc.ravel()[None, :]
    soma, peso = 0.0, 0.0
    for camada, w in CAMADAS:
        a = _ler(var, camada)
        L2, C2 = np.clip(L, 0, a.shape[0] - 1), np.clip(C, 0, a.shape[1] - 1)
        soma = soma + w * a[L2, C2]
        peso += w
    return soma / peso / FATOR[var]


# ----------------------------------------------------------------------------- complemento dos perfis
COLUNAS_COMPLEMENTO = ["id_perfil", "uf", "municipio", "municipio_chave", "lat", "lon", "classe_n1",
                       "ph", "v_pct", "argila_pct", "c_org_gkg", "ds_gcm3", "estoque_c_0_20_tha", "fonte"]
DS_PADRAO = 1.33   # densidade mediana dos perfis do BDsolos (g/cm³), usada no estoque de C estimado


def calibracao(perfis):
    """Compara o SoilGrids com os perfis medidos do BDsolos (pontos com coordenadas) e devolve
    as correções e a relação V% ~ pH. Tudo calibrado nos próprios dados da Embrapa."""
    import pandas as pd
    q = perfis.dropna(subset=["lat", "lon"])
    out = {"n_pontos": int(len(q))}
    for var, col in (("phh2o", "ph"), ("clay", "argila_pct"), ("soc", "c_org_gkg")):
        v = valor_0_20(var, q["lat"].to_numpy(), q["lon"].to_numpy())[:, 0]
        m = q[col].to_numpy(dtype=float)
        ok = np.isfinite(v) & np.isfinite(m)
        out[var] = {"r": float(np.corrcoef(v[ok], m[ok])[0, 1]), "media_sg": float(v[ok].mean()),
                    "media_bdsolos": float(m[ok].mean()), "n": int(ok.sum()),
                    "dp_residuo": float(np.std(m[ok] - v[ok] * (m[ok].mean() / v[ok].mean() if var == "soc" else 1)
                                               - (0 if var == "soc" else m[ok].mean() - v[ok].mean())))}
    out["phh2o"]["ajuste"] = out["phh2o"]["media_bdsolos"] - out["phh2o"]["media_sg"]      # soma
    out["clay"]["ajuste"] = out["clay"]["media_bdsolos"] - out["clay"]["media_sg"]          # soma
    out["soc"]["ajuste"] = out["soc"]["media_bdsolos"] / out["soc"]["media_sg"]             # multiplica
    d = perfis.dropna(subset=["ph", "v_pct"])
    d = d[(d["v_pct"] > 0) & (d["v_pct"] <= 100)]
    X = np.c_[np.ones(len(d)), d["ph"].to_numpy(float)]
    b = np.linalg.lstsq(X, d["v_pct"].to_numpy(float), rcond=None)[0]
    pred = X @ b
    yv = d["v_pct"].to_numpy(float)
    out["v_ph"] = {"a": float(b[0]), "b": float(b[1]), "n": int(len(d)),
                   "r2": float(1 - ((yv - pred) ** 2).sum() / ((yv - yv.mean()) ** 2).sum()),
                   "rmse": float(np.sqrt(((yv - pred) ** 2).mean()))}
    return out


def gerar_complemento(perfis, min_medidos: int = 3, janela: int = 1, sorteios: int = 3, semente: int = 2026,
                      cal: dict | None = None):
    """Perfis estimados (SoilGrids, corrigido pelo BDsolos) para municípios com menos de
    `min_medidos` perfis medidos e com coordenadas. Cada pixel 5 km da janela (2*janela+1)² em
    torno do centro dos perfis do município gera `sorteios` perfis estimados, somando ao valor do mapa
    um erro sorteado com o desvio-padrão observado entre o SoilGrids e os perfis medidos (e o resíduo da
    relação V% ~ pH). Sem isso, o mapa suavizado subestima a variabilidade do solo e superestima a
    viabilidade (ver validacao_soilgrids no README)."""
    import pandas as pd
    cal = cal or calibracao(perfis)
    g = (perfis.groupby(["uf", "municipio", "municipio_chave"])
         .agg(n=("id_perfil", "size"), lat=("lat", "mean"), lon=("lon", "mean")).reset_index())
    alvo = g[(g["n"] < min_medidos) & g["lat"].notna()].reset_index(drop=True)
    lat, lon = alvo["lat"].to_numpy(), alvo["lon"].to_numpy()
    ph = valor_0_20("phh2o", lat, lon, janela) + cal["phh2o"]["ajuste"]
    arg = valor_0_20("clay", lat, lon, janela) + cal["clay"]["ajuste"]
    c = valor_0_20("soc", lat, lon, janela) * cal["soc"]["ajuste"]
    rng = np.random.default_rng(semente)
    rep = lambda a: np.repeat(a, sorteios, axis=1)
    ph, arg, c = rep(ph), rep(arg), rep(c)
    ph = np.clip(ph + rng.normal(0, cal["phh2o"]["dp_residuo"], ph.shape), 3.5, 8.5)
    arg = np.clip(arg + rng.normal(0, cal["clay"]["dp_residuo"], arg.shape), 2, 90)
    c = np.clip(c + rng.normal(0, cal["soc"]["dp_residuo"], c.shape), 1, 150)
    v = np.clip(cal["v_ph"]["a"] + cal["v_ph"]["b"] * ph + rng.normal(0, cal["v_ph"]["rmse"], ph.shape), 5, 95)
    linhas = []
    for i, m in alvo.iterrows():
        for k in range(ph.shape[1]):
            if not (np.isfinite(ph[i, k]) and np.isfinite(arg[i, k]) and np.isfinite(c[i, k])):
                continue
            linhas.append({"id_perfil": f"SG-{m.uf}-{m.municipio_chave}-{k}", "uf": m.uf, "municipio": m.municipio,
                           "municipio_chave": m.municipio_chave, "lat": float(m.lat), "lon": float(m.lon),
                           "classe_n1": "", "ph": round(float(ph[i, k]), 2), "v_pct": round(float(v[i, k]), 1),
                           "argila_pct": round(float(arg[i, k]), 1), "c_org_gkg": round(float(c[i, k]), 2),
                           "ds_gcm3": DS_PADRAO, "estoque_c_0_20_tha": round(float(c[i, k]) * DS_PADRAO * 2, 1),
                           "fonte": "SoilGrids"})
    return pd.DataFrame(linhas, columns=COLUNAS_COMPLEMENTO), cal


if __name__ == "__main__":
    # Regenera perfis_soilgrids_complemento.csv (precisa dos 9 .tif em dados_soilgrids/ e do tifffile).
    import json
    import pandas as pd
    aqui = Path(__file__).parent
    perfis = pd.read_csv(aqui / "perfis_bdsolos_0_20.csv", dtype={"id_perfil": str})
    comp, cal = gerar_complemento(perfis)
    comp.to_csv(aqui / "perfis_soilgrids_complemento.csv", index=False)
    (aqui / "perfis_soilgrids_calibracao.json").write_text(json.dumps(cal, indent=2), encoding="utf-8")
    print(f"{comp['municipio_chave'].nunique()} municípios, {len(comp)} perfis estimados")
    print(json.dumps(cal, indent=2))
