# Evaluación numérica del arrastre aerodinámico de un espejo retrovisor lateral

**ICM3920 — Dinámica de Fluidos Computacional**  
**Integrantes:** Ignacio Chacón y Rafael Moya  
Pontificia Universidad Católica de Chile · 2026

## Objetivo y alcance

El proyecto evalúa modificaciones geométricas de un espejo retrovisor lateral simplificado mediante simulaciones tridimensionales incompresibles y transientes (URANS, modelo de turbulencia k–ω SST). Se estudió una corriente de aire de 41,67 m/s, con densidad de 1,184 kg/m³ y viscosidad cinemática de 1,5625 × 10⁻⁵ m²/s.

Se realizaron dos campañas diferenciadas:

1. **Exploratoria:** cuatro geometrías O, A, B y C, calculadas con OpenFOAM Foundation 14, fronteras laterales de deslizamiento y una ventana común de análisis de 0,10–0,137680921053 s.
2. **Comparativa definitiva:** ocho simulaciones con OpenCFD v2412 y una pared lateral próxima sin deslizamiento. Se analizaron tres resoluciones de malla para O y B, sensibilidad al dominio y al número de Courant. El intervalo nominal de promedio fue 0,20–0,30 s.

Las dos campañas utilizaron configuraciones diferentes; sus resultados no deben combinarse en una misma comparación de refinamiento.

## Resultados principales

El diseño B conserva el ancho y la profundidad de O y reduce su altura de 200 a 120 mm. Su área frontal es el 60 % de la original.

| Malla | Celdas O | Celdas B | Arrastre O (N) | Arrastre B (N) | Reducción |
|---|---:|---:|---:|---:|---:|
| Gruesa | 54.491 | 52.284 | 12,366 | 7,122 | 42,41 % |
| Media | 100.000 | 99.522 | 13,147 | 7,578 | 42,36 % |
| Fina | 173.751 | 175.355 | 12,738 | 7,301 | 42,69 % |

Con la malla media, el coeficiente de arrastre referido al área frontal propia disminuyó de 0,40726 a 0,39124 (3,93 %). La reducción de fuerza se atribuye principalmente a la disminución del área frontal. La sensibilidad no monótona al refinamiento limita la precisión de la mejora del coeficiente; no se estableció independencia estricta de malla.

## Organización de los archivos

| Ruta | Contenido |
|---|---|
| [geometrias/](geometrias/) | Superficies STL de O, A, B y C en metros. |
| [casos/](casos/) | Entradas, mallas, campos y registros de la campaña exploratoria. |
| [Espejo100k/](Espejo100k/) | Caso de referencia, variantes numéricas y scripts de ejecución del clúster. |
| [Espejo100k/B_UC/](Espejo100k/B_UC/) | Preparación y ejecución de B. |
| [resultados/](resultados/) | Series, tablas y resultados de la campaña exploratoria. |
| [resultados/cluster_030/](resultados/cluster_030/) | Resultados de las ocho simulaciones definitivas y análisis comparativo. |
| [Figuras/](Figuras/) | Figuras y datos derivados para el artículo. |
| [scripts/](scripts/) | Generación geométrica, análisis y posprocesamiento. |
| [cluster/](cluster/) | Configuraciones preliminares y antecedentes de cálculo. |
| [informes/](informes/) | Diagnósticos técnicos y registros de trazabilidad. |
| antes/ | Malla de una etapa anterior de desarrollo; no corresponde a la comparación definitiva. |

## Resultados y reproducción de la campaña definitiva

- [Guía de cálculo del diseño original](Espejo100k/README.md).
- [Guía de cálculo del diseño B](Espejo100k/B_UC/LEEME.md).
- [Resultados, criterios de verificación y análisis](resultados/cluster_030/README.md).
- [Tabla comparativa por malla](resultados/cluster_030/comparacion_por_malla.csv).
- [Procedencia y generación de las figuras definitivas](Figuras/articulo_969311/README.md).
- [Respaldo de casos y campos reconstruidos: entrega-969311.tar.gz](https://github.com/ignaciochaconuc/UC/releases/download/CFD/entrega-969311.tar.gz).

Para reproducir los resultados integrales sin repetir los cálculos, se requiere Python 3.9 o posterior; la generación de figuras requiere Matplotlib.

```bash
cd resultados/cluster_030
python3 analizar.py
python3 analizar.py --figura
```

Los casos definitivos se ejecutaron con OpenCFD v2412, pimpleFoam y ocho procesos MPI por trabajo. Los diccionarios conservados constituyen la referencia para las condiciones efectivamente implementadas. El respaldo del Release permite consultar los campos reconstruidos mediante ParaView.

## Reproducción de la campaña exploratoria

Se utilizó Foundation 14 con `foamRun -solver incompressibleFluid`, PIMPLE 2×2, una corrección no ortogonal, discretización temporal backward y tratamiento de pared mediante funciones de pared. El dominio local fue x ∈ [−1,1; 2] m, y/z ∈ [−0,6; 0,6] m. Las dependencias de posprocesamiento son Python 3, NumPy, SciPy, Matplotlib y VTK.

Los casos O y B conservan campos hasta 0,15 s; A hasta 0,14025974026 s y C hasta 0,137680921053 s. Los enlaces de geometría deben conservarse o desreferenciarse al transferir los archivos.

Desde la raíz del proyecto:

```bash
python3 scripts/generar_B.py --check
python3 scripts/resumir_mallas.py
python3 scripts/analizar_resultados.py
python3 scripts/verificar_proyecto.py
```

Para generar una copia independiente de las entradas de O:

```bash
python3 scripts/preparar_reproduccion.py O --dest /ruta/nueva/O
python3 scripts/generar_malla.py --caso /ruta/nueva/O
```

El segundo comando presenta el plan de mallado; el argumento `--ejecutar` realiza el cálculo. La copia parte desde tiempo cero con horizonte piloto de 0,002 s. Los casos originales y sus registros deben mantenerse intactos. Los reinicios requieren conservar el último estado MPI completo, los campos históricos backward, phi y uniform/time. Los límites de recursos y las comprobaciones de estabilidad de los scripts locales forman parte de la configuración de ejecución.

Los resultados exploratorios y los diagnósticos de malla se documentan en [informes/informe_exploratorio.md](informes/informe_exploratorio.md), [informes/informe_CFD_B.md](informes/informe_CFD_B.md) y [informes/diagnostico_mallas.md](informes/diagnostico_mallas.md).

## Consideraciones de reproducibilidad

Los archivos de resultados originales y sus sumas de comprobación se conservan sin modificaciones. Los respaldos comprimidos corresponden a las configuraciones y registros de su fecha de creación; la documentación vigente se encuentra en los README del repositorio. La calidad de malla, el tratamiento de pared, la sensibilidad numérica y la pérdida de área reflectante deben considerarse al interpretar la comparación aerodinámica.
