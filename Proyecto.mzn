
% PROYECTO: Minimizar la Polarización en una Población (MinPol)
% Curso: Análisis de Algoritmos II - Universidad del Valle
% Archivo: Proyecto.mzn


% 1. PARÁMETROS DE ENTRADA (Según Sección 3.1 del enunciado)

int: n;                            % Número total de personas
int: m;                            % Número de opiniones posibles (1..m)
set of int: OP = 1..m;
set of int: POS = 1..n;            % Posiciones ordenadas de los n individuos

array[OP] of int: p;               % Distribución inicial de personas por opinión
array[OP] of float: v;             % Valores reales de las opiniones v[i] in [0, 1]
array[OP] of float: ce;            % Costo extra si la opinión destino tenía p[j] == 0
array[OP, OP] of float: c;         % Matriz de costos base de mover de i a j
float: ct;                         % Costo total máximo permitido
int: maxM;                         % Máximo número de movimientos permitidos

% Validación de integridad de los parámetros de entrada
constraint assert(n > 0, "Error: n debe ser positivo.");
constraint assert(m > 0, "Error: m debe ser positivo.");
constraint assert(sum(i in OP)(p[i]) == n, "Error: la suma de p[i] debe ser igual a n.");

% Permutación que ordena las opiniones de menor a mayor según su valor v[i]
% (Garantiza cálculo exacto de la mediana incluso si v no viene ordenado)
array[OP] of int: ord = arg_sort(v);

% Índices centrales para calcular la mediana de los n individuos
int: mid1 = (n + 1) div 2;
int: mid2 = (n div 2) + 1;

% 2. VARIABLES DE DECISIÓN (Enteras, Binarias y Continuas -> Modelo Mixto)

% Variables enteras: personas que pasan de opinión i a opinión j
array[OP, OP] of var 0..n: x;

% Variables enteras: distribución resultante de personas por opinión
array[OP] of var 0..n: p_final;

% Variables enteras auxiliares: frecuencia acumulada ordenada de p_final
array[OP] of var 0..n: acum;

% Variables binarias para determinar la mediana exacta en la población ordenada:
% z1[k] = 1 si el individuo en la posición mid1 tiene opinión ord[k]
% z2[k] = 1 si el individuo en la posición mid2 tiene opinión ord[k]
array[OP] of var 0..1: z1;
array[OP] of var 0..1: z2;

% Variables continuas para la mediana y las desviaciones absolutas (linealización)
var 0.0..1.0: mediana;
array[OP] of var 0.0..1.0: dev;   % dev[i] >= |v[i] - mediana|

% 3. RESTRICCIONES DEL MODELO

% R1 (Lineal Entera): No se pueden mover más personas de las que había inicialmente
constraint forall(i in OP) (
  sum(j in OP)(x[i, j]) <= p[i]
);

% R2 (Lineal Entera): Conservación de población y cálculo de distribución final
constraint forall(j in OP) (
  p_final[j] = p[j] - sum(k in OP)(x[j, k]) + sum(k in OP)(x[k, j])
);

% R3 (Lineal Entera): Ninguna persona sale fuera del total n
constraint sum(j in OP)(p_final[j]) == n;

% R4 (Lineal Mixta - Entera con coeficientes reales): Presupuesto máximo (ct)
% Si p[j] == 0 inicialmente, se suma el costo extra ce[j] por cada persona movida
constraint sum(i in OP, j in OP where i != j) (
  int2float(x[i, j]) * (
    c[i, j] * (1.0 + int2float(p[i]) / int2float(n)) +
    if p[j] == 0 then ce[j] else 0.0 endif
  )
) <= ct;

% R5 (Lineal Entera): Límite máximo de movimientos permitidos (maxM)
% Mover 1 persona de i a j equivale a |j - i| movimientos
constraint sum(i in OP, j in OP where i != j) (
  abs(j - i) * x[i, j]
) <= maxM;

% R6 (Lineal Entera): Cálculo de frecuencias acumuladas según el orden de v
constraint acum[1] = p_final[ord[1]];
constraint forall(k in 2..m) (
  acum[k] = acum[k - 1] + p_final[ord[k]]
);

% R7 (Lineal Mixta - Binaria + Entera): Ubicación de la mediana (posiciones mid1 y mid2)
% Exactamente una opinión contiene a la persona en mid1 y otra (o la misma) a mid2
constraint sum(k in OP)(z1[k]) == 1;
constraint sum(k in OP)(z2[k]) == 1;

% Si z1[k] = 1, entonces acum[k-1] < mid1 <= acum[k]
constraint forall(k in OP) (
  acum[k] >= mid1 - n * (1 - z1[k])
);
constraint forall(k in 2..m) (
  acum[k - 1] <= (mid1 - 1) + n * (1 - z1[k])
);
constraint (mid1 - 1) + n * (1 - z1[1]) >= 0;

% Si z2[k] = 1, entonces acum[k-1] < mid2 <= acum[k]
constraint forall(k in OP) (
  acum[k] >= mid2 - n * (1 - z2[k])
);
constraint forall(k in 2..m) (
  acum[k - 1] <= (mid2 - 1) + n * (1 - z2[k])
);
constraint (mid2 - 1) + n * (1 - z2[1]) >= 0;

% R8 (Lineal Mixta - Continua + Binaria): Valor exacto de la mediana
% Si n es impar, mid1 == mid2 y mediana = v[ord[k]]; si es par, es el promedio
constraint mediana = 0.5 * (
  sum(k in OP)(v[ord[k]] * int2float(z1[k])) +
  sum(k in OP)(v[ord[k]] * int2float(z2[k]))
);

% R9 (Lineal Continua): Linealización del valor absoluto |v[i] - mediana| <= dev[i]
constraint forall(i in OP) (
  dev[i] >= v[i] - mediana /\
  dev[i] >= mediana - v[i]
);

% 4. FUNCIÓN OBJETIVO (Programación Lineal Mixta)

var float: costo_usado = sum(i in OP, j in OP where i != j) (
  int2float(x[i, j]) * (
    c[i, j] * (1.0 + int2float(p[i]) / int2float(n)) +
    if p[j] == 0 then ce[j] else 0.0 endif
  )
);

var int: movs_usados = sum(i in OP, j in OP where i != j) (
  abs(j - i) * x[i, j]
);

var float: polarizacion = sum(i in OP)(dev[i]) - int2float(m);

solve :: int_search(
  [x[i, j] | i in OP, j in OP where i != j],
  first_fail,
  indomain_min
) minimize polarizacion;

% 5. SALIDA FORMATEADA (Facilita lectura en GUI y verificación de restricciones)

output [
  "POLARIZACION_MINIMA=" ++ show_float(0, 6, polarizacion) ++ "\n",
  "MEDIANA=" ++ show_float(0, 6, mediana) ++ "\n",
  "DISTRIBUCION_FINAL=" ++ show(p_final) ++ "\n",
  "COSTO_USADO=" ++ show_float(0, 4, costo_usado) ++ " / " ++ show_float(0, 4, ct) ++ "\n",
  "MOVIMIENTOS_USADOS=" ++ show(movs_usados) ++ " / " ++ show(maxM) ++ "\n",
  "MATRIZ_MOVIMIENTOS=\n"
] ++
[
  show([fix(x[i, j]) | j in OP]) ++ "\n" | i in OP
];