# Ensayo único de simplificación de B: resultado y decisión

Se obtuvo una malla de **146,806 celdas** frente a 162,744: reducción de **9.79 %**. **No se alcanzó el objetivo orientativo de 70.000–90.000**. Se mantuvieron el nivel superficial mínimo 4, las tres capas y los refinamientos prescritos de estela; no se forzó el recuento rebajando esos controles. No se declara equivalencia ni validación CFD.

## Alcance y límites

Un solo blockMesh y un solo snappyHexMesh, seguidos de checkMesh estándar/configurado/ampliado, medición de capas, análisis de concavidad y prueba independiente de aristas/vértices frente a envolvente convexa. La secuencia principal consumió **73.23 s**; los cálculos extra nativos, **4.79 s activos**. Todos los procesos geométricos terminaron antes de **228.59 s desde el inicio**, incluyendo el intervalo de preparación de ese análisis, dentro de 300 s. Máximo RSS agregado observado: **652.10 MiB**. No se agotaron límites. No se ejecutó CFD ni se utilizó el clúster.

La geometría física STL y sus dimensiones permanecen idénticas byte a byte. También se conservaron la malla base, dominio, condiciones físicas/de borde, SST, tratamiento Spalding de pared, esquemas, tolerancias, snap y extrusión. Sólo se modificaron cuatro selecciones volumétricas; [diferencias exactas](auditoria/cambios.diff). Los diccionarios originales y los resultados previos se verifican por SHA-256.

## Refinamiento y objetivo de coste

El tubo de nivel 5 pasó de radio efectivo 12 a 6 mm; el de nivel 4 de 20 a 12 mm. Se conserva la misma circunferencia auxiliar y el mismo STL. La envolvente posterior de nivel 4 pasó de una caja x=[−25;15] mm, y/z=±115 mm a un cilindro **inside**, x=[−16;5] mm y radio 105 mm. No usa distancia a un cilindro cerrado ni vuelve a crear el disco lejano de nivel 5 del ensayo histórico. Las bandas al STL pasaron de (8 mm,4)/(35 mm,3)/(55 mm,2) a (3 mm,4)/(20 mm,3)/(40 mm,2). nCellsBetweenLevels=4 permanece intacto.

![Distribución del refinamiento](figuras/distribucion_refinamiento.png)

| Nivel | B anterior | B simplificada |
| --- | --- | --- |
| 0 | 19284 | 19308 |
| 1 | 9076 | 8940 |
| 2 | 21268 | 21080 |
| 3 | 14106 | 12914 |
| 4 | 58643 | 52916 |
| 5 | 40367 | 31648 |

La estela cercana mantiene nivel 2 hasta x=0,65 m y y/z=±0,14 m; la lejana nivel 1 hasta x=1,3 m y y/z=±0,20 m. Esto conserva los controles de resolución, **no una malla punto a punto idéntica**: cambian las transiciones procedentes del cuerpo. En las máscaras cilíndricas de comparación, la estela cercana pasa de 12.028 a 11.980 celdas y la lejana permanece en 3.192.

El ahorro se concentra alrededor de las envolventes del cuerpo/borde (108.224→95.914 celdas); el resto fuera de cuerpo y estelas pasa de 39.300 a 35.720. Los niveles 4/5 aún suman 84.564 celdas. Esto explica por qué recortar sólo refinamiento auxiliar no aproxima el total a O. Una reducción mucho mayor exigiría revisar de nuevo superficie/transiciones o la distribución de la malla base, con otra validación; no se hizo un segundo ensayo.

## Calidad: mejoras y deterioros

| Indicador | B anterior | B simplificada |
| --- | --- | --- |
| Celdas | 162744 | 146806 |
| No ortogonalidad máxima (°) | 57.00283 | 52.207917 |
| No ortogonalidad media (°) | 8.4779417 | 8.6076818 |
| Skewness máximo | 0.69933457 | 0.64850211 |
| Aspect ratio máximo | 8.3518809 | 8.3495173 |
| Volumen mínimo (m³) | 7.6437201e-10 | 5.6292807e-10 |
| Determinante mínimo | 0.1524902 | 0.28649427 |
| Peso mínimo de interpolación | 0.10380629 | 0.11435109 |
| Razón mínima de volúmenes | 0.041090202 | 0.045560113 |
| Planitud mínima | 0.82737271 | 0.87727143 |
| Caras con aviso de concavidad | 38 | 120 |
| Celdas marcadas por concavidad | 5934 | 5140 |

