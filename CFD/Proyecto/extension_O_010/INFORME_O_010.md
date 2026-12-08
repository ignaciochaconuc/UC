# Espejo O: continuación exploratoria hasta 0,10 s

O alcanzó **0,100000 s** continuando desde el estado de 0,05 s, con cuatro procesos MPI. El solver terminó normalmente, sin activar ninguna guarda, en **648,75 s (10 min 48,75 s)**. El máximo RSS agregado muestreado del trabajo fue **699,63 MiB (0,683 GiB)**, por debajo de los límites autorizados de 20 minutos y 4 GiB. Se ejecutaron 3.464 pasos adicionales. El coste nominal reservado fue 0,721 horas de núcleo (4 × tiempo de pared); no es una medición de CPU efectiva.

**El nivel medio de Cd comienza a estabilizarse alrededor de 0,352, pero todavía no hay evidencia suficiente para afirmar estacionariedad estadística o un promedio definitivo.** La interpretación sigue siendo exploratoria y está condicionada por la malla y el tratamiento de pared existentes.

## Alcance y conservación

Se utilizó una copia independiente en `caso_O_extension/`, dentro de esta carpeta. Los resultados originales de `preparacion_extension_O/` y de las etapas anteriores permanecen intactos. Se conservaron los estados anteriores, los nuevos estados cada 0,005 s hasta 0,10 s, los campos de reinicio y los registros completos. No se ejecutaron A, B o C, no se utilizó el clúster, no se modificaron STL y no se generaron mallas.

Se mantuvieron la malla, las condiciones de borde, las propiedades físicas, el modelo de turbulencia, los esquemas, las tolerancias y los cuatro subdominios MPI. El entorno local siguió siendo OpenFOAM Foundation 14. Los únicos cambios de control son el horizonte final, la referencia de inicio y el paso temporal inicial tomado del último estado válido; el ajuste adaptativo conserva `maxCo=0.5`. Véase [diferencia de controlDict](auditoria/controlDict.diff). `startFrom latestTime` seleccionó 0,05 s; no se reinicializaron los campos.

El último Cd anterior era 0,28804348; el primero tras reanudar fue 0,28810512 en 0,05001534 s: cambio de 0,0214 %, coherente con una continuación suave. La validación por hashes está en [verificación final](auditoria/verificacion_final.json).

## Historia completa y fuerzas

La serie reúne **6.877 muestras**, desde el primer paso físico disponible (2,3998 × 10⁻⁷ s) hasta 0,10 s. No existe una fuerza calculada en t=0. Se mantienen los grandes impulsos del arranque: el Cd inicial alcanza 25.373,82 y presenta un mínimo de −9.046,45. Esos valores pertenecen al transitorio inicial y no deben incluirse en una media aerodinámica representativa. La figura usa una escala simétrica logarítmica para conservarlos visibles y un panel de detalle con escala lineal.

![Cd completo](figuras/Cd_completo.png)

Tras el descenso inicial, Cd alcanza aproximadamente 0,222 alrededor de 0,025 s y vuelve a aumentar durante el desarrollo de la estela. El crecimiento se atenúa después de 0,075 s; al final aparece una disminución suave. **Cd instantáneo en 0,10 s: 0,35084408**, distinto de cualquier promedio temporal.

| Fuerza longitudinal | Instantánea en 0,10 s (N) | Media exploratoria 0,08–0,10 s (N) |
|---|---:|---:|
| Presión | 10,94815 | 10,98518 |
| Viscosa | 0,37738 | 0,37741 |
| Total | 11,32552 | 11,36260 |

La presión domina el arrastre. Los coeficientes instantáneos de sus contribuciones son 0,33915367 y 0,01169041. La discrepancia relativa máxima entre fuerzas y Cd reconstruido es 5,72 × 10⁻¹³. Las fuerzas y coeficientes completos están en [drag_components.csv](resultados/series/drag_components.csv), [Cd_t.csv](resultados/series/Cd_t.csv) y [coeficientes completos](resultados/coeficientes_completos.csv).

![Fuerzas](figuras/fuerzas_componentes.png)

## Estabilidad numérica y vigilancia espacial

Las cifras siguientes corresponden a la nueva continuación 0,05–0,10 s. Los gráficos y CSV conservan también las fases anteriores.

| Indicador | Resultado |
|---|---:|
| Máximo Courant registrado por el solver | 0,50012668 |
| Intervalo del máximo Courant por paso | 0,49252460–0,50012668 |
| Intervalo de Δt (s) | 1,41547 × 10⁻⁵–1,53374 × 10⁻⁵ |
| Máximo residuo final del último solve de presión de cada paso | 9,98873 × 10⁻⁸ |
| Máximo equivalente para Ux | 8,64359 × 10⁻⁹ |
| Máximo equivalente para Uy / Uz | 1,51642 × 10⁻¹⁰ / 1,24078 × 10⁻¹⁰ |
| Máximo equivalente para k / omega | 5,96293 × 10⁻⁹ / 2,32544 × 10⁻¹⁰ |
| Máximo absoluto de continuidad global tras la última corrección | 1,09627 × 10⁻¹⁴ |

