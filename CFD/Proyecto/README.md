# Espejo lateral · ICM3920

## Resultados del clúster UC a 0,30 s

La [comparación de O y B](resultados/cluster_030/) reúne ocho simulaciones en OpenCFD v2412 con pared lateral próxima `noSlip`. Con malla media el arrastre bajó de 13,147 a 7,578 N (42,36 %). B tiene un 40 % menos de área frontal. Al usar el área de cada diseño, la disminución del coeficiente fue del 3,93 %. El informe de resultados explica la sensibilidad a la malla y los límites de esta comparación.

- [Resumen del original](resultados/cluster_030/resumen-969273.tar.gz) y [resumen conjunto](resultados/cluster_030/resumen-969310.tar.gz)
- [Tabla por malla](resultados/cluster_030/comparacion_por_malla.csv), [figura para el artículo](resultados/cluster_030/comparacion.pdf) y [fragmento LaTeX](resultados/cluster_030/comparacion.tex)
- [Caso de referencia](Espejo100k/), [complemento para B](Espejo100k/B_UC/LEEME.md) e [instrucciones de respaldo de los campos](resultados/cluster_030/README.md#reproducir-los-casos-y-recuperar-los-campos)

## Estudio exploratorio local en Foundation 14

Los apartados siguientes describen la campaña local con fronteras laterales `slip`. Para el análisis del clúster usar los archivos del apartado anterior.

Proyecto consolidado: una geometría central y un caso completo por diseño. El B activo es ahora la semielipsoide obtenida de O con Z×0,6, conservando X/Y exactamente. El B anterior y sus simulaciones se eliminaron; no existe carpeta de respaldo.

**Estado:** O y B conservan campos hasta0,15s; A hasta0,14025974026s y C hasta0,137680921053s. B completó piloto0,002s y continuación hasta0,15s con la malla existente de69.566celdas, por autorización explícita del usuario: 34.91min de solver y pico RSS agregado721.1MiB. Sin alarmas y sin modificar O/A/C ni usar el clúster. La malla sigue sin validación de precisión. [Informe CFD B](informes/informe_CFD_B.md) y [diagnóstico estático previo](informes/diagnostico_mallas.md).

| Ruta | Contenido |
|---|---|
| `geometrias/` | STL centrales O/A/B/C en metros |
| `casos/` | Malla, diccionarios, campos seriales y registros de cada diseño |
| `resultados/` | Series útiles, comparación con dos áreas de referencia, figuras y diagnóstico |
| `scripts/` | Generación, supervisión local y análisis con rutas relativas al proyecto |
| `cluster/` | Referencias de los pilotos y enlace a los resultados de la UC |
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

## Ejecución B completada y reinicio

El piloto partió de los campos iniciales del nuevo B y la continuación del estado0,002s, manteniendo los históricos backward. Finalizó en0,15s dentro de45min acumulados de solver y4GiB RSS. Autorización ligada a hashes de malla/STL: `informes/AUTORIZACION_B_actual.json`. No se cambió el resultado negativo del criterio conservador de capas; se autorizó expresamente esta prueba exploratoria con esa limitación.

`ejecutar_local.sh` sin argumentos muestra únicamente estado/plan. `--ejecutar` rechaza repetir la secuencia porque ya existen sus registros. No lanzar otra ejecución ni extender más allá de0,15s sin nueva autorización.

Se conservan todos los tiempos seriales guardados (0,002s y cada0,005s hasta0,15s), y el último checkpoint MPI0,15s completo de4procesadores con `*_0`, phi, uniform/time y direccionamiento. Tras comprobar la reconstrucción se retiraron únicamente checkpoints MPI intermedios duplicados y VTK sin uso. Permanecen VTK de pared y cinco volúmenes para cortes; registros/series completos. `resultados/B/conservacion.json` documenta la consolidación.

Guardas usadas: Co objetivo0,5, duro1 y persistente0,7; residuos finales, continuidad, bounding, no finitos, fuerzas ausentes/incoherentes y Cd anómalo. Política en `resultados/politica_B.json`; muestreo de RSS agregado cada0,25s, solicitud de escritura desde3,8GiB y límite duro4GiB. No se activaron guardas. El posproceso no se carga al presupuesto de solver.

Para O/A/C, un reinicio futuro debe usar el último tiempo real de processor* y conservar archivos `*_0`, phi y uniform/time. A/C terminaron con stopAt writeNow: hay que preparar y autorizar un horizonte nuevo antes de reanudarlos. O/A/C no están autorizados para ejecución por el supervisor actual.

## Interpretación de los ensayos locales

Cd común usa Aref=0,03140331153 m². Cd propio usa la proyección STL real de cada diseño. B tiene 60 % del área frontal de O: una fuerza menor no demuestra mejor Cd propio. En0,10–0,137680921053s, B tiene Fx=6,62345N, Cd común0,205182 y Cd propio0,341970: frente a O, fuerza−41,36% y Cd propio−2,27%. La señal tardía tiene poca deriva, pero esa pequeña diferencia de coeficiente no está validada frente al error espacial. No hay ganador validado ni estudio de independencia completado.

Los [pilotos del clúster](cluster/README.md) se conservan como antecedentes. Las [simulaciones completadas en v2412](resultados/cluster_030/) tienen su propia configuración.

La limpieza está documentada por archivo en `informes/limpieza_manifest.csv` (origen/destino/acción/tamaño/motivo); se escribió antes de borrar. `scripts/reorganizar.py` es el registro de la migración ya aplicada y **rechaza repetirse**. No debe usarse para una nueva limpieza.
