# Comparación aerodinámica exploratoria local O/A/B/C

**Campaña terminada. No iniciar otro solver sobre esta entrega.** Consultar el [informe completo](INFORME_COMPARACION.md), el [gráfico de Cd(t)](figuras/Cd_comparativo.png), la [tabla CSV](resultados/comparacion.csv) y el [estado final](resultados/ESTADO_FINAL.json).

O alcanzó 0,15 s. A, B y C se detuvieron por presupuesto en 0,14025974026; 0,0222275810711 y 0,137680921053 s, respectivamente, conservando estados de reinicio. No se demostró una mejora frente a O. B no tiene horizonte suficiente para una clasificación de régimen; su piloto estable no valida precisión. La referencia y las comparaciones deben leerse con las ventanas explícitas del informe.

La autorización completa está conservada en `auditoria/autorizacion.txt`. Las copias independientes están en `casos/`; las carpetas originales no se modifican. El entorno local es OpenFOAM Foundation 14, como en las ejecuciones anteriores, con cuatro MPI. No se utilizó el clúster ni se ejecutó ningún mallador.

Orden: A, C, piloto B, continuación condicionada B, O. A y C parten de 0,002 s con un máximo individual de 2.100 s de solver; O parte de 0,10 s con 1.200 s. B utiliza exclusivamente la malla del ensayo 02 de 162.744 celdas y un máximo acumulado de 2.700 s de solver, incluido el piloto. Objetivo físico 0,15 s por diseño; no se extrapolan casos incompletos.

Cada solver dispone de supervisión de Courant, residuos, continuidad, valores no finitos, bounding, fuerzas, coherencia fuerzas–Cd, RSS agregado del árbol de procesos y tiempo. La parada se solicita con margen para escribir el último estado; si no responde, se termina el grupo de procesos. Los límites de cada fase y sus registros se conservan en `resultados/politica_*.json`, `auditoria/politica_B_*.json` y `casos/*/logs_*/`.

B arranca desde campos uniformes, por lo que la guarda de fuerzas distingue el impulso inicial ya observado en O: sólo antes de 0,0001 s utiliza una envolvente de |Cd| y saltos de 30.000; después aplica los límites originales de 10 y 5 con persistencia. La detección de valores no finitos, coherencia de fuerzas y todas las guardas numéricas permanece activa desde el comienzo. La envolvente se contrastó reproduciendo los registros originales, sin CFD. Un piloto estable no valida la precisión de la malla.

Se conservan exactamente los diccionarios físicos, condiciones de borde, modelo, esquemas, tolerancias, definición de fuerzas y área de referencia. Los cambios de control afectan al horizonte, el Δt de reinicio tomado del estado válido y la frecuencia de escritura. El paso sigue siendo adaptativo con maxCo=0,5. Las mallas se copian byte a byte; `decomposePar` para B sólo particiona la malla existente.

`scripts/secuencia.py` gestiona las etapas autorizadas y se detiene tras O; no reintenta un caso inestable ni modifica su física. No repetir scripts de preparación o ejecución sobre esta entrega. `scripts/estado.py` es de lectura. Los análisis generan series y ventanas ponderadas por tiempo, indicadores de estela con volúmenes nativos y figuras PNG/PDF. Una media descriptiva no certifica estacionariedad, independencia temporal ni precisión de malla.

La [auditoría final](auditoria/verificacion_final.json) verifica originales e inputs protegidos, límites y checkpoints; `auditoria/manifest.sha256` cubre la entrega. Se conservaron también los análisis independientes de las etapas B en `resultados/B_piloto`, `B_extension01` y `B_extension05`. `auditoria/prueba_analisis` contiene una comprobación de lectura del piloto A previo y una referencia por enlace a ese original, sin escritura en él.
