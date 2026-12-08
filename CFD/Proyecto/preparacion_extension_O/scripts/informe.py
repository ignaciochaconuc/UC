#!/usr/bin/env python3
"""Informe y figuras desde evidencia existente; no CFD."""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
def table(h,rows):return '| '+' | '.join(h)+' |\n| '+' | '.join(['---']*len(h))+' |\n'+''.join('| '+' | '.join(map(str,r))+' |\n' for r in rows)
def main():
 s=json.loads((ROOT/'resultados/revision_mallas.json').read_text());cost=json.loads((ROOT/'resultados/coste_actualizado.json').read_text());p=json.loads((ROOT/'resultados/politica_parada.json').read_text());names=['O','A','C','B']
 def layer(n,region):
  if n=='B':return s[n]['layers']['regions'][{'all':'total','curved':'superficie_frontal_curva','flat':'cara_posterior'}[region]]
  v=s[n]['layers']['regions'][region];return dict(coverage=v['layer_coverage_area'],three_layers=v['layer_histogram_area'].get('3',0),histogram_area=v['layer_histogram_area'])
 def dist(n):return s[n]['distance']['total']['center_distance_m'] if n=='B' else s[n]['distance']['regions']['all']['center_distance_m']
 fig,ax=plt.subplots(figsize=(8,4));bottom=np.zeros(4)
 for i,color in enumerate(['#b04a47','#e4ae67','#5aa5bb','#34836c']):
  value=np.array([100*layer(n,'all')['histogram_area'].get(str(i),0) for n in names]);ax.bar(names,value,bottom=bottom,color=color,label=f'{i} capas');bottom+=value
 ax.set(ylim=(0,102),ylabel='Área de pared [%]',title='Cobertura medida por área; B corresponde al ensayo 02');ax.legend(ncol=4,loc='upper center',bbox_to_anchor=(.5,1.18));fig.tight_layout()
 for ext in ['png','pdf']:fig.savefig(ROOT/f'figuras/capas_comparacion.{ext}',dpi=180,bbox_inches='tight')
 plt.close(fig)
 text='''# Evaluación de mallas y preparación de la extensión de O

Fecha: 8 de diciembre de 2026. Se revisaron los archivos existentes de O, A y C de `exploracion_geometrias/casos` y B de `validacion_malla_B/ensayo_02/caso_B`. No se regeneró ninguna malla ni se ejecutó el solver. B ensayo 02 queda registrado como **mejor malla B disponible, pendiente de validación CFD**, sin nuevos ajustes.

**Recomendación: sí es razonable autorizar una extensión local y supervisada de O hasta t=0,05 s**, conservando su malla y estado a 0,002 s. Es una prueba exploratoria para observar evolución de estela/Cd y medir coste; no una validación aerodinámica ni una comparación definitiva entre geometrías. Los fallos ampliados y las limitaciones de resolución permanecen explícitos. La copia de reanudación está preparada, pero la ejecución sigue pendiente de autorización.

## 1. Comparación de calidad global

'''
 text+=table(['Malla','Celdas','No ortog. máxima [°]','Skewness máximo','Celdas marcadas cóncavas','% marcado','Caras con ángulos cóncavos'],[(n+' ensayo 02' if n=='B' else n,s[n]['quality']['cells'],f"{s[n]['quality']['non_orth_max_deg']:.3f}",f"{s[n]['quality']['skewness_max']:.4f}",s[n]['quality']['concave_cells'],f"{100*s[n]['quality']['concave_cells']/s[n]['quality']['cells']:.3f}%",s[n]['quality']['concave_faces']) for n in names])
 text+='''
**En las cuatro mallas** pasan `checkMesh` estándar y `checkMesh -meshQuality`. También pasan la conectividad/topología básica, volúmenes, pirámides y tetraedros de caras. En las cuatro, la comprobación ampliada falla **un control: concavidad de celdas**. El retorno 0 de la utilidad no se interpreta como que todos sus controles pasan.

Las cifras anteriores usan el mismo test ampliado para comparar las cuatro. La comprobación independiente de aristas/vértices de B confirmó 5707 celdas no convexas, pero no se aplicó esa prueba adicional a O/A/C en esta revisión. No se equiparan esos 5707 con los conteos de otro criterio. Parte de los avisos puede depender de coplanaridad/alabeo y parte corresponde a no convexidad discreta real; los avisos se conservan.

'''
 text+=table(['Malla','Determinante mínimo','Peso de interpolación mínimo','Relación de volúmenes mínima','Planitud mínima','Volumen mínimo [m³]'],[(n,f"{s[n]['quality']['min_cell_determinant']:.6f}",f"{s[n]['quality']['min_face_weight']:.6f}",f"{s[n]['quality']['min_volume_ratio']:.6f}",f"{s[n]['quality']['min_face_flatness']:.6f}",f"{s[n]['quality']['min_volume_m3']:.3e}") for n in names])
 text+='''
Los umbrales configurados incluyen no ortogonalidad 65°, skewness interno 4/límite 20, determinante mínimo 0,001, peso mínimo 0,05, relación de volúmenes mínima 0,01 y calidad de tetraedros ≥10⁻¹⁵. O/A/C tienen poco margen en el peso mínimo; O también tiene skewness sensiblemente mayor. Es evidencia de precisión potencialmente limitada, aunque los controles configurados pasen.

## 2. Capas y tratamiento de pared

'''
 text+=table(['Malla','≥1 capa total','Tres capas total','≥1 capa curva','≥1 capa tapa','Tres capas tapa','Centro-pared p50 / p99 [mm]'],[(n,f"{100*layer(n,'all')['coverage']:.2f}%",f"{100*layer(n,'all')['three_layers']:.2f}%",f"{100*layer(n,'curved')['coverage']:.2f}%",f"{100*layer(n,'flat')['coverage']:.2f}%",f"{100*layer(n,'flat')['three_layers']:.2f}%",f"{1000*dist(n)['p50_area']:.3f} / {1000*dist(n)['p99_area']:.3f}") for n in names])
 text+='''
Las coberturas son por área. O/A/C no tienen tres capas en todas las zonas: su cobertura con al menos una capa ronda 98 %, pero con las tres baja a 79–87 %. La mediana de distancia no revela los huecos: hay primeras celdas mucho más alejadas en las zonas sin capas.

![Capas disponibles](figuras/capas_comparacion.png)

El tratamiento de pared es **idéntico en las cuatro**: `nutUSpaldingWallFunction`, `kqRWallFunction` y `omegaWallFunction`, con URANS k–ω SST. Se solicitaron tres capas, primer espesor 0,45 mm y expansión 1,2; la distancia nominal del centro a la pared es 0,225 mm. Se conserva la estrategia Spalding, sin mezclarla con low-Re ni declarar resuelta la subcapa por tener un y+ medio moderado.

B ensayo 02 conserva 100 % con tres capas, pero tiene 48 celdas añadidas marcadas por concavidad y ajustes de espesor en 1,23 % del área. Por eso queda como mejor B disponible **sin validación CFD**, no como una malla perfecta. No se hicieron ajustes adicionales.

## 3. y+ existente y su alcance

'''
 text+=table(['Malla','Instante [s]','y+ mínimo','Media por área','p95 por área','Máximo','Área con y+>300'],[(n,'0,002',f"{s[n]['yPlus']['regions']['all']['yPlus']['min']:.2f}",f"{s[n]['yPlus']['regions']['all']['yPlus']['mean_area']:.2f}",f"{s[n]['yPlus']['regions']['all']['yPlus']['p95_area']:.2f}",f"{s[n]['yPlus']['regions']['all']['yPlus']['max']:.2f}",f"{100*json.loads((ROOT.parent/f'exploracion_geometrias/resultados/comparacion.json').read_text())[n]['yPlus_above_300_area']:.3f}%") for n in ['O','A','C']]+[['B ensayo 02','Sin CFD','—','—','—','—','—']])
 text+='''
Estos valores corresponden a **0,002 s, aproximadamente 0,42 D/U**, durante el arranque. No acreditan una pared validada con flujo desarrollado ni garantizan precisión en separación o arrastre. Hay regiones de buffer/estancamiento, máximos locales y huecos de capas que una media puede ocultar. Se deberá volver a evaluar y+ durante una extensión autorizada.

No se trasladan a B ensayo 02 los valores de y+ del B inicial de 56 762 celdas: son mallas distintas y el B actual no tiene solución CFD. El dato correcto para B actual es **no disponible**.

## 4. Evidencia numérica existente de O, A y C

'''
 text+=table(['Caso','Pasos hasta 0,002 s','Co máximo','Último pFinal','Mayor cierre final por paso de p','Último error global de continuidad'],[(n,s[n]['smoke']['steps'],f"{s[n]['smoke']['Co_max']:.6f}",f"{s[n]['residuals']['p']['last_final']:.3e}",f"{s[n]['residuals']['p']['max_last_solve_per_step_final']:.3e}",f"{float(s[n]['continuity_last']['global']):.3e}") for n in ['O','A','C']])
 text+='''
Las tres pruebas terminaron normalmente, sin errores fatales. Se releían los campos internos guardados U, p, k, ω, nut y φ: todos son finitos; k, ω y nut internos son positivos. No se interpreta una velocidad local negativa como divergencia: puede corresponder al transitorio y flujo inverso.

Los últimos cierres de U/k/ω se mantienen bajo 10⁻⁸ y los cierres finales de presión bajo 10⁻⁷ en todos los pasos del piloto. Los residuos intermedios de p usan `relTol=0.05` y **no deben juzgarse como si fueran pFinal**, cuyo relTol es cero. Los balances externos impresos difieren menos de 10⁻⁶ %; son indicadores limitados por la precisión exportada. La concordancia entre fuerza dimensional y Cd ya comprobada es consistente con la normalización común.

El piloto verifica funcionamiento en un intervalo muy breve; no demuestra estabilidad futura, convergencia estadística ni independencia de resolución. B ensayo 02 todavía necesita su propio piloto funcional antes de una extensión comparable.

## 5. Clasificación operativa de problemas

| Categoría | Qué la define | Situación observada |
| --- | --- | --- |
| Impide iniciar sin resolver | Volúmenes negativos/cero, topología inválida, tetraedros/pirámides inválidos, campos no finitos, checkpoint incompleto o incompatible | No observado en O/A/C; en O se verificó además la copia íntegra del estado y la descomposición MPI |
| Advertencia admisible para una prueba acotada | Concavidad con los restantes controles pasando, sin inestabilidad observada en el piloto y con supervisión/guardado | Presente en O/A/C; aceptar solo para el propósito exploratorio descrito |
| Puede comprometer precisión | Skewness de O, concavidad real/alabeo, zonas sin capas, y+ transitorio, estela y borde poco resueltos | Presente; impide presentar Cd como resultado validado o un ranking definitivo |
| Falta de evidencia operativa | Malla actual sin piloto CFD ni y+ propio | B ensayo 02; conservarla sin nuevos ajustes, sin atribuirle el piloto de B antiguo |

La aceptación propuesta para O es **aptitud operativa condicional para una prueba corta**, no aprobación de precisión aerodinámica. No se declara que la concavidad sea inocua ni que el solver no pueda volverse inestable. La evidencia positiva es la combinación de geometría sin fallos duros, cierres numéricos existentes, campos finitos y una extensión limitada con parada supervisada.

### Valoración por caso

- **O:** razonable para extender hasta 0,05 s bajo los límites siguientes. Tiene el mayor skewness y huecos de capas en tapa/borde; el resultado será diagnóstico del transitorio y del coste, con precisión incierta.
- **A:** sin impedimento duro observado en su piloto; calidad y capas similares a O, skewness menor. La corta duración y los huecos de capas impiden validar arrastre. No se preparó ni autorizó aquí su extensión.
- **C:** sin impedimento duro observado en su piloto; skewness bajo, pero menor fracción con tres capas y distancias máximas centro-pared elevadas en zonas sin capas. No se preparó ni autorizó aquí su extensión.
- **B ensayo 02:** mejor B disponible, preservado. Tiene mejor cobertura, pero refinamiento más fino y defectos locales persistentes; falta un piloto de esa malla. Se deja sin ajustes.

## 6. Comparabilidad de las cuatro mallas

Se verificó igualdad byte a byte de los campos físicos iniciales, ν, modelo de turbulencia, esquemas, tolerancias, funciones de fuerzas y descomposición entre los casos. Física común: aire a propiedades de 25 °C, U=41,67 m/s, ρ=1,184 kg/m³, μ=1,85×10⁻⁵ Pa·s, ν=1,5625×10⁻⁵ m²/s, Aref=0,03140331153 m², mismo dominio y contornos, flujo +x, PIMPLE y SST.

La **resolución no es equivalente**: O/A/C tienen superficie nivel 3 y refinamiento de aristas nivel 4, mientras B tiene superficie/tapa nivel 4 y refinamiento tubular nivel 5, además de tres capas completas. Su mayor número de celdas y sus capas no son una mera consecuencia de la forma. Por ahora, la extensión de O debe decidir horizonte físico y coste; no aislar el efecto geométrico de B ni sostener una reducción porcentual de Cd entre las cuatro. Un futuro estudio comparativo deberá conservar horizontes y ventanas comunes y cuantificar esa incertidumbre de resolución, sin nuevos ajustes automáticos de B.

## 7. Extensión O preparada, sin ejecutar

Se creó `caso_O_extension/`, una copia independiente. Se conservaron:

- Malla serial y las cuatro particiones MPI, incluido su direccionamiento.
- Los estados 0 y **0,002 s**, tanto seriales como por proceso.
- U, k, ω y φ con sus campos históricos `_0`, y `uniform/time` con Δt y Δt0; necesarios para reanudar `backward` sin reiniciar deliberadamente su historia.
- Campos p/nut/y+ guardados y las series de fuerzas originales en `postProcessing`.
- Física, contornos, modelo de pared, esquemas, tolerancias, Co objetivo 0,5 y Δt máximo 5×10⁻⁵ s.

El único diccionario cambiado es `controlDict`: `startTime 0.002`, `endTime 0.05`, semilla de Δt igual al último valor guardado (1,07994482284×10⁻⁵ s) e intervalo de escritura 0,005 s. Sigue `startFrom latestTime`, `purgeWrite 0` y el control adaptativo original. El tiempo más reciente realmente disponible continúa siendo **0,002 s**; un endTime preparado de 0,05 no acredita ejecución.

Se verificó la copia mediante SHA-256 y las historias de tiempo de cada proceso; se leyeron los diccionarios con `foamDictionary -expand`, sin solver ni remallado. No se volverá a descomponer una malla diferente ni se hará mapeo de campos.

## 8. Duración y coste revisados

El objetivo es **t final=0,05 s**, avanzando 0,048 s desde el estado guardado. D/U≈0,0047996 s: 10,42 tiempos convectivos totales. El transporte nominal desde la nariz a x=1,3 m tarda ≈0,0336 s y hasta la salida ≈0,0504 s; son referencias cinemáticas, no una prueba de estela desarrollada. Se revisará el avance alrededor de 0,01; 0,02; 0,035 y 0,05 s.

'''
 ranges=cost['range_seconds']
 text+=table(['Estimación para 0,048 s adicionales','Tiempo'],[('Pendiente de pasos finales (ventanas 20/40/80/120)',f"{ranges['late_seconds']/60:.2f} min"),('Media de todo el piloto',f"{ranges['full_average_seconds']/60:.2f} min"),('Planificación: extremo mayor +50 %',f"{ranges['planning_upper_seconds']/60:.2f} min"),('Tope de solver propuesto','35 min'),('Reserva posterior para reconstrucción/posproceso','Hasta 2 min')])
 text+=f'''
Son extrapolaciones del **mismo piloto ya existente**, no nuevas mediciones. Se prevén unos {cost['additional_steps_if_dt_constant']:.0f} pasos adicionales si persiste el Δt final. La formación de la estela puede reducir Δt o aumentar iteraciones y coste; no se promete alcanzar 0,05 s dentro del límite.

Recursos propuestos: **4 MPI locales**, un hilo por proceso, RSS agregado vigilado ≤4 GiB y reserva de RAM disponible ≥3 GiB. El piloto observó ≈{cost['observed_RSS_MiB']:.0f} MiB; el equipo dispone de 16 CPU lógicas y unos 15,6 GiB visibles. El presupuesto no presupone acelerar usando más núcleos.

Cada checkpoint, contando copias serial y MPI, ocupa aproximadamente {cost['one_checkpoint_serial_and_MPI_MiB']:.1f} MiB; diez adicionales serían ≈{cost['ten_new_checkpoints_MiB']:.0f} MiB. Se propone 1 GiB libre mínimo al iniciar y parada bajo 0,5 GiB durante la ejecución; actualmente hay holgura. No se borran resultados ni se usa purgeWrite. La reconstrucción de nuevos tiempos se deja como posproceso separado, con reserva de 120 s, conservando siempre los checkpoints MPI.

## 9. Criterios de parada y revisión preparados

El monitor propuesto está en `scripts/ejecutar_extension.py` y `scripts/supervision.py`. Por defecto solo muestra el plan; solo el argumento explícito `--ejecutar`, después de autorización, iniciaría O. No contiene mallado, selección de A/B/C ni envío a clúster.

| Motivo | Acción preparada |
| --- | --- |
| Tiempo de solver | Solicitar `stopAt writeNow` a 34 min 30 s; terminar antes del tope de 35 min si no responde |
| Memoria | Solicitar parada al RSS agregado ≥3,8 GiB para reservar margen respecto de 4 GiB, o RAM disponible <3 GiB |
| Disco | No iniciar con <1 GiB libre; solicitar parada con <0,5 GiB |
| NaN/Inf, error fatal, fuerzas no finitas | Parada al detectar el fallo; preservar logs y últimos campos escritos |
| Courant | Objetivo adaptativo 0,5 intacto; parar ante Co>1 o Co>0,7 durante cinco pasos consecutivos |
| Colapso de Δt | Parar si Δt<10⁻⁷ s durante veinte pasos, como señal de coste/estabilidad a revisar; no aumentar Δt automáticamente |
| Residuos lineales finales | Último solve de p por paso >10⁻⁵ o U/k/ω >10⁻⁶ durante diez pasos; no usar cierres intermedios p como pFinal |
| Continuidad | Error global absoluto >10⁻⁴ durante diez pasos |
| Turbulencia acotada por el solver | Mensajes persistentes de bounding de k/ω durante veinte pasos |
| Fuerzas/Cd | Parar por valores no finitos; abs(Cd)>10 o saltos consecutivos abs(ΔCd)>5 durante cinco muestras |
| Registro de fuerzas | Parar si tras 60 s reales faltan pares fuerza/Cd durante más de 0,001 s de avance físico |
| Consistencia fuerza/Cd | Diferencia normalizada >10⁻³ durante cinco pares de muestras |

Estos umbrales son **guardas operativas propuestas**, no límites universales de CFD ni evidencia de convergencia. Una oscilación de Cd, su cambio de signo o un incremento de residuos iniciales no activan por sí solos una parada. No se impone arrastre monótono ni una supuesta media esperada. La historia antigua se distingue del segmento de reanudación para no confundir el impulso de arranque con un fallo nuevo.

El supervisor registra cada paso, residuo final/initial, Courant, Δt y puntos de revisión. Ante una alarma solicita escritura y salida; si el solver no responde, se termina y se conserva el último checkpoint completo, sin prometer guardar un paso interrumpido. Una parada temprana se informa con su tiempo físico real y motivo; no se presenta como objetivo completado ni se relanza automáticamente.

Se verificó la supervisión **sin CFD** mediante replay del log real y archivos de fuerzas, más eventos sintéticos de Co elevado, colapso temporal, residuos, continuidad, bounding, fuerzas ausentes/no finitas y filas parcialmente escritas. El replay real no produce falsas alarmas y mantiene la distinción entre p intermedio y pFinal. El archivo `auditoria/pruebas_supervision.json` conserva la evidencia. El monitor no está validado mediante una nueva integración; esa limitación permanece.

## 10. Interpretación y decisión solicitada

**Recomiendo autorizar únicamente O hasta 0,05 s con este presupuesto y estas guardas.** No se observa hoy un defecto duro que obligue a regenerar O antes de esa prueba, y la evidencia operativa permite una extensión exploratoria acotada. La precisión seguirá limitada por skewness, concavidad, capas incompletas, resolución de separación/estela y ausencia de independencia de dominio, malla y paso temporal.

El objetivo es observar formación y evolución de estela, Cd(t), presión/viscosidad y coste. Incluso a 0,05 s puede no existir una ventana estable o suficientes ciclos de desprendimiento para un Cd medio confiable. No se convertirá automáticamente la duración en una media ni se elegirán candidatos con valores de arranque. La extensión tampoco valida B ni corrige la desigualdad de resolución entre diseños.

La preparación y evaluación están completas; **la extensión no se ejecutó**. No se regeneraron mallas, no se hicieron nuevos ajustes de B y no se utilizó el clúster. Los casos y resultados originales permanecen intactos.
'''
 (ROOT/'EVALUACION_Y_PROPUESTA_O.md').write_text(text)
 with (ROOT/'resultados/comparacion_mallas.csv').open('w') as out:
  out.write('design,cells,nonorth_max_deg,skew_max,concave_cells,coverage_area,three_layers_area,yPlus_area_mean\n')
  for n in names:
   v=s[n];y=v['yPlus']['regions']['all']['yPlus']['mean_area'] if n!='B' else ''
   out.write(f"{n},{v['quality']['cells']},{v['quality']['non_orth_max_deg']},{v['quality']['skewness_max']},{v['quality']['concave_cells']},{layer(n,'all')['coverage']},{layer(n,'all')['three_layers']},{y}\n")
 print('Informe y comparación guardados; no se ejecutó CFD.')
if __name__=='__main__':main()
