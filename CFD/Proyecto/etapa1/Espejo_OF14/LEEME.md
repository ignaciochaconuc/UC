# Espejo lateral · OpenFOAM Foundation 14

El caso `base/` corresponde al espejo original de la preentrega de ICM3920. Incluye el STL en metros, los cinco campos iniciales y los diccionarios para construir la malla y resolver el flujo. La primera corrida está preparada como piloto de **0,02 s físicos**. Con ella puedes inspeccionar la malla, los primeros valores de arrastre, el número de Courant y el tiempo de cálculo.

## 1. Primera corrida en Linux o WSL

Abre una terminal con **OpenFOAM Foundation 14**. En la instalación estándar de Ubuntu puedes cargarla con `source /opt/openfoam14/etc/bashrc`. En el computador de la universidad también puedes abrir la terminal del módulo ya instalado. Comprueba que `echo "$WM_PROJECT_VERSION"` muestre `14` y que `command -v foamRun` devuelva una ruta.

Desde la carpeta donde descargaste el ZIP, ejecuta los bloques en orden.

```bash
unzip Espejo_OpenFOAM14.zip
cd Espejo_OF14/base
bash Allmesh
```

`Allmesh` ejecuta `surfaceCheck`, `blockMesh`, `surfaceFeatures`, `snappyHexMesh` y `checkMesh`. Al finalizar debe aparecer **Mesh OK.** y una cantidad positiva de caras de pared en el espejo. Abre `base/espejo.foam` desde **File → Open** en ParaView. Activa la malla interna, aplica un **Slice** normal a `(0 1 0)` en `(0 0 0)` y selecciona **Surface With Edges**. Verás la punta curva hacia la izquierda, la cara plana en x = 0 y el refinamiento de la estela hacia la derecha.

Desde esa misma carpeta inicia el flujo.

```bash
bash Allrun
```

Para usar cuatro procesos en un computador que tenga cuatro núcleos disponibles y MPI instalado, ejecuta `bash Allrun 4` en lugar del comando anterior. El mallado se hace en serie en ambos casos. El lanzador paralelo descompone la malla con Scotch y reconstruye los campos para ParaView cuando termina. Para reanudar, conserva el mismo número de procesos.

Al terminar, exporta la curva desde la carpeta principal del proyecto.

```bash
cd ..
python3 analizar_cd.py base
```

El resultado es `base/Cd_t.csv`. Si tienes Matplotlib, `python3 analizar_cd.py base --grafico` genera también `base/Cd_t.png`. Los programas de preparación y exportación CSV solo requieren Python 3.

## 2. Qué quedó configurado

| Propiedad | Valor o implementación |
|---|---|
| Espejo | STL original a escala 0,001 y girado 180° alrededor de z. La punta está en x ≈ −0,09997 m y la cara plana en x = 0. La superficie tiene 8.316 triángulos. |
| Entrada y fluido | U = (41,67, 0, 0) m/s. Aire a 25 °C, densidad 1,184 kg/m³ y viscosidad cinemática 1,5625 × 10⁻⁵ m²/s. |
| Arrastre | Fuerza en +x. Área frontal proyectada del STL original 0,03140331 m². La longitud de referencia es 0,20 m. |
| Dominio inicial | x de −2,10 a 10,00 m, y de −0,20 a 2,60 m, z de −1,10 a 2,10 m. Distancias nominales entre la superficie y los laterales de 0,10 y 2,50 m. |
| Bordes | En entrada, velocidad fija y gradiente normal de presión nulo. En salida, presión cinemática relativa fija en 0 y velocidad `inletOutlet` con velocidad de retorno nula. En laterales, techo y piso, velocidad `slip`. En el espejo, `noSlip`. |
| Modelo | URANS incompresible, k–ω SST y PIMPLE. Dos correctores externos, dos de presión y uno no ortogonal. Derivada temporal `backward`. |
| Turbulencia de entrada asumida | Intensidad I = 1 %, longitud ℓ = 0,014 m = 0,07 D. Con `k = 1.5*(U*I)^2` y `omega = sqrt(k)/(0.09^0.25*ℓ)`, se obtiene k = 0,26046 m²/s² y ω = 66,555 s⁻¹. |
| Pared | 16 capas solicitadas, altura total de la primera celda 16 µm y razón de expansión 1,30. Su centro quedaría aproximadamente a 8 µm de la pared si se logra el espesor previsto. Objetivo y⁺ ≈ 1. |
| Piloto | Δt inicial 2 × 10⁻⁷ s, adaptativo hasta 2 × 10⁻⁵ s con Courant máximo objetivo 0,7. Campos cada 0,002 s. |

