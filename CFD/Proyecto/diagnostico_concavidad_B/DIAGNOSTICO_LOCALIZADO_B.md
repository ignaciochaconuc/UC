# Diagnóstico localizado de la concavidad de B

Fecha: 8 de diciembre de 2026. Se analizó únicamente la malla existente de `validacion_malla_B/ensayo_01/caso_B`, con 228 659 celdas y 9760 marcadas por el test ampliado. No se regeneró ninguna malla, no se ejecutó CFD ni se modificaron diseños, diccionarios o resultados de etapas anteriores.

**Hallazgo principal:** las 9760 celdas marcadas están en el lado grueso de una interfaz de refinamiento. Solo 24 pertenecen al set de capas añadidas y ninguna es adyacente a la tapa. Se confirma no convexidad de la conectividad en el 97,5 % de las marcadas, a la tolerancia declarada. La prioridad es revisar las transiciones y la extensión innecesaria del refinamiento del auxiliar cilíndrico, conservando los parámetros de extrusión que recuperaron tres capas sobre toda la superficie. La información actual identifica la asociación topológica, pero no demuestra en qué etapa temporal se creó cada deformación.

## 1. Método y límites de la atribución

Se cruzaron `concaveCells`, `addedCells`, `cellLevel`, owner/neighbour, puntos y caras nativos y los registros de snappy/checkMesh. Se considera una interfaz de refinamiento cuando una cara interna conecta celdas de distinto `cellLevel`; no se infiere solo por proximidad a una caja geométrica. La diferencia máxima entre niveles vecinos es uno: no aparecen saltos de dos o más niveles en una sola cara.

Para cada celda marcada se recalcularon centros y normales de caras en doble precisión, un centro volumétrico de su representación facetada, distancia a la superficie STL y pruebas geométricas de convexidad. La búsqueda de superficie más cercana usa un localizador sobre el STL existente. La localización final utiliza los centros calculados desde la malla nativa: los centros/subvolúmenes exportados por VTK no se usan como referencia de calidad de las celdas problemáticas. En algunas celdas no convexas, la descomposición exportada difiere del volumen nativo y puede desplazar un centro agregado; la versión preliminar del análisis se conservó en auditoría.

No hay una instantánea independiente de la malla justo antes de las capas: los registros indican que se escribió en `constant`, pero la escritura final sustituyó esa instancia durante el ensayo ya realizado. Por eso no se puede separar rigurosamente qué deformación fue introducida por snap y cuál por la contracción medial de capas. No se generó una malla adicional para resolver esa limitación.

## 2. Localización espacial

Se adopta una distancia de 10 mm al STL para distinguir la zona próxima al cuerpo del volumen exterior. Dentro de ella se clasifica por el punto más próximo: curva anterior x<−20 mm, banda posterior curva −20≤x<0 mm y tapa x≈0. Son regiones de localización de celdas de fluido, no necesariamente celdas que tocan la pared.

| Región | Celdas marcadas | % de las 9760 |
| --- | --- | --- |
| Cerca de banda/borde posterior | 372 | 3.811% |
| Cerca de superficie curva anterior | 519 | 5.318% |
| Cerca de tapa | 180 | 1.844% |
| Volumen exterior, distancia al espejo >10 mm | 8689 | 89.027% |

Solo **8 celdas marcadas son adyacentes al patch curvo** y **0 al patch posterior**. Las 180 clasificadas cerca de la tapa están en el fluido próximo, sin compartir una cara con ella. La distancia mediana al espejo es 21.25 mm; el percentil 95 es 573.3 mm. Por tanto, no corresponde intentar resolver todos los avisos cambiando la normal o el espesor de la capa de pared.

![Distribución por niveles](figuras/localizacion_niveles.png)

![Detalle próximo al cuerpo](figuras/detalle_cuerpo.png)

