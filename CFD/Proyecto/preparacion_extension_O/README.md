# Evaluación de O/A/C y extensión O preparada

Consultar [EVALUACION_Y_PROPUESTA_O.md](EVALUACION_Y_PROPUESTA_O.md) para la recomendación, comparación de las cuatro mallas, coste y guardas propuestas.

**Se recomienda autorizar solo una extensión exploratoria de O hasta t=0,05 s. No se ejecutó.** No se regeneró ninguna malla ni se modificaron los casos anteriores. B ensayo 02 queda registrado como la mejor malla B disponible, pendiente de validación CFD y sin nuevos ajustes.

## Entrega

- `caso_O_extension/`: copia independiente de O, con malla serial, cuatro particiones MPI, estados 0/0.002 e historias `_0`, y fuerzas anteriores conservadas.
- `caso_O_extension/ESTADO.json`: preparado, pendiente de autorización; el tiempo disponible sigue siendo 0,002 s.
- `resultados/revision_mallas.json` y `comparacion_mallas.csv`: calidad, capas, y+, cierres numéricos y dictamen de O/A/C/B actual.
- `resultados/REFERENCIA_B.json`: selección explícita de B ensayo 02, sin cambiar ni validar ese caso.
- `resultados/coste_actualizado.json`: extrapolación de 17–22 min, aproximadamente 33 min con margen; tope propuesto de 35 min de solver.
- `resultados/politica_parada.json`: límites operativos y puntos de revisión.
- `scripts/supervision.py`: lectura de logs y fuerzas, sin procesos CFD.
- `scripts/ejecutar_extension.py`: muestra el plan por defecto; solo una opción explícita de ejecución iniciaría el solver local O.
- `auditoria/`: hashes de preservación, copia, diccionarios, replay del monitor y diferencias de controlDict.

## Verificaciones permitidas sin CFD

Requisitos: Python 3, NumPy, SciPy y Matplotlib/VTK para las herramientas de análisis. Foundation 14 para leer diccionarios; el solver local preparado no es OpenCFD v2412.

```bash
python3 scripts/preflight.py
python3 scripts/verificar_supervision.py
python3 scripts/ejecutar_extension.py
```

El último comando **solo imprime el plan**. Las pruebas de supervisión reproducen archivos existentes y eventos sintéticos, sin ejecutar OpenFOAM CFD. No se deben repetir `revisar.py`/`preparar.py` sobre destinos ya poblados ni borrar datos para eludir la protección: una reproducción completa requiere una carpeta nueva en la misma estructura de proyecto.

## Ejecución preparada, todavía no autorizada

El comando siguiente se documenta para una autorización posterior. **No se ejecutó durante esta etapa.**

```text
source /opt/openfoam14/etc/bashrc
python3 scripts/ejecutar_extension.py --ejecutar
```

El ejecutor verifica la copia inicial, la versión 14 y que no haya otro avance/ejecución en el destino. Usa `mpirun --host localhost:4 -np 4`, sin clúster ni Slurm; no descompone ni regenera la malla. Solo O está seleccionado. No cambia esquemas, Co objetivo o tolerancias para abaratar el cálculo.

Se reservan 35 min de solver, con solicitud de escritura/parada a los 34 min 30 s, RSS vigilado 4 GiB (parada anticipada a 3,8 GiB), RAM disponible ≥3 GiB y control de espacio libre. Las guardas numéricas/registro están detalladas en el informe. El monitor se probó con replay y eventos sintéticos, **no mediante una nueva simulación**.

Las fuerzas se escriben por paso; y+ y campos en los nuevos tiempos de escritura, cada 0,005 s. `purgeWrite 0` conserva todos los campos. Los datos nuevos de fuerzas deben distinguirse del segmento antiguo de arranque; el monitor solo evalúa muestras posteriores a 0,002 s.

Al finalizar, los checkpoints permanecen en las cuatro particiones MPI. La reconstrucción se deja como etapa separada de posproceso, sin avance CFD, con una reserva de 120 s. Un ejemplo de comando preparado para ese momento, desde la copia, es:

```text
timeout 120s reconstructPar -fileHandler uncollated -newTimes
```

No se ejecutó esa reconstrucción adicional ahora. Si un paso se interrumpe o falla la reconstrucción, se conservan los últimos checkpoints completos y se informa el tiempo real alcanzado. No se relanza automáticamente el solver ni se presenta un cálculo parcial como completado.

La recomendación es para observar evolución y coste de O. No valida Cd medio ni permite comparar cuantitativamente B más fino con O/A/C sin evaluar la incertidumbre de resolución.