El STL listo para el caso es `base/constant/geometry/espejo.stl`. El archivo de entrada de referencia está en `original/espejo_mm.stl`. El área, el sentido del flujo y la escala ya están incorporados al caso. Para reproducir la transformación por separado, desde la raíz del paquete puedes ejecutar `surfaceTransformPoints 'scale=(0.001 0.001 0.001), Rz=180' original/espejo_mm.stl espejo_verificacion.stl`.

## 3. Qué mirar antes de prolongar el piloto

| Resultado | Dónde encontrarlo | Cómo usarlo |
|---|---|---|
| Calidad y celdas | `base/logs/checkMesh.log` | Anota número final de celdas, no ortogonalidad y skewness. |
| Capas | `base/logs/snappyHexMesh.log` | Busca el resumen final de capas sobre el espejo. Revisa su cobertura especialmente en el borde de la cara plana. |
| Resolución de pared | `base/postProcessing/yPlus/` y el campo `yPlus` en ParaView | Selecciona la superficie del espejo. Revisa la distribución y los mínimos, medias y máximos en los tiempos guardados. Ajusta las capas si el objetivo queda lejos en una parte importante de la superficie. |
| Residuos, Courant y continuidad | `base/logs/solver.log` | Compara los residuos iniciales y finales de cada paso, los errores de continuidad, el Courant máximo y el tiempo de ejecución. |
| Arrastre | `base/postProcessing/arrastre/<inicio>/forceCoeffs.dat` | La columna rotulada `Cd` es el coeficiente de arrastre. Los reinicios producen carpetas adicionales. |
| Fuerza de presión y viscosa | `base/postProcessing/fuerzas/<inicio>/forces.dat` | Extrae las componentes x de los vectores de fuerza de presión y fricción. La suma es la fuerza de arrastre en N. Con esta área y velocidad, 1 unidad de Cd equivale aproximadamente a 32,28 N. |
| Balance global de masa | `base/postProcessing/caudalEntrada/` y `caudalSalida/` | `phi` es caudal volumétrico. Compara en el mismo instante Qentrada (negativo) y Qsalida (positivo). Usa 100 × abs(Qentrada + Qsalida)/abs(Qentrada). |
| Velocidad y presión | `base/espejo.foam` | U está en m/s. La presión p es cinemática, en m²/s². Para Cp usa (p − p∞)/(0,5 U∞²), con p∞ tomado aguas arriba. |

Para prolongar el piloto, aumenta `endTime` al tiempo físico total deseado. Por ejemplo, desde `base/`:

```bash
foamDictionary system/controlDict -entry endTime -set 0.10
bash Allrun
```

Si corriste en cuatro procesos, usa `bash Allrun 4` también aquí. El caso continúa desde el último tiempo escrito. En una corrida larga puedes aumentar `writeInterval` en `system/controlDict` para guardar menos campos de volumen. El coeficiente sigue registrándose en cada paso.

Para guardar U y p medios después del transitorio, espera a un tiempo escrito que elijas como inicio de promedio. Con la corrida detenida, ejecuta `cp system/promedioEjemplo system/promedioActivo`, aumenta `endTime` y reanuda. Los siguientes tiempos escritos incluirán `UMean` y `pMean` y el promedio se ponderará por tiempo físico.

## 4. Pruebas con el mismo espejo

Trabaja desde `Espejo_OF14/`. Cada comando crea una carpeta nueva. Para ejecutar una prueba entra en su carpeta y usa `bash Allmesh` seguido de `bash Allrun` o `bash Allrun 4`. Cuando se usa `--misma-malla` el programa copia la malla ya verificada y puedes empezar directamente por `Allrun`. Todos los casos nuevos arrancan desde los mismos campos iniciales en `0/`.

**Dominio.** Determina con el piloto un paso fijo que mantenga un Courant aceptable también en la malla más exigente. Los números siguientes son solo un ejemplo reproducible de uso. Sustituye `DT` por el valor que hayas comprobado y `FIN` por el tiempo que permita comparar dos ventanas posteriores al arranque. Con paso fijo, el programa registra el Courant y el usuario debe revisarlo.

```bash
DT=1e-6
FIN=0.10
python3 crear_caso.py pruebas/D010_media --misma-malla base --dt "$DT" --fin "$FIN"
python3 crear_caso.py pruebas/D050_media --lateral 0.50 --malla media --dt "$DT" --fin "$FIN"
```