Los casos con mayor déficit de volumen respecto de su envolvente convexa se agrupan cerca de la curva, en x≈−37 a −41 mm, radio≈97–98 mm y a unos 2,5 mm del STL, sobre el lado nivel 4 de la transición hacia nivel 5. Por ejemplo, la celda nativa 32406 tiene déficit de 14,61 % en la representación facetada empleada. No está dentro de `addedCells`. Estos casos locales merecen atención aun cuando numéricamente dominen los avisos alejados del espejo.

## 3. Capas frente a transiciones de refinamiento

| Asociación | Celdas | % de las marcadas |
| --- | --- | --- |
| Dentro de addedCells y tocando interfaz de niveles | 24 | 0.246% |
| Fuera de addedCells y tocando interfaz de niveles | 9736 | 99.754% |
| Sin contacto directo con interfaz de niveles | 0 | 0 % |

Esta partición es excluyente y suma 9760. El porcentaje asociado topológicamente a interfaces es **100 %**; la pertenencia a capas se solapa con esa asociación. Además, 140 celdas no pertenecientes a capas son vecinas directas de una celda añadida; esa vecindad no las convierte en capas y no altera la partición.

| Interfaz | Marcadas en lado grueso | Marcadas en lado fino | % del total marcado |
| --- | --- | --- | --- |
| 0-1 | 768 | 0 | 7.869% |
| 1-2 | 919 | 0 | 9.416% |
| 2-3 | 796 | 0 | 8.156% |
| 3-4 | 2108 | 0 | 21.598% |
| 4-5 | 5169 | 0 | 52.961% |

El 52,96 % se encuentra en 4–5 y el 21,60 % en 3–4. **Ninguna celda de nivel 5 está marcada.** El patrón es compatible con caras subdivididas del lado grueso que dejan de ser coplanares al deformarse la malla, y con reentrancias en los poliedros de transición. No es evidencia de un colapso general de las capas prismáticas.

## 4. Concavidad real y efecto de caras no planas

El test de Foundation 14 comprueba si el centro de otra cara queda al lado positivo del plano medio de una cara, con tolerancia angular: q=(Cj−Ci)·ni/|Cj−Ci| >−10⁻⁶. Puede marcar coplanaridad y depende del plano medio elegido para caras alabeadas. El valor q positivo no es, por sí solo, una certificación independiente de concavidad de un sólido con caras no planas.

Se aplicaron comprobaciones complementarias:

| Prueba | Resultado | Interpretación |
| --- | --- | --- |
| Test de planos: q>10⁻⁵ | 9188 (94,14 %) | Positivo con el criterio auxiliar anterior |
| Test de planos: abs(q)≤10⁻⁵ | 572 (5,86 %) | Avisos casi coplanares; no todos son necesariamente inocuos |
| Cara testigo alabeada | 8936 (91.56 %) | Alabeo >10⁻⁶ del tamaño diagonal de celda |
| Soporte en cara casi plana, con margen superior al alabeo | 1266 (12,97 %) | Evidencia auxiliar dependiente de tolerancia |
| Soporte en cara plana a tolerancia absoluta de 10⁻¹² m | 0 | Esta prueba por sí sola no certifica la concavidad |
| Vértice o arista de contorno dentro de la envolvente convexa | **9516 (97,50 %)** | No convexidad de la conectividad existente, independiente de la diagonal elegida para las caras |

La primera cifra preliminar de 1946 se basaba en caras casi planas y no se usa como certificación estricta. Al exigir una salida superior al alabeo de la cara más máx(10⁻¹⁰ m,10⁻⁷L), quedan 1266; al exigir cara plana a 10⁻¹² m y salida >10⁻¹⁰ m, no hay casos. Esto muestra por qué el plano medio de una cara alabeada no basta para separar causas.

La prueba más concluyente comprueba los **vértices y puntos medios de las aristas originales** frente a los planos de la envolvente convexa. Si una arista de contorno recta o un vértice queda estrictamente dentro del hull por más de máx(10⁻¹⁰ m,10⁻⁶L), la celda no puede ser convexa conservando esa conectividad. Se confirma esa condición en **9516 celdas**, incluidas 9311 con algún vértice interior. La profundidad interior máxima medida en puntos medios de aristas es 0,324 mm. Esta prueba evita elegir una diagonal para las caras no planas.

