"""
Inventario de emisiones atmosfericas por fuentes de area
=========================================================
Estimacion de emisiones de Compuestos Organicos Volatiles (COV / VOC)
provenientes del almacenamiento y distribucion de combustibles liquidos
(gasolina) en estaciones de servicio del Valle de Aburra, tratadas como
fuentes de area/dispersas.

Metodologia: factores de emision de la US EPA AP-42, Cap. 5.2
"Transportation and Marketing of Petroleum Liquids".

Autora: Silvia Camila Melo Reina
Stack: Python, Pandas, NumPy, Matplotlib.

NOTA: el consumo por estacion es sintetico pero calibrado con ordenes de
magnitud realistas; los factores de emision son valores publicados AP-42.
El objetivo es demostrar la metodologia de construccion, validacion y
estimacion de un inventario de emisiones por fuentes de area.
"""

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

rng = np.random.default_rng(42)
FIGS = Path("figs")
FIGS.mkdir(exist_ok=True)

# ----------------------------------------------------------------------
# 1. Factores de emision AP-42 Cap. 5.2 (gasolina)  [lb VOC / 1000 gal]
# ----------------------------------------------------------------------
# Conversion: 1 lb = 0.453592 kg ; 1 gal US = 3.78541 L
LB_TO_KG = 0.453592
GAL_TO_L = 3.78541

EF_AP42 = {
    # Llenado de tanque subterraneo, carga sumergida (sin control)
    "llenado_tanque": 7.3,
    # Respiracion/vaciado del tanque subterraneo
    "respiracion_tanque": 1.0,
    # Repostaje de vehiculos: desplazamiento de vapor (sin control)
    "repostaje_desplazamiento": 11.0,
    # Derrames en el repostaje
    "derrames": 0.7,
}
EF_TOTAL_UNCONTROLLED = sum(EF_AP42.values())  # lb/1000 gal

# Eficiencias de control tipicas (recuperacion de vapores)
CONTROL_STAGE_I = {"llenado_tanque": 0.95, "respiracion_tanque": 0.95}   # Fase I
CONTROL_STAGE_II = {"repostaje_desplazamiento": 0.92}                     # Fase II

# ----------------------------------------------------------------------
# 2. Inventario de actividad: estaciones de servicio (fuentes de area)
# ----------------------------------------------------------------------
N_STATIONS = 128
municipios = {
    "Medellin": 0.46, "Bello": 0.11, "Itagui": 0.10, "Envigado": 0.09,
    "Sabaneta": 0.06, "La Estrella": 0.05, "Caldas": 0.04,
    "Copacabana": 0.04, "Girardota": 0.03, "Barbosa": 0.02,
}
munis = rng.choice(list(municipios), size=N_STATIONS, p=list(municipios.values()))

# Ventas mensuales de gasolina por estacion [galones/mes]
# distribucion log-normal: mayoria medianas, algunas de alto volumen
ventas_gasolina = rng.lognormal(mean=np.log(55000), sigma=0.55, size=N_STATIONS)
# Coordenadas aproximadas dentro del Valle de Aburra
lat = 6.25 + rng.normal(0, 0.11, N_STATIONS)
lon = -75.58 + rng.normal(0, 0.06, N_STATIONS)

stations = pd.DataFrame({
    "id_estacion": [f"EDS-{i:03d}" for i in range(1, N_STATIONS + 1)],
    "municipio": munis,
    "lat": lat.round(4),
    "lon": lon.round(4),
    "ventas_gasolina_gal_mes": ventas_gasolina.round(0),
})

# ----------------------------------------------------------------------
# 3. Validacion / control de calidad de los datos de actividad
# ----------------------------------------------------------------------
qc = {}
qc["registros"] = len(stations)
qc["duplicados_id"] = int(stations["id_estacion"].duplicated().sum())
qc["ventas_no_positivas"] = int((stations["ventas_gasolina_gal_mes"] <= 0).sum())
# outliers por rango intercuartil (IQR)
q1, q3 = stations["ventas_gasolina_gal_mes"].quantile([0.25, 0.75])
iqr = q3 - q1
lo, hi = q1 - 3 * iqr, q3 + 3 * iqr
stations["outlier_ventas"] = ~stations["ventas_gasolina_gal_mes"].between(lo, hi)
qc["outliers_ventas"] = int(stations["outlier_ventas"].sum())

