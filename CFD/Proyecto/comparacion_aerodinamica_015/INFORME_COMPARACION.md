# Comparación aerodinámica exploratoria local O/A/B/C

La campaña permite una **clasificación aerodinámica parcial, no un ganador definitivo**. O completó 0,15 s; A, C y B se detuvieron por presupuesto en 0,14025974026; 0,137680921053 y 0,0222275810711 s, respectivamente. **No hay una reducción de Cd demostrada frente a O.** A y C presentan mayor arrastre en una ventana tardía común; B sigue en transitorio y no alcanza esa ventana.

## Ejecuciones y coste real

| Diseño | Tiempo físico final (s) | Solver adicional (min) | RSS agregado máximo (MiB) | Pared s / ms físico | Terminación |
| --- | --- | --- | --- | --- | --- |
| O | 0.15 | 15.804134 | 712.07812 | 18.965 | Objetivo 0,15 s |
| A | 0.14025974026 | 34.510538 | 696.65234 | 14.9764 | Parada por presupuesto |
| B | 0.0222275810711 | 44.523481 | 861.00391 | 120.184 | Parada por presupuesto |
| C | 0.137680921053 | 34.515103 | 712.0625 | 15.2631 | Parada por presupuesto |

Se ejecutaron cuatro procesos MPI por caso, secuencialmente: A, C, piloto B, continuaciones condicionadas B y O. Los costes de A/C parten de 0,002 s; el de B incluye su piloto desde cero; el de O corresponde sólo a 0,10–0,15 s. Los tiempos de preparación y posproceso están separados en auditoría. El RSS es el máximo agregado observado por el supervisor, no un máximo continuo del kernel. La reserva de parada explica que el solver termine antes del límite máximo autorizado.

La tasa de coste por milisegundo físico resume fases distintas del flujo y no es una garantía de coste futuro. B resulta más caro por paso y requiere más pasos físicos; disponer de memoria libre no elimina ese coste de CPU.

Coste total de solver de esta campaña: **129.353 min**; equivalente nominal con cuatro tareas: **8.624 horas de núcleo**. No es una medición de CPU efectiva. No se extrapolan Cd ni estados físicos no alcanzados.

## Comparabilidad física y numérica

U∞=41,67 m/s en +x; aire a 25 °C, ρ=1,184 kg/m³ y ν=1,5625×10⁻⁵ m²/s. Área de referencia común 0,03140331153 m², longitud de referencia 0,20 m. Solver transiente incompressibleFluid mediante foamRun, PIMPLE, k-omega SST en URANS; tratamiento nutUSpaldingWallFunction, kqRWallFunction y omegaWallFunction. Entorno local OpenFOAM Foundation 14, igual al original local.

Los once archivos de física, campos iniciales/condiciones de borde, modelo, esquemas, solución, fuerzas y partición coinciden byte a byte con O. Dominio común: x∈[−1,10;2,00] m, y/z∈[−0,60;0,60] m. Véanse [comparabilidad](auditoria/comparabilidad.json) y [dominio común](auditoria/dominio_comun.json). Se mantuvo el ajuste adaptativo con maxCo=0,5; B tiene un Δt efectivamente menor debido a su discretización. Se cambiaron sólo controles de inicio/final, semilla Δt tomada del estado de reinicio y frecuencia de escritura; los esquemas y tolerancias se conservaron.

Cada continuación usa campos históricos U_0/k_0/omega_0/phi_0 y uniform/time para conservar el esquema temporal. B utiliza exclusivamente las 162.744 celdas del ensayo 02; decomposePar sólo particionó esa malla existente. No se regeneró ninguna malla ni se modificó un STL.

## Cd(t) completo y ventanas de comparación

![Cd de los cuatro diseños](figuras/Cd_comparativo.png)

Se conservan los impulsos iniciales y todas las reanudaciones. El panel superior usa symlog; los detalles usan ejes lineales comunes. Las curvas terminan donde hay resultados reales. Las medias/desviaciones se integran con ponderación temporal e interpolación dentro de los datos disponibles; no se ponderan por número de pasos. σ incluye deriva y **no es incertidumbre del promedio ni intervalo de confianza**.

**Ventana prioritaria 0,10–0,15 s: valores descriptivos sólo cuando está completa.**

| Diseño | Cd medio | σ temporal | Cambio respecto de O (%) |
| --- | --- | --- | --- |
| O | 0.349863 | 0.000295325 | 0 |
| A | N/D | N/D | N/D |
| B | N/D | N/D | N/D |
| C | N/D | N/D | N/D |

N/D significa ventana no alcanzada; no significa arrastre nulo ni se reemplaza con otro intervalo. No existe una ventana tardía completa común a los cuatro diseños en esta campaña.

