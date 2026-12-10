# Configuración y reproducción de las simulaciones del diseño B

[Resultados de las tres mallas, archivos y comparación con O](../../resultados/cluster_030/) · [Paquete para transferir al clúster](../Comparacion_B_UC.tar.gz)

Este complemento se extrae dentro de Espejo100k. Requiere los scripts del paquete original y la carpeta del caso de referencia. Solo añade B_UC. Cada simulación nueva genera casos/B_ID y uc-ID.log. El STL corresponde al [B del proyecto](https://github.com/ignaciochaconuc/UC/blob/c726dac609f628a40807da7e9a41730c2bfa461a/CFD/Proyecto/geometrias/B.stl). Se verifica su huella antes de mallar. El nombre de la región se adapta a espejo. Se conservan las coordenadas en metros.

## 1. Transferencia de archivos

Guardar Comparacion_B_UC.tar.gz en el escritorio y ejecutar en PowerShell.

```powershell
cd ([Environment]::GetFolderPath("Desktop"))
$usuario = Read-Host "Usuario del cluster"
scp .\Comparacion_B_UC.tar.gz "${usuario}@cluster.ing.uc.cl:/tmp0/$usuario/Espejo100k/"
ssh "${usuario}@cluster.ing.uc.cl"
```

## 2. Seleccionar la referencia

En el clúster, ejecutar desde la carpeta que contiene casos y tabla.py.

```bash
cd "/tmp0/$USER/Espejo100k"
tar -xzf Comparacion_B_UC.tar.gz
python3 B_UC/verificacion.py
```

El lector usa las tablas de 0,20–0,30 s ya calculadas por los cinco trabajos. Si falta alguna, generar el resumen y revisar el registro. Para descargar los datos de verificación, enviar una vez el siguiente trabajo.

```bash
sbatch guardar.slurm resumen
```

Cuando termine, reemplazar ID por el número de ese trabajo y copiar desde otra ventana de PowerShell.

```powershell
scp "${usuario}@cluster.ing.uc.cl:/tmp0/$usuario/Espejo100k/resumen-ID.tar.gz" .
```

Examinar Cd.csv y ventanas.csv. Verificar que las dos mitades del promedio y las ventanas sucesivas sean representativas. Revisar residuos, continuidad, balance de masa, y+ en ambas paredes, capas y defectos de malla. Comparar O–D para el dominio, G–O–F para la malla y O–T para el paso temporal. Considerar el costo y las variaciones frente a la mejora que se desea detectar. Una discrepancia importante con D puede exigir revisar también la sensibilidad de malla en el dominio amplio.

## 3. Ejecución de B

Si se conserva O, enviar una sola vez el siguiente trabajo desde Espejo100k.

```bash
sbatch B_UC/simular.slurm O_969200
squeue -u "$USER"
```

El argumento selecciona el caso original que se usará para construir y comparar B. Por ejemplo, sustituir O_969200 por F_969204 si se justifica la malla fina, o por D_969201 para el dominio amplio. La campaña definitiva utilizó las referencias G, O y F para reproducir los tres niveles de refinamiento de B. El caso A del paquete anterior es otro diseño.

El script parte de cero y copia de la referencia los diccionarios, las condiciones iniciales y las propiedades del aire. Conserva la pared próxima noSlip, la estrategia de capas y el refinamiento espacial de la estela. La geometría cambia el número final de celdas. Usa OpenCFD v2412, ocho procesos, 12 GB y un máximo de nueve horas. La meta es 0,30 s, con escritura cada 0,01 s. Los campos medios empiezan en 0,20 s.

Para observar B, reemplazar ID por el número recibido. Ctrl+C cierra el monitor.

```bash
tail -f uc-ID.log
```

En caso de interrupción del flujo, conservar la carpeta y revisar el último estado completo antes de usar `sbatch B_UC/simular.slurm retomar B_ID 0.30`. Si falló únicamente la comparación, revisar la cobertura de ambas series y volver a ejecutar solo `python3 B_UC/comparar.py casos/B_ID` después de generar las medias necesarias. Para un intervalo común distinto, usar por ejemplo `sbatch B_UC/guardar.slurm resumen --desde 0.15 --hasta 0.30` y, cuando termine, `python3 B_UC/comparar.py casos/B_ID 0.15 0.30`. Los campos medios ya escritos conservan su intervalo original.

## 4. Criterios de comparación aerodinámica

El resultado automático queda en `casos/B_ID/analisis/diseno_0.2_0.3.csv`. Una reducción positiva indica una disminución. Informar fuerza en N, aporte de presión, aporte viscoso y dos coeficientes.

- Con el área original común de 0,03140331 m², la variación porcentual de Cd coincide con la de la fuerza.
- Con el área frontal de cada diseño, usar 0,01884199 m² para B. Por tanto Cd propio de B = Cd común de B / 0,6.
- B comprime la coordenada z por 0,6. Pierde un 40 % de área frontal y también de superficie reflectante plana. Si la fuerza cae exactamente un 40 %, el Cd propio permanece igual. Si cae menos, el Cd propio aumenta. Comentar el costo funcional y comprobar las restricciones de tamaño y visibilidad que se hayan indicado aparte.
- Comparar las diferencias con la variación temporal y las sensibilidades de dominio, malla y paso. Una diferencia comparable a estas variaciones requiere cautela. La desviación de la serie describe fluctuaciones y por sí sola no cuantifica el error de discretización.

En ParaView abrir los dos archivos espejo.foam en modo reconstruido y seleccionar 0,3 s. Usar la misma escala de colores. Mostrar UMean en dirección x, presión media y la zona de recirculación. Usar cortes en z = 0 e y = 0 para apreciar la reducción de altura. Para la presión cinemática y referencia de salida cero, Cp medio = 2 pMean / 41,67². Contrastar la presión en la cara posterior, los cambios de separación y la longitud de la estela. Distinguir los campos medios de los instantáneos. Fundamentar el cambio de geometría a partir del flujo de referencia y explicar las limitaciones.

## 5. Respaldo de resultados

Una vez terminado B, generar un resumen actualizado. Para la entrega, reemplazar B_ID por el nombre real. Mantener las carpetas originales hasta tener respaldo.

```bash
sbatch B_UC/guardar.slurm resumen
sbatch B_UC/guardar.slurm entrega O_969200 D_969201 G_969203 F_969204 T_969205 B_ID
```

El segundo trabajo produce entrega-ID.tar.gz con geometrías, mallas, entradas, scripts, campos reconstruidos y registros. Descargar igual que el resumen, cambiando el nombre del archivo. Conservar por separado processor* si se requiere reiniciar. El respaldo permite examinar los casos reproducibles asociados al artículo.

## Verificación preliminar

Con la configuración de O, OpenCFD v2412 produjo 99.522 celdas, no ortogonalidad máxima de 56,75° y skewness máximo de 2,408. Pasaron el control estándar y el de calidad configurado. El ampliado marcó 4.224 celdas cóncavas y señaló 129 caras con ángulos cóncavos. Revisar su ubicación y el efecto sobre el resultado. El recuento puede cambiar con la revisión instalada en la UC o con otra referencia.

En una copia de prueba se adelantaron las escrituras y la ventana de promedio para ensayar ocho procesos MPI hasta 0,0003 s. Se verificaron la reconstrucción, y+, las fuerzas y la comparación. Esa prueba cubre el arranque. Las tres simulaciones definitivas de 0,30 s se ejecutaron posteriormente en el clúster.

## Simulaciones definitivas

| Malla | Referencia O | Caso B | Celdas B |
|---|---|---|---:|
| Gruesa | G_969203 | B_969277 | 52.284 |
| Media | O_969200 | B_969274 | 99.522 |
| Fina | F_969204 | B_969275 | 175.355 |

Los tres casos alcanzaron 0,30 s. Las tablas comparativas y limitaciones numéricas se presentan en [resultados/cluster_030](../../resultados/cluster_030/README.md). Los campos reconstruidos se conservan en el [respaldo final](https://github.com/ignaciochaconuc/UC/releases/download/CFD/entrega-969311.tar.gz).