Las **244 restantes (2,50 %)** son todas casi coplanares según el test de planos; no se confirma no convexidad por encima de la tolerancia de aristas/vértices. Su déficit relativo de volumen máximo es 3,05×10⁻⁶ (0,000305 %), compatible con un aviso geométrico muy pequeño. Se mantienen identificadas como casos no confirmados, no como una certificación exacta de convexidad. Los umbrales son diagnósticos y no límites CFD normalizados.

También se comparó el volumen firmado de la superficie triangulada en abanico desde cada centro de cara con el de la envolvente convexa de todos sus vértices: δ=(Vhull−Vfan)/Vhull. Para caras no planas esta medida depende de cómo se representa su superficie; describe la malla discreta adoptada y no la geometría CAD del espejo.

| Déficit relativo δ | Celdas | % marcado |
| --- | --- | --- |
| δ≤10⁻⁸ | 4 | 0.041% |
| 10⁻⁸<δ≤10⁻⁵ | 532 | 5.451% |
| 10⁻⁵<δ≤10⁻³ | 4821 | 49.395% |
| δ>10⁻³ | 4403 | 45.113% |

La mediana del déficit es **0.0837 %**, el p95 **0.821 %** y el máximo **14.61 %**. En 4403 celdas supera 0,1 %; 1040 de ellas están a ≤10 mm del espejo y 3363 más lejos. Solo cuatro presentan δ≤10⁻⁸ con esta representación; ese conteo no se confunde con las 244 no confirmadas por la prueba independiente de aristas/vértices. No es defendible descartar las 9760 como simples falsos positivos del test de caras no planas; tampoco corresponde equiparar toda concavidad microscópica con un fallo grave del solver.

![Déficit respecto de envolvente convexa](figuras/no_convexidad.png)

## 5. Qué muestran los registros y qué impide o no impide ejecutar

La última comprobación estándar y la configurada pasan. No se detectan volúmenes negativos, tetraedros o pirámides inválidos, regiones desconectadas ni fallos de direccionamiento. Indicadores existentes:

| Indicador | Malla B ensayada | Límite configurado / lectura |
| --- | --- | --- |
| No ortogonalidad máxima | 63,328° | 65°; margen pequeño |
| Skewness máximo | 0,75284 | 4 interno / 20 límite |
| Determinante mínimo | 0,226795 | 0,001 |
| Peso de interpolación mínimo | 0,116890 | 0,05 |
| Relación de volúmenes mínima | 0,036552 | 0,01 |
| Volumen mínimo | 4,9954×10⁻¹⁰ m³ | Positivo |
| Planitud de cara mínima | 0,83953 | El test ampliado de planitud pasa |
| Caras con ángulos cóncavos | 21 | Aviso persistente |
| Capas y primera distancia normal | 3 capas / ≈0,225 mm | Recuperadas y medidas |

**No se observa un impedimento geométrico duro que haga necesariamente imposible arrancar el solver. Eso no acredita estabilidad, precisión ni seguridad de una integración prolongada.** Las no convexidades y la escasa holgura de no ortogonalidad justifican seguir condicionando la aceptación; un futuro piloto necesitaría autorización y controles de residuos, continuidad, Courant y y+. La comprobación ampliada sigue fallando un control. En esta revisión no se ejecutó el solver ni se levantó esa condición de aceptación.

El log de snap registra la fusión de 4220 conjuntos de caras y la eliminación de 2358 puntos de aristas rectas. `mergeFaces false` evita la fusión en la etapa de capas, pero no desactiva esa fusión previa de snap en esta implementación. Es una posible contribución local a la forma de los poliedros de pared, pero **no explica por sí sola los miles de avisos en transiciones internas alejadas**. No se recomienda cambiar `resolveFeatureAngle` a ciegas para suprimirla: alteraría también el tratamiento de aristas y refinamiento.

