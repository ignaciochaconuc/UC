# Segundo ensayo B: refinamiento tubular del borde

Fecha: 8 de diciembre de 2026. OpenFOAM Foundation 14. Comparación del ensayo 01 con el ensayo 02, ambos exclusivamente de mallado.

**Resultado: reducción clara de celdas y de concavidad, conservando tres capas en el 100 % del área. La validación geométrica global sigue pendiente.** El nuevo auxiliar elimina el refinamiento fino del disco aguas abajo. Mejoran no ortogonalidad máxima y skewness, pero persisten avisos ampliados y empeoran algunos indicadores locales. Se detuvo la ejecución tras este único ensayo; no se ejecutó CFD ni se hicieron nuevas correcciones.

## 1. Cambio autorizado y conservación de entradas

Se copió la preparación del ensayo 01 a `ensayo_02/caso_B`, sin copiar su malla ni sus resultados de ejecución. El STL se conservó byte a byte, así como los campos físicos iniciales, el dominio, los esquemas, las tolerancias y `meshQualityDict`.

El único cambio de la receta de mallado es el auxiliar `anilloPosterior`:

| Entrada | Ensayo 01 | Ensayo 02 |
| --- | --- | --- |
| Geometría auxiliar | Cilindro finito con discos extremos | Superficie tubular `extrudedCircle` sobre círculo cerrado auxiliar |
| Centro de la línea circular | No corresponde | x=−5 mm, radio al eje=95 mm |
| Línea auxiliar | No corresponde | `borde_auxiliar.eMesh`, 256 segmentos cerrados |
| Radio de superficie tubular | No corresponde | 6 mm |
| Distancia de refinamiento nivel 5 | 4 mm al cilindro | 6 mm a la superficie tubular: alcance nominal de unos 12 mm desde la línea |
| Distancia de refinamiento nivel 4 | 10 mm al cilindro | 14 mm a la superficie tubular |

El auxiliar es una ayuda de selección de refinamiento; **no es un STL nuevo del espejo ni un cuerpo añadido al dominio**. El resultado efectivo se comprobó con `cellLevel`, sin asumir que la descripción analítica equivale exactamente a la selección discreta.

Se conservaron exactamente `snapControls` y **todo `addLayersControls`**: tres capas, primer espesor 0,45 mm, expansión 1,2, `mergeFaces false`, buffer de dos celdas, suavizados e iteraciones. `nSmoothDisplacement` no se añadió ni modificó; sigue con el valor efectivo anterior. La superficie de la tapa conserva `level (4 4)` y los refinamientos volumétricos locales se aplican con las mismas reglas de combinación. También permanecen idénticos la caja posterior, refinamiento de estela y `nCellsBetweenLevels=4`.

La diferencia de diccionario completa está en `auditoria/cambio_unico.diff`; `auditoria/preparacion.json` registra las comprobaciones de igualdad. Los archivos y resultados anteriores permanecen intactos.

## 2. Tamaño y cobertura de capas

| Indicador | Ensayo 01 | Ensayo 02 |
| --- | --- | --- |
| Celdas | 228659 | 162744 |
| Puntos | 269014 | 191369 |
| Caras del espejo | 12001 | 9662 |
| Celdas nivel 5 | 101616 | 40367 |

El total de celdas se reduce **28.83 %** y el nivel 5 **60.27 %**.

| Región | 01: ≥1 capa | 02: ≥1 capa | 01: tres capas | 02: tres capas |
| --- | --- | --- | --- | --- |
| Toda la superficie | 100.00% | 100.00% | 100.00% | 100.00% |
| Superficie curva completa | 100.00% | 100.00% | 100.00% | 100.00% |
| Frente x<−20 mm | 100.00% | 100.00% | 100.00% | 100.00% |
| Banda curva posterior x≥−20 mm | 100.00% | 100.00% | 100.00% | 100.00% |
| Tapa posterior | 100.00% | 100.00% | 100.00% | 100.00% |