**Ventana realmente común a los cuatro: 0.0022275810711–0.0222275810711 s.** Es descriptiva y contiene transitorios; no constituye una clasificación aerodinámica definitiva. Δ%=100(Cd/CdO−1), siempre con la misma ventana.

| Diseño | Cd medio | σ temporal | Δ respecto O (%) | Presión media Fx (N) | Viscosa media Fx (N) |
| --- | --- | --- | --- | --- | --- |
| O | 0.363605 | 0.15494 | 0 | 11.3532 | 0.384297 |
| A | 0.441542 | 0.175358 | 21.4345 | 13.9101 | 0.34326 |
| B | 0.492881 | 0.102717 | 35.5538 | 15.547 | 0.363526 |
| C | 0.816359 | 0.262226 | 124.518 | 26.2066 | 0.146152 |

La comparación tardía adicional de O/A/C utiliza exactamente el mismo intervalo entre esos tres; B queda fuera por falta de horizonte, no se compara con su media temprana.

Intervalo O/A/C: [0.1, 0.137680921053] s.

| Diseño | Cd medio | σ temporal | Δ respecto O (%) | Presión media Fx (N) | Viscosa media Fx (N) |
| --- | --- | --- | --- | --- | --- |
| O | 0.349927 | 0.000314681 | 0 | 10.9187 | 0.377205 |
| A | 0.437882 | 0.000335565 | 25.135 | 13.7963 | 0.338821 |
| C | 0.835981 | 0.00106864 | 138.901 | 26.8411 | 0.144994 |

## Deriva, fluctuaciones y estacionariedad

![Ventanas consecutivas](figuras/ventanas_consecutivas.png)

Los CSV por diseño incluyen todas las ventanas consecutivas de 0,01 s completadas. La tabla siguiente muestra además la última ventana propia de 0,01 s: sus fechas difieren entre casos y **no deben usarse para calcular una mejora frente a O**.

| Diseño | Última ventana propia (s) | Cd medio | σ temporal | Deriva entre mitades (%) | σ tras retirar tendencia |
| --- | --- | --- | --- | --- | --- |
| O | 0.14–0.15 | 0.349666 | 4.66559e-06 | -0.00140738 | 3.68985e-06 |
| A | 0.13025974–0.14025974 | 0.437611 | 6.32432e-06 | -0.00243019 | 4.57103e-07 |
| B | 0.0122275811–0.0222275811 | 0.425105 | 0.00748165 | -2.76469 | 0.0013603 |
| C | 0.127680921–0.137680921 | 0.83517 | 9.30717e-06 | 0.00175817 | 4.58532e-06 |

En 0,10–0,137680921053 s, las diferencias entre medias de las dos mitades son −0,129 % (O), −0,110 % (A) y −0,184 % (C): sus niveles medios URANS están bastante asentados para una lectura exploratoria. En las últimas ventanas propias de 0,01 s la deriva cae a −0,00141 % (O), −0,00243 % (A) y +0,00176 % (C). La dispersión continúa cambiando/decreciendo: esto es compatible con aproximación a una solución URANS casi estacionaria, **no demuestra una estadística turbulenta desarrollada**. B conserva una deriva de **−2,765 %**, σ=0,007482 y cambio lineal equivalente de −5,995 % en 0,0122275810711–0,0222275810711 s; esa ventana todavía no es representativa de régimen. Su registro total cubre sólo 4.631 tiempos D/U∞. La nueva media descriptiva de O en 0,10–0,15 s es 0,349863317 (σ=0,000295325), alrededor de 0,605 % inferior a la antigua media exploratoria de 0,08–0,10 s; la anterior no se trató como definitiva.

Una media asentada no demuestra constancia de varianza, independencia de muestras ni varios ciclos resueltos. No se realizó independencia de Δt, malla o dominio. No se declara convergencia estadística, promedio definitivo ni incertidumbre numérica cuantificada. Las fluctuaciones de fuerzas transversales y la evolución de la estela complementan la observación de Cd.

## Fuerzas y estelas

![Presión y viscosidad](figuras/fuerzas_presion_viscosas.png)

![Fuerzas transversales](figuras/fuerzas_transversales.png)

Los CSV de fuerzas conservan presión, viscosidad, porosidad si aparece, momentos y componentes x/y/z; los coeficientes incluyen Cl y Cm. Fuerzas en N, momentos en N·m y p de campo convertido desde presión cinemática con ρ para presentar Pa.

![Indicadores de estela](figuras/estelas_indicadores.png)

Los cortes siguientes comparan **el mismo tiempo guardado, 0.02 s**, con escalas comunes. Al ser un tiempo temprano, muestran el desarrollo inicial y no prueban una estela estadísticamente estacionaria.

![Velocidad al mismo tiempo](figuras/estela_corte_comun.png)