Para el segundo dominio se añade un bloque entre y = −0,60 y −0,20 m. Las coordenadas y subdivisiones del bloque original se conservan. Si el efecto sobre el arrastre sigue siendo importante, puedes añadir `--lateral 1.00` en otro caso y comparar.

**Malla.** Una vez elegido el dominio, genera las resoluciones gruesa y fina. Aquí se muestra el ejemplo para un lateral de 0,50 m. Reutiliza el caso medio del estudio anterior.

```bash
LATERAL=0.50
python3 crear_caso.py pruebas/gruesa --lateral "$LATERAL" --malla gruesa --dt "$DT" --fin "$FIN"
python3 crear_caso.py pruebas/fina   --lateral "$LATERAL" --malla fina   --dt "$DT" --fin "$FIN"
```

| Malla | Tamaño nominal de fondo | Tamaño nominal en superficie, nivel 4 | Borde, nivel 5 | Estela cercana, nivel 3 |
|---|---:|---:|---:|---:|
| Gruesa | 120 mm | 7,50 mm | 3,75 mm | 15 mm |
| Media | 80 mm | 5,00 mm | 2,50 mm | 10 mm |
| Fina | 56 mm | 3,50 mm | 1,75 mm | 7 mm |

Las cifras corresponden al tamaño nominal antes del ajuste al STL. Se conserva el espesor normal objetivo junto a la pared para comparar con el mismo tratamiento de turbulencia. Anota celdas finales, cobertura de capas, y⁺ alcanzado, tiempo de cálculo y Cd medio para cada malla.

**Paso temporal.** Sobre la malla seleccionada compara el paso anterior con su mitad. Este ejemplo toma la malla media del dominio de 0,50 m. Ejecuta primero su mallado y su solución de referencia.

```bash
DT_MITAD=$(python3 -c 'import sys; print(float(sys.argv[1]) / 2)' "$DT")
python3 crear_caso.py pruebas/dt_mitad --misma-malla pruebas/D050_media --dt "$DT_MITAD" --fin "$FIN"
(cd pruebas/dt_mitad && bash Allrun)
```

**Comparación.** Grafica las series, descarta el arranque y elige un intervalo común. El siguiente comando supone que los dos casos alcanzaron 0,10 s y que tu revisión justifica comenzar en 0,06 s.

```bash
python3 analizar_cd.py pruebas/D010_media pruebas/D050_media --desde 0.06 --hasta 0.10 --grafico
```

El programa informa el promedio temporal, la desviación de las fluctuaciones, la media en cada mitad y la diferencia porcentual respecto del primer caso. Integra en tiempo físico incluso con Δt variable. Si las mitades muestran deriva, prolonga las corridas. Para cambiar el tamaño de celda, los niveles de refinamiento o el tratamiento de pared, utiliza una variante nueva para conservar los resultados anteriores.

## Archivos que puedes editar

| Archivo | Qué controla |
|---|---|
| `base/0/U`, `p`, `k`, `omega`, `nut` | Campos iniciales y condiciones de borde. |
| `base/constant/physicalProperties`, `momentumTransport` | Viscosidad y modelo de turbulencia. |
| `base/system/blockMeshDict`, `snappyHexMeshDict` | Dominio, refinamiento alrededor del espejo y en la estela, capas. |
| `base/system/fvSchemes`, `fvSolution` | Discretización espacial y temporal, PIMPLE y solvers lineales. |
| `base/system/controlDict`, `functions` | Duración, escritura, paso temporal y magnitudes registradas. |

## Comprobaciones del paquete

Se verificaron el cierre, la orientación y el área proyectada del STL, la conectividad de los bloques de fondo en las nueve combinaciones de dominio y resolución, y la lectura de los cinco campos iniciales. El posprocesador se probó con series de referencia de paso variable y reinicios. El entorno de preparación carecía de una instalación de OpenFOAM 14. La malla ajustada, el y⁺ y el arrastre deben comprobarse con la ejecución local.

## Referencias de OpenFOAM 14

Consulta la documentación de [mallado con snappyHexMesh](https://doc.cfd.direct/openfoam/user-guide-v14/snappyhexmesh), [cálculo de coeficientes de fuerza](https://cpp.openfoam.org/v14/classFoam_1_1functionObjects_1_1forceCoeffs.html) y [ejecución en paralelo](https://doc.cfd.direct/openfoam/user-guide-v14/running-applications-parallel).
