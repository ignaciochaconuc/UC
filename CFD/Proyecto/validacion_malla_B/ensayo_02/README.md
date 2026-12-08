# Segundo ensayo de mallado B: auxiliar tubular

Ver [INFORME_ENSAYO_02.md](INFORME_ENSAYO_02.md) para resultados, comparación y limitaciones.

Se ejecutó **un solo nuevo mallado B**, sin CFD. El auxiliar cilíndrico se sustituyó por una superficie tubular sobre un círculo cerrado `.eMesh`. El STL, el nivel superficial 4 de la tapa, los parámetros de snap y extrusión y los umbrales de calidad permanecen idénticos al ensayo 01.

Resultado: **162 744 celdas**, tres capas en **100 % del área**, **5934 avisos de concavidad** y **5707 casos de no convexidad confirmada**. Se reducen tamaño, avisos y no ortogonalidad, pero persisten fallos ampliados y deterioros locales en capas. No se declara validación completa ni se inicia CFD.

## Entrega

- `caso_B/constant/polyMesh/`: nueva malla final con niveles y sets.
- `caso_B/constant/geometry/`: STL copiado sin cambios y círculo auxiliar `borde_auxiliar.eMesh`.
- `caso_B/logs/`: mallado, verificaciones, VTK y recursos medidos.
- `resultados/comparacion_ensayos.json` y `comparacion_resumen.csv`: comparación con el ensayo 01.
- `resultados/celdas_localizadas.csv`: diagnóstico de cada celda marcada, con IDs nativos.
- `resultados/malla_y_capas.json`, `distancias_nuevas.csv` y `reduccion_espesor.json`: cobertura, distancia de pared y ajuste real de espesor.
- `figuras/`: distribución efectiva de nivel 5 y comparación de concavidad.
- `auditoria/cambio_unico.diff`: las dos entradas modificadas del diccionario.
- `auditoria/preparacion.json`, `ejecucion.json` y `verificacion_final.json`: igualdad de controles, límites y preservación de archivos.

## Reproducción y alcance

Herramientas locales: OpenFOAM Foundation 14, Python 3 con NumPy, SciPy, VTK y Matplotlib. Mantener la estructura de etapas hermanas. Los comandos siguientes documentan lo realizado; **no repetirlos sobre los resultados entregados** ni borrar archivos para eludir sus protecciones. Una repetición requiere una copia nueva y autorización acorde con el alcance.

```text
python3 scripts/preparar.py
source /opt/openfoam14/etc/bashrc
python3 scripts/ejecutar_mallado.py
python3 scripts/localizar.py
python3 scripts/medir_capas_calidad.py
python3 scripts/refinar_soporte.py
python3 scripts/probar_aristas.py
python3 scripts/complementar.py
python3 scripts/resumir.py
python3 scripts/informe.py
```

El ejecutor tiene una lista cerrada: lectura de diccionario, blockMesh, snappyHexMesh, checkMesh estándar/configurado/ampliado y foamToVTK con `-noFunctionObjects`. No contiene solver CFD ni Slurm. La secuencia comparte un límite de 300 s y 4 GiB, con parada anticipada y reserva para terminar; no se alcanzó ningún límite. Los demás scripts son análisis estáticos de archivos existentes.

Los hashes de entrada cubren las etapas anteriores, incluidos O/A/C. El preparador comprueba que únicamente cambie la selección del auxiliar, conserva el STL byte a byte y rechaza un destino de caso existente. El auxiliar nuevo no se agrega a la lista de aristas físicas extraídas: solo selecciona refinamiento volumétrico. No se modificó `nSmoothDisplacement`.

La interpretación de no convexidad utiliza las mismas tolerancias que el diagnóstico previo. La prueba de aristas/vértices se distingue del aviso de checkMesh y de la medida complementaria dependiente de la triangulación de caras no planas. La cobertura 100 % no equivale a calidad perfecta: el informe conserva explícitamente los 48 casos marcados dentro de capas y el ajuste local de espesor.

**Ejecución detenida tras el ensayo 02. Sin otro mallado, sin CFD y sin cambios a O/A/C.**
