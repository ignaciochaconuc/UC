# Ensayo autorizado de regeneración de B

Consultar [INFORME_VALIDACION_B.md](INFORME_VALIDACION_B.md) para la comparación completa.

Se generó **una sola malla B**, sin CFD, en `caso_B/constant/polyMesh/`. La secuencia de generación, comprobación y exportación duró 51,07 s, con RSS agregado máximo muestreado de 453,6 MiB. Se mantuvieron los STL, los casos anteriores y O/A/C intactos.

Se recuperaron tres capas sobre el 100 % del área total y de la tapa; **la calidad global sigue pendiente por concavidad y deterioro de algunos indicadores**. No se aprueba pasar al solver a partir de este ensayo. No hay y+ nuevo.

## Evidencia

- `caso_B/logs/`: blockMesh, snappyHexMesh, checkMesh estándar, configurado y ampliado; exportación VTK y recursos de cada comando.
- `resultados/comparacion.json` y `comparacion_resumen.csv`: métricas anteriores/nuevas.
- `resultados/distancias_nuevas.csv`: medición geométrica de la primera celda de pared.
- `resultados/concavidad_nueva.csv`: clasificación auxiliar de las celdas marcadas.
- `resultados/ESTADO_FINAL.json`: dictamen y parada de la ejecución.
- `figuras/`: capas sobre perfil y tapa, con escalas iguales entre mallas.
- `auditoria/`: autorización, hashes iniciales, ejecución, análisis intermedios conservados y verificación final de preservación.

## Código y comandos utilizados

OpenFOAM Foundation 14 (`/opt/openfoam14/etc/bashrc`); Python con NumPy, SciPy, VTK y Matplotlib.

```text
source /opt/openfoam14/etc/bashrc
python3 scripts/ejecutar_mallado.py
python3 scripts/comparar.py
```

Estos comandos son un registro de lo ejecutado, no una instrucción para iniciar otro ensayo. El ejecutor rechaza una malla preexistente y crea logs nuevos. No repetirlo sobre el caso entregado ni borrar datos para eludir la protección. Una eventual repetición necesita una carpeta nueva y autorización acorde con su alcance. El script de comparación solo lee mallas y produce análisis; depende de las herramientas guardadas en las etapas hermanas `exploracion_geometrias` y `revision_mallado_y_coste`.

El ejecutor contiene exclusivamente una lista cerrada de comandos de mallado/comprobación/exportación, sin solver CFD. Los recursos se limitaron de forma agregada a la secuencia: parada anticipada a 295 s y 3,8 GiB de RSS, con terminación antes de 300 s; límite adicional de espacio virtual de 4 GiB por comando y reserva de RAM disponible de 3 GiB. Ningún límite se alcanzó.

**No se ejecutó ninguna otra malla ni simulación después de este ensayo.**
