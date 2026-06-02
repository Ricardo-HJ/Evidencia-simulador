"""
app.py
Interfaz Streamlit para la simulacion del centro de entregas con drones.

Ejecutar:  streamlit run app.py
"""

import types
import numpy as np
import pandas as pd
import streamlit as st

from simulacion import (construir_params, ESCENARIOS,
                        correr_escenario, correr_simulacion)
from analisis import (resumen_escenario, tabla_comparativa, anova_throughput,
                      t_tests_pareados, cuello_de_botella, sensibilidad, METRICAS)
import visualizacion as viz

st.set_page_config(page_title="Centro de entregas con drones", layout="wide")
st.title("Simulacion: centro de entregas con drones")
st.caption("Sistema de colas M/M/k  ·  2 estaciones de preparacion + N drones (FIFO)")


# ----------------------------- Sidebar ------------------------------
st.sidebar.header("Parametros del modelo")
media_lleg = st.sidebar.slider("Tiempo medio ENTRE LLEGADAS (min)", 0.5, 6.0, 2.0, 0.1,
                               help="lambda = 1 / este valor. Mas chico = mas carga.")
media_prep = st.sidebar.slider("Tiempo medio de PREPARACION (min)", 1.0, 8.0, 3.0, 0.5)
entrega_rango = st.sidebar.slider(
    "Tiempo de ENTREGA ida+vuelta (min, uniforme)",
    1.0, 12.0, (3.0, 7.0), 0.5,
    help="Distribución uniforme entre el mínimo y el máximo seleccionado."
)
entrega_min, entrega_max = entrega_rango
prob_falla = st.sidebar.slider("Probabilidad de FALLA del dron", 0.0, 0.30, 0.05, 0.01)
n_est = st.sidebar.slider("Numero de ESTACIONES", 1, 8, 2)
n_dro = st.sidebar.slider("Numero de DRONES", 1, 10, 3)
t_sim = st.sidebar.slider("Tiempo simulado (min)", 120, 1440, 480, 60,
                          help="480 min = 8 horas (1 jornada).")
n_rep = st.sidebar.slider("Replicas por escenario", 5, 50, 30, 5)

modo = st.sidebar.radio("Modo", ["Un escenario", "Comparar los 3 escenarios"])
ejecutar = st.sidebar.button("Ejecutar simulacion", type="primary")

params_usuario = {
    "media_entre_llegadas": media_lleg, "media_preparacion": media_prep,
    "entrega_min": entrega_min, "entrega_max": entrega_max,
    "prob_falla": prob_falla,
    "n_estaciones": n_est, "n_drones": n_dro,
    "tiempo_sim": float(t_sim), "dt_monitor": 0.5,
}

# Carga teorica (referencia rapida)
rho_e = (1 / media_lleg * media_prep) / n_est
media_ent = (entrega_min + entrega_max) / 2
rho_d = (1 / media_lleg * media_ent) / n_dro
c1, c2 = st.sidebar.columns(2)
c1.metric("rho estaciones", f"{rho_e:.2f}")
c2.metric("rho drones", f"{rho_d:.2f}")
if max(rho_e, rho_d) >= 1:
    st.sidebar.warning("rho >= 1: sistema inestable (la cola crece sin limite).")


# --------------------- funciones cacheadas --------------------------
@st.cache_data(show_spinner=False)
def cache_escenario(params, n_rep):
    return correr_escenario(params, n_replicas=n_rep, semilla_base=0)


@st.cache_data(show_spinner=False)
def cache_detalle(params):
    """Corre 1 replica y devuelve un objeto ligero y picklable para las graficas."""
    _, c = correr_simulacion(params, semilla=0, devolver_objeto=True)
    return types.SimpleNamespace(esperas_dron=c.esperas_dron,
                                 muestras_cola=c.muestras_cola,
                                 eventos=c.eventos, params=params)


# ------------------------------ Logica ------------------------------
if not ejecutar:
    st.info("Ajusta los parametros en la barra lateral y pulsa **Ejecutar simulacion**.")
    st.stop()

if modo == "Comparar los 3 escenarios":
    # B y C heredan los parametros del usuario, solo cambian recursos
    resultados = {}
    for nombre, ov in ESCENARIOS.items():
        p = construir_params(params_usuario)
        p.update(ov)
        resultados[nombre] = cache_escenario(p, n_rep)
    detalle = cache_detalle({**construir_params(params_usuario),
                             **ESCENARIOS["A - Base"]})
