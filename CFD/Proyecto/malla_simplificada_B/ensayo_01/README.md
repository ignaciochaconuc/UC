# B simplificada: ensayo único terminado, sin CFD

Se generó una malla independiente de **146.806 celdas**, un 9,79 % menos que B ensayo 02. No se alcanzó el intervalo orientativo de 70.000–90.000. Se mantienen tres capas en el 100 % del área y los parámetros físicos, numéricos, de pared y del STL original.

Consultar el [informe completo](INFORME_SIMPLIFICACION_B.md), la [comparación CSV](resultados/comparacion.csv), la [distribución del refinamiento](figuras/distribucion_refinamiento.png) y la [verificación final](auditoria/verificacion_final.json).

- `caso_B/`: única nueva malla, campos de capas y registros de generación/validación. Es el caso de diagnóstico de malla; no ejecutar CFD sobre él.
- `resultados/`: calidad, capas, distancias geométricas, prueba de no convexidad, resolución superficial, escenarios de coste y datos por celda.
- `piloto_preparado/`: copia independiente para un piloto futuro hasta 0,002 s. **CFD no autorizado ni ejecutado.** El ejecutor muestra el plan por defecto y exige autorización posterior registrada para lanzar CFD.
- `auditoria/`: cambios exactos, hashes originales, límites, recursos y manifiesto SHA-256.

La secuencia principal duró 73,23 s; los cálculos geométricos adicionales terminaron antes de 228,59 s desde el inicio. El máximo RSS agregado observado fue 652,10 MiB. No se agotaron los límites de cinco minutos y 4 GiB.

La nueva malla pasa los controles estándar y configurados, pero conserva concavidad/no convexidad y algunos indicadores locales empeoran. Es candidata a un piloto exploratorio con advertencias, no una malla equivalente ni validada para CFD. **No sustituir todavía B_162744 para completar la simulación:** el ahorro es modesto y empezar desde cero puede consumir la ventaja respecto de continuar su estado válido de 0,02223 s.

No se modificaron los originales ni se ejecutaron CFD, trabajos de clúster u otro ensayo de mallado. No repetir los scripts de generación sobre esta entrega ni borrar sus protecciones para forzar otra iteración. El usuario debe autorizar por separado cualquier CFD o nueva regeneración.
