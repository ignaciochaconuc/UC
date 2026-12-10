# Resultados de la campaña definitiva: diseños O y B

En la malla media, el arrastre del espejo pasó de **13,147 a 7,578 N**. La reducción fue del **42,36 %**. B también perdió un 40 % de área frontal y de superficie reflectante plana. Con el área frontal de cada diseño, el coeficiente de arrastre disminuyó un **3,93 %**. La reducción de fuerza se mantuvo en las tres mallas. La magnitud precisa de la mejora del coeficiente es más sensible a la discretización.

[Comparación por malla](comparacion_por_malla.csv) · [Ocho casos y controles](casos.csv) · [Figura vectorial](comparacion.pdf) · [Texto para Overleaf](comparacion.tex) · [Preparación del clúster](../../Espejo100k/) · [Geometría B](../../geometrias/B.stl)

![Fuerza media y coeficiente con área frontal propia en tres niveles de malla](comparacion.png)

## Archivos de resultados y trazabilidad

| Archivo original | Contenido |
|---|---|
| [resumen-969273.tar.gz](resumen-969273.tar.gz) | Cinco cálculos del espejo original. Incluye los estudios de dominio, malla y paso temporal. |
| [resumen-969310.tar.gz](resumen-969310.tar.gz) | Los mismos cinco casos y tres cálculos completos de B. Conserva además el registro parcial del trabajo cancelado 969276, excluido de todas las comparaciones. |

Los dos archivos mantienen su contenido original. Las carpetas de los cinco casos iniciales coinciden en ambos resúmenes. Para inspeccionar las series basta con el segundo. Si se extraen ambos, usar carpetas distintas. Los [hashes SHA-256](SHA256SUMS) permiten comprobarlos.

**Para comparar geometrías usar la tabla por malla.** En el CSV original, la columna `cambio_Cd_pct_vs_O` toma siempre O medio como referencia. Por eso el −44,47 % del B fino compara dos resoluciones distintas. Frente al original fino, la reducción de fuerza es del 42,69 %. En la tabla nueva un porcentaje positivo indica reducción.

## Comparación a igual nivel de refinamiento

Promedios temporales entre 0,20 y 0,30 s, con integración trapezoidal y paso variable. Cada fila compara el mismo dominio, condiciones, estrategia de refinamiento y Courant objetivo de 0,5. El cambio de superficie modifica el recuento final de celdas.

| Malla | Trabajos O / B | Celdas O / B | Fuerza O / B (N) | Reducción de fuerza | Cd propio O / B | Reducción de Cd propio |
|---|---|---|---|---:|---|---:|
| Gruesa | 969203 / 969277 | 54.491 / 52.284 | 12,366 / 7,122 | 42,41 % | 0,38308 / 0,36769 | 4,02 % |
| Media | 969200 / 969274 | 100.000 / 99.522 | 13,147 / 7,578 | 42,36 % | 0,40726 / 0,39124 | 3,93 % |
| Fina | 969204 / 969275 | 173.751 / 175.355 | 12,738 / 7,301 | 42,69 % | 0,39460 / 0,37694 | 4,48 % |

La velocidad es 41,67 m/s y la densidad es 1,184 kg/m³. OpenFOAM integra las fuerzas sobre el espejo. Se usa el área de O, 0,03140331 m², como referencia común. La proyección de B mide 0,01884199 m², el 60 % de la original. Por tanto, dividir el Cd común de B por 0,6 da su Cd propio. La reducción se calcula como 100 × (1 − B/O) para cada magnitud y cada par.

Si el Cd propio se mantuviera constante, el cambio de área por sí solo predeciría una reducción del 40 %. En la malla media se obtuvieron 2,36 puntos porcentuales adicionales. El efecto de área y el de coeficiente se combinan multiplicativamente. La pérdida de superficie reflectante debe discutirse junto con las restricciones de visibilidad.

En esa misma malla, la contribución de presión bajó de 12,767 a 7,282 N y la viscosa de 0,380 a 0,295 N. La presión explica el 98,48 % de los 5,569 N de reducción. Las fuerzas integradas permiten cuantificar ese aporte. Para localizar los cambios de presión, separación y recirculación se necesitan los campos espaciales.

## Verificación y límites