![Presión al mismo tiempo](figuras/presion_corte_comun.png)

Volumen inverso: suma de volúmenes nativos con Ux<0 y centros en 0<x<1,3 m, |y|,|z|<0,2 m. La extensión central usa |y|,|z|<0,02 m; está cuantizada por la malla y no es una longitud exacta de recirculación. La selección por centros y la resolución diferente limitan comparaciones pequeñas.

| Diseño | Último campo guardado (s) | Volumen Ux<0 (cm³) | Extremo central (m) | y+ medio por área | y+ máximo |
| --- | --- | --- | --- | --- | --- |
| O | 0.15 | 3507.99 | 0.248637 | 28.6144 | 238.794 |
| A | 0.14025974026 | 4310.17 | 0.278502 | 27.8845 | 196.247 |
| B | 0.0222275810711 | 2960.86 | 0.175102 | 28.9637 | 41.908 |
| C | 0.137680921053 | 8434.44 | 0.368002 | 22.4302 | 285.942 |

La tabla de últimos estados tiene tiempos diferentes y se entrega como diagnóstico individual. La comparación temporal está en las curvas y en los cortes al mismo tiempo.

El aumento de arrastre de A/C es de presión: en la ventana tardía común, A tiene Fx de presión 13,7963 N y viscosa 0,33882 N; C, 26,8411 N y 0,14499 N; O, 10,9187 N y 0,37721 N. El menor arrastre viscoso de A/C no compensa el aumento de presión. En **0,125 s**, los volúmenes inversos son **3.497,88 cm³ (O), 4.308,77 cm³ (A) y 8.434,10 cm³ (C)**, con extremos centrales de aproximadamente 0,249; 0,279 y 0,368 m: C muestra una región de flujo inverso mayor y A una intermedia. Es una asociación observada, no una cuantificación de error de malla. B todavía desarrolla su estela: entre 0.02 y 0.0222275810711 s su volumen inverso cambia un +6.827 %. En su última ventana propia, Fy=0,06106 N con σ=0,02326 N y Fz=0,007237 N con σ=0,003705 N; sus componentes transversales siguen evolucionando. No se deduce una frecuencia de desprendimiento fiable ni se equipara una longitud central cuantizada constante con estacionariedad.

## Estabilidad y piloto B

![Supervisión numérica](figuras/estabilidad_comparativa.png)

| Diseño | Co máximo durante solver | Máximo último residuo p | Máximo \|continuidad global final\| | Coherencia fuerzas–Cd (error relativo máx.) |
| --- | --- | --- | --- | --- |
| O | 0.4995185426 | 2.58395e-08 | 6.82226e-15 | 5.71427e-13 |
| A | 0.5003092412 | 9.99945e-08 | 1.88991e-14 | 5.48112e-13 |
| B | 0.5007395098 | 9.99551e-08 | 8.94408e-15 | 2.37778e-13 |
| C | 0.5008213454 | 9.9978e-08 | 3.80476e-14 | 5.51377e-13 |

Se grafican los residuos finales del último solve de cada paso; los cierres intermedios y residuos iniciales quedan en los registros completos. Las pequeñas superaciones del objetivo adaptativo Co=0,5 no equivalen al umbral de parada. Una buena resolución algebraica no certifica precisión aerodinámica. Los estados inspeccionados tienen campos finitos; la inspección espacial no observa cada celda en todos los pasos internos.

Se conservaron guardas por Co>1 o >0,7 persistente, colapso de Δt, residuos finales altos persistentes, continuidad, no finitos, bounding persistente, anomalías de Cd, coherencia fuerzas–coeficientes, memoria y tiempo. El arranque uniforme B usa una envolvente de fuerzas únicamente antes de 0,0001 s, contrastada contra el impulso inicial de O; después conserva los límites originales. No se relajaron guardas numéricas. [Pruebas de supervisión](auditoria/pruebas_supervision.json).

B completó el piloto de 0,002 s en 393.379 s, con 860.395 MiB de RSS agregado. Los campos fueron finitos, k/omega positivos y las fuerzas coherentes. En las 5.934 celdas marcadas por concavidad, incluido el subconjunto de 5.707 no convexas confirmadas, Co máximo guardado fue 0.126924. No se identificó una anomalía localizada que impidiera la continuación exploratoria. **El piloto no valida precisión ni elimina defectos geométricos.** [Decisión del piloto](resultados/decision_piloto_B.json).

En 0,002 y 0,01 s la celda limitante de Courant de B fue la 87375, nivel 5, cerca del borde (−0,01869;0,03711;0,09413) m; no estaba marcada por concavidad. En 0,01 s el Δt guardado era aproximadamente 8,01×10⁻⁶ s. El coste se debe evaluar por celdas y por Δt/iteraciones; no basta multiplicar por la razón de tamaños de malla.

