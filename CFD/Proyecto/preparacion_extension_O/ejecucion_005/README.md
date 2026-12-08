# O completado hasta 0,05 s

Consultar [INFORME_EXTENSION_O_005.md](INFORME_EXTENSION_O_005.md) y el [gráfico completo de Cd(t)](figuras/Cd_completo.png).

La extensión autorizada continuó O desde 0,002 hasta **0,05 s** con 4 MPI locales. Terminó normalmente en **642,96 s**, con pico RSS agregado de **697,04 MiB**, sin activar las guardas. No se ejecutó otra simulación ni se modificaron mallas. No se declara Cd medio representativo ni convergencia temporal: Cd y la estela siguen evolucionando.

## Resultados

- `../caso_O_extension/`: todos los campos originales de la copia y los nuevos tiempos, cuatro particiones MPI y reconstrucción serial.
- `../caso_O_extension/logs_extension/`: solver completo, monitor por paso, recursos cada 5 s, comando y estado final.
- `resultados/series/`: Cd(t), fuerzas de presión/viscosidad, residuos, continuidad, Courant, balances y datos originales de y+.
- `resultados/series_resumen.json`: ejecución, fuerzas finales y estimaciones A/C.
- `resultados/ventanas_descriptivas.csv`: estadísticas para diagnosticar deriva, **no medias representativas**.
- `resultados/campos_y_estela.json` y `.csv`: estela nativa, valores finitos y seguimiento del entorno de skewness máximo.
- `resultados/localizacion_skewness.json`: cara 211487 del patch espejo; skewness de contorno 3,09182 e interno máximo 0,88727.
- `resultados/yPlus_evolucion.csv` y perfiles por tiempo: evolución de pared y estela.
- `resultados/recomendacion_coste.json`: propuesta futura de O a 0,10 s, no ejecutada.
- `figuras/`: PNG y PDF de Cd completo/detalle, estabilidad, componentes, recursos, campos, perfiles y entorno de skewness.
- `auditoria/`: autorización, código empleado, posproceso, hashes y verificación de preservación.

## Qué se ejecutó

El solver se lanzó **una sola vez**, con el supervisor preparado y una copia que añade registro de recursos cada 5 s:

```text
source /opt/openfoam14/etc/bashrc
python3 ../scripts/ejecutar_extension_autorizada.py --ejecutar
```

Es un registro histórico: **no repetir el comando para iniciar otro cálculo**. El destino ya contiene el avance y sus protecciones impiden reutilizarlo como si aún estuviera en 0,002 s.

Después de terminar el solver se ejecutaron únicamente reconstrucción, `foamPostProcess -func CourantNo` y `foamToVTK` con los campos guardados. No hay avance físico en esas utilidades. El posproceso estuvo limitado a 120 s y pasó sus controles de recursos.

## Reproducir el análisis, sin CFD

Requiere Python con NumPy, SciPy, Matplotlib y VTK y conservar la estructura de carpetas hermanas. Las herramientas leen la malla y campos existentes:

```text
python3 scripts/geometria_exacta.py
python3 scripts/analizar_series.py
python3 scripts/analizar_campos.py
python3 scripts/informe.py
```

Los comandos documentan la secuencia, pero varios destinos rechazan sobrescritura. `informe.py` usa también `resultados/recomendacion_coste.json` como insumo de planificación preservado; ese JSON documenta las pendientes y la estimación del horizonte futuro, que no se ejecutó. Para una reproducción completa usar una réplica con los mismos datos de entrada y salidas de análisis vacías; no borrar los resultados entregados ni cambiar los campos originales. El paso de localización exacta se complementó con la separación de máximos de skewness interno y de contorno, registrada en `resultados/localizacion_skewness.json`.

`procesar_series.py` es una copia adaptada del analizador previo para incluir el log del piloto y `logs_extension/solver.log`. Conserva todos los segmentos de fuerzas. El volumen de estela y Co usan la malla nativa; las subdivisiones VTK se usan para visualización y perfiles, no para duplicar celdas o sustituir el volumen nativo.

Las medias de ventana están ponderadas por tiempo porque el paso es adaptativo. La prueba es exploratoria y no demuestra independencia de malla, dominio o paso temporal.

**Ejecución detenida. No se inició A/B/C, no se modificó B y no se envió trabajo al clúster.**
