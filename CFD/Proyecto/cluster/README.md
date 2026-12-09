# Clúster UC

La campaña de 0,30 s está en [resultados/cluster_030](../resultados/cluster_030/). Allí se encuentran los dos archivos originales, las comparaciones y los pasos para respaldar los campos. Los scripts utilizados están en [Espejo100k](../Espejo100k/) y [B_UC](../Espejo100k/B_UC/LEEME.md).

## Referencias históricas de los pilotos

El estado descrito a continuación corresponde a la recopilación previa a esa campaña.

Entorno comunicado por el usuario: OpenFOAM **OpenCFD v2412**, `/usr/lib/openfoam/openfoam2412/etc/bashrc`, Slurm, partición `512x1024`. No se accedió ni modificó el clúster y no se enviaron trabajos.

`scripts/arranque02.slurm`, `piloto02.slurm`, `piloto03.slurm` y `piloto04.slurm` se conservaron íntegros. Piloto04 propone 16 MPI, 32 GB y 4 h, pero no se dispone de un resumen de ejecución que demuestre que sea la referencia definitiva. Sus condiciones de lateral noSlip difieren del lateral slip de la comparación exploratoria local: no sustituir los diccionarios locales por éstos sin decidir y justificar esa diferencia.

Para reproducir esos Slurm hay que recuperar del directorio de envío del clúster (los scripts indican `~/Espejo_UC`):

- `crear.py`, incluido `signature`, y `ejecutar_2412.sh`.
- `modelo/` completo con `0/`, `constant/`, `system/` y geometrías incluidas.
- `casos/piloto02/`: `caso.json`, `snap.ok`, `capas.ok`, diccionarios y geometría; especialmente `antes_capas/polyMesh/` y `antes_capas/0/` que piloto04 reutiliza.
- Del piloto que efectivamente funcionó: `casos/piloto0N_<jobid>/caso.json`, `trabajo.slurm`, todos los diccionarios finales, registros de mallado/checkMesh/solver y mediciones, último estado serial o MPI completo con direccionamiento y `uniform/time`.
- `resumen-p0N-<jobid>.txt`, `p0N-<jobid>.log` y los resúmenes correspondientes de pilotos02/03/04 para decidir la referencia por evidencia.

Estas dependencias **no están disponibles localmente**; no se reconstruyeron ni inventaron. Incorporarlas bajo `cluster/` en una carpeta de referencia del piloto correspondiente, conservando sus rutas relativas. No basta con los cuatro Slurm para preparar un envío definitivo.

`configuraciones/estudios14/` contiene 14 configuraciones sin malla de estudios de dominio, malla y paso temporal, con plantillas y herramientas. Son referencias **Foundation14**, con otra estrategia de pared y dominio; no equivalen al protocolo comparativo O/A/B/C actual y no están validadas en v2412. No se ejecutaron sus malladores/solvers. Sus geometrías idénticas se enlazan a O.stl central. Se comprobó lectura de diccionarios y lanzadores en seco después del traslado. La adaptación v2412, la selección del piloto demostrado y cualquier envío quedan pendientes.
