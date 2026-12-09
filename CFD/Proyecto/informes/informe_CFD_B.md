# CFD exploratoria del nuevo B achatado

Tiempo físico de fuerzas alcanzado: **0.15s**; último campo serial reiniciable: **0.15s**. Solver acumulado: **2094.52s (34.91min)**; pico RSS agregado muestreado: **721.1MiB**. Cuatro MPI, OpenFOAM Foundation14 local. No se ejecutó el clúster, no se simuló O/A/C ni se modificaron su malla/entradas/resultados. No hubo regeneración de B.

## Ejecución y controles

| Etapa | Tiempo alcanzado [s] | Solver [s] | Pico RSS [MiB] | Motivo de parada |
|---|---:|---:|---:|---|
| piloto | 0.002 | 43.58 | 720.1 | Objetivo alcanzado |
| extension | 0.15 | 2050.94 | 721.1 | Objetivo alcanzado |

Courant máximo registrado: 0.500255; máximo |error global de continuidad| en todos los correctores: 2.664e-14; máximo error local de continuidad: 1.088e-13. La continuidad acumulada se conserva separada por reinicio en continuidad_completa.csv. El residuo final máximo de presión por paso fue 1e-07; resto de campos: Ux=9.99e-09, Uy=9.99e-09, Uz=9.38e-09, k=1e-08, omega=9.98e-09.

Alarmas conservadas: 0. Campos guardados: finitos y k/omega positivos; inspección de tiempos guardados, complementada con guardas en cada paso del solver, no prueba de precisión espacial. Pico RSS muestreado incluye supervisor, MPI y procesos descendientes; no incluye otras aplicaciones del equipo. Muestreo0,25s, por lo que no resuelve picos más breves. El tiempo de posproceso no se carga al presupuesto de solver.

![Cd completo](../resultados/figuras/B_Cd_completo.png)

![Fuerzas](../resultados/figuras/B_arrastre.png)

## Comparación aerodinámica

U=41,67m/s, rho=1,184kg/m³, nu=1,5625e-5m²/s, mu=1,85e-5Pa·s; mismas condiciones de borde, URANS SST, PIMPLE y esquemas que O. Campos iniciales de tiempo0 del nuevo B; la continuación parte del estado0,002s y conserva los históricos backward.

Área común=0.03140331153m²; área propia B=0.018841986918m², 60 % de O. Cd propio=Cd común/0,6. Los dos objetos nativos forceCoeffs coinciden con esa transformación con discrepancia relativa máxima 4.54e-13.

| Caso | Ventana [s] | Fx total [N] | Presión [N] | Viscoso [N] | Cd común ±σ temporal | Cd propio ±σ temporal | ΔFx/O | ΔCd propio/O |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| O | 0.100–0.137680921053 | 11.295935 | 10.918729 | 0.377205 | 0.3499275 ±0.0003147 | 0.3499275 ±0.0003147 | +0.000% | +0.000% |
| A | 0.100–0.137680921053 | 14.135163 | 13.796342 | 0.338821 | 0.4378816 ±0.0003356 | 0.4378816 ±0.0003356 | +25.135% | +25.135% |
| B | 0.100–0.137680921053 | 6.623445 | 6.328864 | 0.294581 | 0.2051822 ±0.0000185 | 0.3419704 ±0.0000309 | -41.364% | -2.274% |
| C | 0.100–0.137680921053 | 26.986123 | 26.841129 | 0.144994 | 0.8359809 ±0.0010686 | 0.8359809 ±0.0010686 | +138.901% | +138.901% |

σ describe fluctuaciones temporales ponderadas; no es un intervalo de confianza ni una estimación de incertidumbre de malla. Las medias se integran con interpolación lineal entre muestras e incluyen sólo la ventana indicada. La historia completa conserva el impulso inicial de arranque y lo separa de las ventanas tardías.

| Ventana B [s] | Cd común | σ | Cd propio | Fx [N] | Deriva entre mitades [%] |
|---|---:|---:|---:|---:|---:|
| 0.001–0.002 | 0.5195975 | 0.0338350 | 0.8659958 | 16.773017 | -11.4492 |
| 0.01–0.02 | 0.2656421 | 0.0218169 | 0.4427368 | 8.575137 | -13.7411 |
| 0.02–0.03 | 0.2087122 | 0.0036843 | 0.3478536 | 6.737394 | -0.8969 |
| 0.05–0.075 | 0.2051930 | 0.0000846 | 0.3419883 | 6.623792 | +0.0211 |
| 0.075–0.1 | 0.2051862 | 0.0000249 | 0.3419770 | 6.623572 | -0.0046 |
| 0.1–0.125 | 0.2051821 | 0.0000190 | 0.3419702 | 6.623440 | +0.0003 |
| 0.125–0.15 | 0.2051826 | 0.0000152 | 0.3419710 | 6.623456 | +0.0000 |
| 0.1–0.15 | 0.2051823 | 0.0000172 | 0.3419706 | 6.623448 | +0.0002 |
| 0.1–0.137680921053 | 0.2051822 | 0.0000185 | 0.3419704 | 6.623445 | +0.0003 |
| 0.14–0.15 | 0.2051826 | 0.0000110 | 0.3419710 | 6.623456 | +0.0001 |