La cobertura se integra por área desde `nSurfaceLayers`, no solo desde el resumen de snappy. En el ensayo 02, el 100 % del área tiene tres capas: 0 % tiene cero, una o dos. La tapa se identifica por su patch explícito; la banda pertenece al patch curvo y excluye la tapa. La superficie curva completa incluye frente y banda, de modo que esas filas no son regiones independientes que deban sumarse.

El set `addedCells` contiene **28986** celdas, consistente con 9662 caras de pared × tres capas.

### Espesor y distancia real: matiz importante

Los parámetros solicitados son idénticos, pero el algoritmo puede ajustar localmente la solución de extrusión. No se considera suficiente comprobar solo el número de capas.

| Medición | Ensayo 01 | Ensayo 02 |
| --- | --- | --- |
| Mediana centro-pared total [mm] | 0.225228 | 0.225216 |
| Mínimo centro-pared total [mm] | 0.224347 | 0.188779 |
| Mediana centro-pared tapa [mm] | 0.225000 | 0.225000 |
| Área con espesor global de capas reducido | 0 % | 1.233% |
| Fracción de espesor mínima | 1,000 | 0.823345 |

El ajuste de espesor afecta 134 caras, aproximadamente **1.23 % del área**, sin perder ninguna de las tres capas. El espesor total mínimo es 1.3486 mm frente al nominal 1,638 mm. No se ocultó este cambio: la cobertura permanece íntegra, pero la distribución local no es idéntica. No hay y+ nuevo porque no se ejecutó flujo.

## 3. Concavidad: conteos y prueba independiente

Se aplicaron los mismos análisis del diagnóstico anterior: test ampliado oficial y prueba de vértices/aristas originales frente a la envolvente convexa. Esta última confirma no convexidad de la conectividad cuando un vértice o punto medio de una arista de contorno queda dentro del hull más de máx(10⁻¹⁰ m,10⁻⁶L). Las celdas no confirmadas no se declaran convexas de manera exacta.

| Indicador | Ensayo 01 | Ensayo 02 | Cambio |
| --- | --- | --- | --- |
| Marcadas por checkMesh | 9760 | 5934 | -39.20% |
| Marcadas / todas las celdas | 4.268% | 3.646% | Disminuye también la proporción |
| No convexidad confirmada por aristas/vértices | 9516 | 5707 | -40.03% |
| Confirmadas / todas las celdas | 4.162% | 3.507% | Misma tolerancia geométrica |
| Marcadas sin confirmar por esa prueba | 244 | 227 | No certificadas como convexas |

La reducción no se explica solo por tener menos celdas: también disminuye el porcentaje marcado y el porcentaje de no convexidad confirmada. Aun así, las celdas restantes requieren revisión; se conservan sus IDs nativos y medidas por celda.

### Distribución entre niveles

| Interfaz | Marcadas lado grueso: 01 | Marcadas lado grueso: 02 | Reducción |
| --- | --- | --- | --- |
| 0-1 | 768 | 743 | 3.26% |
| 1-2 | 919 | 885 | 3.70% |
| 2-3 | 796 | 745 | 6.41% |
| 3-4 | 2108 | 1753 | 16.84% |
| 4-5 | 5169 | 1760 | 65.95% |

La interfaz 4–5 pasa de **5169 a 1760** avisos: disminución del **65,95 %**, coherente con el objetivo de limitar esa región fina. Las otras interfaces también disminuyen. La diferencia máxima de nivel entre vecinos sigue siendo uno: no aparecen saltos de dos o más niveles en una cara. No hay celdas nivel 5 marcadas por concavidad.

En el ensayo 02 hay 5886 marcadas en interfaces, todas en el lado grueso; las otras 48 están en capas sin contacto directo con una interfaz de `cellLevel`. Por ello la tabla suma 5886 y no las 5934 totales.

![Concavidad entre niveles](figuras/concavidad_interfaces.png)

![Localización comparada](figuras/localizacion_comparada.png)

### Deterioros locales que impiden dar el problema por cerrado

