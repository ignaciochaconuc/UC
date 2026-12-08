# Informe exploratorio: geometrías del espejo

Fecha: 8 de diciembre de 2026.

Se completaron cuatro geometrías verificadas, cuatro mallados independientes y cuatro pruebas CFD de funcionamiento hasta **0,002 s**, bajo límites de recursos. No se ejecutó la extensión preliminar de 0,12 s porque su coste proyectado excedía el presupuesto local. **No existe evidencia suficiente para seleccionar el mejor candidato ni calcular Cd medio aerodinámico.** El diseño B presenta además cobertura de capas insuficiente y debe corregirse antes de compararlo cuantitativamente.

## Antecedentes y alcance

Se revisaron los archivos locales, el diagnóstico `etapa1/DIAGNOSTICO_MALLA.txt` y el repositorio GitHub `ignaciochaconuc/UC`; HEAD y origin/main coincidían en `6f663ee4469b632e896254d4afd928e3b0f73f68`. Las referencias y hashes iniciales están en `auditoria/plan_inicial.json`. Se usaron el STL original de `etapa2_cluster/casos/base/original`, el generador previo de `etapa3_modificado` y los diccionarios locales de `etapa1/Espejo_OF14/base_piloto01`. Las copias de entrada permiten reproducir sin modificar esas etapas.

El piloto anterior tenía 333 018 celdas, cobertura insuficiente de capas para low-Re y y+ elevado; no constituye una referencia low-Re validada. Su tiempo disponible era aproximadamente 0,00217 s. Se mantuvieron física y esquemas locales técnicamente funcionales, preparando un dominio común para una exploración aislada. No se reutilizaron mallas ni se recuperaron archivos faltantes del clúster.

## Geometrías y verificaciones

Eje x, flujo +x, nariz en x≈−0,09997 m y cara posterior plana en x=0. Radio máximo 0,1 m, diámetro circunscrito 0,2 m. Los límites cartesianos son ligeramente menores por la discretización azimutal. Los cuatro conservan la misma proyección poligonal, Aref=0,03140331153 m²; equivale al círculo de 200 mm con una diferencia de discretización de aproximadamente 0,04 %. La diferencia de área proyectada entre candidatos es inferior a 5×10⁻¹⁰ m².

- **O:** STL original byte a byte, incluidas sus caras alargadas; no se retocó su geometría ni triangulación.
- **A:** familia del primer diseño, x=−H cos(θ)^α, r=R sin(θ), α=1,4. Cambia la distribución de curvatura. Se retesseló con anillos adaptativos y tapa distribuida para eliminar triángulos diminutos cerca del polo; no es una copia binaria del STL modificado anterior.
- **B:** frente elipsoidal con profundidad H−rb, desplazado rb, unido a un arco circular de radio **rb=10 mm**. La unión es tangente, aunque no exige continuidad de curvatura. El radio máximo aparece en x=−10 mm; el arco termina tangente al plano posterior. **La tapa plana tiene diámetro 180 mm**, mientras que el diámetro máximo y área frontal siguen siendo 200 mm y Aref común. El frente también cambia ligeramente respecto de O; este ensayo no aísla exclusivamente el redondeo del borde.
- **C:** x=−H+Ht, r=R√[t(t+2a)/(1+2a)], a=0,10, t∈[0,1]. Perfil cercano al cono, con radio de punta finito ≈8,34 mm, frente circular y base posterior plana. La triangulación inicial tenía caras estrechas: se sustituyó por conexión explícita de anillos antes del mallado; ambas versiones se conservaron.

Todos los STL finales son cerrados, conexos, orientados consistentemente hacia fuera y con volumen firmado positivo: Euler=2, cero caras degeneradas. `surfaceCheck -checkSelfIntersection` no detectó autointersecciones. Esto es una comprobación geométrica discreta, no una certificación CAD exacta. Calidad de triángulo: 1 corresponde a equilátero.

| Diseño | Triángulos | Área total [m²] | Volumen [m³] | Calidad mínima |
| --- | --- | --- | --- | --- |
| O | 8316 | 0.09420363 | 0.002092293 | 0.0283 |
| A | 11800 | 0.08945912 | 0.001845882 | 0.6523 |
| B | 12574 | 0.09354854 | 0.002182858 | 0.5992 |
| C | 10184 | 0.07744507 | 0.001132971 | 0.6620 |

![Perfiles STL](figuras/perfiles_superpuestos.png)