## 6. Por qué hay tantas celdas y dónde reducir coste

El auxiliar `anilloPosterior` está definido como un **cilindro finito cerrado**, x∈[−25,15] mm y radio 95 mm, con refinamiento nivel 5 a 4 mm de su superficie. Su cálculo de distancia incluye los discos extremos, como confirma el código local de Foundation 14. El disco aguas arriba queda dentro del cuerpo; el de aguas abajo crea una lámina de refinamiento fino frente a buena parte de la tapa y del núcleo de estela, aunque no sea el borde que se quería resolver.

| Componente del cilindro más próxima | Celdas actuales de nivel 5 |
| --- | --- |
| lateral | 69572 |
| disco_aguas_arriba | 0 |
| disco_aguas_abajo | 32044 |

Hay **101 616 celdas de nivel 5**, el **44.44 %** de toda la malla. De ellas, 32 044 están más cerca del disco aguas abajo y 31 712 están además a ≤4 mm de ese disco. La clasificación se hace por componente más próxima; incluye celdas añadidas y buffers que heredan nivel, por lo que no es un historial exacto de creación de cada celda.

Un tubo anular de radio menor 12 mm alrededor del círculo x=−5 mm, r=95 mm contiene 27 918 centros actuales de nivel 5; **73 698** de los centros de nivel 5 quedan fuera. Es una medida del exceso potencial de extensión, **no un pronóstico de cuántas celdas se eliminarían**: una malla nueva cambia posiciones, buffers y supervivencia de capas. No se convierten estos conteos en minutos de CFD sin una nueva medición.

![Selecciones auxiliares de refinamiento](figuras/refinamiento_auxiliar.png)

Reducir esa extensión fina puede ahorrar tanto celdas como interfaces 4–5. No se propone bajar el nivel de la tapa de 4 ni reducir globalmente la resolución superficial, porque eso arriesga la recuperación lograda. Mantener capas/espesores y reducir volumen auxiliar es una intervención más localizada. El ahorro de tiempo CFD también depende del Δt y del trabajo por paso; no se garantiza proporcionalidad con el número de celdas.

## 7. Dos alternativas de corrección como máximo

### Alternativa 1 — Refinamiento anular realmente localizado: probar primero

**Cambiar solo la selección auxiliar que origina el nivel 5**, conservando de partida el resto de snap, extrusión, superficie/tapa nivel 4, caja posterior y `nCellsBetweenLevels=4`.

Propuesta geométrica concreta para ese auxiliar: círculo cerrado en x=−0,005 m y radio 0,095 m, con zona fina tubular de radio menor ≈0,012 m. Puede representarse en Foundation 14 mediante `extrudedCircle` alrededor de una línea circular cerrada auxiliar `.eMesh`: radio de superficie tubular 0,006 m y refinamiento por distancia `((0.006 5)(0.014 4))`. Se usaría **modo distance**, sin depender de una selección inside; así el nivel 5 cubre aproximadamente hasta 12 mm de la línea, incluidos los puntos interiores del tubo. La superficie auxiliar y su `.eMesh` serían solo ayudas de refinamiento: no tocarían el STL ni añadirían un cuerpo físico.

Los parámetros son una propuesta inicial, no un caso probado. El tipo está disponible en el código local; todavía no se generó la línea auxiliar ni se verificó su selección efectiva con snappy. Debe comprobarse que el tubo cubra todo el arco de 10 mm y su unión con la tapa, que el buffer de nivel 4 lo envuelva sin interfaces coincidentes innecesarias y que la tapa conserve su resolución y capas.

**Motivo de prioridad:** actúa sobre la interfaz 4–5, que reúne el 53 % de los avisos, y elimina el refinamiento asociado al disco auxiliar aguas abajo. Puede reducir coste sin alterar las columnas de capas. No se espera eliminar automáticamente los avisos 0–1, 1–2 y 2–3 ni se promete cobertura 100 % antes de un ensayo.

