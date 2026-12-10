# Posprocesamiento y figuras aerodinámicas del artículo

Se usan exclusivamente **O_969200 (100.000 celdas)** y **B_969274 (99.522 celdas)**, malla media, OpenFOAM **OpenCFD v2412**, U∞=41,67m/s, flujo+x y tiempo final0,30s. No se utilizaron las simulaciones exploratorias locales hasta0,15s ni otros diseños/mallas del respaldo.

## Procedencia y disponibilidad de los campos

- Release: https://github.com/ignaciochaconuc/UC/releases/tag/CFD
- Archivo: https://github.com/ignaciochaconuc/UC/releases/download/CFD/entrega-969311.tar.gz
- Tamaño:370.031.832bytes.
- SHA-256:`66cb3a49c350115b81641f7fd9b0758c0c01f8dd8ff314b26294a807c51ecee4`, comprobado contra el digest publicado por GitHub.
- Los dos casos guardan tiempos0 y0,3. En0,3 existen **UMean.gz y pMean.gz**, además de U,p,k,omega,nut,phi,históricos y diagnósticos. Los campos medios tienen100.000/99.522 valores volumétricos, finitos; las caras del espejo tienen3.420/2.416 valores superficiales.
- `system/monitores` configura `fieldAverage`, `timeStart0.20`, `base time`, ejecución cada paso y sin reinicio de acumuladores al escribir.
- `0.3/uniform/functionObjects/functionObjectProperties.gz` confirma las medias: O acumula7.820pasos y0,1000127877238422s; B5.771pasos y0,10001733086453s, para U y p en ambos casos. Se conserva ese promedio real; **no se reconstruye una media con dos snapshots ni se usa un campo instantáneo**. El intervalo0,20–0,30s es nominal: la discretización de la activación temporal explica el pequeño exceso del contador sobre0,1s. No se forzó una duración exactamente idéntica ni se atribuye resolución temporal continua al archivo.

Los resultados originales y el archivo comprimido no se modificaron. Se extrajeron copias sólo de ambos casos a una carpeta temporal. `procedencia.json` y `datos_visualizacion/metadatos.json` conservan identificadores, parámetros, acumuladores y SHA-256 de los campos/mallas/diccionarios fuente. La nueva carpeta de salida evita sobrescribir las figuras anteriores.

## Archivos y tratamiento por figura

| Sección | Archivos | Datos y filtros | Unidades/escala |
|---|---|---|---|
|4.1|`velocidad_original.pdf`, `.png`|O_969200, UMean guardado en0,30s; promedio nominal0,20–0,30s; interpolación celda→punto, corte longitudinalY=0 y magnitud del vector medio|Velocidad0–60m/s; x/z en m|
|4.2|`presion_O_B.pdf`, `.png`|O_969200 y B_969274; pMean de las caras nativas del patch espejo; Cp calculado por cara, sin interpolación/suavizado superficial|Cp adimensional,−1 a1; barra compartida|
|4.5|`estelas_O_B.pdf`, `.png`|UMean de ambos casos; filtros idénticos de4.1, misma región y aspecto físico; contornos de velocidad axial media cero y mitad de U∞|Velocidad0–60m/s; x/z en m|

**Magnitud representada:** `|UMean|=|promedio(U)|`, calculada después de interpolar el vector medio. No es `promedio(|U|)` ni U instantánea. La paleta viridis es idéntica en figuras1 y3. Los contornos negros discontinuos señalan UxMean=0 y el contorno gris punteado `|UMean|=0,5U∞=20,835m/s`; no se dibujan líneas de corriente proyectadas de un flujo tridimensional. La geometría gris es la intersección **real de las caras de la malla CFD** conY=0, sin sustituirla por una forma analítica.

**Región de los cortes:**x∈[−0,20;1,20]m,z∈[−0,25;0,25]m, Y=0. Mismo origen, extensión, relación de aspecto física y escala de color en O/B. El cuerpo tiene cara posterior nominal enx=0. La región mostrada es menor que el dominio completo y alcanza1,2m aguas abajo. No se reescala B para igualar su altura a O.

**Lectura y filtros:**ParaView/pvpython5.11.2 con OpenFOAMReader sobre los archivos comprimidos, `Decomposepolyhedra=0` para conservar el recuento nativo, `Createcelltopointfiltereddata=0` y un CellDataToPointData explícito sólo para el corte. Se conservan los triángulos del corte; al dibujar se unen únicamente puntos coincidentes con valores exactamente iguales y se omiten triángulos de área numéricamente nula. No se usa triangulación Delaunay que rellene el sólido, suavizado geométrico ni campos sintéticos. Los gradientes poligonales visibles son interpolación del campo discreto. Los puntos y arrays de visualización son los de VTK, sin reescribir los archivos fuente.

## Definición de Cp y referencia

La presión OpenFOAM tiene dimensiones `[0 2 -2 0 0 0 0]`, es decir,m²/s². Por ello:

\[
C_p=\frac{\rho\overline p_{kin}-\rho p_{kin,ref}}{\tfrac12\rho U_\infty^2}
=\frac{\overline p_{kin}-p_{kin,ref}}{\tfrac12U_\infty^2}.
\]

