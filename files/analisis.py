"""
analisis.py
Estadistica sobre los resultados de las replicas:
  - Intervalos de confianza al 95% (t-Student, n replicas)
  - ANOVA de una via sobre el throughput de los 3 escenarios
  - t-tests pareados post-hoc (numeros aleatorios comunes)
  - Analisis de sensibilidad (barrido de un parametro)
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


def anova_throughput(resultados):
    """ANOVA de una via: ?hay diferencia de throughput entre escenarios?"""
    grupos = [[f["throughput"] for f in filas] for filas in resultados.values()]
    F, p = stats.f_oneway(*grupos)
    return float(F), float(p)


def t_tests_pareados(resultados, metrica="throughput"):
    """Compara cada par de escenarios. Como se usan numeros aleatorios comunes
    (misma semilla por replica), se usa t-test pareado (mas potente)."""
    nombres = list(resultados.keys())
    pares = []
    for i in range(len(nombres)):
        for j in range(i + 1, len(nombres)):
            a = [f[metrica] for f in resultados[nombres[i]]]
            b = [f[metrica] for f in resultados[nombres[j]]]
            t, p = stats.ttest_rel(a, b)
            pares.append((nombres[i], nombres[j], float(t), float(p)))
    return pares


def cuello_de_botella(filas_base):
    """Recurso con mayor utilizacion en el escenario base = cuello probable."""
    df = pd.DataFrame(filas_base)
    ud = df["util_drones"].mean()
    ue = df["util_estaciones"].mean()
    cuello = "drones" if ud >= ue else "estaciones"
    return cuello, ud, ue


def sensibilidad(correr_escenario, construir_params, escenario_overrides,
                 valores_llegada, n_replicas=15, semilla_base=0):
    """Barre 'media_entre_llegadas' y devuelve DataFrame throughput vs carga."""
    filas = []
    for media_lleg in valores_llegada:
        ov = dict(escenario_overrides)
        ov["media_entre_llegadas"] = media_lleg
        params = construir_params(ov)
        res = correr_escenario(params, n_replicas=n_replicas, semilla_base=semilla_base)
        tp = np.mean([f["throughput"] for f in res])
        filas.append({"media_entre_llegadas": media_lleg,
                      "lambda_por_min": 1.0 / media_lleg,
                      "throughput": tp})
    return pd.DataFrame(filas)