En una futura ejecución autorizada, conservar instantáneas tras castellated, snap y capas, usando la misma receta de calidad y esta única modificación de selección. Esas instantáneas permitirían atribuir la deformación sin otro cambio simultáneo. Comparar interfaces por nivel, concavidad/δ, no ortogonalidad, fidelidad de tapa y cobertura por área. No aceptar un menor número de avisos si empeoran las capas o aparecen fallos de volumen/tetraedros.

### Alternativa 2 — Suavizado del desplazamiento interno al extruir, condicionado al origen temporal

Si las instantáneas muestran que las transiciones eran aceptables después de snap y se deforman durante la contracción medial de capas, probar **`nSmoothDisplacement 5` en `addLayersControls`**, manteniendo primero todos los demás controles y el mismo criterio de refinamiento de la alternativa 1. Su valor efectivo actual es 0, según la implementación local. El parámetro aplica suavizado λ–μ al campo de desplazamiento interno, respetando los puntos fijados por el algoritmo; no cambia el número de capas solicitado.

Mantener `firstLayerThickness=0.00045`, expansión 1,2, tres capas, `mergeFaces false`, buffer de dos celdas y todos los umbrales actuales. No modificar a la vez `nSmoothSurfaceNormals`, `featureAngle`, tolerancia de snap o espesor: así se puede atribuir el efecto del nuevo suavizado. El coste añadido es de mallado, no un incremento deliberado de resolución CFD, aunque el número final de celdas podría variar por la supervivencia de capas.

**Límite de esta alternativa:** no resolverá necesariamente una concavidad ya creada por snap. No se debe activar para atribuir automáticamente todos los defectos a la extrusión. Si las instantáneas descartan ese origen, esta alternativa no sería la siguiente prueba justificada. Se conserva como hipótesis controlada, sin afirmar mejora antes de ejecutar.

## Recomendación

**Probar primero la alternativa 1**, una vez autorizada: sustituir la selección cilíndrica por una selección tubular del borde, mantener intactos los controles de capas que funcionaron y guardar las tres etapas. Es la intervención con mayor fundamento espacial/topológico y con oportunidad directa de reducir coste. La alternativa 2 queda condicionada a demostrar que el movimiento de capas deforma las interfaces.

No se preparó ni ejecutó una tercera alternativa, no se relajaron umbrales y no se cambió ningún archivo de los casos existentes. La cobertura 100 % ya obtenida queda como referencia a preservar; si en un futuro ensayo no se conserva íntegramente, deberá revisarse por región junto con la calidad, sin forzar extrusión a costa de celdas inválidas.

## Evidencia y reproducción

- `resultados/celdas_localizadas.csv`: una fila por cada celda nativa marcada, coordenadas, distancia al STL, pertenencia a capas, interfaz, pruebas de convexidad y volúmenes.
- `resultados/diagnostico.json`: particiones y estadísticas; `cruces.json`: lado grueso/fino, pares de niveles y peores casos identificados.
- `resultados/seleccion_auxiliar.json`: conteos sobre el volumen de refinamiento existente; no es una malla nueva.
- `figuras/`: localización, detalle próximo al cuerpo, no convexidad y comparación de selecciones auxiliares.
- `auditoria/`: logs, hashes de entradas y análisis preliminar conservado.

Fuentes primarias locales inspeccionadas: [test de concavidad](/opt/openfoam14/src/meshCheck/primitiveMeshCheck/primitiveMeshCheck.C:1134), [distancia al cilindro](/opt/openfoam14/src/meshTools/searchableSurfaces/cylinder/cylinder_searchableSurface.C:96), [superficie tubular extrudedCircle](/opt/openfoam14/src/meshTools/searchableSurfaces/extrudedCircle/extrudedCircle_searchableSurface.H:25) y [suavizado interno del desplazamiento](/opt/openfoam14/src/mesh/snappyHexMesh/externalDisplacementMeshMover/medialAxisMeshMover.C:1640).
