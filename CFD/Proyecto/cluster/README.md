# Antecedentes computacionales y configuraciones preliminares

## Campaña definitiva

Las ocho simulaciones de referencia se realizaron en el clúster de la Facultad de Ingeniería de la Pontificia Universidad Católica de Chile con OpenCFD v2412, Slurm y ocho procesos MPI por trabajo.

La configuración, ejecución y resultados definitivos se encuentran en:

- [Espejo100k](../Espejo100k/README.md): caso original y estudios de sensibilidad.
- [B_UC](../Espejo100k/B_UC/LEEME.md): comparación con el diseño modificado.
- [Resultados a 0,30 s](../resultados/cluster_030/README.md): series, tablas y verificación.
- [Respaldo de casos reconstruidos](https://github.com/ignaciochaconuc/UC/releases/download/CFD/entrega-969311.tar.gz).

## Ensayos preliminares

Los archivos `scripts/arranque02.slurm`, `piloto02.slurm`, `piloto03.slurm` y `piloto04.slurm` corresponden a una fase previa de preparación computacional. Se conservan como antecedentes y no constituyen la referencia de los resultados finales.

El entorno de estos ensayos correspondía a OpenCFD v2412, con el archivo de inicialización `/usr/lib/openfoam/openfoam2412/etc/bashrc` y la partición Slurm `512x1024`. El piloto04 contemplaba 16 procesos MPI, 32 GB de memoria y cuatro horas de ejecución; no se dispone de evidencia suficiente para considerarlo la configuración definitiva.

Para reproducir los pilotos históricos se requieren los archivos de preparación `crear.py` y `ejecutar_2412.sh`, la carpeta `modelo/`, los estados intermedios y los registros de cada envío. Estas dependencias no están completas en esta carpeta; por ello se recomienda utilizar los paquetes de la campaña definitiva para reproducir el artículo.

## Configuraciones adicionales

La carpeta `configuraciones/estudios14/` contiene 14 configuraciones de estudios de dominio, malla y paso temporal para Foundation 14. Se conservaron como plantillas sin mallas calculadas. Estas configuraciones emplean condiciones de borde y estrategias de mallado diferentes a las de la campaña definitiva y no se validaron en v2412.

Las configuraciones preliminares se mantienen separadas de los resultados definitivos para asegurar la trazabilidad de cada etapa del estudio.