| No convexidad confirmada | B anterior | B simplificada |
| --- | --- | --- |
| Celdas | 5707 | 4936 |
| Porcentaje del total | 3.5067345 | 3.3622604 |
| Máxima profundidad de arista interior (mm) | 0.36551156 | 0.4529267 |
| Percentil 95 déficit relativo de volumen | 0.0090271944 | 0.011094672 |

Ambas pasan checkMesh estándar y criterios configurados; ambas fallan el chequeo ampliado por concavidad de celdas. La nueva pasa volúmenes, pirámides y tets de cara, con no ortogonalidad <65° y skewness dentro de los límites originales. Los 120 avisos de caras tienen un ángulo cóncavo máximo de 26,06°; no se borran porque el chequeo estándar pase. Hay menos celdas no convexas, pero empeoran el volumen mínimo, el recuento de caras cóncavas y algunos extremos de no convexidad. **La mejora no es uniforme.**

La confirmación topológica usa aristas/vértices interiores al hull con tolerancia max(1e−10 m,1e−6 L), igual a la anterior y sin elegir diagonales de caras no planas. No equivale al aviso de checkMesh por planos de cara: son 4.936 confirmadas entre 5.140 marcadas. Todas las marcadas tocan una transición de nivel; 5.116 están fuera de addedCells y 24 en capas (antes 5.886 y 48). Los datos por celda están en [celdas_localizadas.csv](resultados/celdas_localizadas.csv).

## Capas y tratamiento de pared

| Región | Cobertura anterior (%) | Cobertura nueva (%) | Tres capas anterior (%) | Tres capas nueva (%) |
| --- | --- | --- | --- | --- |
| total | 100 | 100 | 100 | 100 |
| superficie_frontal_curva | 100 | 100 | 100 | 100 |
| frente_x_menor_menos20mm | 100 | 100 | 100 | 100 |
| banda_posterior | 100 | 100 | 100 | 100 |
| cara_posterior | 100 | 100 | 100 | 100 |

Parámetros sin cambios: primera capa nominal 0,45 mm, expansión 1,2 y tres capas; total nominal 1,638 mm. El espesor total informado por layerFields tiene media por área 1,637650 mm y mínimo 1,348640 mm en la anterior; en la nueva informa 1,638000 mm en toda el área. Esta medida se distingue de la comprobación geométrica independiente del centro de la primera celda.

| Distancia normal centro de primera celda–pared (mm) | B anterior | B simplificada |
| --- | --- | --- |
| Mínima | 0.18877913 | 0.22434773 |
| Media por área | 0.22515499 | 0.22520121 |
| Máxima | 0.22626338 | 0.22626663 |

En la cara posterior la media geométrica es 0,225019→0,225018 mm. No se ha reducido la distancia nominal a pared para bajar celdas ni cambiado la ley de pared. **El y+ nuevo no está disponible:** conservar distancia y BC no garantiza el mismo y+, esfuerzo cortante o error. El span geométrico medido en los CSV no es el espesor de una columna ideal de tres capas.

## Resolución superficial y fidelidad geométrica

| Parche | Caras anterior | Caras nuevas | Mediana √área anterior (mm) | Mediana √área nueva (mm) | Máxima distancia de vértice a STL anterior/nueva (mm) |
| --- | --- | --- | --- | --- | --- |
| espejo_frente | 7122 | 6600 | 2.3695259 | 3.0354495 | 0.159736 / 0.0972189 |
| espejo_posterior | 2540 | 2408 | 3.7140411 | 3.7396586 | 3.23905e-15 / 3.84892e-15 |

Aunque el mínimo superficial siga siendo nivel 4, reducir el volumen de nivel 5 cambia la resolución tangencial local y las caras del cuerpo. **No es sólo eliminación de celdas lejanas.** La mediana √área del frente aumenta; no se declara equivalencia de resolución o precisión. La pertenencia al parche posterior discretizado puede incluir puntos del borde redondeado: su desviación máxima respecto de x=0 es 0,168973→0,159451 mm; eso no es modificación del STL físico.

