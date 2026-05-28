# Simulación: Centro de Entregas con Drones

Simulación de eventos discretos de un centro de entregas, modelado como sistema de colas **M/M/k**, para la clase de estadística.

**Flujo de un pedido:** llegada aleatoria (Poisson) → estación de preparación (FIFO) → cola central (FIFO) → dron de entrega (ida y vuelta) → éxito o falla. Cada dron puede fallar con probabilidad `p` (falla = pedido perdido, pero el dron igual gasta su tiempo).

Hecho con **SimPy** (motor), **NumPy/SciPy** (aleatoriedad y estadística), **Plotly** (gráficas) y **Streamlit** (interfaz).

---

## Requisitos e instalación

Necesitas Python 3.9+.

```bash
# entorno virtual (opcional pero recomendado)
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

## Cómo correr

```bash
# Interfaz interactiva con sliders (abre el navegador en localhost:8501)
streamlit run app.py

# Versión de consola: corre los 3 escenarios e imprime tablas + ANOVA
python main.py
```

Sin instalar nada, `animacion_demo.html` se abre con doble clic en el navegador para ver la animación de ejemplo.

---

## Estructura

| Archivo | Qué hace |
|---|---|
| `simulacion.py` | Motor SimPy del modelo. Aquí están los parámetros y escenarios por defecto. |
| `analisis.py` | Estadística: IC 95%, ANOVA, t-tests pareados, sensibilidad, diagnóstico de cuello de botella. |
| `visualizacion.py` | Las gráficas Plotly (utilización, histograma, cola, Gantt, heatmap, animación). |
| `app.py` | Interfaz Streamlit (sliders + pestañas Resultados/Gráficas/Animación/Análisis). |
| `main.py` | Runner de consola para correr los 3 escenarios rápido. |
| `requirements.txt` | Dependencias. |

---

## Cómo cambiar parámetros

### Opción 1 — desde la interfaz (lo más fácil)
Corre `streamlit run app.py` y mueve los sliders de la barra lateral: tiempo entre llegadas, preparación, entrega, probabilidad de falla, número de estaciones y drones, tiempo simulado y réplicas. Pulsa **Ejecutar simulación** y todo se recalcula. No hay que tocar código.

La barra lateral muestra en vivo las cargas teóricas `ρ estaciones` y `ρ drones`, y avisa si `ρ ≥ 1` (sistema inestable, la cola crece sin parar).

### Opción 2 — en el código (para cambiar valores por defecto o agregar escenarios)
Todo está en `simulacion.py`:

```python
PARAMS_DEFAULT = {
    "media_entre_llegadas": 2.0,   # min entre llegadas (λ = 1/este valor)
    "media_preparacion":    3.0,   # min en estación
    "media_entrega":        5.0,   # min de vuelo (ida+vuelta)
    "prob_falla":           0.05,
    "n_estaciones":         2,
    "n_drones":             3,
    "tiempo_sim":           480.0, # min (8 h)
    "dt_monitor":           0.5,   # resolución del muestreo de la cola
}
```

Para **agregar o cambiar un escenario**, edita el diccionario `ESCENARIOS` (cada entrada solo sobreescribe los campos que cambian):

```python
ESCENARIOS = {
    "A - Base":           {"n_estaciones": 2, "n_drones": 3},
    "B - Mas drones":     {"n_estaciones": 2, "n_drones": 5},
    "C - Mas estaciones": {"n_estaciones": 4, "n_drones": 3},
    # "D - mi escenario": {"n_estaciones": 3, "n_drones": 4},
}
```

---

## Escenarios y qué responde el análisis

| Escenario | Estaciones | Drones | Para qué |
|---|---|---|---|
| A — Base | 2 | 3 | Caso del enunciado |
| B — Más drones | 2 | 5 | Si mejora ⇒ el cuello eran los drones |
| C — Más estaciones | 4 | 3 | Si mejora ⇒ el cuello eran las estaciones |

Con los valores por defecto el **cuello de botella son los drones** (ρ ≈ 0.83 vs 0.75). Al agregar drones (B) la espera en cola se desploma; al agregar estaciones (C) casi no cambia. La pestaña *Análisis* lo confirma con utilización, ANOVA y t-tests.

> **Ojo con el throughput:** mientras el sistema sea estable (ρ < 1), el throughput es casi igual en los 3 escenarios porque está limitado por la tasa de llegada, no por la capacidad. El cuello se ve en las métricas de **latencia** (espera, tiempo en sistema, longitud de cola) y **utilización**, no en el throughput. Si quieres que el throughput discrimine, sube la carga (baja `media_entre_llegadas`) hasta saturar el sistema; eso es justo lo que muestra el *análisis de sensibilidad*.

---

## Notas para el equipo

- **Reproducibilidad:** cada réplica usa `np.random.default_rng(semilla)` con semilla distinta. Los 3 escenarios comparten la misma secuencia de semillas (números aleatorios comunes), por eso se comparan con t-tests **pareados** (más potentes). Misma config + misma semilla = mismos resultados siempre.
- **Réplicas:** 30 por escenario por defecto, para IC al 95% por el Teorema del Límite Central. Se puede bajar para pruebas rápidas.
- **Rendimiento:** las corridas están cacheadas en la app (`st.cache_data`), así que cambiar de pestaña no vuelve a simular.
- **Animación:** hecha en Plotly (interactiva). Si la rúbrica pide matplotlib/GIF, se puede agregar aparte.