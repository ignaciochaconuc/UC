# Diagnóstico estático previo de las mallas conservadas

Nota posterior: el usuario autorizó explícitamente ejecutar B con esta misma malla, aceptando sus limitaciones exploratorias, sin ajustes ni regeneración. La autorización está ligada al hash de la malla en AUTORIZACION_B_actual.json. Las decisiones de no ejecutar CFD descritas abajo corresponden a la etapa anterior; los resultados nuevos se documentan en informe_CFD_B.md. Los porcentajes y advertencias de calidad permanecen vigentes.

Estado: sólo B se malló en esta reorganización. O/A/C se evaluaron leyendo sus campos y registros existentes. Ninguna simulación CFD se lanzó.

| Diseño | Celdas | No ortog. máx [°] | Skewness máx | Concavidad ampliada | Cobertura total | Tres capas | Cobertura posterior |
|---|---:|---:|---:|---:|---:|---:|---:|
| O | 67,616 | 50.496 | 3.092 | 3,615 (5.35 %) | 97.74 % | 86.75 % | 93.35 % |
| A | 67,428 | 50.431 | 0.958 | 3,585 (5.32 %) | 97.58 % | 86.10 % | 94.30 % |
| B | 69,566 | 44.318 | 3.167 | 3,390 (4.87 %) | 94.01 % | 81.56 % | 79.32 % |
| C | 66,618 | 50.498 | 0.690 | 3,376 (5.07 %) | 98.08 % | 78.74 % | 98.44 % |

Los cuatro registros estándar y con meshQuality contienen Mesh OK. Las comprobaciones ampliadas de los cuatro conservan la advertencia de celdas cóncavas; no debe confundirse el código de salida cero con ausencia de observaciones. En B pasan volúmenes, pirámides y tetraedros de caras; no aparecen volúmenes negativos, desconexiones ni otros fallos ampliados. Esto permite distinguir solvencia geométrica básica de precisión y comparabilidad.

## B: cuatro configuraciones acotadas

| Intento | Cambio respecto de O | Celdas | Cobertura total | Posterior | Tres capas total | No ortog. máx | Skewness | Cóncavas |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | Controles de O sin cambios | 62,968 | 96.11 % | 86.71 % | 83.66 % | 51.14 | 3.152 | 3,232 |
| 2 | Suavizado de capas, iteraciones80 y buffer2 | 61,168 | 88.20 % | 59.11 % | 47.86 % | 64.94 | 3.152 | 2,891 |
| 3 | Controles O, featureAngle110 e iteraciones80 | 62,908 | 95.81 % | 86.71 % | 82.86 % | 51.14 | 3.152 | 3,224 |
| 4 | Controles O, caja fina posterior nivel4 | 69,566 | 94.01 % | 79.32 % | 81.56 % | 44.32 | 3.167 | 3,390 |

Se conserva únicamente la malla del intento4, como diagnóstico pendiente de corrección, no como mejor solución definitiva. Los intentos1–3 se eliminaron tras conservar sus métricas y registros compactos; no hay tres mallas completas de respaldo. El intento1 logró mejor cobertura que4, pero quedó por debajo de O en la tapa. Los métodos de área de1–3 usan VTK; el resumen final común usa área vectorial nativa. La pequeña diferencia de clasificación cerca del borde no explica las pérdidas observadas.

El intento4 no demuestra una mejora global: reduce la no ortogonalidad pero pierde capas en la tapa. La caja posterior añade celdas de nivel4 en una banda x[-4,8]mm, y±102mm, z±62mm. No se tocó el STL, la altura inicial de capa, los esquemas ni las propiedades. El resto de la configuración final es idéntico a O. Ver cambios_mallado_B.txt.

## Capas y pared de B

Se solicitan tres capas de 0,450; 0,540 y 0,648 mm: espesor ideal total1,638mm. Ponderación por área real de caras. Cara posterior aproximada: centro x≥−10µm; el método incluye parte del borde y no identifica exactamente las regiones originales del STL.

