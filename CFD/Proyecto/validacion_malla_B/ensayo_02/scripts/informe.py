#!/usr/bin/env python3
"""Genera el informe a partir de los resultados existentes, sin OpenFOAM."""
from pathlib import Path
import json,csv
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parents[1]
def load(p):return json.loads(p.read_text())
def table(headers,rows):return '| '+' | '.join(headers)+' |\n| '+' | '.join(['---']*len(headers))+' |\n'+''.join('| '+' | '.join(map(str,row))+' |\n' for row in rows)
def main():
 c=load(ROOT/'resultados/comparacion_ensayos.json');o=c['old_quality'];n=c['new_quality'];do=c['old_diagnostic'];dn=c['new_diagnostic'];co=c['old_crosses'];cn=c['new_crosses'];wall=load(ROOT/'resultados/malla_y_capas.json');thin=load(ROOT/'resultados/reduccion_espesor.json');r1=load(ROOT.parent/'ensayo_01/auditoria/ejecucion.json');r2=load(ROOT/'auditoria/ejecucion.json');old=load(ROOT.parent/'ensayo_01/resultados/comparacion.json');metrics={v['metric']:v for v in c['metrics']}
 report='''# Segundo ensayo B: refinamiento tubular del borde

Fecha: 8 de diciembre de 2026. OpenFOAM Foundation 14. Comparación del ensayo 01 con el ensayo 02, ambos exclusivamente de mallado.

**Resultado: reducción clara de celdas y de concavidad, conservando tres capas en el 100 % del área. La validación geométrica global sigue pendiente.** El nuevo auxiliar elimina el refinamiento fino del disco aguas abajo. Mejoran no ortogonalidad máxima y skewness, pero persisten avisos ampliados y empeoran algunos indicadores locales. Se detuvo la ejecución tras este único ensayo; no se ejecutó CFD ni se hicieron nuevas correcciones.

## 1. Cambio autorizado y conservación de entradas

Se copió la preparación del ensayo 01 a `ensayo_02/caso_B`, sin copiar su malla ni sus resultados de ejecución. El STL se conservó byte a byte, así como los campos físicos iniciales, el dominio, los esquemas, las tolerancias y `meshQualityDict`.

El único cambio de la receta de mallado es el auxiliar `anilloPosterior`:

| Entrada | Ensayo 01 | Ensayo 02 |
| --- | --- | --- |
| Geometría auxiliar | Cilindro finito con discos extremos | Superficie tubular `extrudedCircle` sobre círculo cerrado auxiliar |
| Centro de la línea circular | No corresponde | x=−5 mm, radio al eje=95 mm |
| Línea auxiliar | No corresponde | `borde_auxiliar.eMesh`, 256 segmentos cerrados |
| Radio de superficie tubular | No corresponde | 6 mm |
| Distancia de refinamiento nivel 5 | 4 mm al cilindro | 6 mm a la superficie tubular: alcance nominal de unos 12 mm desde la línea |
| Distancia de refinamiento nivel 4 | 10 mm al cilindro | 14 mm a la superficie tubular |

El auxiliar es una ayuda de selección de refinamiento; **no es un STL nuevo del espejo ni un cuerpo añadido al dominio**. El resultado efectivo se comprobó con `cellLevel`, sin asumir que la descripción analítica equivale exactamente a la selección discreta.

Se conservaron exactamente `snapControls` y **todo `addLayersControls`**: tres capas, primer espesor 0,45 mm, expansión 1,2, `mergeFaces false`, buffer de dos celdas, suavizados e iteraciones. `nSmoothDisplacement` no se añadió ni modificó; sigue con el valor efectivo anterior. La superficie de la tapa conserva `level (4 4)` y los refinamientos volumétricos locales se aplican con las mismas reglas de combinación. También permanecen idénticos la caja posterior, refinamiento de estela y `nCellsBetweenLevels=4`.

La diferencia de diccionario completa está en `auditoria/cambio_unico.diff`; `auditoria/preparacion.json` registra las comprobaciones de igualdad. Los archivos y resultados anteriores permanecen intactos.

## 2. Tamaño y cobertura de capas

'''
 report+=table(['Indicador','Ensayo 01','Ensayo 02'],[('Celdas',o['cells'],n['cells']),('Puntos',o['points'],n['points']),('Caras del espejo',sum(o['wall_faces'].values()),sum(n['wall_faces'].values())),('Celdas nivel 5',do['level_counts_all']['5'],dn['level_counts_all']['5'])])
 report+=f"\nEl total de celdas se reduce **{abs(metrics['cells']['change_percent']):.2f} %** y el nivel 5 **{abs(metrics['level5_cells']['change_percent']):.2f} %**.\n\n"
 labels={'total':'Toda la superficie','superficie_frontal_curva':'Superficie curva completa','frente_x_menor_menos20mm':'Frente x<−20 mm','banda_posterior':'Banda curva posterior x≥−20 mm','cara_posterior':'Tapa posterior'}
 report+=table(['Región','01: ≥1 capa','02: ≥1 capa','01: tres capas','02: tres capas'],[(name,f"{100*c['old_layer_regions'][k]['coverage']:.2f}%",f"{100*c['new_layer_regions'][k]['coverage']:.2f}%",f"{100*c['old_layer_regions'][k]['three_layers']:.2f}%",f"{100*c['new_layer_regions'][k]['three_layers']:.2f}%") for k,name in labels.items()])
 report+='''
La cobertura se integra por área desde `nSurfaceLayers`, no solo desde el resumen de snappy. En el ensayo 02, el 100 % del área tiene tres capas: 0 % tiene cero, una o dos. La tapa se identifica por su patch explícito; la banda pertenece al patch curvo y excluye la tapa. La superficie curva completa incluye frente y banda, de modo que esas filas no son regiones independientes que deban sumarse.

'''
 report+=f"El set `addedCells` contiene **{3*sum(n['wall_faces'].values())}** celdas, consistente con {sum(n['wall_faces'].values())} caras de pared × tres capas.\n\n"
 report+='''### Espesor y distancia real: matiz importante

Los parámetros solicitados son idénticos, pero el algoritmo puede ajustar localmente la solución de extrusión. No se considera suficiente comprobar solo el número de capas.

'''
 od=old['new_distance_regions'];nd=wall['distance_regions']
 report+=table(['Medición','Ensayo 01','Ensayo 02'],[
 ('Mediana centro-pared total [mm]',f"{1000*od['total']['center_distance_m']['p50_area']:.6f}",f"{1000*nd['total']['center_distance_m']['p50_area']:.6f}"),
 ('Mínimo centro-pared total [mm]',f"{1000*od['total']['center_distance_m']['min']:.6f}",f"{1000*nd['total']['center_distance_m']['min']:.6f}"),
 ('Mediana centro-pared tapa [mm]',f"{1000*od['cara_posterior']['center_distance_m']['p50_area']:.6f}",f"{1000*nd['cara_posterior']['center_distance_m']['p50_area']:.6f}"),
 ('Área con espesor global de capas reducido','0 %',f"{100*thin['area_fraction_with_reduced_thickness']:.3f}%"),
 ('Fracción de espesor mínima','1,000',f"{thin['thickness_fraction_min']:.6f}")])
 report+=f'''
El ajuste de espesor afecta {thin['faces_with_fraction_less_1']} caras, aproximadamente **{100*thin['area_fraction_with_reduced_thickness']:.2f} % del área**, sin perder ninguna de las tres capas. El espesor total mínimo es {1000*thin['thickness_stats']['min']:.4f} mm frente al nominal 1,638 mm. No se ocultó este cambio: la cobertura permanece íntegra, pero la distribución local no es idéntica. No hay y+ nuevo porque no se ejecutó flujo.

## 3. Concavidad: conteos y prueba independiente

Se aplicaron los mismos análisis del diagnóstico anterior: test ampliado oficial y prueba de vértices/aristas originales frente a la envolvente convexa. Esta última confirma no convexidad de la conectividad cuando un vértice o punto medio de una arista de contorno queda dentro del hull más de máx(10⁻¹⁰ m,10⁻⁶L). Las celdas no confirmadas no se declaran convexas de manera exacta.

'''
 top='cells_with_boundary_edge_or_vertex_inside_hull';po=do['geometry']['topological_convexity'][top];pn=dn['geometry']['topological_convexity'][top]
 report+=table(['Indicador','Ensayo 01','Ensayo 02','Cambio'],[
 ('Marcadas por checkMesh',do['flagged_cells'],dn['flagged_cells'],f"{metrics['concave_cells']['change_percent']:.2f}%"),
 ('Marcadas / todas las celdas',f"{100*do['flagged_cells']/do['native_cells']:.3f}%",f"{100*dn['flagged_cells']/dn['native_cells']:.3f}%",'Disminuye también la proporción'),
 ('No convexidad confirmada por aristas/vértices',po,pn,f"{metrics['confirmed_nonconvex_count']['change_percent']:.2f}%"),
 ('Confirmadas / todas las celdas',f"{100*po/do['native_cells']:.3f}%",f"{100*pn/dn['native_cells']:.3f}%",'Misma tolerancia geométrica'),
 ('Marcadas sin confirmar por esa prueba',do['flagged_cells']-po,dn['flagged_cells']-pn,'No certificadas como convexas')])
 report+='''
La reducción no se explica solo por tener menos celdas: también disminuye el porcentaje marcado y el porcentaje de no convexidad confirmada. Aun así, las celdas restantes requieren revisión; se conservan sus IDs nativos y medidas por celda.

### Distribución entre niveles

'''
 report+=table(['Interfaz','Marcadas lado grueso: 01','Marcadas lado grueso: 02','Reducción'],[(k,co['level_pairs'][k]['flagged_coarse_count'],cn['level_pairs'][k]['flagged_coarse_count'],f"{100*(1-cn['level_pairs'][k]['flagged_coarse_count']/co['level_pairs'][k]['flagged_coarse_count']):.2f}%") for k in co['level_pairs']])
 report+='''
La interfaz 4–5 pasa de **5169 a 1760** avisos: disminución del **65,95 %**, coherente con el objetivo de limitar esa región fina. Las otras interfaces también disminuyen. La diferencia máxima de nivel entre vecinos sigue siendo uno: no aparecen saltos de dos o más niveles en una cara. No hay celdas nivel 5 marcadas por concavidad.

En el ensayo 02 hay 5886 marcadas en interfaces, todas en el lado grueso; las otras 48 están en capas sin contacto directo con una interfaz de `cellLevel`. Por ello la tabla suma 5886 y no las 5934 totales.

![Concavidad entre niveles](figuras/concavidad_interfaces.png)

![Localización comparada](figuras/localizacion_comparada.png)

### Deterioros locales que impiden dar el problema por cerrado

'''
 report+=table(['Indicador local','Ensayo 01','Ensayo 02'],[
 ('Celdas marcadas dentro de addedCells',do['layer_count']['count'],dn['layer_count']['count']),
 ('Celdas marcadas adyacentes al patch curvo',do['curved_wall_adjacent']['count'],dn['curved_wall_adjacent']['count']),
 ('Celdas marcadas adyacentes a tapa',do['rear_wall_adjacent']['count'],dn['rear_wall_adjacent']['count']),
 ('Caras con ángulos cóncavos',o['concave_faces'],n['concave_faces']),
 ('Déficit de volumen frente al hull: mediana [%]',f"{100*do['geometry']['deficit_percentiles']['0.5']:.4f}",f"{100*dn['geometry']['deficit_percentiles']['0.5']:.4f}"),
 ('Déficit frente al hull: p99 [%]',f"{100*do['geometry']['deficit_percentiles']['0.99']:.3f}",f"{100*dn['geometry']['deficit_percentiles']['0.99']:.3f}"),
 ('Déficit frente al hull: máximo [%]',f"{100*do['geometry']['deficit_percentiles']['1']:.3f}",f"{100*dn['geometry']['deficit_percentiles']['1']:.3f}")])
 report+='''
Las **48 celdas nuevas marcadas en capas** están cerca de x=−25,4 a −25,1 mm y radio 98,7–99,8 mm. Todas confirman no convexidad por la prueba de aristas/vértices; hay 16 celdas de pared en esa concentración. La tapa no presenta celdas marcadas adyacentes. El número de capas permanece completo, pero ese foco de calidad de extrusión empeora respecto del ensayo 01 y no debe ocultarse.

El déficit de volumen usa una representación de caras no planas trianguladas en abanico; es un indicador complementario, no una certificación CAD. Sus percentiles describen poblaciones de celdas distintas entre ensayos y no demuestran que cada celda haya empeorado. Sí muestran que la severidad de algunos casos restantes no disminuye junto con el conteo global.

## 4. Calidad general y comprobaciones ampliadas

'''
 report+=table(['Indicador','Ensayo 01','Ensayo 02'],[(label,f'{o[key]:.6g}',f'{n[key]:.6g}') for key,label in [
 ('non_orth_max_deg','No ortogonalidad máxima [°]'),('non_orth_mean_deg','No ortogonalidad media [°]'),('skewness_max','Skewness máximo'),('aspect_ratio_max','Aspect ratio máximo'),('min_cell_determinant','Determinante mínimo'),('min_face_weight','Peso de interpolación mínimo'),('min_face_flatness','Planitud mínima de cara'),('min_volume_ratio','Relación de volúmenes mínima'),('min_volume_m3','Volumen mínimo [m³]')]])
 report+='''
La no ortogonalidad máxima mejora **63,328° → 57,003°** y el skewness **0,75284 → 0,69933**. El determinante, peso de interpolación y planitud mínimos empeoran, aunque permanecen dentro de los mismos umbrales configurados; la relación mínima de volúmenes mejora. No se relajó ningún criterio para conseguir estos resultados.

| Comprobación | Ensayo 01 | Ensayo 02 |
| --- | --- | --- |
| checkMesh estándar | Pasa | Pasa |
| checkMesh -meshQuality | Pasa | Pasa |
| Topología, direccionamiento y conectividad | Pasan | Pasan |
| Volúmenes, pirámides y tetraedros de caras | Pasan | Pasan |
| checkMesh -allGeometry -allTopology | Falla 1 control | Falla 1 control |
| Control ampliado fallido | Concavidad de celdas | Concavidad de celdas |

Se conservaron todos los logs y los sets/superficies de diagnóstico. El retorno 0 de checkMesh no se usa como aceptación automática. No hay un fallo duro de volumen o topología observado, pero la comprobación ampliada sigue sin pasar íntegramente.

La fidelidad de la tapa permanece prácticamente igual: área del patch ≈0,02541754 m² y desviación máxima de puntos respecto de x=0 ≈0,169 mm en ambos. Es un error discreto de snap, no un cambio del STL físico.

## 5. Refinamiento tubular efectivo y coste

![Distribución efectiva de nivel 5](figuras/nivel5_comparacion.png)

El campo `cellLevel` confirma que el nivel 5 dejó de cubrir el disco central aguas abajo. En una ROI fija del fluido, **11≤x≤19 mm y radio<70 mm**, se pasa de 17 472 celdas de nivel 5 a **cero**; el número total de celdas en esa ROI baja a 2216. El nivel 4 de superficie de tapa y la región fina del borde se mantienen. Esta ROI verifica la selección, sin confundirse con una medición de la estela o un resultado CFD.

'''
 report+=table(['Coste medido','Ensayo 01','Ensayo 02','Cambio'],[(label,f"{metrics[key]['old']:.2f}",f"{metrics[key]['new']:.2f}",f"{metrics[key]['change_percent']:+.2f}%") for key,label in [('total_sequence_seconds','Secuencia mallado/comprobación/exportación [s]'),('snappy_seconds','snappyHexMesh [s]'),('peak_RSS_MiB','RSS agregado máximo muestreado [MiB]')]])
 report+='''
Se ahorra **28,83 % de celdas**, **25,16 % del pico RSS muestreado** y **5,49 % del tiempo de la secuencia completa**. El tiempo de snappy por sí solo aumenta 1,42 %; no se atribuye una aceleración de mallado proporcional al número de celdas. El nuevo caso incluye además una lectura estática de diccionario de 0,10 s dentro de su secuencia. Los tiempos son una observación por ensayo, no un benchmark estadístico.

Se respetaron los límites de **300 s y 4 GiB**: la secuencia completa del ensayo 02 duró 48,27 s y el pico fue 339,52 MiB. Se empleó el mismo monitor: muestreo RSS de supervisor y descendientes cada 0,1 s, corte anticipado a 295 s o 3,8 GiB, terminación antes de 300 s y límite adicional de espacio virtual por comando. No se activó ningún corte. Los análisis geométricos posteriores son estáticos y no iniciaron otra etapa de mallado.

No se midió coste CFD ni se promete que el ahorro de tiempo de solver sea 28,83 %: depende del Δt y del trabajo por paso. La longitud mínima de arista cambia de 0,45 a 0,3375 mm, por lo que tampoco debe suponerse que la restricción temporal se relajará automáticamente. No se ejecutó ningún flujo para comprobarlo.

## 6. Dictamen y parada

**El cambio tubular logró su objetivo principal:** reduce claramente tamaño y concavidad, mejora la no ortogonalidad y el skewness, y conserva tres capas sobre toda la superficie, incluida la tapa. El ensayo 02 ofrece un mejor compromiso global respecto del ensayo 01 en esas métricas.

**No se declara resuelta la calidad completa ni se aprueba automáticamente el paso a CFD.** Persisten 5934 avisos, 5707 casos de no convexidad confirmada y un foco local de capas marcado mayor que antes. Las caras cóncavas, la planitud y algunos casos extremos necesitan revisión, aunque no se hayan violado los umbrales estándar. El 100 % de cobertura no compensa esos deterioros locales.

Se detuvo la ejecución tras este único segundo ensayo. No se implementó otra alternativa, no se cambió `nSmoothDisplacement`, no se hicieron ajustes posteriores a la receta, no se regeneraron O/A/C y no se usó el clúster. No hay y+ ni fuerzas de una nueva solución CFD.

Se conservó la malla final y los registros de etapas. No existe una instantánea geométrica separada antes y después de las capas; por ello no se atribuye temporalmente todo el foco residual a snap o contracción sin más evidencia. La comparación controlada sí permite medir el efecto conjunto de cambiar únicamente la selección auxiliar.

## Archivos entregados

- `caso_B/constant/polyMesh/`: nueva malla, niveles y sets de calidad.
- `caso_B/constant/geometry/`: STL idéntico y línea auxiliar nueva `.eMesh`.
- `caso_B/logs/`: comandos, controles estándar/ampliados y recursos por etapa.
- `resultados/comparacion_ensayos.json` y `comparacion_resumen.csv`: tablas y cambios relativos.
- `resultados/celdas_localizadas.csv`: IDs nativos, localización y pruebas de convexidad.
- `resultados/malla_y_capas.json`, `distancias_nuevas.csv` y `reduccion_espesor.json`: cobertura y geometría real de primera celda.
- `resultados/cruces.json`: distribución entre niveles y peores casos.
- `figuras/`: comparaciones efectivas de nivel 5 y concavidad.
- `auditoria/`: cambio único, hashes de entradas, comandos, consumo y verificación final.
'''
 (ROOT/'INFORME_ENSAYO_02.md').write_text(report)
 state=dict(status='MEJORA_GLOBAL_CON_CAPAS_COMPLETAS_CALIDAD_LOCAL_PENDIENTE',CFD_executed=False,further_mesh_generation_stopped=True,previous_cases_unchanged=True,cells=n['cells'],layer_coverage_total=1.,three_layers_area_total=1.,flagged_nonconvex=dn['flagged_cells'],confirmed_nonconvex=pn,extended_check_pass=False,nSmoothDisplacement_changed=False,trial_count=1)
 (ROOT/'resultados/ESTADO_FINAL.json').write_text(json.dumps(state,indent=2)+'\n');print(json.dumps(state,indent=2))
if __name__=='__main__':main()