La pequeña superación del objetivo adaptativo Co=0,5 es de aproximadamente 0,0253 %; no hubo Courant excesivo. El máximo de toda la historia, incluyendo los pilotos anteriores, es 0,50021307. No se detectaron valores no finitos, errores fatales, alarmas de fuerzas ni episodios de bounding. Los residuos citados describen la resolución algebraica al final de cada paso: no demuestran convergencia temporal ni estacionariedad del flujo. Se conservan todas las correcciones intermedias, residuos iniciales, continuidad local/global y recursos en los CSV y registros.

![Estabilidad completa](figuras/estabilidad_completa.png)

Se mantuvieron las guardas originales: Co>1 inmediato o >0,7 durante cinco pasos, residuos finales persistentemente altos, continuidad global, valores no finitos, bounding persistente, saltos/magnitud anómalos de Cd y coherencia fuerzas–coeficientes. Los límites completos, incluida memoria/tiempo, están en [política de parada](resultados/politica_parada.json). Hubo revisiones de control en 0,06; 0,075; 0,09 y 0,10 s. La vigilancia de recursos fue muestreada; el máximo comunicado es el observado por el supervisor, no una integral ni un máximo continuo del kernel.

La cara de skewness máximo de O sigue siendo la 211487, en el parche `espejo`, con **3,09182**, centro aproximadamente (−0,000461; −0,095818; −0,028411) m y celda adyacente 22193. No se alteró ni corrigió esta geometría. En los campos guardados no se observó crecimiento explosivo localizado: en 0,10 s el Courant de esa celda es 0,1664 y el máximo de su vecindad de 21 celdas es 0,2057, frente a 0,4995 global. Todos los campos examinados son finitos. Esta inspección espacial usa estados guardados y no observa cada celda en todos los pasos internos.

![Zona de skewness máximo](figuras/skewness_supervision_espacial.png)

La continuidad entre las distintas fases se revisó sin regenerar la malla. Se reconstruyeron únicamente los nuevos tiempos y se calcularon campos geométricos y exportaciones para análisis, sin ejecutar otro solver CFD. El Courant calculado a partir de flujos y volúmenes nativos coincide con el posprocesado de OpenFOAM (diferencia final máxima 1,34 × 10⁻¹⁴).

## Estela y transitorio físico

Se compararon estados con la misma escala de color. La región de observación es 0<x<1,3 m, |y|,|z|<0,2 m. El volumen con Ux<0 se obtiene sumando volúmenes de celdas cuyos centros están en esa región. Es una medida discreta dependiente de la malla, no una reconstrucción exacta de la superficie de separación.

| Tiempo (s) | Volumen con Ux<0 (cm³) | Extremo posterior central (m) |
|---|---:|---:|
| 0,05 | 3.378,09 | 0,23369 |
| 0,06 | 3.416,20 | 0,24864 |
| 0,07 | 3.417,83 | 0,24864 |
| 0,08 | 3.409,08 | 0,24864 |
| 0,09 | 3.444,02 | 0,24864 |
| 0,10 | 3.460,86 | 0,24864 |

El extremo central utiliza |y|,|z|<0,02 m y centros de celda. Su valor final equivale aproximadamente a 1,24 D y está cuantizado por la resolución local: una posición constante no prueba que la burbuja sea estacionaria. El volumen inverso todavía crece un 0,489 % entre 0,09 y 0,10 s y alrededor de 1,52 % entre 0,08 y 0,10 s. La estela está formada y evoluciona más lentamente, pero continúa cambiando.

![Evolución de la estela](figuras/estela_U.png)

Los cortes de presión y perfiles de velocidad complementarios están en [estela de presión](figuras/estela_p.png) y [perfiles](figuras/perfiles_estela.png). No se identifica una frecuencia de desprendimiento fiable ni suficientes ciclos independientes con este registro. El comportamiento es compatible con una relajación hacia un estado de menor variación; no permite distinguir todavía una solución URANS casi estacionaria de una dinámica lenta que requiera más observación.

## Ventanas consecutivas y estacionariedad

Las medias y desviaciones se calculan ponderando por tiempo, con interpolación en los extremos de ventana, para no sesgar los resultados por Δt adaptativo. σ describe la variación temporal de la señal, incluyendo deriva; **no es incertidumbre del promedio ni intervalo de confianza**.

| Ventana (s) | Media Cd | σ temporal | Cambio entre medias de sus dos mitades (%) |
|---|---:|---:|---:|
| 0,04–0,05 | 0,268182 | 0,011224 | +7,259 |
| 0,05–0,06 | 0,307432 | 0,010730 | +6,050 |
| 0,06–0,07 | 0,337025 | 0,006116 | +3,121 |
| 0,07–0,08 | 0,350049 | 0,001818 | +0,873 |
| 0,08–0,09 | 0,352497 | 0,000135 | −0,039 |
| 0,09–0,10 | 0,351488 | 0,000387 | −0,192 |

