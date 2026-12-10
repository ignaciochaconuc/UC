# Configuración y reproducción de las simulaciones del diseño original

[Descargar el caso completo para la UC](https://github.com/ignaciochaconuc/UC/raw/refs/heads/main/CFD/Proyecto/Espejo100k/Espejo100k.tar.gz)

El archivo incluye la malla del espejo original, las condiciones iniciales y de borde, los diccionarios y los scripts para Slurm. El caso O está listo para calcular con OpenCFD v2412. Cada envío trabaja en una copia independiente. Los [resultados a 0,30 s](../resultados/cluster_030/) incluyen cinco corridas del original y tres del diseño B.

**Para el diseño B** descargar también [Comparacion_B_UC.tar.gz](Comparacion_B_UC.tar.gz) y extraerlo dentro de Espejo100k. La [guía de B](B_UC/LEEME.md) explica la ejecución y el respaldo. La alternativa A que aparece más abajo corresponde a otro diseño.

![Corte de la malla y detalle de las capas del espejo](malla.png)

## Procedimiento de reproducción en el clúster

Guardar el archivo comprimido en el Escritorio. En PowerShell, usar la cuenta y el directorio de trabajo asignados por la UC. Los siguientes comandos suponen que el nombre de usuario es el mismo en SSH y en la ruta de almacenamiento.

```powershell
cd ([Environment]::GetFolderPath("Desktop"))
$usuario = Read-Host "Usuario del cluster"
scp .\Espejo100k.tar.gz "${usuario}@cluster.ing.uc.cl:/tmp0/$usuario/"
ssh "${usuario}@cluster.ing.uc.cl"
```

Una vez dentro, ejecutar el siguiente bloque. La carpeta en /tmp0 debe estar habilitada para la cuenta. Si se usa otra ruta autorizada, cambiar la primera línea.

```bash
cd "/tmp0/$USER" || exit
tar -xzf Espejo100k.tar.gz
cd Espejo100k || exit
df -h .
squeue -u "$USER"
sbatch -J espejo-O simular.slurm O
bash estado.sh
```

Si se trabaja desde un clon del repositorio, entrar directamente en esta carpeta y enviar el trabajo. El script extrae la malla del archivo comprimido cuando falta en la copia de trabajo. Para abrir la malla base en ParaView sin calcular, descomprimir el paquete y abrir `base/espejo.foam`, seleccionar la malla interna y usar un corte en z = 0.

Cada trabajo se configuró para solicitar un nodo, 8 CPU, 12 GB de memoria y hasta 9 horas. La ejecución está sujeta a la disponibilidad de recursos y a los límites de la partición del clúster.

## Monitorear y recuperar

```bash
cd "/tmp0/$USER/Espejo100k"
watch -n 60 bash estado.sh
```

Salir del monitor con Ctrl+C. El archivo `uc-ID.log` indica el tiempo físico y una estimación de horas restantes basada en la velocidad observada. Esperar varios cientos de pasos y revisar si cambia. El tiempo solicitado a Slurm es un límite. No hay garantía de terminar dentro de ese plazo.

El resultado se guarda en `casos/O_ID`. Al finalizar, revisar el estado de Slurm, la línea FIN, el tiempo alcanzado y los diagnósticos. En estos ejemplos sustituir 123456 por el identificador original.

```bash
sacct -X -j 123456 --format=JobID,State,Elapsed,ExitCode
tail -40 uc-123456.log
ls casos/O_123456/processor0
```

Si se interrumpe el cálculo y hay un último estado completo, respaldar el caso y reanudarlo con el mismo número de procesos. Si hay archivos incompletos, conservarlos y revisar el último estado común. Si ya llegó a la meta y falló el análisis, recuperar el posproceso sin repetir el flujo.

```bash
sbatch simular.slurm retomar O_123456 0.30
```

Para reconstruir un instante adicional de un trabajo detenido, usar un tiempo efectivamente guardado.

```bash
sbatch guardar.slurm reconstruir O_123456 0.25
```

## Configuración física y verificación de la malla

| Parámetro de O | Valor |
|---|---|
| Malla de fondo | 27.264 celdas |
| Después del ajuste y las capas | 96.698 celdas |
| Refinamiento longitudinal adicional de la estela | 3.302 celdas divididas en dos |
| Malla final medida con checkMesh | 100.000 celdas |
| No ortogonalidad máxima | 58,21° |
| Skewness máximo | 2,413 |
| Determinante mínimo | 0,001441 |
| Área del espejo con al menos una capa / tres capas | 99,32 % / 92,83 % |
| Área de la pared lateral con tres capas | 100 % |

La malla pasó los controles estándar y de `meshQualityDict`. **El control ampliado identifica 4.175 celdas cóncavas y 199 caras con ángulos cóncavos.** Los conjuntos quedan en `constant/polyMesh/sets`. Revisar su ubicación y sensibilidad. Se conserva la advertencia en los registros. Los resultados finales y las limitaciones de calidad de malla se documentan en [resultados/cluster_030](../resultados/cluster_030/README.md).

El espejo y la pared próxima tienen `noSlip`. La pared se ubica en y = −0,20 m, a unos 0,10 m del espejo. La entrada tiene velocidad uniforme en +x. La salida fija la presión cinemática en cero. Las otras tres caras exteriores tienen deslizamiento. El dominio compacto cubre x de −2,10 a 3,00 m, y de −0,20 a 1,00 m y z de −0,90 a 0,90 m. Su extensión se contrasta con D.

Se utilizan aire a 41,67 m/s, densidad de 1,184 kg/m³, viscosidad cinemática de 1,5625×10⁻⁵ m²/s, diámetro de 0,20 m y área de referencia fija de 0,03140331153 m². Las fuerzas integran solo el espejo. Se usa pimpleFoam, URANS k–ω SST, PIMPLE 2/2/1 y esquema temporal backward. El paso comienza en 2×10⁻⁷ s, es adaptativo y está limitado a 5×10⁻⁵ s. El objetivo de Courant es 0,5.

Se solicitan tres capas con razón 1,2 en las dos paredes, primera altura de 0,75 mm en el espejo y 5,5 mm en la lateral. Se usan funciones de pared de Spalding para nut, kqR para k y omegaWallFunction. Esta decisión se aparta del objetivo inicial de y+ cercano a 1. En el arranque corto la mediana de y+ ponderada por área fue 68 en el espejo y cercana a 370 en el lateral. La cara posterior incluye una proporción considerable en la zona de transición. Revisar estos valores al final, especialmente la pared lateral y las zonas sin capas.

**Verificación preliminar de la implementación.** Se generaron y revisaron las cinco mallas con OpenCFD v2412, revisión 260127. Al regenerar O coincidieron puntos, caras, conectividad y fronteras. En una copia de prueba de O se ejecutaron 76 pasos hasta 0,0003 s y otros 17 tras reiniciar hasta 0,0004 s con ocho procesos MPI. Se adelantaron los intervalos de escritura y promedio para probar reconstrucción, fuerzas, caudal, y+ y campos medios. La versión instalada en la UC puede tener otra revisión. Las series de arranque no se incluyen como resultados finales. Ver [controles de malla y arranque](validacion/).

## Casos y estudios de sensibilidad

| Caso | Celdas medidas aquí | Pregunta |
|---|---:|---|
| O | 100.000 | Referencia con pared próxima |
| D | 172.259 | Efecto de alejar salida, lateral lejana, techo y piso |
| G | 54.491 | Malla gruesa |
| F | 173.751 | Malla fina |
| T | 100.000 | Efecto de cambiar maxCo a 1 con la misma malla de O |
| A | 99.209 | Cambio de la curvatura frontal con exponente 1,4 |

O y T reutilizan la malla entregada. Los demás generan su propia malla con los diccionarios incluidos. Los conteos pueden variar al regenerar con otra revisión de OpenFOAM. Todos los casos tienen 0,30 s como objetivo. Las mallas auxiliares también presentan concavidad en el control ampliado. Además G tiene 12 celdas de determinante bajo y D tiene 517. Revisar su influencia. Durante la preparación local se ensayó el arranque de O. Los cálculos completos del clúster están enlazados al inicio.

Enviar las etapas que correspondan según los resultados. Comparar O y D primero. Si se justifica el dominio compacto, contrastar G/O/F. T y A suponen que se conserva la malla media. Si se elige otro dominio o resolución, adaptar los casos posteriores antes de sacar conclusiones. Con Courant adaptativo el paso efectivo puede cambiar entre mallas. Examinarlo junto con T. El refinamiento de G/O/F modifica la resolución tangencial y de estela manteniendo los espesores nominales de pared.

```bash
sbatch -J espejo-D simular.slurm D
# Después de evaluar el dominio
sbatch -J espejo-G simular.slurm G
sbatch -J espejo-F simular.slurm F
# Si se selecciona la media
sbatch -J espejo-T simular.slurm T
# Tras revisar el diseño original y fundamentar el cambio
sbatch -J espejo-A simular.slurm A
```

La geometría A conserva el disco posterior y modifica la distribución de curvatura. Verificar si cambia la separación y la presión de base y si ello reduce el arrastre. Los [resultados exploratorios previos](../informes/informe_exploratorio.md) tenían otro dominio y deslizamiento lateral. Mantener esas series separadas.

## Resultados y respaldo

Se guardan campos comprimidos cada 0,01 s. Desde 0,20 s se solicitan UMean y pMean. Se registra Cd por paso y se calculan las medias con ponderación temporal. Comprobar la deriva entre mitades y en ventanas de 0,01 s, las fluctuaciones, residuos, balance de masa y evolución de la estela antes de aceptar 0,20–0,30 s como intervalo representativo. Si el promedio todavía deriva, prolongar o explicitar la limitación. Una diferencia entre diseños solo es concluyente si supera claramente las variaciones numéricas observadas.

En un caso terminado, abrir `espejo.foam` como caso reconstruido. El último instante se reconstruye automáticamente. Comparar Ux en z = 0, presión, esfuerzo de pared e yPlus. Con la salida como referencia, Cp = 2 p / 41,67² para la presión cinemática de OpenFOAM. Para presión media usar pMean y comprobar el intervalo acumulado. El empuje resistivo en N se obtiene multiplicando Cd por 0,5 ρ U∞² Aref.

```bash
sbatch guardar.slurm resumen
# Ejemplo de otro intervalo común, si se justifica
sbatch guardar.slurm resumen --desde 0.15 --hasta 0.20
# Sustituir los nombres por los casos terminados que se usarán en el informe
sbatch guardar.slurm entrega O_123456 D_123457
```

El trabajo de resumen produce `resumen-ID.tar.gz` y una comparación CSV para los casos que cubren la ventana. En la columna de cambio respecto de O, positivo significa mayor arrastre. La desviación temporal describe dispersión. Para calcular reducción usar 100(1 − Cd_mod/Cd_base) con medias sobre el mismo intervalo. El archivo de entrega incluye casos reproducibles, diccionarios, registros, mallas y tiempos reconstruidos. Conservar además las carpetas processor* si se necesita reiniciar. Respaldar fuera de /tmp0. En PowerShell, con la variable de usuario anterior y reemplazando ID por el trabajo de guardado, ejecutar

```powershell
scp "${usuario}@cluster.ing.uc.cl:/tmp0/$usuario/Espejo100k/resumen-ID.tar.gz" .
scp "${usuario}@cluster.ing.uc.cl:/tmp0/$usuario/Espejo100k/entrega-ID.tar.gz" .
```

## Reproducir la malla

En un entorno de cálculo con OpenCFD v2412 activo, desde esta carpeta, ejecutar `bash generar.sh O prueba_nueva`. El destino debe ser nuevo. Se aplican blockMesh, surfaceFeatureExtract, snappyHexMesh en dos pasos y refineMesh en la estela. Para ajustar O a 100.000 celdas se ordenan los centros por distancia elipsoidal a (0,265, 0, 0) m y se dividen en x los más próximos dentro de la región indicada en refinar.py. Las comparaciones usan la misma región física. El script transfiere los campos de capas por el mapa de celdas y comprueba que las caras exteriores mantengan el orden. Las superficies O y A provienen de [las geometrías del proyecto](https://github.com/ignaciochaconuc/UC/tree/769a8dec255653e3152a8188d5dcfcaf88a91dd2/CFD/Proyecto/exploracion_geometrias/geometrias).

## Estado final de la campaña

Los cinco casos O, D, G, F y T alcanzaron 0,30 s. Las tres simulaciones de B se documentan en [B_UC](B_UC/LEEME.md). El análisis utiliza los casos terminados y la ventana nominal 0,20–0,30 s. Los comandos relativos a A y las pruebas de arranque se conservan exclusivamente como antecedentes de preparación; A no forma parte de la campaña definitiva de ocho casos. Los campos reconstruidos se encuentran en el [respaldo final](https://github.com/ignaciochaconuc/UC/releases/download/CFD/entrega-969311.tar.gz).