# ----------------------------------------------------------------------
# 4. Estimacion de emisiones (escenario sin control y con control)
# ----------------------------------------------------------------------
def emisiones_kg_anio(gal_mes, ef_dict, controles=None):
    """kg VOC/anio por proceso a partir de galones/mes y factores lb/1000 gal."""
    gal_anio = gal_mes * 12.0
    out = {}
    for proc, ef in ef_dict.items():
        red = 0.0
        if controles and proc in controles:
            red = controles[proc]
        lb = (gal_anio / 1000.0) * ef * (1 - red)
        out[proc] = lb * LB_TO_KG
    return out

controles_full = {**CONTROL_STAGE_I, **CONTROL_STAGE_II}

emi_sc = stations["ventas_gasolina_gal_mes"].apply(
    lambda g: pd.Series(emisiones_kg_anio(g, EF_AP42)))
emi_cc = stations["ventas_gasolina_gal_mes"].apply(
    lambda g: pd.Series(emisiones_kg_anio(g, EF_AP42, controles_full)))

stations["VOC_kg_anio_sin_control"] = emi_sc.sum(axis=1).round(1)
stations["VOC_kg_anio_con_control"] = emi_cc.sum(axis=1).round(1)

total_sc = stations["VOC_kg_anio_sin_control"].sum() / 1000.0  # toneladas/anio
total_cc = stations["VOC_kg_anio_con_control"].sum() / 1000.0
reduccion = 100 * (1 - total_cc / total_sc)

# ----------------------------------------------------------------------
# 5. Analisis de incertidumbre (Monte Carlo sobre factores de emision)
# ----------------------------------------------------------------------
N_MC = 5000
gal_anio_total = stations["ventas_gasolina_gal_mes"].sum() * 12.0
mc_totales = np.zeros(N_MC)
for k in range(N_MC):
    ef_sample = sum(
        rng.normal(ef, 0.20 * ef)          # 20% de incertidumbre por factor
        for ef in EF_AP42.values()
    )
    mc_totales[k] = (gal_anio_total / 1000.0) * ef_sample * LB_TO_KG / 1000.0
p05, p50, p95 = np.percentile(mc_totales, [5, 50, 95])

# ----------------------------------------------------------------------
# 6. Agregacion por municipio y perfil temporal
# ----------------------------------------------------------------------
por_muni = (stations.groupby("municipio")["VOC_kg_anio_sin_control"]
            .sum().div(1000).sort_values(ascending=False))

# Perfil mensual (mayor volatilidad -> mas emisiones evaporativas en meses calidos)
meses = ["Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Sep","Oct","Nov","Dic"]
temp_factor = np.array([0.95,0.97,1.02,1.05,1.06,1.04,1.05,1.06,1.03,1.00,0.98,0.96])
perfil_mensual = total_sc * temp_factor / temp_factor.sum()

# ----------------------------------------------------------------------
# 7. Exportar dataset y figuras
# ----------------------------------------------------------------------
stations.to_csv("emisiones_estaciones.csv", index=False, encoding="utf-8")

plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": 0.3})
ACC = "#1e508c"

# Fig 1: contribucion por proceso (sin control)
proc_labels = {
    "llenado_tanque": "Llenado de\ntanque",
    "respiracion_tanque": "Respiracion\ntanque",
    "repostaje_desplazamiento": "Repostaje\n(desplazamiento)",
    "derrames": "Derrames",
}
proc_tot = (emi_sc.sum() / 1000.0)
fig, ax = plt.subplots(figsize=(6.4, 3.8))
ax.bar([proc_labels[p] for p in proc_tot.index], proc_tot.values, color=ACC)
ax.set_ylabel("Emisiones VOC [t/anio]")
ax.set_title("Contribucion por proceso (AP-42, sin control)")
fig.tight_layout(); fig.savefig(FIGS / "01_por_proceso.png", dpi=130); plt.close(fig)

