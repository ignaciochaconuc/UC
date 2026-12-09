# Espejo lateral · ICM3920

Proyecto consolidado: una geometría central y un caso completo por diseño. El B activo es ahora la semielipsoide obtenida de O con Z×0,6, conservando X/Y exactamente. El B anterior y sus simulaciones se eliminaron; no existe carpeta de respaldo.

**Estado:** O conserva campos hasta 0,15 s, A hasta 0,14025974026 s y C hasta 0,137680921053 s. B tiene una malla nueva de 69.566 celdas comprobada geométricamente, pero **no aceptada para el piloto por pérdida de capas posterior; sin CFD nuevo**. La autorización del piloto era condicional a controles mínimos; no se rebajó el criterio para ejecutarlo. Consultar [diagnóstico](informes/diagnostico_mallas.md) y [resultados](informes/informe_exploratorio.md).

| Ruta | Contenido |
|---|---|
| `geometrias/` | STL centrales O/A/B/C en metros |
| `casos/` | Malla, diccionarios, campos seriales y registros de cada diseño |
| `resultados/` | Series útiles, comparación con dos áreas de referencia, figuras y diagnóstico |
| `scripts/` | Generación, supervisión local y análisis con rutas relativas al proyecto |
| `cluster/` | Slurm recibidos y referencias de independencia; adaptación pendiente |
| `informes/` | Informe, diagnóstico y manifiesto único de limpieza |

Los enlaces `casos/*/constant/geometry/espejo.stl` apuntan al STL central; al transferir debe conservarse la estructura completa o desreferenciar esos enlaces. O/A/C conservan todos sus estados seriales útiles y sólo su último checkpoint MPI completo, con históricos backward necesarios para reiniciar. No hay copias completas adicionales. No se ha cambiado ninguna entrada física, malla ni resultado conservado de O/A/C; verificación SHA-256 en `informes/verificacion_final.json`.

## Entorno local y física

OpenFOAM **Foundation 14** (`source /opt/openfoam14/etc/bashrc`), solver modular `foamRun -solver incompressibleFluid`, URANS SST, PIMPLE 2×2 con una corrección no ortogonal. U=41,67 m/s en +x, rho=1,184 kg/m³, nu=1,5625e-5 m²/s, mu=1,85e-5 Pa·s. Dominio x[-1,1;2] m, y/z±0,6 m. Espejo noSlip, laterales slip, salida inletOutlet. Pared: Spalding en nut, kqR y omegaWallFunction; no es una malla low-Re validada. Esquemas backward, linearUpwind para U, limitedLinear para k/omega y corrección limitada 0,5. Se conservan los diccionarios originales como autoridad.

Python 3 con numpy, scipy, matplotlib y vtk. El código usa el ABI del encabezado OpenFOAM o DP/Int32 little-endian para los campos que no lo indican. No usar Python `-O`, que deshabilita las aserciones de protección.

## Operaciones sin CFD

Desde `CFD/Proyecto`:

```bash
python3 scripts/generar_B.py --check
python3 scripts/resumir_mallas.py
python3 scripts/analizar_resultados.py
python3 scripts/verificar_proyecto.py
bash scripts/ejecutar_local.sh
```

El último comando sólo imprime el plan. `analizar_resultados.py` conserva los CSV originales de O/A/C y actualiza la comparación global. Los coeficientes propios de O/A/C se calculan desde las fuerzas ya disponibles; para B se ha configurado además `arrastrePropio`, todavía sin resultados.

`generar_B.py` sin `--check` exige que no exista B.stl; nunca lo sobrescribe. Para reproducir una malla sin tocar el caso activo, crear una carpeta nueva de entradas:

```bash
python3 scripts/preparar_reproduccion.py O --dest /ruta/nueva/O
python3 scripts/generar_malla.py --caso /ruta/nueva/O
```

La segunda orden muestra el plan. Añadir `--ejecutar` **sólo cuando se autorice generar esa malla**; impone 300 s y 4 GiB, rechaza mallas existentes y rechaza modificar O/A/C activos. `preparar_reproduccion.py` restablece explícitamente tiempo 0, paso inicial 2e-7 y horizonte piloto 0,002 s; no copia resultados. Los generadores no certifican equivalencia de una malla regenerada.

## Piloto B preparado, pendiente de capas

`ejecutar_local.sh --ejecutar` carga Foundation14 y entra en la secuencia B; **actualmente se bloquea antes de descomponer o lanzar CFD**, porque `acceptable_for_exploratory_pilot=false`. No cambiar ese indicador manualmente: el diagnóstico debe recomputarse después de una corrección y revisión real. O/A/C no están autorizados por el supervisor actual.

La secuencia preparada incluye piloto 0→0,002 s; revisión de campos finitos, k/omega positivos y coste; continuación condicional a 0,15 s con 4 MPI y máximo acumulado de 2.700 s de solver. La continuación exige una previsión no superior a dos veces el presupuesto restante; no promete alcanzar 0,15 s. Límite RSS agregado 4 GiB, solicitud de escritura desde 3,8 GiB; muestreo cada 0,25 s. Guardas completas en `resultados/politica_B.json`: Co objetivo0,5, duro1 y persistente0,7; residuos finales, continuidad, bounding, no finitos, fuerzas ausentes/incoherentes y Cd anómalo. Se solicita writeNow antes de terminar el grupo MPI; un límite duro puede impedir escribir el último paso, conservando los checkpoints previos. El posproceso no se cuenta como solver.

Para O/A/C, el reinicio futuro debe usar el último tiempo **real de processor*** y conservar sus archivos `*_0`, phi y uniform/time. A/C terminaron con stopAt writeNow: hay que preparar y autorizar un horizonte nuevo antes de reanudarlos. No copiar campos de O a B ni reutilizar resultados del B eliminado.

## Interpretación y clúster

Cd común usa Aref=0,03140331153 m². Cd propio usa la proyección STL real de cada diseño. B tiene 60 % del área frontal de O: una fuerza menor no demuestra mejor Cd propio. B todavía no tiene fuerzas, y+ ni estela calculados; no hay ganador entre cuatro diseños ni estudio de independencia completado.

[Clúster](cluster/README.md): OpenCFD v2412 y Slurm, referencias preservadas; no enviados ni ejecutados. No asumir compatibilidad directa con los casos locales Foundation14.

La limpieza está documentada por archivo en `informes/limpieza_manifest.csv` (origen/destino/acción/tamaño/motivo); se escribió antes de borrar. `scripts/reorganizar.py` es el registro de la migración ya aplicada y **rechaza repetirse**. No debe usarse para una nueva limpieza.
