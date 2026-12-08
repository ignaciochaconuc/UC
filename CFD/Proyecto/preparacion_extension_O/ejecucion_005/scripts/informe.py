#!/usr/bin/env python3
"""Informe del ensayo ya terminado. No ejecuta simulaciones."""
from pathlib import Path
import json,csv,shutil
ROOT=Path(__file__).resolve().parents[1];CASE=ROOT.parent/'caso_O_extension'
def load(p):return json.loads(p.read_text())
def table(h,rows):return '| '+' | '.join(h)+' |\n| '+' | '.join(['---']*len(h))+' |\n'+''.join('| '+' | '.join(map(str,r))+' |\n' for r in rows)
def main():
 run=load(CASE/'logs_extension/resultado.json');s=load(ROOT/'resultados/series_resumen.json');fields=load(ROOT/'resultados/campos_y_estela.json');extra=load(ROOT/'resultados/recomendacion_coste.json');skew=fields['skewness'];last=fields['rows'][-1];yp=fields['yPlus'][-1];rt=s['runtime'];windows=s['windows_descriptive']
 text='''# Extensión exploratoria del espejo O hasta 0,05 s

Fecha: 8 de diciembre de 2026. OpenFOAM Foundation 14, 4 MPI locales. Caso ejecutado: `../caso_O_extension/`.

**Se alcanzó t=0,05 s, con terminación normal y sin activarse las guardas. No existe todavía una ventana final suficientemente estable para declarar un Cd medio representativo.** El flujo continúa evolucionando: Cd disminuye y luego crece, y la región de flujo inverso aumenta. La prueba cumplió su objetivo operativo y permite actualizar costes; no valida precisión aerodinámica ni convergencia temporal.

No se ejecutaron A, B ni C, no se regeneró o modificó ninguna malla y no se utilizó el clúster. Se detuvo la ejecución del solver al finalizar O.

## 1. Tiempo físico, ejecución y recursos

'''
 text+=table(['Magnitud','Resultado'],[('Estado de partida','Checkpoint 0,002 s con historias temporales y cuatro particiones MPI conservadas'),('Tiempo físico alcanzado',f"{run['physical_end_s']:.5f} s"),('Avance físico nuevo','0,048 s'),('Pasos nuevos',rt['steps']),('Muestras Cd completas: piloto + extensión',s['series']['samples']),('Tiempo real del solver',f"{run['wall_s']:.2f} s = {run['wall_s']/60:.2f} min"),('RSS agregado máximo muestreado',f"{run['peak_RSS_MiB']:.2f} MiB = {run['peak_RSS_MiB']/1024:.3f} GiB"),('Límites autorizados','35 min / 4 GiB RSS'),('Retorno y motivo de parada','0 / fin programado; ninguna alarma')])
 text+='''
El máximo RSS incluye supervisor, MPI y descendientes, muestreado cada 0,25 s; la suma puede contar páginas compartidas varias veces. Se guardó además una traza de recursos cada 5 s. Las guardas de tiempo, memoria, RAM disponible, disco, Courant, residuos, continuidad, valores no finitos y fuerzas permanecieron activas. No se cambiaron tolerancias, maxCo, modelos, contornos ni esquemas durante el cálculo.

Se reanudó sin un nuevo arranque desde cero. La semilla temporal fue el Δt guardado y el control adaptativo evolucionó de forma normal. La diferencia entre Cd del último paso piloto y el primero reanudado fue −0,265 %, sin un nuevo impulso comparable al arranque original.

Los checkpoints 0,002; 0,005; 0,010; 0,015; 0,020; 0,025; 0,030; 0,035; 0,040; 0,045 y 0,050 s están conservados, con los estados nuevos tanto en MPI como reconstruidos. El estado inicial 0 también permanece. Reconstruir/exportar y calcular Co fue posproceso, sin avance físico ni nueva integración.

![Recursos](figuras/recursos.png)

## 2. Courant, residuos y continuidad

'''
 text+=table(['Indicador durante la extensión','Resultado'],[('Co máximo',f"{rt['Co_max']:.9f}"),('Co mínimo registrado',f"{rt['Co_min']:.6f}"),('Δt mínimo–máximo [s]',f"{rt['deltaT_min']:.4e} – {rt['deltaT_max']:.4e}"),('Mayor cierre final de p por paso',f"{rt['last_final_residual_max']['p']:.3e}"),('Mayor cierre final de Ux/Uy/Uz',f"{max(rt['last_final_residual_max'][f] for f in ['Ux','Uy','Uz']):.3e}"),('Mayor cierre final de k / ω',f"{rt['last_final_residual_max']['k']:.3e} / {rt['last_final_residual_max']['omega']:.3e}"),('Mayor error global absoluto de continuidad, último corrector por paso',f"{rt['continuity_global_abs_max']:.3e}"),('Errores fatales, NaN/Inf o bounding detectados','Ninguno en el registro'),('Campos internos guardados','U, p, k, ω y nut finitos en todos los checkpoints analizados')])
 text+='''
El máximo Co=0,500213 supera el objetivo adaptativo 0,5 en solo ≈0,043 %, y se mantiene muy lejos de las guardas de 0,7 persistente y 1,0. No se aumentó maxCo para acelerar el cálculo.

Los residuos de la tabla son **los últimos solves por paso**: presión cierra alrededor de su tolerancia 10⁻⁷ y U/k/ω alrededor de 10⁻⁸. Los cierres intermedios de p usan relTol=0,05 y no se confunden con pFinal. El último error global de continuidad fue −3,74×10⁻¹⁵ y el acumulado de la extensión −3,09×10⁻¹¹. El acumulado se reinicia con el proceso: no se suma de manera implícita como una única serie física desde t=0.

El desbalance externo máximo impreso fue ≈1,25×10⁻⁸ %; a esa escala está limitado por la precisión escrita. Estos indicadores acreditan buen funcionamiento numérico durante el intervalo observado, no exactitud de la fuerza ni independencia del paso temporal.

![Estabilidad numérica](figuras/estabilidad_numerica.png)

## 3. Región del skewness máximo

Se reprodujeron en Python las fórmulas geométricas de Foundation14: centros de caras con áreas proyectadas, centros de celdas por pirámides y normalización de skewness. Se obtuvo 3,091819905763, coincidente con checkMesh a ≈3×10⁻¹², sin volver a mallar ni cambiar geometría.

'''
 text+=table(['Localización/diagnóstico','Resultado'],[('Cara nativa (índice desde cero)',skew['face_id']),('Patch',skew['patch']),('Centro de cara [m]',', '.join(f'{v:.8f}' for v in skew['face_center_m'])),('Celda adyacente',skew['adjacent_cell_ids'][0]),('Entorno seguido','21 celdas: celda adyacente y dos anillos de vecinos por cara'),('Skewness máximo interno',f"{skew['internal_skewness_max']:.6f}"),('Skewness máximo de contorno',f"{skew['boundary_skewness_max']:.6f}"),('Mayor Co en entorno, entre checkpoints',f"{max(v['Co_maxskew_region_max'] for v in fields['rows']):.6f}"),('Co de celda adyacente a t=0,05 s',f"{last['Co_owner_maxskew']:.6f}"),('Co máximo en entorno a t=0,05 s',f"{last['Co_maxskew_region_max']:.6f}")])
 text+='''
El máximo está en una **cara de pared cercana al borde posterior**, sujeta al límite configurado de skewness de contorno 20; el límite interno es 4 y su máximo real es 0,887. La cifra global 3,092 no debe tratarse como si fuera un máximo interno próximo a 4.

En el entorno seguido, U y p permanecieron finitos y no apareció crecimiento explosivo. El Co local estuvo aproximadamente entre 0,20 y 0,22 en los checkpoints, mientras el máximo global fue cercano a 0,5 en otras celdas del borde. Los máximos Co fueron comprobados de forma independiente con φ, Δt de cada checkpoint y volúmenes nativos; coinciden con `foamPostProcess` a ≈10⁻¹⁴.

**No se observó una señal de inestabilidad localizada asociada a esa cara.** Esto no demuestra ausencia de sesgo en las fuerzas: no se guardaron residuos espaciales por celda y los campos se muestrearon cada 0,005 s. Las guardas globales operaron cada paso y los defectos de malla existentes continúan limitando la precisión.

![Supervisión espacial del entorno](figuras/skewness_supervision_espacial.png)

## 4. Cd(t) completo y transitorios

La serie completa conserva las 3413 muestras, desde el primer paso piloto hasta 0,05 s. No se eliminó el impulso inicial de los datos. El gráfico completo usa escala symlog arriba para mostrar valores positivos y negativos grandes, y un detalle lineal abajo para leer la evolución posterior.

![Cd completo](figuras/Cd_completo.png)

![Cd en la extensión](figuras/Cd_extension.png)

'''
 minimum=extra['minimum_Cd_since_restart'];restart=s['restart']
 text+=table(['Evento','Tiempo [s]','Cd instantáneo'],[('Mayor impulso del arranque piloto',f"{s['first_time_s']:.12g}",f"{s['Cd_max_full']:.3f}"),('Último estado piloto','0,002',f"{restart['last_pilot_Cd']:.6f}"),('Primer paso reanudado',f"{restart['first_restart_time']:.12g}",f"{restart['first_restart_Cd']:.6f}"),('Mínimo después de reanudar',f"{minimum['time_s']:.8f}",f"{minimum['Cd']:.6f}"),('Último valor','0,050',f"{s['Cd_last_instantaneous']:.6f}")])
 text+='''
El arranque original tiene un impulso de Cd≈2,54×10⁴ y una oscilación negativa posterior, asociados al ajuste inicial impulsivo de velocidad/presión; no representan arrastre estacionario. La reanudación desde 0,002 s no reproduce ese impulso.

La extensión presenta dos fases claras: descenso hasta un mínimo alrededor de 0,02755 s y crecimiento posterior. La zona relativamente plana alrededor del mínimo es un punto de cambio de tendencia, no evidencia suficiente de un régimen asentado. Seleccionarla aisladamente sesgaría el promedio.

## 5. Componentes de presión y viscosidad

Las fuerzas se registraron por paso y su normalización concuerda con Cd con discrepancia relativa máxima ≈5,7×10⁻¹³. Se usa ρ=1,184 kg/m³, U∞=41,67 m/s y Aref=0,03140331153 m², sin cambios.

Los siguientes son **valores instantáneos a t=0,05 s**, no medias:

'''
 text+=table(['Componente','Fx [N]','Contribución a Cd'],[('Presión',f"{s['last_pressure_force_N']:.6f}",f"{s['last_pressure_Cd']:.6f}"),('Viscosa',f"{s['last_viscous_force_N']:.6f}",f"{s['last_viscous_Cd']:.6f}"),('Total',f"{s['last_total_force_N']:.6f}",f"{s['Cd_last_instantaneous']:.6f}")])
 text+='''
![Presión y viscosidad](figuras/fuerzas_componentes.png)

El archivo `resultados/series/drag_components.csv` conserva toda la historia dimensional y adimensional, incluido el piloto. El gráfico anterior se centra en la extensión para que el impulso inicial no comprima la escala.

## 6. Formación de la estela y pared

Los campos muestran formación y alargamiento de una región de baja velocidad y flujo inverso detrás de la cara plana. Se extrajeron perfiles Ux/U∞ en x=0,1; 0,2; 0,5 y 1 m, y cortes de velocidad/presión con las mismas escalas entre tiempos. El déficit progresa aguas abajo; no se observa en este intervalo una historia suficientemente larga de ciclos periódicos establecidos para estimar una frecuencia de desprendimiento robusta.

El volumen inverso se calcula con celdas **nativas**, centros y volúmenes de la malla fija, en 0<x<1,3 m, abs(y),abs(z)<0,2 m. Se usa Ux<0, con criterio de centro de celda para incluirlas en la ROI. La extensión central se mide con abs(y),abs(z)<0,02 m y es un indicador discreto, no la longitud exacta de recirculación.

'''
 selected=[v for v in fields['rows'] if v['time_s'] in [.002,.01,.02,.035,.04,.05]]
 text+=table(['Tiempo [s]','Volumen Ux<0 [cm³]','Extensión central por centros [m]'],[(f"{v['time_s']:.3f}",f"{1e6*v['reversed_volume_m3']:.1f}",f"{v['central_reverse_xmax_m']:.4f}") for v in selected])
 before=next(v for v in fields['rows'] if v['time_s']==.04);increase=100*(last['reversed_volume_m3']/before['reversed_volume_m3']-1)
 text+=f'''
Entre 0,04 y 0,05 s, el volumen de flujo inverso crece **{increase:.2f} %** y su extensión central pasa aproximadamente de {before['central_reverse_xmax_m']:.3f} a {last['central_reverse_xmax_m']:.3f} m. Ese crecimiento acompaña la deriva de Cd y desaconseja interpretar el intervalo final como estacionario.

![Evolución de velocidad](figuras/estela_U.png)

La presión está disponible en [cortes comparables](figuras/estela_p.png), los [perfiles de estela](figuras/perfiles_estela.png) y los CSV por tiempo. Las presiones se muestran relativas a la salida, convirtiendo el campo cinemático mediante ρ.

A t=0,05 s, y+ medio por área={yp['mean_area']:.2f}, p95={yp['p95_area']:.2f}, máximo={yp['max']:.2f}; no queda área con y+>300 en ese checkpoint. El mínimo es {yp['min']:.2f}, y no se considera la media como una validación de Spalding. La cobertura de capas sigue siendo la de la malla fija inicial; no mejoró por prolongar el solver.

## 7. ¿Hay ventana suficiente para un promedio preliminar?

**No se identifica una ventana final suficientemente estable para reportar un Cd medio representativo.** Las estadísticas siguientes se calcularon por integración temporal, ponderando correctamente el paso adaptativo; se presentan exclusivamente para diagnosticar deriva. La desviación incluye la tendencia y no debe interpretarse como fluctuación de un régimen estadístico estacionario.

'''
 text+=table(['Ventana [s]','Duración [D/U]','Media descriptiva','Desv. temporal','Media 1.ª mitad','Media 2.ª mitad','Deriva entre mitades'],[(f"{v['start_s']:.3f}–{v['end_s']:.3f}",f"{v['duration_D_over_U']:.2f}",f"{v['Cd_time_mean_DESCRIPTIVE']:.6f}",f"{v['Cd_time_std']:.6f}",f"{v['Cd_first_half']:.6f}",f"{v['Cd_second_half']:.6f}",f"{v['half_drift_percent']:+.2f}%") for v in windows if (v['start_s'],v['end_s']) in [(.02,.03),(.03,.04),(.04,.05),(.03,.05)]])
 text+='''
En 0,04–0,05 s las mitades difieren **7,26 %** y la tendencia lineal equivale a un cambio ≈14,5 % en la duración de la ventana. En 0,03–0,05 s la diferencia entre mitades es **13,50 %**. No basta con disponer de miles de pasos: están correlacionados y el horizonte completo es solo 10,42 tiempos D/U.

Por tanto, el valor Cd=0,288043 es únicamente el último instantáneo. Las medias descriptivas no se proponen para el artículo, un ranking ni una reducción porcentual de arrastre. Tampoco se demuestra **convergencia de discretización temporal**, porque no se hizo sensibilidad a Δt; ese concepto es distinto de estabilidad numérica o ausencia de deriva estadística.

## 8. Coste actualizado de A y C bajo condiciones equivalentes

Se estima continuar sus propios pilotos desde 0,002 hasta 0,05 s, con sus mallas originales de ≈67 mil celdas, 4 MPI, mismo modelo/esquemas, maxCo=0,5 y escritura cada 0,005 s. No se han ejecutado ni preparado nuevas extensiones de esos candidatos en esta etapa.

Se usan dos modelos transparentes: (i) pendientes de sus pilotos cortos en ventanas de 20/40/80/120 pasos; (ii) coste real nuevo de O, escalado por la relación entre pendientes de los pilotos A/O o C/O. La banda no es un intervalo de confianza. La geometría puede cambiar Δt y trabajo por paso.

'''
 text+=table(['Caso','Calibrado con O nuevo [min]','Extrapolación directa del piloto [min]','Planificación: mayor +50 % [min]'],[(n,f"{v['O_calibrated_seconds']/60:.2f}",f"{v['direct_short_pilot_seconds']/60:.2f}",f"{v['planning_upper_seconds']/60:.2f}") for n,v in s['estimated_A_C_costs'].items()])
 text+='''
Como orientación: **A ≈15–25 min** y **C ≈11–18 min**, con márgenes de planificación de ≈37 y ≈28 min. Mantener ejecución secuencial, 4 MPI, RSS agregado máximo 4 GiB y supervisión equivalente. La cota con margen de A supera los 35 min: ese tope no garantiza alcanzar el objetivo en A y no debe ampliarse automáticamente ni recortarse el tiempo físico para fabricar una comparación.

Estas estimaciones son para 0,05 s. Si se adopta otro horizonte común, deberán actualizarse. El consumo de memoria podría variar durante una extensión; los pilotos de A/C no sustituyen la supervisión.

## 9. Recomendación técnica

**No iniciar todavía la comparación larga A/C usando 0,05 s como horizonte de promediado.** O sigue en evolución, de modo que ese horizonte no ha demostrado utilidad para un promedio de resistencia. B ensayo 02 se mantiene como la mejor B disponible, pendiente de su propio piloto CFD; no se realizaron nuevos ajustes.

La siguiente prueba razonable, sujeta a una nueva autorización, sería **prolongar solo O desde 0,05 a 0,10 s**, revisando la evolución a 0,075 y 0,10 s. No es una duración que garantice estacionariedad: sirve para observar si se reduce la deriva y para definir después una ventana común para todos los diseños.

'''
 prop=extra['O_future_proposal_only'];text+=f"Esa prolongación adicional de O costaría aproximadamente **{prop['estimated_minutes_late']:.1f}–{prop['estimated_minutes_average']:.1f} min**, o **{prop['planning_upper_minutes']:.1f} min con margen**, si persisten las condiciones actuales. No se preparó ni ejecutó ese cálculo.\n\n"
 text+='''
Una vez establecido un horizonte útil, comparar ventanas físicas equivalentes de O/A/C, reconocer la incertidumbre de resolución y tratar por separado la malla B más fina. Después corresponderán las verificaciones de dominio, malla y paso temporal para resultados defendibles. No se selecciona una geometría ganadora con estos datos.

## 10. Conservación, archivos y estado final

Los resultados originales de `exploracion_geometrias`, los ensayos de B, las otras geometrías y sus mallas permanecen intactos. También permanecen idénticos los 188 archivos iniciales copiados para reanudar O, incluidos campos e historias de 0,002 s; solo se añadieron nuevos tiempos y resultados. El campo Co inicial se respaldó además antes del posproceso. No se usó purgeWrite ni se borraron campos.

- Caso y todos los campos: `../caso_O_extension/`, con cuatro particiones y reconstrucción serial.
- Solver y monitor: `../caso_O_extension/logs_extension/solver.log`, `monitor.jsonl`, `resultado.json`, `comando.json`.
- Cd completo y fuerzas: `resultados/series/Cd_t.csv`, `drag_components.csv` y archivos originales en postProcessing.
- Estabilidad: CSV de residuos/continuidad/Co y gráfico; `resultados/series_resumen.json`.
- Región de skewness: `resultados/localizacion_skewness.json`, geometría estática NPZ y `campos_y_estela.csv`.
- Estela/y+: `campos_y_estela.json`, `yPlus_evolucion.csv`, perfiles y campos VTK de cada checkpoint.
- Ventanas y costes: `ventanas_descriptivas.csv`, `recomendacion_coste.json` y el resumen de series.
- Auditoría: autorización, código usado, recursos de posproceso, hashes y verificación final.

La reconstrucción, CourantNo y VTK fueron utilidades de posproceso, no simulaciones CFD adicionales. Se conserva el diagnóstico de una corrección del lector de cabecera de boundary durante el análisis geométrico; no afectó al solver ni provocó una repetición de CFD.

**Estado: O completado hasta 0,05 s; promedio representativo no disponible; solver detenido; ninguna otra simulación iniciada.**
'''
 (ROOT/'INFORME_EXTENSION_O_005.md').write_text(text)
 state=dict(status='O_COMPLETADO_0.05_S_EXPLORATORIO_SIN_PROMEDIO_REPRESENTATIVO',physical_end_s=.05,solver_wall_s=run['wall_s'],peak_RSS_MiB=run['peak_RSS_MiB'],CFD_executed=True,CFD_completed=True,mesh_modified=False,other_designs_executed=False,representative_Cd_mean=None,temporal_convergence=False,solver_stopped=True)
 (ROOT/'resultados/ESTADO_FINAL.json').write_text(json.dumps(state,indent=2)+'\n')
 # El estado preparado anterior ya está preservado en auditoría de la ejecución.
 (CASE/'ESTADO.json').write_text(json.dumps(state,indent=2)+'\n')
 (ROOT.parent/'RESULTADO_EXTENSION_005.txt').write_text('O alcanzó 0,05 s. Informe actual: ejecucion_005/INFORME_EXTENSION_O_005.md\nNo se declara Cd medio representativo. Solver detenido. No se ejecutó A/B/C.\nLas evaluaciones y README anteriores documentan la preparación previa y se conservan sin reescribir.\n')
 shutil.copy2(ROOT.parent/'scripts/ejecutar_extension_autorizada.py',ROOT/'auditoria/ejecutar_extension_autorizada_usada.py')
 print(json.dumps(state,indent=2))
if __name__=='__main__':main()