| Indicador local | Ensayo 01 | Ensayo 02 |
| --- | --- | --- |
| Celdas marcadas dentro de addedCells | 24 | 48 |
| Celdas marcadas adyacentes al patch curvo | 8 | 16 |
| Celdas marcadas adyacentes a tapa | 0 | 0 |
| Caras con ángulos cóncavos | 21 | 38 |
| Déficit de volumen frente al hull: mediana [%] | 0.0837 | 0.1111 |
| Déficit frente al hull: p99 [%] | 5.371 | 9.209 |
| Déficit frente al hull: máximo [%] | 14.609 | 18.282 |

Las **48 celdas nuevas marcadas en capas** están cerca de x=−25,4 a −25,1 mm y radio 98,7–99,8 mm. Todas confirman no convexidad por la prueba de aristas/vértices; hay 16 celdas de pared en esa concentración. La tapa no presenta celdas marcadas adyacentes. El número de capas permanece completo, pero ese foco de calidad de extrusión empeora respecto del ensayo 01 y no debe ocultarse.

El déficit de volumen usa una representación de caras no planas trianguladas en abanico; es un indicador complementario, no una certificación CAD. Sus percentiles describen poblaciones de celdas distintas entre ensayos y no demuestran que cada celda haya empeorado. Sí muestran que la severidad de algunos casos restantes no disminuye junto con el conteo global.

## 4. Calidad general y comprobaciones ampliadas

| Indicador | Ensayo 01 | Ensayo 02 |
| --- | --- | --- |
| No ortogonalidad máxima [°] | 63.3282 | 57.0028 |
| No ortogonalidad media [°] | 8.82634 | 8.47794 |
| Skewness máximo | 0.75284 | 0.699335 |
| Aspect ratio máximo | 8.35188 | 8.35188 |
| Determinante mínimo | 0.226795 | 0.15249 |
| Peso de interpolación mínimo | 0.11689 | 0.103806 |
| Planitud mínima de cara | 0.839528 | 0.827373 |
| Relación de volúmenes mínima | 0.0365523 | 0.0410902 |
| Volumen mínimo [m³] | 4.99543e-10 | 7.64372e-10 |

La no ortogonalidad máxima mejora **63,328° → 57,003°** y el skewness **0,75284 → 0,69933**. El determinante, peso de interpolación y planitud mínimos empeoran, aunque permanecen dentro de los mismos umbrales configurados; la relación mínima de volúmenes mejora. No se relajó ningún criterio para conseguir estos resultados.

| Comprobación | Ensayo 01 | Ensayo 02 |
| --- | --- | --- |
| checkMesh estándar | Pasa | Pasa |
| checkMesh -meshQuality | Pasa | Pasa |
| Topología, direccionamiento y conectividad | Pasan | Pasan |
| Volúmenes, pirámides y tetraedros de caras | Pasan | Pasan |
| checkMesh -allGeometry -allTopology | Falla 1 control | Falla 1 control |
| Control ampliado fallido | Concavidad de celdas | Concavidad de celdas |

Se conservaron todos los logs y los sets/superficies de diagnóstico. El retorno 0 de checkMesh no se usa como aceptación automática. No hay un fallo duro de volumen o topología observado, pero la comprobación ampliada sigue sin pasar íntegramente.

La fidelidad de la tapa permanece prácticamente igual: área del patch ≈0,02541754 m² y desviación máxima de puntos respecto de x=0 ≈0,169 mm en ambos. Es un error discreto de snap, no un cambio del STL físico.

## 5. Refinamiento tubular efectivo y coste

![Distribución efectiva de nivel 5](figuras/nivel5_comparacion.png)

El campo `cellLevel` confirma que el nivel 5 dejó de cubrir el disco central aguas abajo. En una ROI fija del fluido, **11≤x≤19 mm y radio<70 mm**, se pasa de 17 472 celdas de nivel 5 a **cero**; el número total de celdas en esa ROI baja a 2216. El nivel 4 de superficie de tapa y la región fina del borde se mantienen. Esta ROI verifica la selección, sin confundirse con una medición de la estela o un resultado CFD.

