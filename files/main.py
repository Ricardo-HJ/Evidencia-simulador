"""
main.py
Corre los 3 escenarios, imprime la tabla comparativa con IC 95%,
el ANOVA, los t-tests pareados y el diagnostico de cuello de botella.

Uso:  python main.py
"""

from simulacion import construir_params, ESCENARIOS, correr_escenario
from analisis import (tabla_comparativa, anova_throughput,
                      t_tests_pareados, cuello_de_botella)


def main(n_replicas=30):
    resultados = {}
    for nombre, ov in ESCENARIOS.items():
        print(f"Corriendo {nombre} ({n_replicas} replicas)...")
        params = construir_params(ov)
        resultados[nombre] = correr_escenario(params, n_replicas=n_replicas,
                                              semilla_base=0)

    print("\n=== TABLA COMPARATIVA (media +/- IC95%) ===")
    print(tabla_comparativa(resultados).to_string())

    F, p = anova_throughput(resultados)
    print(f"\n=== ANOVA throughput ===\nF = {F:.3f}, p = {p:.4g}")
    print("-> Diferencias significativas (p<0.05)" if p < 0.05
          else "-> Sin diferencias significativas")

    print("\n=== t-tests pareados (throughput) ===")
    for a, b, t, pv in t_tests_pareados(resultados):
        print(f"{a:18s} vs {b:18s}: t={t:7.3f}  p={pv:.4g}  "
              f"[{'SIG' if pv < 0.05 else 'ns'}]")

    cuello, ud, ue = cuello_de_botella(resultados["A - Base"])
    print(f"\n=== Cuello de botella (escenario base) ===")
    print(f"Utiliz. drones={ud:.1f}%  estaciones={ue:.1f}%  -> cuello: {cuello}")

    return resultados


if __name__ == "__main__":
    main()
