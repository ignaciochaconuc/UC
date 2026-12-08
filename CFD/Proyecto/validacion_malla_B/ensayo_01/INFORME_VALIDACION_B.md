# Validación de la malla B: ensayo 01

Fecha: 8 de diciembre de 2026. OpenFOAM Foundation 14. Caso nuevo: `caso_B/`.

**Resultado: mejora efectiva de las capas y de la representación de la tapa, pero validación global de calidad pendiente. No recomiendo todavía continuar con el solver CFD.** Se obtuvieron tres capas sobre toda la superficie, sin relajar los umbrales configurados. Sin embargo, la no ortogonalidad máxima aumentó y el test ampliado mantiene concavidad positiva; el problema completo de mallado no queda resuelto.

## Alcance autorizado y recursos

Se ejecutaron únicamente `blockMesh`, `snappyHexMesh`, tres variantes de `checkMesh` y una exportación VTK de campos de capas existentes con `-noFunctionObjects`. No se ejecutó solver CFD, no se recalculó y+, no se usó el clúster y no se regeneraron O/A/C. No hubo un segundo intento de mallado.

La entrada fue una copia byte a byte del caso revisado B en `revision_mallado_y_coste/casos_mallado/B`. El STL con regiones ya preparado se copió **sin alterarlo**; no se generó ni modificó ningún STL. Las dos etapas anteriores y sus resultados permanecen intactos.

| Etapa | Tiempo real [s] | RSS agregado máximo [MiB] | Resultado |
| --- | --- | --- | --- |
| blockMesh | 0.21 | 63.0 | Terminó normalmente |
| snappyHexMesh | 41.39 | 453.6 | Terminó normalmente |
| checkMesh  | 2.07 | 201.4 | Terminó normalmente |
| checkMesh -meshQuality | 2.47 | 201.4 | Terminó normalmente |
| checkMesh -allGeometry -allTopology -writeSets -writeSurfaces | 4.10 | 383.8 | Terminó normalmente |
| foamToVTK | 0.82 | 278.3 | Terminó normalmente |

La secuencia completa duró **51.07 s** y el máximo muestreado fue **453.6 MiB**, por debajo de los límites de 300 s y 4 GiB. El monitor agregó RSS del proceso supervisor y sus descendientes, con muestreo cada 0,1 s; pudo contar memoria compartida varias veces. Se configuró además un límite de espacio virtual de 4 GiB por comando. Había parada anticipada a 295 s o RSS de 3,8 GiB para dejar margen de terminación antes del límite; no se activó ninguna parada. La lectura y comparación posteriores son análisis estáticos, sin nueva generación de malla.

## Tamaño y cobertura real de capas

| Indicador | B anterior | B nueva |
| --- | --- | --- |
| Celdas | 56762 | 228659 |
| Puntos | 65522 | 269014 |
| Caras sobre el espejo | 1528 | 12001 |
| Capas solicitadas | 3 | 3 |
| Primer espesor solicitado [mm] | 0,450 | 0,450 |
| Expansión | 1,2 | 1,2 |

El número de celdas aumentó por un factor **4.03**. La nueva malla tiene 9461 caras en `espejo_frente` y 2540 en `espejo_posterior`.

| Región | Antes: ≥1 capa | Ahora: ≥1 capa | Antes: 3 capas | Ahora: 3 capas |
| --- | --- | --- | --- | --- |
| Toda la superficie | 58.26% | 100.00% | 47.80% | 100.00% |
| Superficie curva completa | 77.03% | 100.00% | 63.21% | 100.00% |
| Frente, x<−20 mm | 100.00% | 100.00% | 84.37% | 100.00% |
| Banda curva posterior, x≥−20 mm | 8.43% | 100.00% | 0.00% | 100.00% |
| Cara posterior | 0.00% | 100.00% | 0.00% | 100.00% |

Estas coberturas se integran por **área de caras** del campo `nSurfaceLayers`, no por cantidad de caras ni por el resumen del log de snappy. Las regiones se solapan: la superficie curva completa incluye frente y banda posterior.

En la malla anterior, que tenía un único patch, se identificó la tapa por x≈0. En la nueva se utiliza el patch explícito `espejo_posterior`, incluso donde snap deja sus puntos ligeramente fuera de x=0. La banda se toma solo dentro de la superficie curva, excluyendo la tapa. Esta distinción evita presentar como tapa únicamente su parte perfectamente plana.

Distribución del área total según capas efectivamente obtenidas:

| Capas obtenidas | B anterior: área | B nueva: área |
| --- | --- | --- |
| 0 | 41.743% | 0.000% |
| 1 | 5.242% | 0.000% |
| 2 | 5.214% | 0.000% |
| 3 | 47.801% | 100.000% |

