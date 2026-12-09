"""Informe de resultados reales. Requiere interpretación técnica explícita."""
from pathlib import Path
import json,csv
ROOT=Path(__file__).resolve().parents[1]

def number(value,digits=6):
    if value is None:return 'N/D'
    return f'{value:.{digits}g}'

def table(header,rows):
    esc=lambda value:str(value).replace('|','\\|')
    return '\n'.join(['| '+' | '.join(map(esc,header))+' |','| '+' | '.join(['---']*len(header))+' |']+['| '+' | '.join(map(esc,row))+' |' for row in rows])+'\n'

def main():
    comp=json.loads((ROOT/'resultados/comparacion.json').read_text())
    interpretation=json.loads((ROOT/'resultados/interpretacion_tecnica.json').read_text())
    series={n:json.loads((ROOT/f'resultados/{n}/series.json').read_text()) for n in 'OABC'}
    fields={n:json.loads((ROOT/f'resultados/{n}/campos.json').read_text()) for n in 'OABC'}
    quality=list(csv.DictReader((ROOT.parent/'preparacion_extension_O/resultados/comparacion_mallas.csv').open()))
    quality.sort(key=lambda q:'OABC'.index(q['design']))
    pilot=json.loads((ROOT/'resultados/decision_piloto_B.json').read_text())
    text=['# Comparación aerodinámica exploratoria local O/A/B/C\n',interpretation['lead']+'\n',
      '## Ejecuciones y coste real\n',
      table(['Diseño','Tiempo físico final (s)','Solver adicional (min)','RSS agregado máximo (MiB)','Pared s / ms físico','Terminación'],[
        [n,number(v['time_end_s'],12),number(v['solver_wall_s']/60,8),number(v['peak_RSS_MiB'],8),
         number(v['solver_wall_s']/((v['time_end_s']-{'O':.1,'A':.002,'B':0.,'C':.002}[n])*1000)),
         'Objetivo 0,15 s' if abs(v['time_end_s']-.15)<1e-8 else 'Parada por presupuesto' if any(r['reason']=='limite_tiempo' for r in v['runs']) else 'Ver registros'] for n,v in series.items()]),
      'Se ejecutaron cuatro procesos MPI por caso, secuencialmente: A, C, piloto B, continuaciones condicionadas B y O. Los costes de A/C parten de 0,002 s; el de B incluye su piloto desde cero; el de O corresponde sólo a 0,10–0,15 s. Los tiempos de preparación y posproceso están separados en auditoría. El RSS es el máximo agregado observado por el supervisor, no un máximo continuo del kernel. La reserva de parada explica que el solver termine antes del límite máximo autorizado.\n',
      'La tasa de coste por milisegundo físico resume fases distintas del flujo y no es una garantía de coste futuro. B resulta más caro por paso y requiere más pasos físicos; disponer de memoria libre no elimina ese coste de CPU.\n',
      f"Coste total de solver de esta campaña: **{sum(v['solver_wall_s'] for v in series.values())/60:.3f} min**; equivalente nominal con cuatro tareas: **{4*sum(v['solver_wall_s'] for v in series.values())/3600:.3f} horas de núcleo**. No es una medición de CPU efectiva. No se extrapolan Cd ni estados físicos no alcanzados.\n",
      '## Comparabilidad física y numérica\n',
      'U∞=41,67 m/s en +x; aire a 25 °C, ρ=1,184 kg/m³ y ν=1,5625×10⁻⁵ m²/s. Área de referencia común 0,03140331153 m², longitud de referencia 0,20 m. Solver transiente incompressibleFluid mediante foamRun, PIMPLE, k-omega SST en URANS; tratamiento nutUSpaldingWallFunction, kqRWallFunction y omegaWallFunction. Entorno local OpenFOAM Foundation 14, igual al original local.\n',
      'Los once archivos de física, campos iniciales/condiciones de borde, modelo, esquemas, solución, fuerzas y partición coinciden byte a byte con O. Dominio común: x∈[−1,10;2,00] m, y/z∈[−0,60;0,60] m. Véanse [comparabilidad](auditoria/comparabilidad.json) y [dominio común](auditoria/dominio_comun.json). Se mantuvo el ajuste adaptativo con maxCo=0,5; B tiene un Δt efectivamente menor debido a su discretización. Se cambiaron sólo controles de inicio/final, semilla Δt tomada del estado de reinicio y frecuencia de escritura; los esquemas y tolerancias se conservaron.\n',
      'Cada continuación usa campos históricos U_0/k_0/omega_0/phi_0 y uniform/time para conservar el esquema temporal. B utiliza exclusivamente las 162.744 celdas del ensayo 02; decomposePar sólo particionó esa malla existente. No se regeneró ninguna malla ni se modificó un STL.\n',
      '## Cd(t) completo y ventanas de comparación\n',
      '![Cd de los cuatro diseños](figuras/Cd_comparativo.png)\n',
      'Se conservan los impulsos iniciales y todas las reanudaciones. El panel superior usa symlog; los detalles usan ejes lineales comunes. Las curvas terminan donde hay resultados reales. Las medias/desviaciones se integran con ponderación temporal e interpolación dentro de los datos disponibles; no se ponderan por número de pasos. σ incluye deriva y **no es incertidumbre del promedio ni intervalo de confianza**.\n',
      '**Ventana prioritaria 0,10–0,15 s: valores descriptivos sólo cuando está completa.**\n',
      table(['Diseño','Cd medio','σ temporal','Cambio respecto de O (%)'],[[n,number(v['mean']) if v else 'N/D',number(v['std']) if v else 'N/D',number(v.get('delta_percent_vs_O_same_window')) if v else 'N/D'] for n,v in comp['priority_descriptive'].items()]),
      'N/D significa ventana no alcanzada; no significa arrastre nulo ni se reemplaza con otro intervalo. No existe una ventana tardía completa común a los cuatro diseños en esta campaña.\n',
      f"**Ventana realmente común a los cuatro: {comp['available_common_window_s'][0]:.12g}–{comp['available_common_window_s'][1]:.12g} s.** Es descriptiva y contiene transitorios; no constituye una clasificación aerodinámica definitiva. Δ%=100(Cd/CdO−1), siempre con la misma ventana.\n",
      table(['Diseño','Cd medio','σ temporal','Δ respecto O (%)','Presión media Fx (N)','Viscosa media Fx (N)'],[[n,number(v['mean']),number(v['std']),number(v.get('delta_percent_vs_O_same_window')),number(v['Fx_pressure_mean']),number(v['Fx_viscous_mean'])] for n,v in comp['available_common_descriptive'].items()]),
      'La comparación tardía adicional de O/A/C utiliza exactamente el mismo intervalo entre esos tres; B queda fuera por falta de horizonte, no se compara con su media temprana.\n',
      f"Intervalo O/A/C: {comp['late_OAC_window_s']} s.\n",
      table(['Diseño','Cd medio','σ temporal','Δ respecto O (%)','Presión media Fx (N)','Viscosa media Fx (N)'],[[n,number(v['mean']),number(v['std']),number(v.get('delta_percent_vs_O_same_window')),number(v['Fx_pressure_mean']),number(v['Fx_viscous_mean'])] for n,v in comp['late_OAC_descriptive'].items()]),
      '## Deriva, fluctuaciones y estacionariedad\n',
      '![Ventanas consecutivas](figuras/ventanas_consecutivas.png)\n',
      'Los CSV por diseño incluyen todas las ventanas consecutivas de 0,01 s completadas. La tabla siguiente muestra además la última ventana propia de 0,01 s: sus fechas difieren entre casos y **no deben usarse para calcular una mejora frente a O**.\n',
      table(['Diseño','Última ventana propia (s)','Cd medio','σ temporal','Deriva entre mitades (%)','σ tras retirar tendencia'],[[n,f"{v['windows'][-1]['start_s']:.9g}–{v['windows'][-1]['end_s']:.9g}",number(v['windows'][-1]['mean']),number(v['windows'][-1]['std']),number(v['windows'][-1]['half_drift_percent']),number(v['windows'][-1]['detrended_std'])] for n,v in series.items()]),
      interpretation['stationarity']+'\n',
      'Una media asentada no demuestra constancia de varianza, independencia de muestras ni varios ciclos resueltos. No se realizó independencia de Δt, malla o dominio. No se declara convergencia estadística, promedio definitivo ni incertidumbre numérica cuantificada. Las fluctuaciones de fuerzas transversales y la evolución de la estela complementan la observación de Cd.\n',
      '## Fuerzas y estelas\n',
      '![Presión y viscosidad](figuras/fuerzas_presion_viscosas.png)\n',
      '![Fuerzas transversales](figuras/fuerzas_transversales.png)\n',
      'Los CSV de fuerzas conservan presión, viscosidad, porosidad si aparece, momentos y componentes x/y/z; los coeficientes incluyen Cl y Cm. Fuerzas en N, momentos en N·m y p de campo convertido desde presión cinemática con ρ para presentar Pa.\n',
      '![Indicadores de estela](figuras/estelas_indicadores.png)\n',
      f"Los cortes siguientes comparan **el mismo tiempo guardado, {comp['common_wake_cut_time_s']:g} s**, con escalas comunes. Al ser un tiempo temprano, muestran el desarrollo inicial y no prueban una estela estadísticamente estacionaria.\n",
      '![Velocidad al mismo tiempo](figuras/estela_corte_comun.png)\n',
      '![Presión al mismo tiempo](figuras/presion_corte_comun.png)\n',
      'Volumen inverso: suma de volúmenes nativos con Ux<0 y centros en 0<x<1,3 m, |y|,|z|<0,2 m. La extensión central usa |y|,|z|<0,02 m; está cuantizada por la malla y no es una longitud exacta de recirculación. La selección por centros y la resolución diferente limitan comparaciones pequeñas.\n',
      table(['Diseño','Último campo guardado (s)','Volumen Ux<0 (cm³)','Extremo central (m)','y+ medio por área','y+ máximo'],[[n,number(f['rows'][-1]['time_s'],12),number(1e6*f['rows'][-1]['reversed_volume_m3']),number(f['rows'][-1]['central_reverse_xmax_m']),number(f['yPlus'][-1]['mean_area']),number(f['yPlus'][-1]['max'])] for n,f in fields.items()]),
      'La tabla de últimos estados tiene tiempos diferentes y se entrega como diagnóstico individual. La comparación temporal está en las curvas y en los cortes al mismo tiempo.\n',
      interpretation['wake_and_forces']+'\n',
      '## Estabilidad y piloto B\n',
      '![Supervisión numérica](figuras/estabilidad_comparativa.png)\n',
      table(['Diseño','Co máximo durante solver','Máximo último residuo p','Máximo |continuidad global final|','Coherencia fuerzas–Cd (error relativo máx.)'],[[n,number(v['Co_max'],10),number(v['final_residual_max']['p']),number(v['continuity_global_abs_max']),number(v['force_Cd_discrepancy_max'])] for n,v in series.items()]),
      'Se grafican los residuos finales del último solve de cada paso; los cierres intermedios y residuos iniciales quedan en los registros completos. Las pequeñas superaciones del objetivo adaptativo Co=0,5 no equivalen al umbral de parada. Una buena resolución algebraica no certifica precisión aerodinámica. Los estados inspeccionados tienen campos finitos; la inspección espacial no observa cada celda en todos los pasos internos.\n',
      'Se conservaron guardas por Co>1 o >0,7 persistente, colapso de Δt, residuos finales altos persistentes, continuidad, no finitos, bounding persistente, anomalías de Cd, coherencia fuerzas–coeficientes, memoria y tiempo. El arranque uniforme B usa una envolvente de fuerzas únicamente antes de 0,0001 s, contrastada contra el impulso inicial de O; después conserva los límites originales. No se relajaron guardas numéricas. [Pruebas de supervisión](auditoria/pruebas_supervision.json).\n',
      f"B completó el piloto de 0,002 s en {pilot['pilot']['wall_s']:.3f} s, con {pilot['pilot']['peak_RSS_MiB']:.3f} MiB de RSS agregado. Los campos fueron finitos, k/omega positivos y las fuerzas coherentes. En las 5.934 celdas marcadas por concavidad, incluido el subconjunto de 5.707 no convexas confirmadas, Co máximo guardado fue {pilot['concave_region_diagnostic'][0]['Co_max']:.6g}. No se identificó una anomalía localizada que impidiera la continuación exploratoria. **El piloto no valida precisión ni elimina defectos geométricos.** [Decisión del piloto](resultados/decision_piloto_B.json).\n",
      'En 0,002 y 0,01 s la celda limitante de Courant de B fue la 87375, nivel 5, cerca del borde (−0,01869;0,03711;0,09413) m; no estaba marcada por concavidad. En 0,01 s el Δt guardado era aproximadamente 8,01×10⁻⁶ s. El coste se debe evaluar por celdas y por Δt/iteraciones; no basta multiplicar por la razón de tamaños de malla.\n',
      '## Mallas y límites de precisión\n',
      table(['Diseño','Celdas','No ortogonalidad máx. (°)','Skewness máx.','Avisos de concavidad (celdas)','Área con capas (%)','Área con tres capas (%)'],[[q['design'],q['cells'],number(float(q['nonorth_max_deg'])),number(float(q['skew_max'])),q['concave_cells'],number(100*float(q['coverage_area'])),number(100*float(q['three_layers_area']))] for q in quality]),
      'Las cuatro pasan los controles estándar/configurados existentes y conservan fallos ampliados por concavidad. No se repitió el mallado ni checkMesh. Los controles previos de volúmenes, pirámides y descomposición de caras no identificaron un defecto fatal que se hubiera corregido durante esta campaña: la geometría es la misma. B mantiene 5.707 no convexidades confirmadas y casos locales de calidad degradada en capas, aunque su cobertura sea 100 %. O conserva skewness 3,092; la vigilancia espacial guardada no mostró una explosión localizada en su vecindad. A/C/O rondan 67.000 celdas, mientras B tiene unas 2,4 veces más: **no hay independencia de malla ni resolución equivalente demostrada**.\n',
      'El mismo tratamiento de pared no garantiza el mismo error: y+ y la cobertura de capas varían entre diseños, con zonas de transición y pérdida local de capas en O/A/C. Los campos y+ sólo describen el estado calculado, no certifican que la pared esté resuelta. Estos factores impiden atribuir diferencias pequeñas exclusivamente a la geometría.\n',
      '## Selección y siguiente paso\n',
      interpretation['selection']+'\n',interpretation['recommendation']+'\n',
      '## Conservación y archivos\n',
      'Todos los casos están en copias independientes de `casos/`. Se preservan los tiempos de reinicio, estados nuevos, campos históricos, registros completos, fuerzas, auditoría y figuras PNG/PDF. [Tabla CSV](resultados/comparacion.csv), [ventana común disponible](resultados/ventana_comun_disponible.csv), [ventana tardía O/A/C](resultados/ventana_tardia_OAC.csv) y [comparación JSON](resultados/comparacion.json). Los CSV por diseño incluyen Cd(t), fuerzas completas, ventanas, estabilidad, y+, estela y diagnóstico espacial.\n',
      'La [verificación final](auditoria/verificacion_final.json) compara hashes de las etapas originales y de entradas protegidas, comprueba límites y estados de reinicio y verifica que no queden procesos OpenFOAM activos. El manifiesto `auditoria/manifest.sha256` cubre esta entrega. **No se utilizó el clúster, no se modificaron STL, no se regeneraron mallas y la secuencia termina después de O. No se iniciará otro solver en esta campaña.**\n']
    (ROOT/'INFORME_COMPARACION.md').write_text('\n'.join(text))
    print('Informe escrito con valores realmente disponibles.')

if __name__=='__main__':main()