else:
    resultados = {f"{n_est} est / {n_dro} dro": cache_escenario(construir_params(params_usuario), n_rep)}
    detalle = cache_detalle(construir_params(params_usuario))

tab_res, tab_graf, tab_anim, tab_est = st.tabs(
    ["Resultados", "Graficas", "Animacion", "Analisis estadistico"])

# ---- Tab Resultados ----
with tab_res:
    if len(resultados) > 1:
        st.subheader("Tabla comparativa (media +/- IC 95%)")
        st.dataframe(tabla_comparativa(resultados), width='stretch')
    else:
        nombre = list(resultados)[0]
        st.subheader(f"Metricas — {nombre}")
        res = resumen_escenario(resultados[nombre])
        df = pd.DataFrame([{"Metrica": METRICAS[m], "Media": f"{med:.2f}",
                            "IC 95% (+/-)": f"{h:.2f}"} for m, (med, h) in res.items()])
        st.dataframe(df, width='stretch', hide_index=True)

# ---- Tab Graficas ----
with tab_graf:
    if len(resultados) > 1:
        st.plotly_chart(viz.fig_utilizacion(resultados), width='stretch')
        st.plotly_chart(viz.fig_throughput(resultados), width='stretch')
    st.plotly_chart(viz.fig_histograma_espera(detalle), width='stretch')
    st.plotly_chart(viz.fig_evolucion_cola(detalle), width='stretch')
    vmax = int(detalle.params["tiempo_sim"])
    v = st.slider("Ventana del Gantt (min)", 0, vmax, (0, min(120, vmax)), 10)
    st.plotly_chart(viz.fig_gantt(detalle, ventana=v), width='stretch')
    st.plotly_chart(viz.fig_heatmap_hora(detalle), width='stretch')

# ---- Tab Animacion ----
with tab_anim:
    st.caption("Flujo de pedidos en tiempo simulado: estaciones -> cola central -> drones. "
               "Usa Play o arrastra el slider de tiempo.")
    vmax = int(detalle.params["tiempo_sim"])
    va = st.slider("Ventana a animar (min)", 0, vmax, (0, min(120, vmax)), 10,
                   key="anim_ventana")
    paso = st.select_slider("Paso entre cuadros (min)", options=[1, 2, 5, 10], value=2)
    st.plotly_chart(viz.fig_animacion(detalle, ventana=va, paso=float(paso)),
                    width='stretch')

# ---- Tab Analisis ----
with tab_est:
    if len(resultados) > 1:
        F, p = anova_throughput(resultados)
        st.subheader("ANOVA de una via (throughput)")
        st.write(f"F = {F:.3f}, p = {p:.4g} — "
                 + ("diferencias significativas (p<0.05)" if p < 0.05
                    else "sin diferencias significativas"))

        st.subheader("t-tests pareados (throughput)")
        filas = [{"Comparacion": f"{a} vs {b}", "t": f"{t:.3f}",
                  "p": f"{pv:.4g}", "Signif.": "Si" if pv < 0.05 else "No"}
                 for a, b, t, pv in t_tests_pareados(resultados)]
        st.dataframe(pd.DataFrame(filas), width='stretch', hide_index=True)

        base = next((k for k in resultados if k.startswith("A")), list(resultados)[0])
        cuello, ud, ue = cuello_de_botella(resultados[base])
        st.subheader("Cuello de botella")
        st.write(f"Utiliz. drones = **{ud:.1f}%**, estaciones = **{ue:.1f}%** "
                 f"-> el cuello es: **{cuello}**.")
    else:
        st.info("El ANOVA y los t-tests requieren el modo 'Comparar los 3 escenarios'.")

    st.divider()
    st.subheader("Analisis de sensibilidad (barrido de la tasa de llegada)")
    if st.button("Correr barrido de sensibilidad"):
        ov = ESCENARIOS["A - Base"] if len(resultados) > 1 else {
            "n_estaciones": n_est, "n_drones": n_dro}
        with st.spinner("Barriendo..."):
            df = sensibilidad(correr_escenario, construir_params, ov,
                              valores_llegada=[3.0, 2.5, 2.0, 1.5, 1.2, 1.0],
                              n_replicas=max(5, n_rep // 3))
        st.plotly_chart(viz.fig_sensibilidad(df), width='stretch')