![Ventanas consecutivas](figuras/ventanas_consecutivas.png)

Las dos últimas medias difieren aproximadamente un **0,287 %**. En **0,08–0,10 s**, la media descriptiva es **0,35199258**, σ=0,00058220 (0,165 % de la media), y la pendiente lineal equivale a un cambio de −0,544 % a lo largo de la ventana. La media de 0,05–0,10 s, 0,33969811, aún mezcla claramente el transitorio y tiene una deriva entre mitades del 7,19 %.

La dispersión de los últimos dos intervalos no es constante: pasa de 0,000135 a 0,000387. Al retirar una tendencia lineal, las dispersiones son 0,000113 y 0,00000945, respectivamente: gran parte de la variación final es deriva suave y no evidencia de fluctuaciones estadísticamente desarrolladas. El coeficiente transversal también cambia: sus medias pasan de +0,00011964 a −0,00009901 y sus desviaciones de 0,00008826 a 0,00002726. Por tanto, una media longitudinal similar no basta para establecer estacionariedad conjunta del flujo.

Con U∞/D=208,35 s⁻¹, el registro total cubre 20,835 tiempos D/U∞, pero la ventana 0,08–0,10 s cubre sólo **4,167**. No se ha demostrado independencia de muestras, constancia de varianza, estabilidad de autocorrelaciones o repetición de ciclos. No se calcula un error estadístico de la media. Tampoco se ha realizado una prueba de independencia de paso temporal. Conclusión: **indicios de estabilización de la media; estacionariedad estadística y convergencia temporal no demostradas**.

## Limitaciones de precisión

La ejecución estable no valida la malla O ni resuelve sus limitaciones de capas y refinamiento. Se conserva el tratamiento de pared Spalding utilizado en el piloto. En 0,10 s, y+ tiene media ponderada por área 28,63, mediana 32,34, percentil 95 de 41,65 y máximo 238,97. Su distribución heterogénea y los defectos geométricos ya documentados siguen limitando la precisión de las fuerzas y separación. El éxito numérico no certifica independencia de malla ni permite trasladar automáticamente esta valoración a B ensayo 02, cuya resolución es diferente.

## Recomendación para comparar A, B y C

Usar **0,10 s como primer horizonte de inspección**, evitando comparar candidatos aún en su transitorio con O cerca de su meseta. Para planificar una comparación preliminar más defendible, propongo **0,15 s por diseño y una ventana candidata común de 0,10–0,15 s** (10,42 D/U∞). Es una duración de planificación, no una garantía de suficiencia. Si se adopta esa ventana, O también necesitaría una extensión posterior autorizada; esta ejecución termina en 0,10 s.

Antes de aceptar esa ventana para cada diseño, revisar en intervalos consecutivos de 0,01 s la deriva de Cd, la dispersión con y sin tendencia, las componentes transversales y la evolución de la estela. Como filtro exploratorio, exigir diferencias de medias inferiores al 1 % y ausencia de tendencia acumulada persistente; además comprobar que la varianza y la estela no sigan relajándose. El filtro del 1 % por sí solo no demuestra convergencia. Si aparecen oscilaciones, observar varios ciclos y estimar el tiempo de correlación antes de atribuir incertidumbre o comparar pequeñas diferencias de Cd. Si un diseño sigue evolucionando, extender la observación mediante una autorización posterior y reconsiderar una ventana común.

Mantener las mismas condiciones físicas, modelo, esquemas, estrategia de Courant y definición de fuerzas. A y C deben continuar desde sus propios estados válidos. B ensayo 02 requiere primero su piloto funcional supervisado; su mejor cobertura de capas no equivale a validación CFD. Las diferencias de resolución entre mallas deben acompañar cualquier clasificación aerodinámica preliminar.

El coste observado de esta fase de O es aproximadamente **12,97 s de pared por milisegundo físico**, con cuatro MPI. Una eventual continuación de O de 0,10 a 0,15 s costaría cerca de 10,8 minutos si se mantuviera ese ritmo; conviene reservar margen, sin tratar esta extrapolación como límite garantizado. Para A/C, las extrapolaciones desde sus pilotos hasta 0,10 s son aproximadamente 30–51 min y 22–38 min, respectivamente, con márgenes superiores de planificación de 76 y 56 min. No incluyen llegar a 0,15 s y no son intervalos estadísticos. B necesita calibración propia sobre su malla actual. Ninguna de estas propuestas se ha ejecutado.

## Archivos y cierre

Los campos, fuerzas y registros permanecen en `caso_O_extension/`; los diagnósticos en `resultados/`; los PNG y PDF en `figuras/`. El registro de terminación original está en [resultado del supervisor](caso_O_extension/logs_extension/resultado.json), los datos completos en [series](resultados/series/summary.json), y las ventanas en [ventanas de fuerzas y fluctuaciones](resultados/ventanas_fuerzas_y_fluctuaciones.csv). El manifiesto SHA-256 de la entrega y la auditoría permiten comprobar su conservación.

**Ejecución O terminada. No se ha iniciado ningún otro caso ni una continuación posterior.**