# Fig 2: emisiones por municipio
fig, ax = plt.subplots(figsize=(6.4, 3.8))
por_muni.plot(kind="barh", color=ACC, ax=ax)
ax.invert_yaxis(); ax.set_xlabel("Emisiones VOC [t/anio]")
ax.set_title("Emisiones por municipio (Valle de Aburra)")
fig.tight_layout(); fig.savefig(FIGS / "02_por_municipio.png", dpi=130); plt.close(fig)

# Fig 3: mapa espacial (burbujas)
fig, ax = plt.subplots(figsize=(5.6, 5.2))
sc = ax.scatter(stations["lon"], stations["lat"],
                s=stations["VOC_kg_anio_sin_control"]/25,
                c=stations["VOC_kg_anio_sin_control"], cmap="YlOrRd",
                edgecolor="k", linewidth=0.3, alpha=0.85)
ax.set_xlabel("Longitud"); ax.set_ylabel("Latitud")
ax.set_title("Distribucion espacial de emisiones VOC")
plt.colorbar(sc, label="kg VOC/anio"); fig.tight_layout()
fig.savefig(FIGS / "03_mapa.png", dpi=130); plt.close(fig)

# Fig 4: incertidumbre Monte Carlo
fig, ax = plt.subplots(figsize=(6.4, 3.8))
ax.hist(mc_totales, bins=45, color=ACC, alpha=0.85)
for v, c, l in [(p05,"#c0392b","P5"),(p50,"k","Mediana"),(p95,"#c0392b","P95")]:
    ax.axvline(v, color=c, ls="--", lw=1.2)
    ax.text(v, ax.get_ylim()[1]*0.9, f"{l}\n{v:,.0f} t", ha="center", fontsize=8)
ax.set_xlabel("Emisiones totales VOC [t/anio]"); ax.set_ylabel("Frecuencia")
ax.set_title("Incertidumbre del inventario (Monte Carlo, n=5000)")
fig.tight_layout(); fig.savefig(FIGS / "04_incertidumbre.png", dpi=130); plt.close(fig)

# Fig 5: control vs sin control
fig, ax = plt.subplots(figsize=(6.4, 3.8))
ax.bar(["Sin control", "Con recuperacion\nde vapores (I+II)"],
       [total_sc, total_cc], color=[ACC, "#2e8b57"])
for i, v in enumerate([total_sc, total_cc]):
    ax.text(i, v, f"{v:,.0f} t", ha="center", va="bottom")
ax.set_ylabel("Emisiones VOC [t/anio]")
ax.set_title(f"Escenario de control (-{reduccion:.0f}%)")
fig.tight_layout(); fig.savefig(FIGS / "05_control.png", dpi=130); plt.close(fig)

# ----------------------------------------------------------------------
# 8. Reporte en consola
# ----------------------------------------------------------------------
print("=== CONTROL DE CALIDAD DE DATOS DE ACTIVIDAD ===")
for k, v in qc.items():
    print(f"  {k:22s}: {v}")
print("\n=== RESULTADOS DEL INVENTARIO ===")
print(f"  Estaciones (fuentes de area) : {N_STATIONS}")
print(f"  Gasolina despachada          : {gal_anio_total/1e6:,.1f} millones gal/anio")
print(f"  Factor de emision total AP-42: {EF_TOTAL_UNCONTROLLED:.1f} lb/1000 gal")
print(f"  VOC total (sin control)      : {total_sc:,.0f} t/anio")
print(f"  VOC total (con control)      : {total_cc:,.0f} t/anio  (-{reduccion:.0f}%)")
print(f"  Intervalo 90% (Monte Carlo)  : [{p05:,.0f} ; {p95:,.0f}] t/anio")
print("\n  Top 3 municipios [t/anio]:")
for m, v in por_muni.head(3).items():
    print(f"    {m:12s}: {v:,.0f}")
print("\nArchivos generados: emisiones_estaciones.csv, figs/*.png")
