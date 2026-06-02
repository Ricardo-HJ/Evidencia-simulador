"""
analisis.py
Estadistica sobre los resultados de las replicas:
  - Intervalos de confianza al 95% (t-Student, n replicas)
"""

import numpy as np
import pandas as pd
from scipy import stats

# Etiquetas legibles para cada metrica
METRICAS = {
    "espera_dron":     "Espera en cola dron (min)",
    "tiempo_sistema":  "Tiempo en sistema (min)",
    "long_cola":       "Long. cola dron",
    "util_drones":     "Utiliz. drones (%)",
    "util_estaciones": "Utiliz. estaciones (%)",
    "completados":     "Pedidos completados",
    "fallas":          "Fallas",
    "throughput":      "Throughput (ped/h)",
}


def ic_95(datos):
    """Devuelve (media, semiancho, (inf, sup)) del IC al 95% con t-Student."""
    datos = np.asarray(datos, dtype=float)
    n = len(datos)
    media = float(datos.mean())
    if n < 2:
        return media, 0.0, (media, media)
    h = float(stats.sem(datos) * stats.t.ppf(0.975, n - 1))
    return media, h, (media - h, media + h)


def resumen_escenario(filas):
    """filas: lista de dicts (1 por replica) -> dict metrica -> (media, semiancho)."""
    df = pd.DataFrame(filas)
    return {m: ic_95(df[m].values)[:2] for m in METRICAS}


def tabla_comparativa(resultados):
    """resultados: dict nombre -> lista de filas. Devuelve DataFrame 'media +/- IC'."""
    cols = {}
    for nombre, filas in resultados.items():
        res = resumen_escenario(filas)
        cols[nombre] = {METRICAS[m]: f"{med:.2f} +/- {h:.2f}"
                        for m, (med, h) in res.items()}
    return pd.DataFrame(cols)