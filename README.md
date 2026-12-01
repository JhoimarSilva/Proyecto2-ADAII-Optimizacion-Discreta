# Proyecto de Curso: Minimizar la Polarización en una Población (MinPol)

**Asignatura:** Análisis de Algoritmos II  
**Institución:** Escuela de Ingeniería de Sistemas y Computación - Universidad del Valle  
**Fecha límite de entrega:** 15 de diciembre de 2026 (23:59)  

---

## 1. Descripción y Objetivo del Proyecto

El objetivo principal es construir e implementar un modelo de optimización (programación lineal, entera o entera mixta) y resolverlo mediante herramientas computacionales y solvers existentes (método *Branch and Bound*)[cite: 1].

### Contexto del Problema (MinPol)
Partiendo de una población de $n$ personas distribuidas inicialmente entre $m$ posibles opiniones (con valores reales $v_i \in [0, 1]$), se busca decidir cuántas personas ($x_{i,j}$) mover de una opinión $i$ a una opinión $j$ para **minimizar la polarización resultante**, respetando un presupuesto máximo de esfuerzo ($ct$) y un límite máximo de movimientos ($maxM$)[cite: 2, 3].

### Definiciones Matemáticas Clave
* **Medida de Polarización:**
  $$Pol(p, v) = \sum_{i=1}^{m} p'_i \cdot \vert{}v_i - \text{mediana}(p', v)\vert{}$$
  *(Donde $p'$ corresponde a la distribución resultante de la población).*
* **Costo de un movimiento** de $x$ personas de la opinión $i$ a la opinión $j$:
  * Si $p_j > 0$: $\text{Costo} = c_{i,j} \left(1 + \frac{p_i}{n}\right) \cdot x$
  * Si $p_j = 0$ (la opinión destino no tenía personas inicialmente): $\text{Costo} = c_{i,j} \left(1 + \frac{p_i}{n}\right) \cdot x + ce_j \cdot x$
* **Cantidad de movimientos:** Mover una persona de la opinión $i$ a la opinión $j$ equivale a $\vert{}j - i\vert{}$ movimientos[cite: 3].

---

## 2. Formato de Archivos de Entrada (`*.mpl`)

Los archivos de instancia deben estar en texto plano con extensión `.mpl` y seguir estrictamente la siguiente estructura por líneas:
1. `n`: Número total de personas (entero).
2. `m`: Número de opiniones posibles (entero).
3. `p_1, p_2, ..., p_m`: Distribución inicial de personas por opinión (enteros separados por comas, suman $n$).
4. `v_1, v_2, ..., v_m`: Valores reales de cada opinión (separados por comas).
5. `ce_1, ce_2, ..., ce_m`: Costos extra por llegar a opiniones inicialmente vacías (reales separados por comas).
6. **Siguientes $m$ líneas:** Matriz de costos individuales $c_{i,j}$ (valores separados por comas).
7. `ct`: Costo total máximo permitido (valor real).
8. `maxM`: Máximo número de movimientos permitidos (entero)[cite: 6].

---

## 3. Requerimientos Técnicos e Implementación

1. **Modelo Genérico en MiniZinc (`Proyecto.mzn`):**
   * Debe soportar cualquier instancia válida y recibir los parámetros desde un archivo `.dzn`[cite: 5].
2. **Interfaz Gráfica (`ProyectoGUIFuentes/`):**
   * Debe permitir configurar manualmente los parámetros o cargar un archivo de entrada `.mpl`[cite: 5, 6].
   * Debe incluir un botón de ejecución que realice automáticamente el siguiente flujo:
     1. Genere el archivo `DatosProyecto.dzn` con los datos cargados[cite: 5].
     2. Ejecute el modelo `Proyecto.mzn` usando MiniZinc por línea de comandos[cite: 5].
     3. Despliegue en pantalla los resultados de la solución obtenida[cite: 5].
3. **Instancias de Reto (`MisInstancias/`):**
   * Crear **5 instancias propias** (entrada `.mpl` y su solución óptima o mejor conocida) para retar a otros grupos[cite: 5, 7].
4. **Informe Escrito (`Informe.pdf`):**
   * Formulación matemática formal (parámetros, variables, restricciones, función objetivo) y justificación[cite: 5, 7].
   * Detalles relevantes de implementación (sin incluir código fuente)[cite: 7].
   * Análisis de los árboles de búsqueda y explicación del funcionamiento de *Branch and Bound* sobre el ejemplo base[cite: 7].
   * Tabla de pruebas (instancias del curso + 5 instancias propias) y análisis estadístico/gráfico de resultados[cite: 5, 7].
   * Enlace al video explicativo y conclusiones[cite: 6, 7].
5. **Video Sustentación:**
   * Duración máxima de **15 minutos** con participación de todos los integrantes[cite: 6].
   * Explicación del modelo, decisiones de implementación y demostración en vivo de al menos 2 pruebas en la interfaz gráfica[cite: 6].

---
