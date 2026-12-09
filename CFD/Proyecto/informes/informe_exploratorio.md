# Informe de reorganización previo a CFD B

**Actualización:** después de este documento el usuario autorizó ejecutar B con la malla actual. B completó0,15s sin alarmas. Los resultados vigentes están en [informe_CFD_B.md](informe_CFD_B.md); este documento conserva el diagnóstico/limpieza de la etapa previa. El tamaño actualizado del proyecto está en verificacion_final.json.

Se completaron limpieza, geometría, preparación de entradas, mallado y diagnóstico. La fase CFD condicional de B queda pendiente: la malla no alcanza el criterio conservador de capas posterior. No hay resultados aerodinámicos del nuevo B y no se declara un ganador.

## Geometría

La transformación se aplica directamente al STL de O: X e Y se conservan exactamente; Z se transforma respecto del plano medio0 con factor0,6. No se modifica la profundidad. Archivo ASCII de precisión suficiente para conservar las coordenadas originales; normales recalculadas.

| Magnitud | O | B nuevo |
|---|---:|---:|
| Volumen [m³] | 0.00209229328156 | 0.00125537596893 |
| Área superficial [m²] | 0.0942036306229 | 0.0657644496038 |
| Área frontal proyectada [m²] | 0.03140331153 | 0.018841986918 |

Dimensiones XYZ discretizadas de O:99,96987915×199,9397583×199,9397583mm; B:99,96987915×199,9397583×119,96385498mm. Son dimensiones nominales100×200×120mm heredadas de la triangulación; no se estiraron X/Y para corregir sus extremos discretizados. La tapa sigue plana en x=0 y ahora es elíptica.

B conserva8316triángulos y4160vértices, superficie cerrada orientada en una componente, sin caras degeneradas ni autointersección en surfaceCheck. Volumen y área frontal son exactamente0,6 veces los de O; área superficial disminuye aproximadamente30,19 %. El volumen analítico ideal es0,00125663706144m³ y la proyección analítica0,0188495559215m²; las pequeñas diferencias son discretización, no otra escala de profundidad. Datos y hashes: resultados/geometria.json.

![Vistas frontal, lateral e isométrica](../resultados/figuras/geometria_O_B.png)

## Malla y CFD de B

Malla activa única:69.566celdas; no ortogonalidad44,318°, skewness3,167, mínimo volumen1,67415e-9m³. Pasa controles estándar/configurados y retiene3390avisos de concavidad en el control ampliado. Cobertura nativa94,01 % total y79,32 % posterior;81,56 % del área tiene las tres capas solicitadas (posterior56,91 %). No se declara validada para CFD. Diagnóstico completo y ensayos descartados: diagnostico_mallas.md.

![Capas y cobertura](../resultados/figuras/capas.png)

Tiempo físico nuevoB:0s. Solver ejecutado:0s; memoria, Courant, residuos, continuidad, Cd, fuerzas, y+ y estela del nuevoB:no disponibles. Ninguna cifra del B anterior se utiliza. La secuencia está preparada con4MPI, piloto0,002s, continuación condicional0,15s,45min acumulados de solver y4GiB RSS. El lanzador está bloqueado por el diagnóstico. No se simuló O/A/C ni se tocó el clúster.

## Comparación disponible

Ventana común real de O/A/C:0,10–0,137680921053s. Medias y desviaciones ponderadas por tiempo, integración lineal por tramos y tratamiento de reinicios sin duplicar ramas. La ventana no incluye B.

| Diseño | Fx total [N] | Presión [N] | Viscoso [N] | Cd común | Cd propio | σ(Cd común) | Cambio Fx vs O |
|---|---:|---:|---:|---:|---:|---:|---:|
| O | 11.295935 | 10.918729 | 0.377205 | 0.349927459 | 0.349927459 | 0.000314681 | +0.000 % |
| A | 14.135163 | 13.796342 | 0.338821 | 0.437881567 | 0.437881561 | 0.000335565 | +25.135 % |
| B nuevo | — | — | — | — | — | — | Sin CFD |
| C | 26.986123 | 26.841129 | 0.144994 | 0.835980872 | 0.835980860 | 0.001068637 | +138.901 % |

