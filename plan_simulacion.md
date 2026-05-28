# Plan: Simulación Centro de Entregas con Drones

## Contexto
Proyecto para clase de estadística (sistemas de colas M/M/k). Simulación de un centro de entregas:
- Llegan paquetes aleatoriamente
- Pasan a **2 estaciones de preparación** (FIFO)
- Salen a una **cola FIFO** central
- **3 drones** recogen paquetes y los entregan (ida y vuelta)
- Los drones pueden fallar (probabilidad p, falla = pedido perdido)

## Stack tecnológico (para maximizar bonus +10)
- **Python 3** como lenguaje base
- **SimPy** → simulación de eventos discretos (librería especializada)
- **NumPy** → generación de variables aleatorias
- **Streamlit** → interfaz interactiva con sliders
- **Plotly** → gráficas interactivas (Gantt, heatmap, histogramas)
- **SciPy.stats** → análisis estadístico (IC, ANOVA, t-tests)
- **Pandas** → manejo de resultados y tabla comparativa

## Parámetros del modelo (todos editables en la interfaz)

| Parámetro | Distribución | Default | Editable |
|---|---|---|---|
| Llegada de pedidos | Exponencial (Poisson) | λ = 1 cada 2 min | ✅ |
| Tiempo de preparación | Exponencial | media = 3 min | ✅ |
| Tiempo de entrega (ida+vuelta) | Exponencial | media = 5 min | ✅ |
| Probabilidad de falla del dron | Bernoulli | p = 0.05 | ✅ |
| Número de estaciones | — | 2 | ✅ |
| Número de drones | — | 3 | ✅ |

**Carga teórica con defaults:**
- ρ_estaciones ≈ (0.5 × 3) / 2 = 0.75
- ρ_drones ≈ (0.5 × 5) / 3 ≈ 0.83
- → Sistema estable pero cargado, drones más saturados (cuello probable)

## Criterio de finalización
- **Tiempo simulado:** 8 horas (480 min) por corrida
- **Réplicas:** 30 por escenario (para IC al 95%)
- **Justificación:** 8h ≈ jornada laboral, suficiente para régimen estacionario; 30 réplicas → validez estadística por TCL.

## Escenarios experimentales

| Escenario | Estaciones | Drones | Objetivo |
|---|---|---|---|
| A — Base | 2 | 3 | Caso del enunciado |
| B — Más drones | 2 | 5 | Si mejora → cuello eran drones |
| C — Más estaciones | 4 | 3 | Si mejora → cuello eran estaciones |

## Métricas obligatorias (a calcular en cada réplica)
1. Tiempo promedio de espera (en cola del dron)
2. Tiempo promedio total en sistema (llegada → entregado)
3. Longitud promedio de cola
4. Utilización de drones (%)
5. Utilización de estaciones (%)
6. Número de pedidos completados
7. Número de fallas
8. Throughput (pedidos completados / hora)

## Arquitectura del código

```
proyecto/
├── app.py              # Streamlit UI principal
├── simulacion.py       # Lógica SimPy del modelo
├── analisis.py         # Estadísticos, IC, ANOVA
├── visualizacion.py    # Gráficas Plotly
└── requirements.txt
```

### Componentes clave de `simulacion.py`
- `class CentroEntregas`: encapsula recursos SimPy (estaciones, drones, cola)
- `proceso_llegada()`: generador Poisson de pedidos
- `proceso_pedido()`: flujo completo de un pedido (estación → cola → dron → entrega/falla)
- `monitor_cola()`: muestrea longitud de cola en intervalos para promedio temporal
- `correr_simulacion(params, semilla)`: ejecuta 1 réplica, devuelve métricas
- `correr_escenario(params, n_replicas=30)`: ejecuta 30 réplicas en paralelo

### Componentes de `app.py` (Streamlit)
- Sidebar con sliders para todos los parámetros
- Selector de escenario o "comparar los 3"
- Botón "Ejecutar simulación"
- Tabs: Resultados | Gráficas | Análisis estadístico | Animación

## Visualizaciones (para cumplir 11.6 + bonus)

**Mínimas (2 gráficas + tabla comparativa):**
1. **Tabla comparativa de los 3 escenarios** con todas las métricas + IC 95%
2. **Gráfica de barras** con utilización de drones vs estaciones por escenario
3. **Histograma** de tiempos de espera

**Para bonus:**
4. **Gantt de recursos** (ocupación de cada dron y estación en el tiempo)
5. **Heatmap** de utilización por hora del día
6. **Evolución de la cola** en el tiempo (línea)
7. **Animación matplotlib** del flujo de pedidos en tiempo simulado

## Análisis estadístico adicional (bonus)
- **IC al 95%** para cada métrica usando t-Student (n=30 réplicas)
- **ANOVA de una vía** comparando throughput entre los 3 escenarios
- **t-tests pareados** post-hoc para identificar qué escenario es mejor
- **Análisis de sensibilidad:** barrer λ de llegada y graficar cómo cambia el throughput

## Respuesta a A2 (cuello de botella)
La estructura del análisis ya está diseñada para responder esto:
- Si Escenario B (más drones) mejora más que C → **drones eran el cuello**
- Si Escenario C (más estaciones) mejora más que B → **estaciones eran el cuello**
- Comparar utilizaciones: el recurso con mayor % de utilización en el escenario base es el cuello
- Con los defaults propuestos, se espera que sean los **drones** (ρ ≈ 0.83 vs 0.75)

## Orden de implementación recomendado
1. ✅ `simulacion.py` con SimPy — modelo básico funcionando, una sola corrida
2. ✅ Agregar recolección de métricas + múltiples réplicas
3. ✅ `analisis.py` con IC y ANOVA
4. ✅ `visualizacion.py` con las gráficas principales
5. ✅ `app.py` Streamlit con sliders y tabs
6. ✅ Agregar animación y Gantt para el bonus
7. ✅ Pruebas con los 3 escenarios y verificación de resultados

## Entregables finales
- **A1:** Script/notebook comentado (los .py de arriba) + documento de la actividad resuelto
- **A2:** Respuesta a "¿cuál fue el principal cuello de botella?" con evidencia gráfica y estadística

## Notas importantes
- Usar `np.random.default_rng(seed)` con semilla distinta por réplica para reproducibilidad
- En SimPy, `env.process()` para procesos concurrentes; `Resource` para estaciones y drones
- Para Streamlit: `st.cache_data` para no re-ejecutar simulaciones al cambiar de tab
- Las fallas del dron: simular el tiempo de entrega normalmente y al final hacer `np.random.random() < p_falla` → cuenta como fallida pero el dron sí "gastó" el tiempo (regresa al pool igual)

## Para el siguiente chat
Pegar este archivo y decir: "Continúa con este plan, empieza implementando `simulacion.py` con SimPy".
