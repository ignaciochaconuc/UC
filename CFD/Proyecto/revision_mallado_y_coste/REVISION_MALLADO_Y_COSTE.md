# Revisión de mallado y coste del espejo original

Fecha: 8 de diciembre de 2026. Etapa independiente de `exploracion_geometrias`. Se conservaron sus geometrías, mallas, campos, coeficientes y registros sin modificaciones.

**Se corrigieron las configuraciones del mallado; la mejora de la malla B no se declara conseguida hasta regenerarla y medirla.** Esta entrega comprende diagnóstico estático de las cuatro mallas existentes, cuatro configuraciones comunes revisadas, superficies multirregión verificadas y una estimación de coste para O. No se ejecutó CFD ni se utilizó el clúster. La regeneración volumétrica de B está pendiente de autorización solicitada por separado.

## Qué falló en B y qué debemos corregir

La cobertura anterior era 58,26 % del área con al menos una capa y 47,80 % con las tres solicitadas. La cara posterior plana no tenía ninguna capa. El log muestra que en la primera iteración se intentó añadir el 100 % de las celdas de capa y se detectaron **192 caras con calidad de tetraedros inferior a 10⁻¹⁵**; en iteraciones posteriores aparecen violaciones de peso de interpolación y twist. El algoritmo retira extrusiones para proteger la calidad y termina sin esas caras ilegales, pero con grandes regiones sin capas. No era simplemente falta de iteraciones: el proceso terminó al estabilizar la extrusión, en la iteración 16.

La extracción de aristas de B produjo **cero aristas**. Por tanto, `features { level 4; }` no refinó su borde liso, mientras que las aristas reales de otras geometrías sí podían activar ese refinamiento. Aplicar la misma entrada nominal no había producido la misma resolución local efectiva. El nivel superficial 3 daba ≈7,5 mm frente a un arco de radio 10 mm y longitud ≈15,7 mm: apenas unas dos celdas a lo largo del arco.

Al separar las muestras por coordenada x se localiza mejor el problema:

| Zona B anterior | Cobertura ≥1 capa | y+ medio por área | Área con y+>300 |
| --- | --- | --- | --- |
| frente | 100.00% | 39.56 | 0.00% |
| borde | 8.43% | 373.54 | 42.99% |
| posterior | 0.00% | 90.53 | 0.00% |

Las zonas son frente x<−20 mm, banda posterior −20≤x<0 mm y tapa x≈0; la banda incluye parte de la transición, no representa exactamente solo el arco. Los valores elevados de y+ se concentran en esa banda, **no en toda la tapa**. La tapa sin capas tiene distancia centro-pared mediana 3,28 mm, unas 14,6 veces la nominal de 0,225 mm; en la banda hay centros aún más alejados. Los y+ son del arranque a 0,002 s y no permiten fijar todavía una condición de pared validada.

La tapa plana representada por la malla tenía área 0,0226991 m² frente a 0,0254367 m² del STL: ≈10,8 % de diferencia en la zona estrictamente plana. Es un indicador de mala representación de la transición; no se confunde con un error del 10,8 % en toda el área frontal proyectada.

![Diagnóstico de pared B](figuras/B_pared_anterior.png)

## Revisión de la concavidad de O, A, B y C

Se leyeron los sets nativos `concaveCells` y `addedCells`, el owner/neighbour y la geometría de caras; las subdivisiones VTK se agregaron por `cellID` para evitar duplicar el número de celdas. Se recalculó el criterio de planos de caras empleado por Foundation 14.

El test oficial marca una celda si encuentra centros de caras con coseno firmado >−10⁻⁶: **incluye pares de caras coplanares**. Se distinguieron casos casi coplanares (|coseno|≤10⁻⁵) de concavidad positiva >10⁻⁵. El umbral auxiliar solo clasifica el aviso; no relaja ni sustituye `checkMesh`.

| Caso | Set concaveCells | % celdas | Casi coplanares | Concavidad positiva | En addedCells | Adyacentes al espejo |
| --- | --- | --- | --- | --- | --- | --- |
| O | 3615 | 5.35 | 1147 | 2468 | 584 | 300 |
| A | 3585 | 5.32 | 1072 | 2513 | 584 | 296 |
| B | 2433 | 4.29 | 752 | 1681 | 152 | 76 |
| C | 3376 | 5.07 | 1088 | 2288 | 616 | 312 |

