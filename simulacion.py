"""
simulacion.py
Modelo de eventos discretos de un centro de entregas con drones (SimPy).

Flujo de un pedido:
llegada (Poisson) -> estacion de preparacion (k=2, FIFO)
                  -> cola central FIFO -> dron (k=3, FIFO) -> entrega ida+vuelta
                  -> si falla: agrega retraso adicional pero igual entrega

Solo depende de numpy y simpy. Devuelve metricas como dicts simples
para que analisis.py / visualizacion.py los procesen con pandas.
"""

import numpy as np
import simpy

# ----------------------------------------------------------------------
# Parametros por defecto (todos editables desde la interfaz / overrides)
# ----------------------------------------------------------------------
PARAMS_DEFAULT = {
    "media_entre_llegadas": 2.0,   # min entre llegadas (lambda = 1 cada 2 min)
    "media_preparacion":    3.0,   # min, tiempo medio en estacion (exponencial)
    "entrega_min":          3.0,   # min, tiempo MINIMO de entrega (uniforme)
    "entrega_max":          7.0,   # min, tiempo MAXIMO de entrega (uniforme)
    "prob_falla":           0.05,  # probabilidad de fallo durante entrega (Bernoulli)
    "media_retraso":        2.0,   # min, retraso adicional si hay fallo (exponencial)
    "umbral_retraso":      15.0,   # min, un pedido se considera "retrasado" si tarda mas que esto
    "n_estaciones":         2,
    "n_drones":             3,
    "tiempo_sim":           480.0, # min (8 horas)
    "dt_monitor":           0.5,   # min, intervalo de muestreo de la cola
}

# Escenarios experimentales (overrides sobre PARAMS_DEFAULT)
ESCENARIOS = {
    "A - Base":           {"n_estaciones": 2, "n_drones": 3},
    "B - Mas drones":     {"n_estaciones": 2, "n_drones": 5},
    "C - Mas estaciones": {"n_estaciones": 4, "n_drones": 3},
}

def construir_params(overrides=None):
    """Combina PARAMS_DEFAULT con un diccionario de overrides."""
    p = dict(PARAMS_DEFAULT)
    if overrides:
        p.update(overrides)
    return p


# ----------------------------------------------------------------------
# Modelo
# ----------------------------------------------------------------------
class CentroEntregas:
    def __init__(self, env, params, rng):
        self.env = env
        self.params = params
        self.rng = rng

        # Recursos con disciplina FIFO (por defecto en SimPy)
        self.estaciones = simpy.Resource(env, capacity=params["n_estaciones"])
        self.drones     = simpy.Resource(env, capacity=params["n_drones"])

        # Acumuladores de tiempo ocupado -> utilizacion exacta
        self.ocupado_estaciones = 0.0
        self.ocupado_drones     = 0.0

        # Registros por pedido
        self.esperas_dron    = []  # tiempo en cola central esperando dron
        self.tiempos_sistema = []  # (tiempo_total, fallo) por pedido terminado
        self.completados     = 0   # entregas (todas, fallaran o no)
        self.fallas          = 0   # entregas que sufrieron fallo (igual se entregaron)
        self.generados       = 0

        # Muestreo de la longitud de la cola central (cola del dron)
        self.muestras_cola = []

        # Traza de eventos para Gantt / animacion (opcional)
        self.eventos = []  # (tipo, id, recurso, t_inicio, t_fin)

    # ---------------- generador de llegadas (Poisson) -----------------
    def proceso_llegada(self):
        while True:
            dt = self.rng.exponential(self.params["media_entre_llegadas"])
            yield self.env.timeout(dt)
            self.generados += 1
            self.env.process(self.proceso_pedido(self.generados))

    # ---------------- ciclo de vida de un pedido ----------------------
    def proceso_pedido(self, pid):
        t_llegada = self.env.now

        # 1) Estacion de preparacion (espera FIFO si las 2 estan ocupadas)
        with self.estaciones.request() as req:
            yield req
            t_ini = self.env.now
            t_prep = self.rng.exponential(self.params["media_preparacion"])
            self.ocupado_estaciones += t_prep
            yield self.env.timeout(t_prep)
            self.eventos.append(("estacion", pid, None, t_ini, self.env.now))

        # 2) Cola central FIFO + dron
        t_pide_dron = self.env.now
        with self.drones.request() as req:
            yield req
            self.esperas_dron.append(self.env.now - t_pide_dron)
            t_ini = self.env.now

            # Tiempo de entrega: DISTRIBUCION UNIFORME (no exponencial)
            t_entrega = self.rng.uniform(
                self.params["entrega_min"],
                self.params["entrega_max"]
            )

            # Bernoulli para fallo. Si falla, el dron IGUAL ENTREGA pero
            # con retraso adicional (segun el caso).
            fallo = self.rng.random() < self.params["prob_falla"]
            if fallo:
                t_entrega += self.rng.exponential(self.params["media_retraso"])
                self.fallas += 1

            self.ocupado_drones += t_entrega
            yield self.env.timeout(t_entrega)
            self.eventos.append(("dron", pid, None, t_ini, self.env.now))

        # 3) TODOS los pedidos se completan (con o sin fallo)
        self.completados += 1
        self.tiempos_sistema.append((self.env.now - t_llegada, fallo))

    # ---------------- monitor de la cola central ----------------------
    def monitor_cola(self):
        dt = self.params["dt_monitor"]
        while True:
            self.muestras_cola.append(len(self.drones.queue))
            yield self.env.timeout(dt)