Cd=Fx/(0,5ρU²A). Área común0,03140331153m²; áreas propias:O0,03140331152996,A/C0,03140331198267 y B0,01884198691798m². Cd propio de B=Cd común/0,6, con diferencia despreciable de redondeo de Aref. A igualdad de Cd propio, reducir el área40 % ya reduce aproximadamente40 % la fuerza: eso no es por sí mismo una mejora del coeficiente aerodinámico.

![Historia de Cd](../resultados/figuras/Cd_comun.png)

![Presión, viscosidad y fuerzas transversales](../resultados/figuras/fuerzas.png)

## Estabilidad y estela existentes

Las medias de primera/segunda mitad de la ventana común cambian −0,129 % en O, −0,110 % en A y−0,184 % en C. Esto indica poca deriva en esa ventana, pero no certifica estacionariedad estadística ni independencia temporal/espacial. Se conservan ventanas consecutivas0,01s y las curvas completas: resultados/ventanas_comparadas.csv y coeficientes_areas.csv. El gran transitorio inicial no se mezcla con el promedio tardío.

| Diseño | Último campo [s] | Volumen con Ux<0 en ROI [m³] | Fracción ROI | Máximo x central con recirculación [m] |
|---|---:|---:|---:|---:|
| O | 0.15 | 0.003507986 | 1.792 % | 0.248637 |
| A | 0.14025974026 | 0.004310167 | 2.201 % | 0.278502 |
| C | 0.137680921053 | 0.008434439 | 4.307 % | 0.368002 |

ROI común de diagnóstico:0<x<1,3m, |y|,|z|<0,2m. Los últimos campos tienen tiempos diferentes: la tabla describe los datos guardados y no es una comparación instantánea sincronizada ni una medida de longitud total de estela. La ventana estadística de fuerzas sí es común. C conserva mayor recirculación en estos indicadores; B no se evaluó.

Los registros conservados de la extensión/comparación muestran Co máximo0,49952(O),0,50031(A),0,50082(C); errores globales instantáneos de continuidad de orden1e-14 y residuos finales de presión≤1e-7. Son registros de sus tramos supervisados conservados, no una nueva ejecución ni una afirmación de convergencia. Todos los campos guardados analizados previamente son finitos, con k/omega positivos.

Al último campo, y+ mediano ponderado32,33(O),32,53(A),22,09(C), con máximos238,79;196,25;285,94. Son distribuciones de la ley de pared Spalding, con zonas fuera de una banda logarítmica ideal; no hay independencia de pared demostrada. Para B no se extrapola y+ a partir de O.

## Continuación recomendada

Corregir y revisar localmente la terminación de capas del nuevoB antes de desbloquear su piloto; mantener controles físicos y umbrales. Una vez aceptada la malla, medir el coste real del piloto0,002s y aplicar la secuencia ya preparada, con parada segura por presupuesto o inestabilidad. Hasta disponer de B en una ventana tardía comparable no clasificar los cuatro diseños. Los promedios O/A/C siguen siendo preliminares y requieren estudios de independencia y muestreo más largo antes de una conclusión definitiva.

## Conservación y reproducibilidad

O conserva campos hasta0,15s; A hasta0,14025974026s y C hasta0,137680921053s. Se conservan sus campos seriales útiles, último checkpoint MPI con históricos backward, diccionarios, mallas, fuerzas y registros. SHA-256 confirmó1733archivos protegidos sin cambios. Los scripts se adaptaron a las rutas canónicas y se verificaron sintaxis, enlaces, plan sin ejecución y lectura OpenFOAM de diccionarios B. En el clúster sólo se consolidaron archivos locales:14configuraciones Foundation14 y56lanzadores en seco; compatibilidad v2412 y dependencias remotas pendientes.

El manifiesto por archivo se escribió antes de cada eliminación. No se conservaron mallas/resultados del B anterior ni copias de respaldo. Alcance de la limpieza:árbol de trabajo CFD/Proyecto; no se reescribió el historial Git del repositorio UC ni se subieron archivos. Ver limpieza_resumen.md y verificacion_final.json.