Las ventanas consecutivas0,01s adicionales están en resultados/ventanas_comparadas.csv. El arranque desde un campo uniforme con noSlip impone un impulso inicial de presión; los primeros pasos no representan resistencia estabilizada. No se declara convergencia estadística ni Cd definitivo. Una deriva pequeña durante pocas escalas convectivas no prueba muestreo suficiente ni independencia de paso temporal.

## Estela, pared y calidad

![Estabilidad y recirculación](../resultados/figuras/B_estabilidad_estela.png)

![Cortes de estela](../resultados/figuras/B_estela_cortes.png)

ROI:0<x<1,3m, |y|,|z|<0,2m; recirculación definida por Ux<0. El máximo x con velocidad inversa en el núcleo es un indicador cuantizado de recirculación, no la longitud total de estela. Cortes interpolados en Y=0 para visualización; estadísticas volumétricas calculadas sobre celdas nativas.

| Diseño | Tiempo común guardado [s] | Volumen Ux<0 [m³] | Máximo x inverso central [m] |
|---|---:|---:|---:|
| O | 0.135 | 0.00349788 | 0.248637 |
| A | 0.135 | 0.00430975 | 0.278502 |
| B | 0.135 | 0.00126409 | 0.159579 |
| C | 0.135 | 0.00843444 | 0.368002 |

B mantiene 69566celdas, no ortogonalidad máxima44.318°, skewness máxima3.167 de contorno y 3390celdas marcadas por concavidad (2794confirmadas por contraste geométrico). No se corrigió ni se validó esa malla durante CFD. Cobertura de capas:94,01 % total,79,32 % posterior; tres capas81,56 % total y56,91 % posterior. La discontinuidad de resolución junto a la tapa puede sesgar separación, presión de base y arrastre.

| Región B al último campo | y+ p05 | Mediana | p95 | Máximo | Área y+>300 |
|---|---:|---:|---:|---:|---:|
| total | 12.840 | 35.354 | 56.400 | 285.638 | 0.000% |
| curva | 20.632 | 36.988 | 40.422 | 285.638 | 0.000% |
| posterior | 8.101 | 16.862 | 77.984 | 213.676 | 0.000% |
| sin_capas | 38.430 | 71.067 | 157.677 | 285.638 | 0.000% |
| tres_capas | 13.945 | 35.936 | 40.364 | 41.899 | 0.000% |

Entre los tiempos guardados, el máximo y+ fue410.90 en t=0.002s, con 0.0664% del área por encima de300. La ausencia de y+>300 al final no elimina ese transitorio ni valida el tratamiento de pared.

Tratamiento Spalding, kqR y omegaWallFunction, heredado de O; no es una resolución low-Re. Los valores y+ no certifican por sí solos la validez en flujo separado. La pérdida de capas posterior y las regiones con y+ elevado requieren validación espacial y de pared antes de atribuir precisión a diferencias pequeñas. Series por región y capa en yPlus_regiones.csv.

Control espacial al último campo: maxskew:Co máximo=0.2374, |U|máx=48.394m/s, k mín=0.656, omega mín=2.18e+03, finitos=True; concave_flagged:Co máximo=0.3071, |U|máx=50.786m/s, k mín=0.2, omega mín=51.4, finitos=True; nonconvex_confirmed:Co máximo=0.3071, |U|máx=50.786m/s, k mín=0.209, omega mín=54.2, finitos=True.

## Interpretación y continuación

En la ventana común disponible, la fuerza de B cambia -41.364% respecto de O y su Cd propio cambia -2.274%. Ambas magnitudes disminuyen en estos datos exploratorios.

Identidad de normalización: FxB/FxO=0.586357=0,6×0.977261. La reducción de fuerza y la reducción de Cd propio son magnitudes diferentes. La pequeña diferencia de Cd propio no puede declararse resuelta frente a una incertidumbre espacial todavía no cuantificada.

En0,1–0.15s: sigma/media=0.0084%, deriva entre mitades=+0.0002%, y duración=10.417tiempos convectivos D/U con D=0,2m. Se observa una meseta de baja deriva y fluctuación según el tamiz descriptivo1%. Este tamiz no demuestra estacionariedad estadística.

Ningún resultado constituye un ganador validado: faltan independencia de malla, paso temporal y dominio y muestreo estadístico suficiente. La baja fluctuación de una solución URANS casi estacionaria no demuestra que se reproduzca la dinámica física real de la estela. La geometría tiene40 % menos área frontal, de modo que esa contribución debe separarse del coeficiente basado en área propia. La siguiente validación relevante es sensibilidad de malla/pared; alargar solamente el tiempo no resolvería esa incertidumbre. Se detuvo al objetivo autorizado; no se continúa más allá de0,15s.

Reinicio: casos/B conserva todos los campos seriales guardados, y el último checkpoint MPI0,15s con U,p,k,omega,nut,phi, históricos *_0, uniform/time y malla particionada. Tras verificar la reconstrucción completa se retiraron únicamente checkpoints MPI intermedios duplicados y VTK no usados; los campos físicos de todos los tiempos permanecen en formato nativo. Se conservan VTK de pared de todos los tiempos y de volumen en los cinco cortes seleccionados, además de curvas, figuras y datos de análisis. Manifiesto de retiradas: informes/limpieza_manifest.csv, resumen resultados/B/conservacion.json. Entradas originales congeladas en resultados/B/entradas_sha256.json; autorización exacta en informes/AUTORIZACION_B_actual.json. Los logs completos y eventos de supervisión se conservan en casos/B/logs_piloto y logs_extension.