Las vistas [lateral](figuras/geometrias_lateral.png), [frontal](figuras/geometrias_frontal.png) e [isométrica](figuras/geometrias_isometrica.png) incluyen los cuatro modelos. Parámetros y perfiles están en `geometrias/`; métricas completas en `resultados/geometria.json`.

## Configuración CFD común

OpenFOAM **Foundation 14**, solver modular `foamRun -solver incompressibleFluid`; no es OpenCFD v2412. Aire incompresible a propiedades de 25 °C: U=41,67 m/s, ρ=1,184 kg/m³, μ=1,85×10⁻⁵ Pa·s y ν=1,5625×10⁻⁵ m²/s; Re_D≈533 376. URANS k–ω SST, PIMPLE con 2 correctores externos, 2 de presión y 1 no ortogonal. k inicial/entrada=0,260458335 m²/s², ω=66,554966 s⁻¹, iguales en los cuatro casos.

Dominio x∈[−1,1;2] m, y,z∈[−0,6;0,6] m; bloque inicial 52×20×20. Entrada U fija, salida p=0 con U inletOutlet, laterales slip, espejo noSlip. Bloqueo frontal ≈2,18 %. Este dominio simétrico común se diferencia del montaje anterior próximo a una pared: los coeficientes de ambas etapas no son directamente intercambiables. No se comprobó independencia del dominio.

Se eligió **nutUSpaldingWallFunction + kqRWallFunction + omegaWallFunction** para todos, dada la resolución local incapaz de justificar low-Re. Se solicitaron 3 capas, primer espesor 0,45 mm, expansión 1,2 y espesor total nominal 1,638 mm. La distancia mediana real del centro de primera celda a la pared es ≈0,225 mm. Esto no garantiza capas uniformes ni validez del modelo de pared; la distribución real se analiza abajo.

Superficie nivel 3 (≈7,5 mm), aristas nivel 4 (≈3,75 mm), refinamiento por distancia y dos cajas de estela comunes, niveles 2 y 1. El radio de redondeo de B queda pobremente resuelto con esta malla económica. Los números de celdas distintos son producto de geometría y supervivencia de capas, no de niveles solicitados diferentes.

Esquema temporal backward, con arranque propio de la implementación; U linearUpwind con gradiente limitado, k/ω limitedLinear, laplacianos y gradientes normales con corrección limitada 0,5. Presión GAMG/DICGaussSeidel, tolerancia 10⁻⁷, relTol=0,05 y pFinal relTol=0; U/k/ω smoothSolver, tolerancia 10⁻⁸, relTol=0. Δt inicial=2×10⁻⁷ s, adaptación con Co≤0,5 y Δt máximo=5×10⁻⁵ s. Dirección de arrastre +x y Aref idénticas; p es cinemática y las figuras la multiplican por ρ para mostrar Pa relativos a la salida.

## Calidad de malla y diagnóstico de capas

| Caso | Celdas | No ortog. máx. [°] | Skewness máx. | Celdas cóncavas | Mallado [s] |
| --- | --- | --- | --- | --- | --- |
| O | 67616 | 50.50 | 3.092 | 3615 | 19.1 |
| A | 67428 | 50.43 | 0.958 | 3585 | 21.5 |
| B | 56762 | 45.91 | 0.689 | 2433 | 15.5 |
| C | 66618 | 50.50 | 0.690 | 3376 | 16.0 |

Los controles estándar `checkMesh` y `checkMesh -meshQuality` pasan. La comprobación ampliada `-allGeometry -allTopology` **no pasa íntegramente**: identifica las celdas cóncavas anteriores (≈4–5 %). Volúmenes, pirámides y tetraedros de caras pasan; no se detectaron otros fallos ampliados. Se permitió únicamente una prueba funcional exploratoria con esta limitación explícita. No se declara validación geométrica completa ni aptitud para resultados de producción. Se conservan los sets de diagnóstico y los tres logs de comprobación por caso.

| Caso | Área con ≥1 capa | Cobertura cara plana | y+ medio por área | y+ p95 por área | y+ máximo | Área y+>300 |
| --- | --- | --- | --- | --- | --- | --- |
| O | 97.74% | 95.80% | 34.37 | 45.20 | 312.5 | 0.013% |
| A | 97.58% | 95.53% | 34.18 | 45.81 | 251.4 | 0.000% |
| B | 58.26% | 0.00% | 115.34 | 576.99 | 1008.6 | 8.155% |
| C | 98.07% | 98.62% | 30.22 | 44.56 | 300.8 | 0.133% |

