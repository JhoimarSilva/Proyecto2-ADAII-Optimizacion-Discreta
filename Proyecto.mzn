% PROYECTO: Minimizar la Polarización en una Población (MinPol)
% Curso: Análisis de Algoritmos II - Universidad del Valle
% Archivo: Proyecto.mzn

% 1. PARÁMETROS DE ENTRADA

int: n;                            % Número total de personas
int: m;                            % Número de opiniones posibles (1..m)
set of int: OP = 1..m;
set of int: POS = 1..n;            % Posiciones ordenadas de los n individuos
set of int: CANT = 0..n;           % Posible cantidad de personas en una opinión

array[OP] of int: p;               % Distribución inicial de personas por opinión
array[OP] of float: v;             % Valores reales de las opiniones v[i] in [0, 1]
array[OP] of float: ce;            % Costo extra si la opinión destino tenía p[j] == 0
array[OP, OP] of float: costo;     % Matriz de costos base de mover de i a j
float: ct;                         % Costo total máximo permitido
int: MaxMovs;                      % Máximo número de movimientos permitidos

% Validación de integridad de los parámetros de entrada
constraint assert(n > 0, "Error: n debe ser positivo.");
constraint assert(m > 0, "Error: m debe ser positivo.");
constraint assert(sum(i in OP)(p[i]) == n, "Error: la suma de p[i] debe ser igual a n.");
constraint assert(ct >= 0.0, "Error: ct no puede ser negativo.");
constraint assert(MaxMovs >= 0, "Error: MaxMovs no puede ser negativo.");

% Permutación que ordena las opiniones de menor a mayor según su valor v[i]
array[OP] of int: ord = arg_sort(v);

% Índices centrales para calcular la mediana de los n individuos
int: mid1 = (n + 1) div 2;
int: mid2 = (n div 2) + 1;

% 2. VARIABLES DE DECISIÓN

array[OP, OP] of var 0..n: x;
array[OP] of var 0..n: p_final;
array[OP] of var 0..n: acum;

array[OP] of var 0..1: z1;
array[OP] of var 0..1: z2;

var 0.0..1.0: mediana;
array[OP] of var 0.0..1.0: dev;

% Variables auxiliares para linealizar p_final[i] * dev[i] sin productos bilineales
array[OP, CANT] of var 0..1: u;
array[OP, CANT] of var 0.0..1.0: w;
array[OP] of var 0.0..int2float(n): pol_op;

% 3. RESTRICCIONES DEL MODELO

% R0: Un movimiento de una opinión hacia sí misma no representa un cambio
constraint forall(i in OP) (
  x[i, i] = 0
);

% R1: No mover más personas de las que había inicialmente
constraint forall(i in OP) (
  sum(j in OP)(x[i, j]) <= p[i]
);

% R2: Conservación de población y distribución final
constraint forall(j in OP) (
  p_final[j] = p[j] - sum(k in OP)(x[j, k]) + sum(k in OP)(x[k, j])
);

% R3: Total de personas conservado
constraint sum(j in OP)(p_final[j]) == n;

% R4: Presupuesto máximo (ct)
constraint sum(i in OP, j in OP where i != j) (
  int2float(x[i, j]) * (
    costo[i, j] * (1.0 + int2float(p[i]) / int2float(n)) +
    if p[j] == 0 then ce[j] else 0.0 endif
  )
) <= ct;

% R5: Límite máximo de movimientos (MaxMovs)
constraint sum(i in OP, j in OP where i != j) (
  abs(j - i) * x[i, j]
) <= MaxMovs;

% R6: Frecuencias acumuladas según orden de v
constraint acum[1] = p_final[ord[1]];
constraint forall(k in 2..m) (
  acum[k] = acum[k - 1] + p_final[ord[k]]
);

% R7: Ubicación de la mediana (posiciones mid1 y mid2)
constraint sum(k in OP)(z1[k]) == 1;
constraint sum(k in OP)(z2[k]) == 1;

constraint forall(k in OP) (
  acum[k] >= mid1 - n * (1 - z1[k])
);
constraint forall(k in 2..m) (
  acum[k - 1] <= (mid1 - 1) + n * (1 - z1[k])
);
constraint (mid1 - 1) + n * (1 - z1[1]) >= 0;

constraint forall(k in OP) (
  acum[k] >= mid2 - n * (1 - z2[k])
);
constraint forall(k in 2..m) (
  acum[k - 1] <= (mid2 - 1) + n * (1 - z2[k])
);
constraint (mid2 - 1) + n * (1 - z2[1]) >= 0;

% R8: Valor exacto de la mediana
constraint mediana = 0.5 * (
  sum(k in OP)(v[ord[k]] * int2float(z1[k])) +
  sum(k in OP)(v[ord[k]] * int2float(z2[k]))
);

% R9: Linealización del valor absoluto |v[i] - mediana| <= dev[i]
constraint forall(i in OP) (
  dev[i] >= v[i] - mediana /\
  dev[i] >= mediana - v[i]
);

% R10: Linealización exacta de pol_op[i] = p_final[i] * dev[i]
constraint forall(i in OP) (
  sum(q in CANT)(u[i, q]) == 1 /\
  p_final[i] == sum(q in CANT)(q * u[i, q]) /\
  forall(q in CANT) (
    w[i, q] <= dev[i] /\
    w[i, q] <= int2float(u[i, q]) /\
    w[i, q] >= dev[i] - (1.0 - int2float(u[i, q]))
  ) /\
  pol_op[i] == sum(q in CANT)(int2float(q) * w[i, q])
);

% 4. FUNCIÓN OBJETIVO

var float: costo_usado = sum(i in OP, j in OP where i != j) (
  int2float(x[i, j]) * (
    costo[i, j] * (1.0 + int2float(p[i]) / int2float(n)) +
    if p[j] == 0 then ce[j] else 0.0 endif
  )
);

var int: movs_usados = sum(i in OP, j in OP where i != j) (
  abs(j - i) * x[i, j]
);

var float: polarizacion = sum(i in OP)(pol_op[i]);

solve minimize polarizacion;

% 5. SALIDA FORMATEADA

output [
  "POLARIZACION_MINIMA=" ++ show_float(0, 6, polarizacion) ++ "\n",
  "MEDIANA=" ++ show_float(0, 6, mediana) ++ "\n",
  "DISTRIBUCION_FINAL=" ++ show(p_final) ++ "\n",
  "COSTO_USADO=" ++ show_float(0, 4, costo_usado) ++ " / " ++ show_float(0, 4, ct) ++ "\n",
  "MOVIMIENTOS_USADOS=" ++ show(movs_usados) ++ " / " ++ show(MaxMovs) ++ "\n",
  "MATRIZ_MOVIMIENTOS=\n"
] ++
[
  show([fix(x[i, j]) | j in OP]) ++ "\n" | i in OP
];