# Registro de comandos

Inspección inicial: cat del adjunto y LEEME.md; lectura de todos los scripts, campos y diccionarios; git status --short; ls; rg; /etc/os-release; uname -a; free -h; nproc; df -h; command -v; mpirun --version; foamRun -help.
Extracción mediante zipfile de Python (unzip no está instalado). ZIP intacto y copia original en auditoria/original.


Mallado inicial: `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 /usr/bin/time -v bash Espejo_OF14/base/Allmesh > auditoria/allmesh_01.log 2>&1`. Ejecución serial.

2026-11-24T19:54:43.005904-03:00 — `checkMesh -allGeometry -allTopology` (cwd: Espejo_OF14/base), salida `checkMesh_completo.log`
Código de salida: 0

Se conserva base original mallada en Espejo_OF14/base_intento01. Nueva base desde copia original: minDeterminant=1e-5 (capas anisotropas), minTetQuality=1e-15 (evitar descomposiciones negativas), minVol=1e-18 y writeFlags(layerFields) para medir cobertura.

2026-11-24T19:55:14.364384-03:00 — `bash Allmesh` (cwd: Espejo_OF14/base), salida `allmesh_02.log`
Código de salida: 0

2026-11-24T19:56:45.289371-03:00 — `checkMesh -allGeometry -allTopology` (cwd: Espejo_OF14/base), salida `checkMesh_completo02.log`
Código de salida: 0

Intento02 conservado. Intento03: nBufferCellsNoExtrude=-1 desactiva truncamiento lateral del número de capas (confirmado en código fuente snappyLayerDriver.C). Intento02 seguía con solo 2.86 capas promedio. Se incorpora caudalLaterales para balance de todos los bordes.

2026-11-24T19:57:03.951023-03:00 — `bash Allmesh` (cwd: Espejo_OF14/base), salida `allmesh_03.log`
Código de salida: 0

Intento03 descartado por pérdida progresiva de cobertura al desactivar truncamiento (se conserva completo). Intento04 mantiene truncamiento original y permite extrusión en el borde de 90 grados con featureAngle=130 (original75), suavizado de normales3/5. Mantiene16 capas, primera16um y expansión1.3.

2026-11-24T19:58:41.396965-03:00 — `bash Allmesh` (cwd: Espejo_OF14/base), salida `allmesh_04.log`
Código de salida: 0

Intento04 cobertura inferior: 2.11 capas promedio, se conserva y descarta. Intento05 reduce expansión1.30->1.20, mantiene primera16um/16capas/ángulo75; espesor teórico total baja3.32mm->1.40mm para reducir deformación y tets negativos. Última corrección de capas antes de seleccionar la mejor malla para diagnóstico piloto.

2026-11-24T20:00:21.981609-03:00 — `bash Allmesh` (cwd: Espejo_OF14/base), salida `allmesh_05.log`
Código de salida: 0

Selección: se restituye intento02 como base (333018celdas, 2.862capas promedio, mayor cobertura entre variantes sin tets deficientes). Intento05 queda respaldado. Piloto exclusivamente diagnóstico, pendiente mejorar pared antes de producción. Se conserva la física original y expansión1.30.

2026-11-24T20:01:51.001269-03:00 — `bash Allrun 4` (cwd: Espejo_OF14/base), salida `piloto_01.log`

2026-11-24T20:02:14.918233-03:00 — `checkMesh -meshQuality -time 0` (cwd: Espejo_OF14/base), salida `calidad_configurada.log`
Código de salida: 0

2026-11-24T20:02:52.696772-03:00: último paso iniciado 1.161837177e-05s. Se cambia únicamente smoother de presión GAMG GaussSeidel -> DICGaussSeidel en ejecución (runTimeModifiable=yes); conserva tolerancia1e-7, relTol0.05/0, PIMPLE y Δt. Causa: ~250 iteraciones en pFinal y ~7s/paso; DICGaussSeidel usado en tutoriales Foundation14 pitzDaily/blockedChannel. Copia anterior auditoria/fvSolution_antes_DIC.

Se detiene piloto01 con stopAt=writeNow luego de primer yPlus(t=0.002): media por caras31.0003,max111.563. No se acepta pared low-Re. Se preservan todos los tiempos, logs y campos; se investigará triangulación de tapa antes del piloto completo.
Código de salida: 0

Piloto01 terminó ordenadamente tras stopAt=writeNow y reconstructPar. Respaldado en base_piloto01. Intento06 conserva STL exacto (sin remallarlo), refina superficie uniformemente5 y arista6, bandas a5/4, para reducir alabeo de caras curvas respecto a primera capa16um y mejorar cobertura. Se conservan16capas, expansión1.30, primera16um y criterios estrictos de tets. Se arranca con DICGaussSeidel, probado en ensayo anterior. No es un estudio de independencia: corrige resolución de pared deficiente demostrada por y+.

2026-11-24T20:17:21.647286-03:00 — `bash Allmesh` (cwd: Espejo_OF14/base), salida `allmesh_06.log`
Código de salida: 130

2026-11-24T20:19:33.479270-03:00: usuario solicita detener ejecución local y cerrar diagnóstico, sin preparar aún casos del clúster. Se verifica ps; snappyHexMesh PID19734 seguía activo en intento06. Se envía SIGINT (kill -INT 19734); Allmesh termina código130. No se inician nuevos solvers ni mallados. Se conservan los archivos parciales. Análisis posterior solo lee logs, CSV y NPZ existentes.

Cierre del diagnóstico solicitado:lectura de logs y NPZ, estadísticas por región, informe DIAGNOSTICO_MALLA.txt, actualización de rutas de visualización (borrador anterior respaldado), diff de configuraciones y manifiesto SHA256. Se verifica por ps la ausencia de foamRun/snappyHexMesh/blockMesh/checkMesh/surfaceFeatures. Se verifica que los STL de todas las variantes coincidan exactamente con el original. No se ejecutó CFD después de la detención.