La cobertura se mide por área en `nSurfaceLayers` de la malla inicial, no por número de caras; significa al menos una capa, no necesariamente las tres. y+ corresponde al instante 0,002 s, todavía transitorio. Los JSON separan superficie curva y plana, histogramas y percentiles.

**Correcciones necesarias antes de una selección:**

1. B pierde todas las capas de la tapa y el 23 % de la zona curva. Revisar la resolución local del arco de 10 mm y la transición a la tapa, extracción de aristas, ajuste superficial y tratamiento de normales/extrusión en esa unión. La cara plana que queda sin capas presenta y+ excesivo; el 8,16 % del área total supera 300. La causa exacta requiere comprobar nuevos mallados, no se atribuye solamente al valor de `featureAngle` sin verificarlo.
2. Refinar la superficie/borde redondeado de forma consistente en los cuatro diseños y volver a medir cobertura, espesores y fidelidad STL→malla. No aceptar el menor número de celdas de B como ventaja computacional sin corregir su resolución de pared.
3. Localizar los sets de celdas cóncavas y corregir transiciones, snap y extrusión. No relajar umbrales para esconder los avisos. O conserva triángulos originales alargados y su mayor skewness también merece atención.
4. Comprobar la distribución y+ con flujo desarrollado, capas y sensibilidad espacial. Spalding común evita mezclar modelos, pero no demuestra independencia del tratamiento de pared. No intentar convertir estas mallas económicas en low-Re cambiando solo una condición de contorno.

No se regeneraron mallas tras este diagnóstico: se preserva el ensayo realizado y se evita iniciar una nueva campaña local.

## Ejecución, estabilidad y coste

Límites implementados: 4 tareas MPI, casos secuenciales, 300 s de solver por caso, 1200 s agregados, RSS agregado ≤4 GiB y reserva de RAM disponible ≥3 GiB. Mallado limitado a 120 s/caso y máximo 200 000 celdas. El monitor solicita escritura y parada segura al alcanzar un límite, con terminación posterior si no responde. El muestreo de RAM es periódico y la suma RSS puede contabilizar páginas compartidas varias veces.

| Caso | Tiempo físico [s] | Pasos | Solver real [s] | RSS pico [MiB] | Co máximo | Extensión a 0,12 s estimada [min] |
| --- | --- | --- | --- | --- | --- | --- |
| O | 0,002 | 225 | 54.3 | 679 | 0.4992 | 42.0 |
| A | 0,002 | 242 | 67.4 | 677 | 0.4993 | 65.3 |
| B | 0,002 | 101 | 25.7 | 659 | 0.4988 | 18.1 |
| C | 0,002 | 204 | 59.9 | 674 | 0.4992 | 46.1 |

Las cuatro pruebas terminaron normalmente (`End`, retorno 0), sin NaN ni errores fatales y con fuerzas registradas. El tiempo total de solver fue **207,36 s**. Las proyecciones proceden de los últimos 40 pasos de arranque: son orientativas, no una predicción garantizada. Suman ≈172 min adicionales frente a 16,5 min restantes del presupuesto. El filtro de coste bloqueó la extensión **antes de iniciar otro solver**; el objetivo preparado de 0,12 s se conservó. No se recortó ese objetivo para fabricar una clasificación.

Los CSV de residuos y continuidad están disponibles por caso. Las resoluciones intermedias de presión usan relTol=0,05 y no deben confundirse con pFinal. Por ejemplo, el último pFinal de O acaba en 9,45×10⁻⁸ y el último error global de continuidad en −8,39×10⁻¹⁵. El balance externo final disponible difiere menos de 10⁻⁸ %; el muestreo de caudales no coincide exactamente con el último instante. Estos indicadores muestran funcionamiento numérico en este intervalo, no convergencia aerodinámica.

Los máximos de Co recalculados con los campos finales se localizan cerca de la zona posterior/borde; los Δt necesarios son pequeños aunque las mallas tengan pocas celdas. El Co del campo final puede diferir del registrado antes de cada paso. Ambos se conservan; no se elevó arbitrariamente Co para reducir coste.

## Fuerzas y campos disponibles

D/U≈0,0048008 s. La prueba dura **0,417 D/U** y el flujo recorre solo 83 mm: todavía no se desarrolla la estela. No hay ventana estable, media temporal, RMS aerodinámico ni reducción porcentual de arrastre defendibles. Las variaciones de Cd(t) son transitorios de arranque; sus series completas y componentes están disponibles para inspección. No se usa la dispersión de este arranque como medida de fluctuación estacionaria.

La siguiente tabla muestra **solo el último valor instantáneo a 0,002 s**, sin orden de mérito:

| Caso | Cd instantáneo | Componente presión | Componente viscosa |
| --- | --- | --- | --- |
| O | 0.912502 | 0.897883 | 0.014620 |
| A | 1.055349 | 1.042141 | 0.013207 |
| B | 0.553164 | 0.536545 | 0.016619 |
| C | 1.685879 | 1.679386 | 0.006493 |

La suma de fuerzas dimensionales y su normalización concuerda con Cd registrado con discrepancia relativa máxima <6×10⁻¹³. Las componentes son coeficientes en la tabla; sus fuerzas en N están en `drag_components.csv`.

![Cd de arranque](figuras/Cd_comparacion_detalle.png)

También se conserva [Cd completo](figuras/Cd_comparacion_completa.png), incluido el impulso inicial. El gráfico de detalle oculta únicamente t<0,0001 s para visualizar las curvas; no calcula promedios ni elimina muestras de los datos.

![Velocidad en el arranque](figuras/campos_U_arranque.png)

![Presión en el arranque](figuras/campos_p_arranque.png)

Los cortes y=0 utilizan los mismos límites espaciales y de color entre diseños. Muestran aceleración alrededor del cuerpo y déficit de velocidad inmediatamente detrás, propios del arranque; no permiten estimar una estela asintótica. Se extrajeron perfiles Ux/U∞ en x=0,1;0,2;0,5;1 m y un indicador de flujo inverso en 0<x<1,3 m, |y|,|z|<0,2 m:

| Caso | Volumen instantáneo Ux<0 [m³] | x máximo central de centros Ux<0 [m] |
| --- | --- | --- |
| O | 0.0009354 | 0.0400 |
| A | 0.0009627 | 0.0442 |
| B | 0.0003985 | 0.0103 |
| C | 0.0014038 | 0.0533 |

Estos son indicadores discretos instantáneos dependientes de ROI y malla; **x máximo de centros no es la longitud exacta de recirculación**. La menor región inversa de B no demuestra una mejor estela, en particular por su defecto de capas. Los perfiles aguas abajo apenas han tenido tiempo de responder.

## Recomendación y estado de entrega

No se selecciona candidato ganador ni dos diseños aerodinámicamente más prometedores con evidencia suficiente. A y C tienen cobertura de capas parecida a O y constituyen candidatos viables para seguir evaluando; eso no demuestra menor arrastre. B mantiene interés como hipótesis de control de separación, pero primero debe corregirse su malla. C no se favorece por su aspecto puntiagudo. No se hizo sensibilidad sobre dos candidatos porque aún no existe una selección sustentada y el coste de la simulación base ya excedía el presupuesto.

| Trabajo | Estado y alcance |
| --- | --- |
| Geometrías O/A/B/C y parámetros | Generados y comprobados con métricas STL y surfaceCheck |
| Cuatro casos Foundation 14 | Preparados y ejecutados hasta 0,002 s |
| Mallados | Generados; controles estándar pasan; concavidad ampliada pendiente y capas de B insuficientes |
| Funcionamiento del solver y registro de fuerzas | Verificados únicamente en el intervalo de arranque |
| Preliminares hasta 0,12 s | Preparados conceptualmente; ejecución bloqueada por coste; controlDict actual refleja 0,002 s |
| Cd medio, ranking y fluctuaciones desarrolladas | No disponibles; no validados |
| Independencia de dominio, malla y paso temporal | No realizada |
| Adaptación OpenCFD v2412 y Slurm | Pendiente; no se utilizó el clúster |

Para continuar: corregir y verificar mallados en una carpeta nueva, conservar física y tratamiento de pared común, adaptar diccionarios/solver a OpenCFD v2412 y contrastarlos con el caso real del clúster. Comprobar un piloto de funcionamiento allí antes de ampliar la duración. Estimar primero el coste para un transitorio suficiente y una ventana común estable, revisar balance, y+ y estela, y solo entonces comparar Cd medio, presión, viscosidad y fluctuaciones. El objetivo 0,12 s equivale a unos 25 D/U, pero no garantiza por sí solo convergencia estadística. La selección debe resistir una comprobación económica de resolución espacial y temporal; después corresponderá estudiar dominio, malla y paso temporal de manera formal.

Todos los archivos anteriores permanecen intactos. No se preparó una afirmación de validación para el artículo ni se envió trabajo al clúster. Los comandos y recursos de cada programa OpenFOAM constan en `auditoria/comandos.jsonl` y `casos/*/logs/*.resources.json`; las instrucciones de reproducción están en [README.md](README.md).