| Coste medido | Ensayo 01 | Ensayo 02 | Cambio |
| --- | --- | --- | --- |
| Secuencia mallado/comprobación/exportación [s] | 51.07 | 48.27 | -5.49% |
| snappyHexMesh [s] | 41.39 | 41.98 | +1.42% |
| RSS agregado máximo muestreado [MiB] | 453.63 | 339.52 | -25.16% |

Se ahorra **28,83 % de celdas**, **25,16 % del pico RSS muestreado** y **5,49 % del tiempo de la secuencia completa**. El tiempo de snappy por sí solo aumenta 1,42 %; no se atribuye una aceleración de mallado proporcional al número de celdas. El nuevo caso incluye además una lectura estática de diccionario de 0,10 s dentro de su secuencia. Los tiempos son una observación por ensayo, no un benchmark estadístico.

Se respetaron los límites de **300 s y 4 GiB**: la secuencia completa del ensayo 02 duró 48,27 s y el pico fue 339,52 MiB. Se empleó el mismo monitor: muestreo RSS de supervisor y descendientes cada 0,1 s, corte anticipado a 295 s o 3,8 GiB, terminación antes de 300 s y límite adicional de espacio virtual por comando. No se activó ningún corte. Los análisis geométricos posteriores son estáticos y no iniciaron otra etapa de mallado.

No se midió coste CFD ni se promete que el ahorro de tiempo de solver sea 28,83 %: depende del Δt y del trabajo por paso. La longitud mínima de arista cambia de 0,45 a 0,3375 mm, por lo que tampoco debe suponerse que la restricción temporal se relajará automáticamente. No se ejecutó ningún flujo para comprobarlo.

## 6. Dictamen y parada

**El cambio tubular logró su objetivo principal:** reduce claramente tamaño y concavidad, mejora la no ortogonalidad y el skewness, y conserva tres capas sobre toda la superficie, incluida la tapa. El ensayo 02 ofrece un mejor compromiso global respecto del ensayo 01 en esas métricas.

**No se declara resuelta la calidad completa ni se aprueba automáticamente el paso a CFD.** Persisten 5934 avisos, 5707 casos de no convexidad confirmada y un foco local de capas marcado mayor que antes. Las caras cóncavas, la planitud y algunos casos extremos necesitan revisión, aunque no se hayan violado los umbrales estándar. El 100 % de cobertura no compensa esos deterioros locales.

Se detuvo la ejecución tras este único segundo ensayo. No se implementó otra alternativa, no se cambió `nSmoothDisplacement`, no se hicieron ajustes posteriores a la receta, no se regeneraron O/A/C y no se usó el clúster. No hay y+ ni fuerzas de una nueva solución CFD.

Se conservó la malla final y los registros de etapas. No existe una instantánea geométrica separada antes y después de las capas; por ello no se atribuye temporalmente todo el foco residual a snap o contracción sin más evidencia. La comparación controlada sí permite medir el efecto conjunto de cambiar únicamente la selección auxiliar.

## Archivos entregados

- `caso_B/constant/polyMesh/`: nueva malla, niveles y sets de calidad.
- `caso_B/constant/geometry/`: STL idéntico y línea auxiliar nueva `.eMesh`.
- `caso_B/logs/`: comandos, controles estándar/ampliados y recursos por etapa.
- `resultados/comparacion_ensayos.json` y `comparacion_resumen.csv`: tablas y cambios relativos.
- `resultados/celdas_localizadas.csv`: IDs nativos, localización y pruebas de convexidad.
- `resultados/malla_y_capas.json`, `distancias_nuevas.csv` y `reduccion_espesor.json`: cobertura y geometría real de primera celda.
- `resultados/cruces.json`: distribución entre niveles y peores casos.
- `figuras/`: comparaciones efectivas de nivel 5 y concavidad.
- `auditoria/`: cambio único, hashes de entradas, comandos, consumo y verificación final.
