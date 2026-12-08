# Exploración local de geometrías del espejo

Entrega del 8 de diciembre de 2026. Consultar [INFORME_EXPLORATORIO.md](INFORME_EXPLORATORIO.md) antes de interpretar los coeficientes.

Se generaron cuatro geometrías, cuatro mallas y cuatro pruebas de funcionamiento hasta **0,002 s**. Las simulaciones preliminares de 0,12 s quedaron **sin ejecutar por coste estimado**. No hay selección aerodinámica ni validación de independencia. El diseño B requiere corregir sus capas antes de una comparación cuantitativa. No se utilizó el clúster.

## Contenido

- `geometrias/`: STL finales O/A/B/C, perfiles y parámetros.
- `entradas/`: copias congeladas de fuentes y diccionarios locales. O conserva los bytes originales.
- `scripts/`: generación paramétrica, preparación, límites de ejecución y análisis.
- `casos/`: mallas, diccionarios, campos iniciales y finales, particiones MPI, fuerzas y logs íntegros.
- `figuras/`: vistas geométricas, Cd de arranque y campos a escala común; PNG y PDF.
- `resultados/`: comparación CSV/JSON, diagnósticos de pared, residuos, continuidad y perfiles de estela.
- `auditoria/`: comandos OpenFOAM con directorio y límites, decisiones de coste, fuentes y archivos intermedios conservados.

## Reproducir en una carpeta nueva

Estos comandos **ejecutan mallado y CFD local** en las fases indicadas. No ejecutarlos sobre los resultados entregados. Requieren OpenFOAM **Foundation 14**, MPI, Python 3 con NumPy, SciPy, Matplotlib y VTK. Los límites actuales detienen la extensión preliminar según el coste observado. Los tiempos dependen del computador.

```bash
cd CFD/Proyecto/exploracion_geometrias
python3 scripts/clonar_estudio.py ../exploracion_geometrias_replica
cd ../exploracion_geometrias_replica
source /opt/openfoam14/etc/bashrc
python3 scripts/generar.py
python3 scripts/figuras_geo.py
python3 scripts/preparar.py
python3 scripts/ejecutar_local.py mesh
# Revisar todos los logs de calidad antes de autorizar el cálculo en otra sesión.
python3 scripts/ejecutar_local.py smoke
python3 scripts/ejecutar_local.py prelim
# prelim evalúa el presupuesto antes de lanzar cualquier solver adicional.
# Estas exportaciones y el análisis corresponden a la prueba smoke de 0,002 s:
python3 scripts/exportar.py
python3 scripts/procesar.py
for n in O A B C; do
  python3 scripts/estela.py "casos/$n/VTK/${n}_0.002.vtk" --out "resultados/$n/estela"
done
```

La versión final del generador corrige la triangulación inicial de C; las versiones iniciales se conservaron en `auditoria/`. El generador y preparador rechazan destinos existentes. El ejecutor rechaza sobrescribir mallas/logs existentes; `procesar.py` requiere resultados nuevos. `--plots-only` vuelve a dibujar gráficos desde campos existentes sin CFD. `figuras_geo.py` sobrescribe únicamente sus figuras derivadas.

`caso.json` conserva el objetivo preparado de 0,12 s. Los `controlDict` entregados reflejan lo realmente ejecutado: `endTime 0.002`; sus copias previas están en `logs/controlDict_antes_smoke`. No cambiar ese valor para insinuar una ejecución que no ocurrió. Para un nuevo ensayo se debe usar una réplica y registrar la nueva decisión.

El clúster utiliza OpenCFD v2412: estos casos Foundation 14 **no se declaran adaptados ni validados para esa distribución**. No se crearon ni enviaron trabajos Slurm en esta etapa.