## Coste estimado: escenarios, no CFD nuevo

A igual Δt, velocidad e iteraciones, el modelo lineal por celdas da razón de coste **0.9021** (ahorro 9.79 %). La longitud geométrica mínima 2V/Σárea pasa de **0.206448 a 0.231023 mm**, pese al menor volumen mínimo. Si ese cociente se trasladara favorablemente al Δt, el coste sería 0.8061 (ahorro 19.39 %). **No es un cálculo del Courant con velocidades reales ni una predicción fiable de Δt.** Los nuevos mínimos de volumen tampoco permiten afirmar, por sí solos, que Δt empeore.

Calibrando con la campaña anterior de B y su último tramo, un cálculo lineal de 0→0,15 s arroja escenarios del orden de **3.57–4.52 horas con 4 MPI**. Es planificación condicionada; no un intervalo de confianza ni resultados físicos extrapolados. La estimación del piloto 0→0,002 s es **5.29–5.91 min** bajo los mismos supuestos. No se promete completar B localmente en 45 min. [Supuestos y cálculos](resultados/coste_estimado.json).

**Coste de reiniciar con otra malla:** la anterior ya tiene un estado válido en 0.0222275810711 s. En un modelo con igual coste por unidad de tiempo físico, iniciar la simplificada desde cero exige ahorrar al menos **14.82 %** para compensar ese avance. El recorte de celdas de 9,79 % no alcanza ese umbral: bajo Δt constante, completar la nueva desde cero sería aproximadamente **5.90 % más caro** que continuar la anterior. Incluso el escenario geométrico favorable sólo daría alrededor de **5.37 % de ahorro neto**. No son tiempos medidos: muestran por qué el beneficio debe comprobarse y por qué no se deben ignorar los resultados ya calculados.

## Piloto preparado y recomendación

La calidad estática permite **proponer un piloto exploratorio con advertencias**, no validar CFD ni sustituir definitivamente B_162744. Está preparado un caso independiente en `piloto_preparado/casos/B/`, con la nueva malla copiada, campos uniformes originales, misma física, esquemas y controles de Courant/residuos/continuidad/no finitos/fuerzas. Propuesta pendiente: 0→0,002 s, cuatro MPI, 10 min máximos de solver y 4 GiB RSS agregado. **No está autorizado ni ejecutado.** El ejecutor por defecto sólo muestra el plan; para CFD exige una autorización posterior registrada y no existe ese archivo habilitante.

**Decisión:** conservar esta malla como candidata para medir coste/estabilidad en un piloto, pero **no la usaría todavía para sustituir la anterior y completar B**. Reduce sólo 9,79 % las celdas y el beneficio real de Δt es desconocido; el ahorro previsto sigue siendo modesto. Primero hay que comprobar tiempo por paso, Δt, Co espacial, fuerzas, y+ y estabilidad en el piloto autorizado por separado. Si no demuestra una ventaja suficiente, no justificaría reemplazar la malla anterior por coste. No se hicieron nuevos ajustes automáticos para forzar 70.000–90.000.

La simulación anterior de B hasta 0,0222275810711 s corresponde a otra malla. Sus campos **no se copian** a esta ni se concatenan las curvas Cd como una reanudación. El piloto propuesto inicia desde las condiciones uniformes originales; para aprovechar estados previos mediante interpolación haría falta un procedimiento y validación independientes.

## Conservación

La malla de 162.744 celdas y todos los CFD anteriores permanecen en sus rutas originales. Esta entrega usa `caso_B/` para el único ensayo de mallado y `piloto_preparado/` para el futuro piloto. Se conservan todos los registros y diagnósticos. [Comparación JSON](resultados/comparacion.json), [tabla CSV](resultados/comparacion.csv), [validación y recursos](auditoria/ejecucion.json), [cálculos extra acotados](auditoria/extra_recursos.json) y [verificación final](auditoria/verificacion_final.json). El manifiesto SHA-256 cubre la entrega. **Sin CFD, sin clúster y sin otra regeneración.**