## Mallas y límites de precisión

| Diseño | Celdas | No ortogonalidad máx. (°) | Skewness máx. | Avisos de concavidad (celdas) | Área con capas (%) | Área con tres capas (%) |
| --- | --- | --- | --- | --- | --- | --- |
| O | 67616 | 50.4963 | 3.09182 | 3615 | 97.7357 | 86.7492 |
| A | 67428 | 50.4306 | 0.958222 | 3585 | 97.577 | 86.0961 |
| B | 162744 | 57.0028 | 0.699335 | 5934 | 100 | 100 |
| C | 66618 | 50.4977 | 0.689697 | 3376 | 98.0744 | 78.735 |

Las cuatro pasan los controles estándar/configurados existentes y conservan fallos ampliados por concavidad. No se repitió el mallado ni checkMesh. Los controles previos de volúmenes, pirámides y descomposición de caras no identificaron un defecto fatal que se hubiera corregido durante esta campaña: la geometría es la misma. B mantiene 5.707 no convexidades confirmadas y casos locales de calidad degradada en capas, aunque su cobertura sea 100 %. O conserva skewness 3,092; la vigilancia espacial guardada no mostró una explosión localizada en su vecindad. A/C/O rondan 67.000 celdas, mientras B tiene unas 2,4 veces más: **no hay independencia de malla ni resolución equivalente demostrada**.

El mismo tratamiento de pared no garantiza el mismo error: y+ y la cobertura de capas varían entre diseños, con zonas de transición y pérdida local de capas en O/A/C. Los campos y+ sólo describen el estado calculado, no certifican que la pared esté resuelta. Estos factores impiden atribuir diferencias pequeñas exclusivamente a la geometría.

## Selección y siguiente paso

**Menor Cd observado:** O en el intervalo común temprano; entre los diseños nuevos, **A**, seguido de B y C. Los valores 0,441542 (A), 0,492881 (B) y 0,816359 (C) corresponden al mismo intervalo 0,0022275810711–0,0222275810711 s, que es fuertemente transitorio. Ese orden no prueba un orden en régimen. En la ventana tardía común de O/A/C, A da **+25,13 %** y C **+138,90 %** frente a O. **Comparación nueva más controlada actualmente: A**, por su horizonte tardío, media asentada y resolución/distribución de tres capas cercanas a O. C también tiene una media asentada y menor skewness, pero mayor arrastre y menor área con tres capas; no se afirma que A tenga el menor error absoluto sin independencia de malla. **B permanece sin clasificar en régimen**. Su media propia final 0,425105 y su último Cd instantáneo cercano a 0,413 no se pueden enfrentar directamente con la media tardía de A o de O; las fechas, el desarrollo del flujo y la malla son distintos.

**Conservar O como diseño preferido provisional y referencia.** Estos resultados no justifican sustituirlo por A o C. **La siguiente evaluación que priorizaría en el clúster es B junto con O**, para completar primero el horizonte común 0,10–0,15 s y separar el efecto de geometría del de resolución; B es una prioridad para resolver la incertidumbre pendiente, **no un ganador ni una reducción de arrastre demostrada**. No invertiría aún en una validación final de alta precisión de una supuesta mejora. Antes de concluir, B necesita completar el desarrollo temporal y contrastar una malla de calidad/resolución comparable con O, conservando la mayor cobertura de capas; después corresponden independencia de malla, paso temporal y dominio. A es la variante nueva con menor Cd sustentado en las ventanas disponibles, pero empeora la referencia; C no ofrece una señal de mejora en este ensayo. A y C aún necesitan sus pequeños tramos hasta 0,15 s si se exige estrictamente la ventana originalmente propuesta. No se ejecuta aquí ninguna extensión adicional ni ajuste de malla.

## Conservación y archivos

Todos los casos están en copias independientes de `casos/`. Se preservan los tiempos de reinicio, estados nuevos, campos históricos, registros completos, fuerzas, auditoría y figuras PNG/PDF. [Tabla CSV](resultados/comparacion.csv), [ventana común disponible](resultados/ventana_comun_disponible.csv), [ventana tardía O/A/C](resultados/ventana_tardia_OAC.csv) y [comparación JSON](resultados/comparacion.json). Los CSV por diseño incluyen Cd(t), fuerzas completas, ventanas, estabilidad, y+, estela y diagnóstico espacial.

La [verificación final](auditoria/verificacion_final.json) compara hashes de las etapas originales y de entradas protegidas, comprueba límites y estados de reinicio y verifica que no queden procesos OpenFOAM activos. El manifiesto `auditoria/manifest.sha256` cubre esta entrega. **No se utilizó el clúster, no se modificaron STL, no se regeneraron mallas y la secuencia termina después de O. No se iniciará otro solver en esta campaña.**
