
# Validación e integración — MinPol

## Objetivo

Verificar el funcionamiento del modelo MinPol mediante pruebas
automatizadas en Python y ejecuciones reales con MiniZinc y HiGHS,
comprobando el cumplimiento de las restricciones del problema.

## Pruebas realizadas

Se implementaron pruebas para verificar:

- Conservación de la población y distribución final no negativa.
- Cumplimiento del presupuesto y límite de movimientos.
- Consistencia de la matriz de movimientos.
- Cálculo independiente de los costos.
- Costo adicional para opiniones inicialmente vacías.
- Resultados oficiales de MinPol1 y MinPol2.

## Resultados

| Instancia | Esperado | Obtenido | Estado |
|-----------|----------|----------|--------|
| MinPol1   | 0.090    | 0.090    | PASS   |
| MinPol2   | 0.000    | 0.000    | PASS   |

Se ejecutaron 12 pruebas automatizadas con los siguientes
resultados:

- PASS: 12
- FAIL: 0
- ERROR: 0

Comando de ejecución:

    python -m unittest discover -s tests -p "test_*.py" -v

## Conclusión

Las pruebas finalizaron correctamente y los resultados de
MinPol1 y MinPol2 coincidieron con los valores oficiales.

Se verificaron las restricciones principales para MinPol1.
El costo adicional se comprobó mediante un caso controlado
en Python. La validación de las demás instancias y de la
interfaz gráfica queda fuera del alcance de estas pruebas.
