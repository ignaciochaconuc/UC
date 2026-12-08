# Revisión del mallado y coste de O

Ver [REVISION_MALLADO_Y_COSTE.md](REVISION_MALLADO_Y_COSTE.md) para diagnóstico, correcciones preparadas y propuesta de duración. Esta etapa usa los archivos existentes en `../exploracion_geometrias/`, que se mantienen intactos.

**No se ejecutó CFD ni se regeneraron mallas volumétricas.** La petición de autorización pendiente se refiere exclusivamente a comprobar la nueva malla B, con límite de 5 minutos y 4 GiB, sin solver CFD. Los diccionarios corregidos todavía no acreditan una mejora efectiva.

## Archivos

- `casos_mallado/O,A,B,C`: campos iniciales y diccionarios comunes revisados, STL con regiones frente/posterior y aristas extraídas. No contienen `constant/polyMesh`.
- `resultados/diagnostico_estatico.json`: concavidad y localización de los defectos de pared anteriores; CSV por celda y cara.
- `resultados/configuraciones.json`: comprobación de facetas físicas sin cambios.
- `resultados/coste_O.json` y `.csv`: estimaciones de tiempo y escenarios de malla, no mediciones de corridas nuevas.
- `figuras/`: localización de concavidades, capas/y+ de B anterior y proyección de coste; PNG/PDF.
- `auditoria/`: comandos estáticos, diferencias de diccionarios, versiones y comprobación de conservación de entradas.

## Herramientas

Python 3 con NumPy, SciPy, VTK y Matplotlib. Las herramientas OpenFOAM requieren **Foundation 14**, `/opt/openfoam14/etc/bashrc`; no son comandos para OpenCFD v2412.

Se ejecutaron:

```text
python3 scripts/diagnostico_estatico.py
python3 scripts/preparar_revision.py
source /opt/openfoam14/etc/bashrc
python3 scripts/verificar_configuracion.py
python3 scripts/analizar_coste_O.py
python3 scripts/figuras_diagnostico.py
```

El verificador ejecuta únicamente `foamDictionary -expand`, `surfaceCheck -checkSelfIntersection` y `surfaceFeatures`. Ninguno genera una malla volumétrica ni resuelve CFD. Los comandos concretos constan en `auditoria/comandos_estaticos.json`.

Para reproducir, usar una copia nueva de la estructura de proyecto con `exploracion_geometrias` como carpeta hermana y destinos de resultados vacíos: el preparador, los CSV y los logs rechazan sobrescritura. No repetir el preparador sobre estos casos ni borrar resultados para forzar su ejecución. Las figuras derivadas sí pueden volver a generarse.

**Preparado y no ejecutado:** `scripts/mallar_B.py`. Cuando se autorice expresamente, ejecutará solo blockMesh/snappyHexMesh, comprobaciones y exportación de capas para B; conserva resultados si alcanza un límite. Nunca llama un solver CFD. Un fallo ampliado de concavidad no se acepta por el mero retorno 0 de checkMesh. Sus resultados, si se generan posteriormente, deben revisarse y añadirse al informe; no cambian retroactivamente el estado de esta entrega.

La extensión de O a **t=0,05 s** está propuesta, sin ejecutar. El rango de **17–22 min** (≈33 min con margen) corresponde exclusivamente a la malla O anterior. Tras corregir la malla debe medirse y actualizarse el coste antes de autorizar CFD. Ningún script de esta revisión inicia una simulación de flujo.
