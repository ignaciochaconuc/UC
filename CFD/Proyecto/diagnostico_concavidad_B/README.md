# Diagnóstico localizado de concavidad de B

Ver [DIAGNOSTICO_LOCALIZADO_B.md](DIAGNOSTICO_LOCALIZADO_B.md) para las seis preguntas, mapas y dos alternativas propuestas.

Se usaron únicamente archivos ya existentes. **No se ejecutaron utilidades de generación de malla, checkMesh adicional ni CFD.** No se modificó ningún STL, diccionario ni resultado de los casos anteriores.

Hallazgo: las 9760 celdas marcadas tocan una transición de refinamiento por su lado grueso. Solo 24 pertenecen a capas añadidas; 99,754 % está fuera de ellas. La prueba de aristas/vértices confirma no convexidad a tolerancia declarada en 9516 (97,5 %); 244 son casos casi coplanares no confirmados. Probar primero una selección de refinamiento realmente tubular del borde, conservando el tratamiento de capas existente. Las propuestas todavía no están implementadas ni validadas.

## Archivos

- `resultados/celdas_localizadas.csv`: 9760 filas con IDs nativos, centros volumétricos, región, nivel, capas, interfaces, alabeo y pruebas de convexidad.
- `resultados/diagnostico.json`: estadísticas finales y tolerancias.
- `resultados/cruces.json`: interfaces por nivel, localización y peores casos.
- `resultados/seleccion_auxiliar.json`: conteos sobre la malla actual para analizar el alcance del nivel 5, sin pronosticar el tamaño de una nueva malla.
- `figuras/`: PNG/PDF con mapas y la selección auxiliar propuesta.
- `auditoria/`: entradas SHA-256, logs y versiones preliminares conservadas.

## Reproducción del análisis, sin OpenFOAM

Python 3, NumPy, SciPy, VTK y Matplotlib. Se requiere conservar las carpetas hermanas de las etapas anteriores. Ejecutar en una réplica con destinos vacíos, no sobrescribir este diagnóstico.

```text
python3 scripts/localizar.py
python3 scripts/refinar_soporte.py
python3 scripts/probar_aristas.py
python3 scripts/complementar.py
```

Los scripts leen `../validacion_malla_B/ensayo_01/caso_B` y herramientas de `../exploracion_geometrias` y `../revision_mallado_y_coste`. No contienen llamadas a blockMesh, snappyHexMesh, foamRun o Slurm. Los pasos de refinamiento del análisis conservan sus versiones intermedias en auditoría; no representan nuevos ensayos de mallado.

El análisis inicial con caras casi planas no se interpreta como prueba estricta de concavidad: el diagnóstico final usa una prueba adicional de aristas/vértices dentro del hull. Los volúmenes por abanico de centros de cara se usan como indicador complementario dependiente de la representación de caras alabeadas, no como una certificación CAD exacta.

La selección auxiliar de la alternativa 1 y el parámetro de la alternativa 2 son propuestas escritas en el informe: **no se crearon nuevos casos ni auxiliares geométricos**.