**Los avisos no son todos inocuos ni proceden exclusivamente de las capas.** La mayoría de las celdas marcadas queda fuera del set de celdas añadidas en la extrusión. Hay concentraciones alrededor del cuerpo y en la estela/transiciones de refinamiento. La localización no demuestra por sí sola qué etapa originó cada defecto; para aislarlo se deberán comparar mallas anteriores y posteriores a snap/capas.

| Caso | Máximo coseno positivo | Máxima distancia positiva asociada [mm] | Marcadas en caja cercana al cuerpo | Marcadas en caja de estela |
| --- | --- | --- | --- | --- |
| O | 0.22243 | 1.320 | 1858 | 888 |
| A | 0.22265 | 1.321 | 1877 | 888 |
| B | 0.04635 | 0.486 | 696 | 900 |
| C | 0.22590 | 1.296 | 1996 | 532 |

Caja cercana: −0,15<x<0,05 m y radio<0,15 m. Caja de estela: 0,05≤x<1,3 m, |y|,|z|<0,2 m. Las distancias son las del par que maximiza el coseno por celda y su máximo agregado; no son un índice universal de error del solver. Se conservan CSV por celda con posición, clasificación, volumen y Co final y [figuras de localización](figuras/O_concavidad.png) para las cuatro mallas.

La calidad estándar, volúmenes, pirámides y tetraedros pasaban en la etapa anterior, pero la comprobación ampliada fallaba en los cuatro casos. No se declaran aptos para comparación cuantitativa por haber terminado las pruebas CFD.

## Configuración revisada, todavía pendiente de mallar

En `casos_mallado/O,A,B,C` se mantienen **idénticos** física, dominio, campos iniciales, URANS SST, Spalding, PIMPLE, esquemas, tolerancias, Aref y umbrales de calidad. La revisión del mallado es común a los cuatro diseños:

| Cambio | Motivo y límite |
| --- | --- |
| STL con regiones `frente` y `posterior` | Identifica y permite medir/tratar la tapa separadamente. Se conservan exactamente los mismos triángulos y coordenadas; no se modifica la geometría física. |
| Superficie nivel 4 ≈3,75 mm | Mejora la representación del cuerpo y tapa; antes era nivel 3. |
| Banda posterior explícita y cilindro auxiliar con distancia nivel 5 ≈1,875 mm | Refina la transición independientemente de que exista una arista extraíble. El cilindro **solo dirige el refinamiento**, no es un sólido del dominio. El arco B tendría nominalmente unas ocho celdas a lo largo; debe medirse su representación real. |
| Refinamiento por distancia y `nCellsBetweenLevels=4` | Extiende la resolución próxima y distribuye las transiciones con mayor separación entre niveles. No garantiza por sí solo convexidad. |
| Snap: más suavizado/resolución e iteraciones, tolerancia 1,5 | Busca mejor ajuste sin permitir desplazamientos mayores. Hay que comprobar fidelidad y calidad resultantes. |
| `mergeFaces false` durante capas | Evita la fusión previa de caras sobre la misma superficie curva, una fuente posible de caras difíciles de extruir. Es una hipótesis de corrección, no una causa probada de todos los defectos. |
| Más suavizado de normales/espesores, recorrido medial 30 y buffer de 2 celdas | Hace más gradual la terminación de capas; puede reducir cobertura cerca de aristas. Se prioriza calidad. |
| Primer espesor 0,45 mm, 3 capas, expansión 1,2 | Se conserva la estrategia de pared; no se adelgazan/inflan capas para aparentar una solución de y+. |
| Sin relajación de umbrales | Permanecen no ortogonalidad≤65°, skewness interno≤4 y límite≤20, minTetQuality≥10⁻¹⁵, minFaceWeight≥0,05, minDeterminant≥0,001, minVolRatio≥0,01. `nRelaxedIter` coincide con el máximo de iteraciones. |

La tapa y el frente tienen el mismo modelo y espesor solicitado. En B su unión es tangente: `geometricTestOnly yes` evita convertir la nueva etiqueta de región en una arista física artificial. Que B siga teniendo cero aristas geométricas sería normal; el refinamiento nuevo ya no depende de ellas. O, A y C conservan sus aristas reales. Se verificó que las condiciones `espejo.*` y las funciones de fuerzas incluyen ambos patches.

