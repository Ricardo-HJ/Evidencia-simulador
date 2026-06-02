"""
main.py
Corre los 3 escenarios e imprime la tabla comparativa con IC 95%.

Uso:  python main.py
"""

from simulacion import construir_params, ESCENARIOS, correr_escenario
from analisis import tabla_comparativa


def main(n_replicas=30):
    resultados = {}
    for nombre, ov in ESCENARIOS.items():
        print(f"Corriendo {nombre} ({n_replicas} replicas)...")
        params = construir_params(ov)
        resultados[nombre] = correr_escenario(params, n_replicas=n_replicas,
                                              semilla_base=0)

    print("\n=== TABLA COMPARATIVA (media +/- IC95%) ===")
    print(tabla_comparativa(resultados).to_string())

    return resultados


if __name__ == "__main__":
    main()