- **Tiempo y convergencia iterativa.** Las ocho series llegan a 0,30 s. El máximo residuo final registrado para la última corrección de presión de cada paso fue inferior a 1,01 × 10⁻⁷. El máximo desbalance de caudal muestreado en la ventana fue inferior a 2,83 × 10⁻⁷ %. La diferencia entre las dos mitades de la ventana fue inferior al 0,013 % de la media en todos los casos. Al iniciar el promedio en 0,15 s, la reducción de fuerza cambia menos de 0,02 puntos porcentuales en los tres pares. Estos controles describen las series calculadas.
- **Dominio y paso temporal.** Respecto de O medio, D_969201 amplió el dominio y redujo Cd un 0,88 %. T_969205 elevó el Courant objetivo a 1 y redujo Cd un 0,45 %. Se mantuvo el dominio compacto y el objetivo de 0,5 para comparar diseños. Estas pruebas se hicieron sobre O.
- **Malla.** Al pasar de media a fina, el Cd propio disminuyó un 3,11 % en O y un 3,65 % en B, referido a la media. Las tres resoluciones presentan una tendencia no monótona en ambos diseños. La reducción de fuerza entre diseños varía solo 0,33 puntos porcentuales, pero la mejora de Cd propio es del orden de la sensibilidad de cada solución a la malla. La magnitud de esa mejora debe interpretarse con cautela. El rango observado no constituye un intervalo de confianza ni demuestra independencia estricta.
- **Pared y geometría de celdas.** El control ampliado detectó concavidad en todos los casos. También hubo determinantes bajos en las dos mallas gruesas y en D. En la malla media se registraron 4.175 celdas cóncavas en O y 4.224 en B. Las medianas de y+ ponderadas por área al final fueron 51 y 56 sobre el espejo, 22 y 25 sobre la cara plana y aproximadamente 260 en la pared lateral. Se usaron funciones de pared. La zona de transición y las limitaciones de URANS SST condicionan la interpretación.

## Reproducir el análisis

Desde esta carpeta, ejecutar con Python 3.9 o posterior. La segunda orden requiere Matplotlib. El programa lee los dos comprimidos directamente, comprueba sus huellas, verifica los pares y las fuerzas y vuelve a integrar las series sin duplicar los casos compartidos.

```bash
python3 analizar.py
python3 analizar.py --figura
```

Para el artículo, copiar [comparacion.tex](comparacion.tex) y [comparacion.pdf](comparacion.pdf) a la misma carpeta del proyecto LaTeX, cargar `graphicx` e insertar `\input{comparacion}`. El fragmento se limita a los datos integrales comprobados.

## Reproducir los casos y recuperar los campos

Usar el [paquete base](../../Espejo100k/Espejo100k.tar.gz) y el [complemento B](../../Espejo100k/Comparacion_B_UC.tar.gz) con OpenCFD v2412. Descomprimir primero el paquete base. Extraer el complemento dentro de Espejo100k. En un clon del repositorio ya están los scripts y el lanzador extrae la malla de O si hace falta. Consultar la [guía base](../../Espejo100k/README.md) y la [guía de B](../../Espejo100k/B_UC/LEEME.md). Para una nueva ejecución sustituir los identificadores de referencia por los asignados por Slurm. El conjunto exploratorio de [casos locales](../../casos/) utiliza Foundation 14, otras fronteras y otra duración. Mantener sus estadísticas separadas.

Los resúmenes incluyen series de Cd, balances, tablas y registros. Los campos tridimensionales y las mallas reconstruidas se respaldaron por separado en [entrega-969311.tar.gz](https://github.com/ignaciochaconuc/UC/releases/download/CFD/entrega-969311.tar.gz) (370.031.832 bytes). Su procedencia se documenta en [Figuras/articulo_969311](../../Figuras/articulo_969311/README.md). El siguiente comando reproduce el procedimiento de respaldo utilizado en el clúster, si los directorios de cálculo originales siguen disponibles.

```bash
cd "/tmp0/$USER/Espejo100k"
sbatch B_UC/guardar.slurm entrega O_969200 D_969201 G_969203 F_969204 T_969205 B_969274 B_969275 B_969277
```

El procedimiento genera `entrega-<número del trabajo de guardado>.tar.gz`. El respaldo definitivo corresponde al trabajo 969311. Conservar aparte las carpetas processor* para posibles reinicios. En ParaView, abrir los archivos espejo.foam reconstruidos de O_969200 y B_969274, seleccionar 0,3 s y contrastar UMean y pMean en cortes y = 0 y z = 0 con escalas comunes. Para presión cinemática con referencia de salida cero, Cp medio = 2 pMean / 41,67². Usar los campos instantáneos de esfuerzo de pared con su tiempo indicado y contrastarlos con la zona de velocidad axial media negativa para analizar la separación y la estela.