La reetiquetación se comprobó con igualdad exacta de las coordenadas y orden orientado de cada faceta, tras reagruparlas. Los cuatro STL pasan `surfaceCheck -checkSelfIntersection`; todos los diccionarios expanden sin error con Foundation 14 y se extrajeron sus aristas. Esto **no verifica la generación volumétrica ni el consumo real**.

### Validación necesaria y coste de mallado

Propuesta inicial: regenerar **solo B**, con presupuesto orientativo de 1–5 min, corte a los 300 s, RSS agregado máximo 4 GiB, reserva de RAM 3 GiB y objetivo máximo 350 000 celdas. El rango de 150–350 mil celdas es de planificación, no un resultado ni un máximo garantizado por snappy durante la extrusión. Se detiene si supera recursos; se conservan los datos. Las mallas anteriores tardaron 15–22 s con 57–68 mil celdas, pero el nuevo nivel 5 y las capas pueden encarecer mucho esa cifra.

El script preparado `scripts/mallar_B.py` **no se ha ejecutado**. No contiene ningún solver CFD. Después del mallado deben revisarse:

1. `checkMesh`, `-meshQuality` y `-allGeometry -allTopology` completos, sin aceptar automáticamente los fallos de concavidad por su retorno 0. Si persisten, separar coplanaridad de concavidad positiva y aislar su origen por etapas antes de decidir otro cambio.
2. Cobertura por área total, frente, banda y tapa; objetivo de revisión ≥95 % en cada zona, con predominio de las tres capas y sin una región extensa desconectada. Es un criterio de trabajo propuesto, no una garantía ni sustituto de los controles geométricos.
3. Espesor real, distancia centro-pared, forma de las celdas y área/fidelidad de la tapa. La cobertura no compensa un deterioro geométrico.
4. **No hay y+ nuevo sin CFD.** Con igual esfuerzo cortante, recuperar la distancia normal nominal reduciría el y+, pero el esfuerzo cambia con el flujo y no puede prometerse un factor exacto. Se comprobará solo tras autorizar un piloto.

Si B mejora sin sacrificar calidad, aplicar y verificar la misma estrategia en O/A/C. No comparar B remallado contra O/A/C antiguos como si la resolución fuese equivalente. Si el ensayo no cumple, conservarlo como iteración fallida y ajustar una causa cada vez; no aumentar los límites para conseguir más capas.

## Coste de extender únicamente O

Equipo visible: AMD Ryzen 7 5800X, 16 CPU lógicas y aproximadamente 15 GiB de RAM; al medir había unos 13 GiB disponibles. El piloto usó 4 MPI, pico RSS agregado ≈679 MiB y 54,32 s para llegar a 0,002 s. La RAM se muestrea periódicamente y el RSS puede contar páginas compartidas varias veces. No hay evidencia de que usar más núcleos acelere este caso pequeño; se conservan 4 MPI.

Se ajustaron pendientes de ClockTime frente al tiempo físico en ventanas de 20, 40, 80 y 120 pasos. ClockTime tiene resolución de 1 s, por lo que no se extrapola el coste de un único paso. La mediana de esas pendientes y la media de todo el piloto dan una banda orientativa. Se añade 50 % de margen sobre el extremo mayor; no es un intervalo estadístico de confianza.

| Tiempo final [s] | D/U acumulados | Minutos adicionales: pasos finales | Minutos: media del piloto | Con margen +50 % [min] |
| --- | --- | --- | --- | --- |
| 0.020 | 4.17 | 6.5 | 8.1 | 12.2 |
| 0.030 | 6.25 | 10.1 | 12.7 | 19.0 |
| 0.050 | 10.42 | 17.4 | 21.7 | 32.6 |
| 0.100 | 20.84 | 35.4 | 44.4 | 66.5 |
| 0.120 | 25.00 | 42.7 | 53.4 | 80.1 |

### Duración propuesta

**Objetivo inicial: t final = 0,05 s**, extendiendo 0,048 s desde el estado existente. D/U=0,0048008 s: supone 10,4 tiempos convectivos desde el arranque. El transporte nominal desde la nariz hasta x=1,3 m tarda ≈0,0336 s; hasta la salida, ≈0,0504 s. Son referencias cinemáticas, no tiempos de propagación de presión ni una demostración de que la estela esté desarrollada. A 0,02 s solo se alcanzan 4,17 D/U, útil como control intermedio, pero insuficiente para observar una región de estela de 1,3 m desde la nariz.