| Región | 0 capas | 1 capa | 2 capas | 3 capas | Espesor medio de columna [mm] |
|---|---:|---:|---:|---:|---:|
| Toda la pared | 5.99 % | 6.29 % | 6.15 % | 81.56 % | 1.408 |
| Curva | 0.09 % | 4.13 % | 4.31 % | 91.47 % | 1.545 |
| Posterior aproximada | 20.68 % | 11.67 % | 10.75 % | 56.91 % | 1.068 |

Distancia real del centro de primera celda a la pared: mediana ponderada 0.225mm, p95 1.736mm, rango 0.108–2.504mm. En la zona plana la media es 0.498mm; la pérdida de prismas produce saltos locales respecto de la distancia ideal0,225mm. Esta distancia no es el espesor completo de la primera capa. El campo thickness describe la columna de extrusión, no la distancia del centro a pared.

El tratamiento heredado es nutUSpaldingWallFunction, kqRWallFunction y omegaWallFunction. No se ha calculado y+ para B y no puede validarse estáticamente: depende de la solución y de la tensión de pared. Cobertura, distancia y ley de pared se evalúan por separado. No se busca y+≈1 ni se declara adecuada una pared sólo porque tenga tres capas.

## Concavidad y localización

En B se marcan 3,390 celdas (4.873 %). Un contraste independiente con la envolvente convexa y aristas confirma no convexidad en 2,794 (4.016 % del total), con tolerancia max(1e-10m,1e-6·diagonal). Las otras 596 son avisos del criterio de planos de caras que no confirma este contraste: pueden intervenir caras no planas o tolerancias, sin que ello pruebe ausencia de cualquier defecto. No todas las marcas son artefactos.

| Nivel | Celdas totales | Celdas marcadas por planos |
|---|---:|---:|
| 0 | 19,552 | 632 |
| 1 | 7,318 | 1,084 |
| 2 | 20,026 | 504 |
| 3 | 7,922 | 706 |
| 4 | 14,748 | 464 |

Las transiciones mantienen nCellsBetweenLevels3 y niveles de estela2/1, sin errores adicionales de conectividad o volúmenes en el control ampliado. No son transiciones certificadas por independencia de malla. La skewness máxima3,1668 es de contorno, en el espejo cerca del borde posterior: centro de cara (−0,0004587;0,0957200;−0,0172058)m. La interna máxima es0,7381. Su valor global alto no equivale a skewness interna por encima del límite4. Localización exacta y vecindad: resultados/B/localizacion_skewness.json.

## Decisión antes del piloto

No se ejecutó CFD. Se mantuvo el criterio conservador del diagnóstico: además de controles estándar/configurados y tetraedros/pirámides/volúmenes correctos, cobertura total≥95 % y posterior≥90 %, sin otros fallos ampliados salvo concavidad. Son criterios operativos de comparabilidad elegidos para esta prueba, no límites universales del solver ni una validación automática del tratamiento de pared. El intento4 no los cumple (94,01 % y79,32 %). No se atribuye un fallo numérico ya observado a B: no existe todavía una solución CFD.

La pérdida posterior respecto de O (93,35 %→79,32 %) y el aumento local de distancia a pared impiden declarar suficiente comparabilidad sin una revisión adicional. Conservar una malla barata no justifica rebajar retrospectivamente el criterio. Se detuvo la exploración tras cuatro ensayos; no se lanzó la secuencia condicional de piloto/continuación.

Siguiente modificación recomendada: partir otra vez del refinamiento de O (sin caja posterior del intento4) y localizar la terminación de columnas en el borde de la tapa para corregir localmente snap/extrusión. Evitar refinar uniformemente la tapa, que empeoró la cobertura. Mantener STL, altura/expansión y umbrales de calidad; evaluar también distancias y regularidad, no sólo porcentajes. Esa prueba no se ejecuta ahora.

## Coste

Última secuencia de utilidades de mallado y comprobación: 15.58s, pico RSS agregado muestreado 197.4MiB. La generación snappy tomó 13.23s. Límite aplicado por ensayo300s y4GiB; no agotado. Estos tiempos no incluyen el análisis Python posterior. 1.029 veces las celdas de O es sólo un factor aproximado de trabajo por paso, no una previsión de duración CFD: faltan paso temporal, iteraciones y ritmo medidos del nuevo B. Coste real de solver nuevoB:0s; memoria solver:no medida.