# ----------------------------------------------------------------------
# Corridas
# ----------------------------------------------------------------------
def correr_simulacion(params, semilla, devolver_objeto=False):
    """Ejecuta 1 replica y devuelve un dict de metricas."""
    rng = np.random.default_rng(semilla)
    env = simpy.Environment()
    centro = CentroEntregas(env, params, rng)
    env.process(centro.proceso_llegada())
    env.process(centro.monitor_cola())
    env.run(until=params["tiempo_sim"])

    T     = params["tiempo_sim"]
    horas = T / 60.0

    util_est  = centro.ocupado_estaciones / (params["n_estaciones"] * T)
    util_dron = centro.ocupado_drones     / (params["n_drones"]     * T)
    espera    = float(np.mean(centro.esperas_dron)) if centro.esperas_dron else 0.0

    # Tiempo en sistema: ahora incluye TODOS los pedidos (con y sin fallo)
    todos = [t for (t, _) in centro.tiempos_sistema]
    sistema = float(np.mean(todos)) if todos else 0.0

    # NUEVA METRICA: % de pedidos retrasados (tiempo en sistema > umbral)
    umbral = params["umbral_retraso"]
    retrasados = sum(1 for t in todos if t > umbral)
    pct_retrasados = (retrasados / len(todos) * 100.0) if todos else 0.0

    cola = float(np.mean(centro.muestras_cola)) if centro.muestras_cola else 0.0

    metricas = {
        "espera_dron":     espera,
        "tiempo_sistema":  sistema,
        "long_cola":       cola,
        "util_drones":     util_dron * 100.0,
        "util_estaciones": util_est  * 100.0,
        "completados":     centro.completados,
        "fallas":          centro.fallas,
        "pct_retrasados":  pct_retrasados,
        "throughput":      centro.completados / horas,
    }
    if devolver_objeto:
        return metricas, centro
    return metricas


def correr_escenario(params, n_replicas=30, semilla_base=0):
    """Ejecuta n_replicas. Misma secuencia de semillas en todos los escenarios
    -> numeros aleatorios comunes (CRN) para poder comparar con t-tests pareados."""
    return [correr_simulacion(params, semilla_base + i) for i in range(n_replicas)]


if __name__ == "__main__":
    # Prueba rapida de una sola corrida del escenario base
    p = construir_params(ESCENARIOS["A - Base"])
    print(correr_simulacion(p, semilla=0))