En todas las regiones nuevas, la distribución es 0 % con cero/una/dos capas y 100 % con tres. La media por área es exactamente tres capas. El set nativo `addedCells` contiene 36 003 celdas, coincidente con 12 001 caras de pared × 3 capas. El campo `thickness` informa 1,638 mm y `thicknessFraction` es 1 en todas las caras; las distancias geométricas se comprobaron de forma independiente abajo. `thickness` y `thicknessFraction` se conservaron en los VTK para auditar también el espesor, sin interpretar la sola cobertura como validación.

![Capas sobre el perfil](figuras/capas_perfil.png)

![Capas sobre la tapa](figuras/capas_cara_posterior.png)

## Distancia real del centro de la primera celda a la pared

Se calcularon los centroides volumétricos de las celdas nativas a partir de puntos, caras, owner y neighbour. La distancia se proyectó sobre la normal de cada cara de pared y los percentiles se ponderaron por área. No se confundió primer espesor solicitado de 0,45 mm con distancia al centro: el valor nominal de esta última es 0,225 mm.

| Región | Antes: mediana [mm] | Nueva: mediana [mm] | Nueva: p95 [mm] | Nueva: mínimo–máximo [mm] |
| --- | --- | --- | --- | --- |
| Toda la superficie | 0.225091 | 0.225228 | 0.225584 | 0.224347–0.226264 |
| Superficie curva | 0.224931 | 0.225257 | 0.225684 | 0.224347–0.226264 |
| Cara posterior | 3.275098 | 0.225000 | 0.225169 | 0.225000–0.225492 |

La distancia mediana en la tapa pasó de **3.275 mm a 0.225 mm**: se elimina la región extensa de celdas de pared sin capas. En el conjunto nuevo, las distancias son muy uniformes, entre 0.224347 y 0.226264 mm.

La extensión geométrica de la primera celda en la dirección normal (`normal_span`, que no es idéntica al espesor de una columna ideal) tiene mediana 0.453151 mm y p95 0.492318 mm; en la tapa, mediana 0.450000 mm.

**No existe un y+ nuevo.** La recuperación de la distancia normal hace más razonable el tratamiento de pared previsto, pero el y+ también depende del esfuerzo cortante de la solución. Los y+ antiguos no se trasladan a la nueva malla ni se promete un valor nuevo sin ejecutar flujo.

## Calidad geométrica: mejoras y deterioros

No se relajó ningún umbral respecto de la configuración revisada autorizada. El criterio de aceptación no se deduce del código de retorno: `checkMesh` devolvió 0 incluso cuando su comprobación ampliada informó un fallo.

| Indicador | B anterior | B nueva | Lectura |
| --- | --- | --- | --- |
| No ortogonalidad máxima [°] | 45.908 | 63.328 | Empeora; límite configurado 65° |
| No ortogonalidad media [°] | 7.312 | 8.826 | Empeora |
| Skewness máximo | 0.689398 | 0.752840 | Empeora ligeramente; pasa umbral |
| Aspect ratio máximo | 12.318 | 8.352 | Mejora |
| Determinante mínimo | 0.016671 | 0.226795 | Mejora |
| Peso de interpolación mínimo | 0.050897 | 0.116890 | Mejora |
| Relación de volúmenes mínima | 0.035507 | 0.036552 | Mejora ligeramente |
| Planitud de cara mínima (1=plana) | 0.890136 | 0.839528 | Empeora |
| Volumen mínimo [m³] | 1.481349e-08 | 4.995433e-10 | Positivo; menor por refinamiento |
| Área de cara mínima [m²] | 1.185394e-06 | 4.373288e-07 | Positiva; menor por refinamiento |
| Caras con ángulos cóncavos | 16 | 21 | Persisten |
| Celdas marcadas cóncavas | 2433 | 9760 | Ver clasificación abajo |

En ambas mallas pasan los controles estándar y los umbrales configurados, y pasan volúmenes, pirámides y tetraedros de caras. La comprobación ampliada `-allGeometry -allTopology` **falla un control en ambas**: concavidad de celdas. No se detectaron otros fallos ampliados.

### Concavidad: no basta con contar celdas

| Diagnóstico de concavidad | B anterior | B nueva |
| --- | --- | --- |
| Celdas marcadas | 2433 | 9760 |
| Fracción del total | 4.286% | 4.268% |
| Casi coplanares, |cos|≤10⁻⁵ | 752 | 572 |
| Concavidad positiva, cos>10⁻⁵ | 1681 | 9188 |
| Fracción positiva del total | 2.961% | 4.018% |
| Celdas marcadas dentro de addedCells | 152 | 24 |
| Celdas marcadas adyacentes al espejo | 76 | 8 |
| Coseno positivo máximo | 0.046346 | 0.094001 |
| Distancia positiva máxima asociada [mm] | 0.485541 | 0.204691 |

