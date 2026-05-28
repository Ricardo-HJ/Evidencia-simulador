"""
visualizacion.py
Graficas Plotly para la simulacion del centro de entregas.

Las funciones de "detalle" (histograma, cola, Gantt, heatmap) reciben un objeto
con los atributos: .esperas_dron, .muestras_cola, .eventos, .params
(la clase CentroEntregas lo cumple, y app.py pasa una version ligera y picklable).
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

COLOR_DRON = "#2563eb"
COLOR_EST  = "#f59e0b"


# ---------------- agregadas (varias replicas) ----------------
def fig_utilizacion(resultados):
    """Barras agrupadas: utilizacion media de drones vs estaciones por escenario."""
    nombres = list(resultados.keys())
    ud = [np.mean([f["util_drones"] for f in resultados[n]]) for n in nombres]
    ue = [np.mean([f["util_estaciones"] for f in resultados[n]]) for n in nombres]
    fig = go.Figure()
    fig.add_bar(name="Drones", x=nombres, y=ud, marker_color=COLOR_DRON,
                text=[f"{v:.0f}%" for v in ud], textposition="outside")
    fig.add_bar(name="Estaciones", x=nombres, y=ue, marker_color=COLOR_EST,
                text=[f"{v:.0f}%" for v in ue], textposition="outside")
    fig.update_layout(barmode="group", yaxis_title="Utilizacion (%)",
                      yaxis_range=[0, 105],
                      title="Utilizacion por recurso y escenario")
    return fig


def fig_throughput(resultados):
    """Barras de throughput con barra de error (IC aproximado por desviacion)."""
    nombres = list(resultados.keys())
    medias = [np.mean([f["throughput"] for f in resultados[n]]) for n in nombres]
    errs   = [np.std([f["throughput"] for f in resultados[n]], ddof=1) for n in nombres]
    fig = go.Figure(go.Bar(x=nombres, y=medias, marker_color=COLOR_DRON,
                           error_y=dict(type="data", array=errs)))
    fig.update_layout(title="Throughput por escenario", yaxis_title="Pedidos / hora")
    return fig


# ---------------- detalle (una replica) ----------------
def fig_histograma_espera(centro, nbins=30):
    fig = px.histogram(x=centro.esperas_dron, nbins=nbins,
                       color_discrete_sequence=[COLOR_DRON])
    fig.update_layout(title="Distribucion del tiempo de espera (cola del dron)",
                      xaxis_title="Espera (min)", yaxis_title="Pedidos")
    return fig


def fig_evolucion_cola(centro):
    dt = centro.params["dt_monitor"]
    y = centro.muestras_cola
    x = np.arange(len(y)) * dt
    fig = go.Figure(go.Scatter(x=x, y=y, mode="lines", line_color=COLOR_DRON,
                               fill="tozeroy"))
    fig.update_layout(title="Evolucion de la cola del dron en el tiempo",
                      xaxis_title="Tiempo (min)", yaxis_title="Pedidos esperando dron")
    return fig


def _carriles(intervalos, k):
    """Asigna cada intervalo (ini,fin) a uno de k 'carriles' libres (greedy).
    Reconstruye una ocupacion valida por servidor para el Gantt."""
    orden = sorted(range(len(intervalos)), key=lambda i: intervalos[i][0])
    carril = [0] * len(intervalos)
    libre = [0.0] * k          # instante en que se libera cada carril
    for idx in orden:
        ini, fin = intervalos[idx]
        c = min(range(k), key=lambda j: libre[j])
        if libre[c] > ini + 1e-9:           # ninguno libre -> el que se libera antes
            c = int(np.argmin(libre))
        carril[idx] = c
        libre[c] = fin
    return carril


def fig_gantt(centro, ventana=(0, 120)):
    """Ocupacion de cada dron y estacion en una ventana de tiempo (min)."""
    t0, t1 = ventana
    def filtra(tipo):
        return [(e[3], e[4]) for e in centro.eventos
                if e[0] == tipo and e[4] > t0 and e[3] < t1]
    ev_e, ev_d = filtra("estacion"), filtra("dron")
    ke, kd = centro.params["n_estaciones"], centro.params["n_drones"]
    ce, cd = _carriles(ev_e, ke), _carriles(ev_d, kd)

    fig = go.Figure()
    for (ini, fin), c in zip(ev_e, ce):
        fig.add_bar(y=[f"Estacion {c+1}"], x=[fin - ini], base=ini, orientation="h",
                    marker_color=COLOR_EST, showlegend=False, hoverinfo="x")
    for (ini, fin), c in zip(ev_d, cd):
        fig.add_bar(y=[f"Dron {c+1}"], x=[fin - ini], base=ini, orientation="h",
                    marker_color=COLOR_DRON, showlegend=False, hoverinfo="x")
    fig.update_layout(title=f"Ocupacion de recursos (min {t0}-{t1})",
                      xaxis_title="Tiempo (min)", barmode="overlay",
                      xaxis_range=[t0, t1])
    return fig


def fig_heatmap_hora(centro):
    """Mapa de calor: utilizacion (%) de drones y estaciones por hora simulada."""
    T = centro.params["tiempo_sim"]
    H = max(1, int(np.ceil(T / 60)))
    kd, ke = centro.params["n_drones"], centro.params["n_estaciones"]

    def busy_por_hora(tipo):
        arr = np.zeros(H)
        for e in centro.eventos:
            if e[0] != tipo:
                continue
            ini, fin = e[3], e[4]
            for h in range(H):
                a, b = max(ini, h * 60), min(fin, (h + 1) * 60)
                if b > a:
                    arr[h] += b - a
        return arr

    util_d = busy_por_hora("dron") / (kd * 60) * 100
    util_e = busy_por_hora("estacion") / (ke * 60) * 100
    fig = go.Figure(go.Heatmap(z=[util_d, util_e],
                               x=[f"H{h+1}" for h in range(H)],
                               y=["Drones", "Estaciones"],
                               colorscale="YlOrRd", zmin=0, zmax=100,
                               colorbar_title="% util"))
    fig.update_layout(title="Utilizacion por hora simulada")
    return fig


def fig_sensibilidad(df):
    """Linea throughput vs tasa de llegada (df de analisis.sensibilidad)."""
    fig = go.Figure(go.Scatter(x=df["lambda_por_min"], y=df["throughput"],
                               mode="lines+markers", line_color=COLOR_DRON))
    fig.update_layout(title="Sensibilidad: throughput vs tasa de llegada",
                      xaxis_title="Llegadas por minuto (lambda)",
                      yaxis_title="Throughput (ped/h)")
    return fig