Se usa **pkin,ref=0**, el mismo datum impuesto por `fixedValue` en la salida de los dos casos y comprobado también en pMean de esa frontera. No se resta una media distinta a cada caso ni se confunde la presión cinemática con Pa. Es una referencia de salida común; no se supone que la presión estática aguas arriba sea exactamente cero. U∞=41,67m/s en el denominador de ambos casos. La densidad se cancela.

Para presión se muestran caras con color correspondiente a **pMean/Cp de cara**, sin iluminación que altere la lectura cromática, transparencia ni reescalado individual. Las vistas principales son ortográficas, elevación25°,azimut−140°, y las vistas posteriores auxiliares elevación0°,azimut0°. Cada tipo de vista usa la misma cámara/límites/escala en O y B; las vistas auxiliares tienen menor tamaño editorial que las principales. Límites comunes:x[−0,165;0,065]m,y/z±0,115m, unidades físicas iguales. B conserva la altura aproximada0,12m frente a0,20m de O. Los rangos reales de Cp se mantienen dentro de−1..1:O[−0,79194;0,99976],B[−0,84890;0,98375].

## Métrica de recirculación del corte

Se recorta el campo interpolado a `UxMean<0`, con0<x<1,2m y|z|<0,25m. Se integra el área triangular real en ese plano y se obtiene su extremo aguas abajo:

|Caso|Área de velocidad axial media negativa[m²]|Máximo x[m]|
|---|---:|---:|
|O_969200|0,0325291|0,260161|
|B_969274|0,0136413|0,175068|

Esta comparación respalda una menor extensión de la **recirculación media en Y=0** en B. **No define la longitud total de la estela**, la extensión tridimensional de la recirculación ni un umbral universal de recuperación de velocidad. Los valores dependen de malla/interpolación y se redondean en el texto del artículo; tampoco certifican por sí solos una mejora de eficiencia aerodinámica.

## Exportación y comprobación

- PNG a**400dpi**, fondo blanco; PDF**vectorial** con fuentes incrustadas y sin imágenes rasterizadas, incluida la barra de colores.
- Anchura editorial7,10in para `figure*` en artículo de dos columnas. No reducir estas figuras a media anchura sin revisar las fuentes; se diseñaron a ancho de dos columnas.
- Fuentes8,5–12pt en el tamaño final. Misma cámara y orientación entre geometrías; mismas escalas0–60m/s y−1..1.
- Revisión visual de las tres imágenes: cuerpos en posición correcta, flujo+x, B achatado, leyendas/barras completas y sin cruces de rótulos. No se ejecutaron solver, malladores, reconstructPar, foamToVTK ni otras utilidades OpenFOAM.
- Comprobación de integridad de los archivos extraídos contra el respaldo y de los PNG/PDF en `verificacion.json`.

## Reproducción sin CFD

Los datos derivados ligeros están en `datos_visualizacion/` y permiten regenerar las figuras sin descargar otra vez el respaldo:

```bash
cd CFD/Proyecto/Figuras/articulo_969311
python3 generar_figuras.py
```

Por defecto se rechazan salidas ya existentes. Para una regeneración intencionada de **estas seis salidas derivadas** usar `--sobrescribir-salidas`; no afecta a resultados CFD ni a figuras anteriores fuera de esta carpeta.

Para repetir la extracción, descargar el mismo asset y verificar su SHA-256; extraer sólo `casos/O_969200` y `casos/B_969274` en una carpeta nueva, preservando su estructura y los `.gz`. Ejecutar:

```bash
pvpython extraer_campos.py --fuentes /ruta/copia_extraida --salida /ruta/datos_nuevos
```

`--fuentes` debe contener la carpeta `casos/`; la utilidad crea únicamente un marcador vacío `lectura.foam` en esas copias si falta y los datos derivados en `--salida`. No apuntar a resultados originales si se quiere evitar incluso ese marcador. La extracción requiere una instalación de ParaView con pvpython disponible. El respaldo se utiliza como fuente de campos y mallas; el posprocesamiento se realiza mediante los scripts de esta carpeta.

## Incorporación de las figuras al artículo

Usar PDF con `\usepackage{graphicx}` y, para estas figuras a ancho completo:

```latex
\begin{figure*}[t]
  \centering
  \includegraphics[width=\textwidth]{Figuras/articulo_969311/velocidad_original.pdf}
  \caption{Magnitud de la velocidad media del diseño O en el plano $Y=0$, con promedio temporal nominal entre $0{,}20$ y $0{,}30\,\mathrm{s}$.}
  \label{fig:velocidad-original}
\end{figure*}
```

Para las otras figuras sustituir el nombre por `presion_O_B.pdf` o `estelas_O_B.pdf` y definir sus etiquetas. `textos_articulo.tex` contiene tres párrafos técnicos listos para adaptar a las secciones4.1,4.2 y4.5, sin mezclar resultados locales exploratorios ni atribuir una longitud total de estela a un contorno de recirculación.