La clasificación reproduce la geometría del test de planos de caras con un umbral auxiliar; **no sustituye ni cambia el test oficial**. Los avisos casi coplanares disminuyen, pero las celdas con concavidad positiva aumentan en número y proporción. Por eso sería incorrecto concluir que la concavidad mejoró solo porque su fracción total apenas cambió o porque el desplazamiento dimensional máximo se redujo con el refinamiento.

La concavidad asociada directamente a las capas sí disminuye: solo 24 de las 9760 celdas marcadas pertenecen al set `addedCells` y ocho son adyacentes al espejo. Esto orienta la siguiente revisión hacia el cuerpo de la malla y las transiciones de refinamiento/snap, además de los casos residuales de pared. No prueba por sí solo qué etapa generó cada defecto: habría que aislar etapas en un ensayo futuro autorizado. Se conservan `concaveCells`, `concaveFaces`, sus superficies VTK y un CSV con la clasificación por celda.

### Fidelidad de la tapa y geometría de entrada

| Área de tapa [m²] | Valor | Diferencia respecto del STL |
| --- | --- | --- |
| STL | 0.025436682 | Referencia |
| Malla anterior, caras x≈0 | 0.022699120 | -10.762% |
| Malla nueva, patch posterior | 0.025417537 | -0.075% |

La representación de la tapa mejora notablemente. No obstante, el patch posterior nuevo presenta una desviación máxima de sus puntos respecto de x=0 de **0.169 mm**, localizada dentro de la discretización del patch. No se ha impuesto una tapa matemáticamente plana a la malla ni se debe ocultar ese error de snap. La geometría STL sigue siendo exactamente la de entrada; la desviación pertenece únicamente a la malla. La definición anterior de tapa por coordenada omite su zona redondeada por snap, mientras que el nuevo patch la incluye: las áreas son indicadores de fidelidad y no una prueba exacta de error en toda la proyección frontal.

## Dictamen y siguiente paso, sin ejecución

- **Efectivo:** tres capas reales en toda la superficie, incluida tapa y banda; primera distancia normal prácticamente nominal; mejor representación de tapa, determinante, peso de interpolación y aspect ratio.
- **Pendiente y relevante:** mayor no ortogonalidad, peor planitud mínima y concavidad positiva persistente y más frecuente. La mejora de cobertura no compensa estos defectos ni valida Spalding o y+.
- **Adecuación para continuar:** apta como ensayo conservado para diagnosticar y revisar el mallado; **no aprobada todavía como malla de la comparación aerodinámica ni para pasar al solver en esta etapa**.

La siguiente intervención debería localizar los peores casos en los sets, separar calidad tras castellated/snap/capas y corregir transiciones o ajuste sin relajar umbrales. No se hizo ese segundo ensayo ni se alteraron de nuevo los diccionarios. Si después se autoriza un piloto CFD, deberá comprobarse y+ real y coste sobre la malla finalmente aceptada; la estimación de la malla antigua no es transferible sin medirla.

**Ejecución detenida tras esta prueba.** No se ejecutaron otras mallas, simulaciones CFD ni la extensión propuesta para O.

## Archivos y trazabilidad

- `caso_B/constant/polyMesh/`: nueva malla completa y sets de calidad.
- `caso_B/logs/`: logs de cada comando y muestreo de tiempo/RSS.
- `caso_B/VTK/`: malla y campos de capas exportados, sin campos de una nueva solución de flujo.
- `resultados/comparacion.json`: métricas completas de ambas mallas y clasificación por regiones.
- `resultados/distancias_nuevas.csv`: distancia por cara de pared y celda nativa; JSON con estadísticas.
- `resultados/concavidad_nueva.csv`: diagnóstico geométrico de cada celda marcada.
- `auditoria/ejecucion.json`: comandos exactos, consumo y terminación.
- `auditoria/entradas_sha256.json` y `verificacion_final.json`: conservación de entradas y resultados anteriores.
- `auditoria/analisis_por_coordenada_inicial/`: primera versión del análisis conservada; el informe definitivo usa patches explícitos para la tapa nueva. No corresponde a otro mallado.

El lector de logs tuvo inicialmente un error de formato al interpretar un número seguido de punto; se corrigió únicamente el parser, conservando el log del error. No se repitió ningún comando de generación o comprobación por ese motivo.