Con la **malla O anterior**, la extensión a 0,05 s costaría unos **17–22 min**, aproximadamente **33 min con margen** y unos 4445 pasos adicionales si persistiera Δt≈1,08×10⁻⁵ s. Propuesta de límite: **35 min de solver, 4 MPI, RSS 4 GiB, reserva 3 GiB**, escritura cada 0,005 s, sin borrar campos previos y reserva de almacenamiento de 1 GiB. El monitor debe guardar y detener en un límite: si no alcanza 0,05 s, conservar el tiempo realmente alcanzado y no presentar la prueba como completada.

No se cambian Co, tolerancias, esquema temporal ni modelo de pared para abaratar la ejecución. Guardar Cd y fuerzas en cada paso y campos a intervalos permite revisar simultáneamente coste, estabilidad, crecimiento del déficit, formación de flujo inverso y evolución de presión. Se propone evaluar el avance alrededor de 0,01; 0,02; 0,035 y 0,05 s. Esos controles no definen ventanas de promedio automáticamente.

**La malla actual de O también presenta concavidad positiva.** El coste anterior sirve como referencia medida y para un eventual piloto diagnóstico con esa limitación explícita; no constituye recomendación de prolongarla como referencia aerodinámica validada. La secuencia preferida es verificar primero la corrección en B, aplicar el criterio común a O y, cuando O pase los controles, recalibrar su coste antes de autorizar CFD. Una malla nueva exige arrancar desde t=0 para este estudio, salvo que se justifique y audite un mapeo; no se reutilizan los campos antiguos en una malla diferente.

### Efecto de la revisión de malla sobre el presupuesto

La estimación de 17–22 min **no es transferible a la malla corregida**. El coste varía con el número de celdas, el Δt impuesto por las celdas limitantes y el trabajo del solver. El escalado N/Δt siguiente es ilustrativo para 0,048 s adicionales; no se ha medido ninguna de estas mallas:

| Celdas hipotéticas | Δt respecto de O actual | Minutos ilustrativos sin margen |
| --- | --- | --- |
| 150000 | 1.0 | 39–48 |
| 150000 | 0.5 | 77–96 |
| 250000 | 1.0 | 64–80 |
| 250000 | 0.5 | 128–161 |
| 350000 | 1.0 | 90–112 |
| 350000 | 0.5 | 180–225 |

Una corrida desde cero añadiría el coste de arranque, que también cambia al remallar. Se mantendrá 0,05 s como objetivo físico inicial de diagnóstico, pero **no se autoriza automáticamente un cálculo más largo para cumplirlo**: si la nueva calibración excede el presupuesto local, se presenta otra decisión antes de ejecutar. No se reduce la duración para fabricar promedios o rankings.

A 0,05 s todavía podría faltar tiempo para un Cd medio estable o para ciclos de desprendimiento. La utilidad de esta prueba es decidir, con evolución real y coste medido, si hace falta más duración, otra resolución o reservar los siguientes cálculos. No se fija de antemano una frecuencia de desprendimiento ni se inventa una ventana de promedio. Los otros tres candidatos solo deberían ejecutarse después con el mismo horizonte y criterios y mallas comparables.

## Estado final de esta revisión

| Trabajo | Estado |
| --- | --- |
| Diagnóstico espacial de concavidad y pared | Ejecutado sobre archivos existentes; CSV/JSON/figuras guardados |
| Diccionarios de mallado corregidos para O/A/B/C | Preparados, coherentes entre diseños y leídos por Foundation 14 |
| Reetiquetación de STL en dos regiones | Ejecutada y comprobada, sin alterar facetas físicas |
| Nuevas mallas volumétricas | Pendientes de autorización y generación; no se declara B corregido experimentalmente |
| y+ tras la corrección | No disponible; requiere una nueva solución de flujo autorizada |
| Extensión O a 0,05 s | Propuesta con presupuesto; no ejecutada |
| Tres candidatos largos, comparaciones definitivas y clúster | No ejecutados |

Los cambios por diccionario están en `auditoria/*_diccionarios.diff`. `resultados/coste_O.json` conserva modelos, ventanas, recursos y escenarios; `resultados/diagnostico_estatico.json` conserva la clasificación de los sets. Los resultados de la etapa anterior se preservan íntegros.
