# Resumen de limpieza anterior a CFD B

**Actualización:** después de este documento el usuario autorizó ejecutar B con la malla actual. B completó0,15s sin alarmas. Los resultados vigentes están en [informe_CFD_B.md](informe_CFD_B.md); este documento conserva el diagnóstico/limpieza de la etapa previa. El tamaño actualizado del proyecto está en verificacion_final.json.

Se inspeccionaron 13,052 archivos (7,295,880,336 bytes). El manifiesto se escribió antes de eliminar y recoge origen, destino, acción, tamaño y motivo de cada archivo. Los archivos conservados incluyen SHA-256. No existían procesos CFD activos antes de modificar las carpetas.

La primera limpieza eliminó 10,879 archivos obsoletos, 6,080,189,195 bytes. Tras la nueva geometría, malla, análisis y documentación, el proyecto ocupa aproximadamente 1.216 GB frente a 7.296 GB: reducción neta aproximada 6.079 GB (5.662 GiB). Cifras de tamaños lógicos de archivos regulares, sin contar dos veces enlaces; pueden diferir de du por bloques y compresión del sistema de archivos. El valor exacto actualizado está en verificacion_final.json.

## Lista de eliminaciones

Lista completa por archivo: **limpieza_manifest.csv**, filas ELIMINAR, ELIMINAR_INTENTO_DESCARTADO y ELIMINAR_DERIVADO_REGENERABLE. No duplicamos aquí las más de 11.000 entradas; incluyen además archivos creados y descartados durante esta tarea y no deben interpretarse como 11.000 archivos originales distintos.

Se retiraron del árbol activo, tras extraer y comprobar sus datos útiles:

- B anterior completo: geometría redondeada, mallas, pilotos, simulaciones y diagnósticos de validacion_malla_B, diagnostico_concavidad_B, malla_simplificada_B y sus copias dentro de exploracion_geometrias, etapa3_modificado y comparacion_aerodinamica_015.
- Copias completas de O de preparacion_extension_O y extension_O_010. Campos útiles, reinicio y registros originales quedaron en casos/O, sin alterar bytes protegidos.
- Árboles anteriores etapa1, exploracion_geometrias, revision_mallado_y_coste y comparacion_aerodinamica_015: sólo se eliminaron sus contenidos descartados después de mover O/A/C, herramientas genéricas y documentación necesaria a las rutas canónicas.
- Espejo_OpenFOAM14.zip y Espejo_Cluster_Etapa2.tar.gz con su sha256: geometría y contenidos críticos contrastados con los archivos conservados (423 miembros críticos idénticos del tar).
- Diseno_espejo_modificado.zip: diseño sustituido sin dependencia de los nuevos generadores o de los STL definitivos A/C.
- Scripts sustituidos, exportaciones VTK regenerables, cachés Python, informes repetidos, paquetes y auditorías anteriores sin dependencia activa.
- Checkpoints MPI intermedios ya reconstruidos en estados seriales completos; se conservó el último MPI de O/A/C con sus históricos backward y direccionamiento.
- Mallas nuevas B de intentos1–3, una vez resumidas sus métricas y registros. No se guardaron casos completos adicionales de esos intentos.

Los cuatro Slurm principales **se movieron, no se eliminaron**: cluster/scripts/. Las configuraciones útiles de etapa2_cluster se trasladaron a cluster/configuraciones/estudios14/. Se sustituyeron STL duplicados por enlaces verificados al original central.

## Conservación comprobada

- 1733 archivos protegidos de O/A/C verificados por SHA-256, sin diferencias. Incluye STL, mallas, entradas, campos conservados, resultados y registros.
- O: último estado0,15s, 32 carpetas seriales contando0. A:0,14025974026s, 31; C:0,137680921053s, 30.
- Cada caso O/A/C tiene exactamente un último estado MPI completo en cuatro procesadores, además de la malla particionada; no se eliminaron sus archivos *_0, phi ni uniform/time.
- B: STL nuevo de precisión completa, malla y campos iniciales, sin resultados CFD. Sólo una malla activa B; no hay carpeta archivo_B_anterior ni respaldo equivalente.
- Enlaces resueltos, sintaxis de herramientas y shell comprobada, plan local sin ejecución funcional. Comprobación de 266 diccionarios en 14 configuraciones de referencia y56lanzadores en seco; no certifica v2412.

No se identificaron eliminaciones con dependencias inciertas pendientes de autorización. Sí quedan pendientes las dependencias **ausentes** del clúster (crear.py, ejecutar_2412.sh, modelo y piloto02); su ausencia se documenta en cluster/README.md, no se atribuye a esta limpieza.

No se accedió al clúster, no se enviaron trabajos ni se subieron archivos a GitHub. La eliminación afecta al árbol de trabajo CFD/Proyecto: no se reescribió el historial Git del repositorio UC. No se creó ningún archivo comprimido o carpeta de respaldo del B sustituido. Las otras asignaturas/carpetas del repositorio no se modificaron.
