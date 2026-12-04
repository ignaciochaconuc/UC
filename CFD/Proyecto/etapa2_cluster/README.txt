ICM3920 — CONFIGURACIONES PARA CLÚSTER, ETAPA2

ESTADO:14 casos PREPARADOS y verificados estáticamente. NINGUNA malla nueva
ha sido generada o validada. NINGUNA simulación ni trabajo de cola fue lanzado.
La etapa1 se conserva. El STL es idéntico byte a byte al original.
Consultar DIAGNOSTICO_ETAPA2.txt para resultados de esta preparación.

1. ORGANIZACIÓN
casos/validacion/pared_media:primer candidato para resolver el problema de pared.
casos/base/original:espejo y dominio original; configuración de referencia histórica.
casos/dominio/D010,D050,D100:lateral próximo a0.10,0.50,1.00m del espejo.
casos/dominio/entrada_larga:entrada x=-4.10m, comparada con D050(x=-2.10m).
casos/dominio/salida_larga:salida x=15m, comparada con D050(x=10m).
casos/dominio/fronteras_lejanas:y máximo5.1m,z[-2.1,4.1]m, comparado con D050.
casos/malla/gruesa,media,fina:dominio D050 PROVISIONAL; h nominal en razón√2.
casos/temporal/dt,dt_mitad,dt_cuarto:misma malla media a importar; dt,dt/2,dt/4.
plantillas/:datos de entrada y funciones, sin mallas ni soluciones.
tools/:preparación,lectura estática,revisión,ejecución y posprocesamiento.
cluster/:configuraciones INCOMPLETAS y cuerpo neutral; no hay archivo de envío.
auditoria/:diagnóstico previo,verificaciones,datos históricos identificados y hashes.

La entrada/salida y fronteras lejanas se añaden como bloques exteriores,
conservando las coordenadas y divisiones de los bloques centrales. El estudio
de fronteras_lejanas cambia juntas tres caras alejadas; si detecta influencia,
habrá que separarlas para identificar la contribución de cada una.

2. FÍSICA COMÚN Y PARÁMETROS PROVISIONALES
Foundation14:foamRun -solver incompressibleFluid;URANS kOmegaSST,PIMPLE2/2/1.
Aire a25°C:rho1.184kg/m³,nu1.5625e-5m²/s;U=(41.67 0 0)m/s.
Espejo rígido noSlip;entrada hacia cara curva;fronteras originales conservadas.
I1%,longitud0.014m;k0.260458335;omega66.554966;nutLowReWallFunction.
Cd=Fx/(0.5*rho*U²*Aref),Aref0.03140331153m²,p cinemática [m²/s²].
DICGaussSeidel en presión, con tolerancias y PIMPLE originales.

El caso validation tiene endTime0.02s y dt adaptativo,maxCo0.7.
Los demás contienen dt fijo1e-6s y endTime0.10s como VALORES PROVISIONALES;
el estudio temporal contiene1e-6,5e-7,2.5e-7s. No se garantiza que esos pasos
cumplan Courant en la malla nueva, ni siquiera durante el arranque impulsivo.
Se deben calibrar usando las mallas corregidas(incluida fina) y escoger un
paso común para dominio/malla; no usar paso adaptativo para comparaciones
de independencia. Los lanzadores detienen ordenadamente al superar el límite.
La duración0.10s no certifica estacionariedad; no hay ventana de promedio elegida.

D050 aún NO es el dominio seleccionado. Después del estudio de dominio,
regenerar carpetas nuevas si la selección cambia; NO editar solo algunos casos.
Ejemplo de preparación SIN EJECUTAR CFD, desde esta raíz:
  python3 tools/preparar.py --dest casos_seleccionados --lateral-reference 1.0 --dt 2e-7 --end 0.5
Los números son un ejemplo de sintaxis, no decisiones validadas.
Para conservar extensiones exteriores seleccionadas, añadir --reference-extensions
ruta.json, con las claves necesarias:xmin,xmax,ymax,zmin,zmax. Solo admite
extender hacia afuera del dominio inicial. Esto se aplica a malla y temporal.
Conservar sin cambios los casos anteriores; el generador rechaza destinos existentes.
Actualizar la selección de estudio para que coincida con la matriz regenerada.

3. PROPUESTA DE CORRECCIÓN DEL MALLADO
No se reutiliza polyMesh de etapa1. Correcciones aún pendientes de comprobar:
- Superficie uniforme nivel5,arista6 y bandas de distancia5/4. Se evita que una
  parte grande de la curva quede a nivel4. Coarse/media/fine conservan niveles,
  zonas y espesor normal objetivo; cambia sistemáticamente h de fondo.
- Transiciones entre niveles4 celdas; ajuste al STL con100 iteraciones de
  solución,8 de relajación y20 de captura de aristas.
- Se separan castellated+snap y addLayers para inspeccionar cada etapa.
- Controles explícitos:minVol1e-18,minTetQuality1e-15,nonOrtho65,
  skewness4 interno/20 pared,minFaceWeight0.05,minVolRatio0.01.
  No hay relajación automática a75°. minDeterminant1e-5 permite anisotropía,
  pero los determinantes pequeños requieren revisión espacial documentada.
- Se mantienen16 capas,primera nominal16µm,expansión1.30,ángulo75,
  truncamiento0. No se repiten -1 ni angle130 como soluciones supuestas:
  sus pruebas anteriores fracasaron. Se guardan layerSets y layerFields.
- Más iteraciones no garantizan éxito. Esta propuesta debe corregirse de nuevo
  si las evidencias de capas,altura real o calidad geométrica son insuficientes.

No se cambia la geometría física ni se retessela el STL. La revisión de su
triangulación alargada queda pendiente; cualquier cambio geométrico exige autorización.

4. INFORMACIÓN DEL CLÚSTER Y EJECUCIÓN
Faltan nombre/documentación,gestor de colas,distribución/versión de OpenFOAM,
módulos,compilador/MPI compatible,CPU/tareas,nodos,RAM,walltime,cuotas,filesystem,
proyecto/cuenta y reglas de ejecución. Ver cluster/PENDIENTES.txt.
No se supone Slurm,Foundation14 instalada ni mpirun como lanzador obligatorio.

El paquete completo se traslada conservando su árbol. Los scripts no dependen
de rutas del computador. En el clúster,cargar el entorno según su documentación
y ejecutar solamente la inspección(no calcula CFD):
  python3 tools/preflight.py
Completar una copia de cluster/cluster.example.json. environment_verified y
mpi_abi_verified son afirmaciones técnicas que deben verificarse, no permisos
para ejecutar. mpi_command debe ser una lista con {np}, según el clúster real;
por ejemplo ["mpirun","-np","{np}"] SOLO si corresponde a su MPI y política.
No hay directivas de cola ni comandos sbatch,qsub,bsub o equivalentes.
cluster/job_body.sh es únicamente el cuerpo adaptable de una asignación ya concedida.

SIN --execute,todos los lanzadores solo muestran un plan, incluso Allresume.
Ejemplo seguro de plan(no calcula):
  python3 casos/validacion/pared_media/Allmesh

SOLAMENTE DESPUÉS DE AUTORIZACIÓN Y CON UNA ASIGNACIÓN REAL:
Los siguientes son ejemplos documentales, no se han ejecutado.
  python3 tools/run_case.py mesh-snap --case casos/validacion/pared_media --np 1 --cluster-config cluster/real.json --execute
  python3 tools/run_case.py mesh-layers --case casos/validacion/pared_media --np 1 --cluster-config cluster/real.json --execute
El mallado de este paquete es SERIAL por etapas; solicita1 tarea con memoria
suficiente. No hay un procedimiento de mallado MPI validado y no se presenta
como tal. La solución sí está preparada para MPI,Scotch,uncollated.
Allmesh equivale solo a mesh-snap;Alllayers completa la segunda etapa.
Antes de regenerar otra malla se debe revisar su costo y obtener autorización.

mesh-snap exige caso limpio:surfaceCheck,blockMesh,surfaceFeatures,snappyHexMesh
sin capas y checkMesh -meshQuality. Verifica cierre del STL y pared no vacía.
mesh-layers requiere primera etapa aprobada;respalda polyMesh y0 completos
antes de modificar la malla. Ejecuta snappy de capas y tres revisiones:
checkMesh estándar,-meshQuality y -allGeometry -allTopology con conjuntos
para localizar defectos. No confía solo en el código de salida(checkMesh puede
retornar0 aunque informe fallos). No genera una aceptación automática.
Si se interrumpe una etapa,conservar el directorio y crear una variante nueva;
no repetir sobre la malla parcial ni borrar resultados para forzar el avance.

5. MEDIR Y REVISAR ANTES DEL PILOTO
Después de mallado autorizado,exportar campos con la acción export:
  python3 tools/run_case.py export --case CASO --np 1 --cluster-config cluster/real.json --execute
Antes del flujo esto exporta0. Después de MPI reconstruye tiempos nuevos y
exporta campos. Respaldar requiere disco:el exportador conserva VTK anteriores.
Se registran hashes para asociar las evidencias a esa malla y configuración.

Análisis de los archivos existentes,sin ejecutar CFD:
  python3 tools/wall_stats.py CASO/VTK/espejo/espejo_0.vtk --out capas.json
  python3 tools/medir_pared.py --case CASO --out distancia.json
medir_pared lee puntos,caras,owner/neighbour y reconstruye centroides de las
celdas adyacentes. Reporta distancia centro-pared proyectada y extensión
normal;no deduce la altura de firstLayerThickness. Soporta ASCII y binario
faceCompactList. Sin arch en cabecera,por defecto DP/Int32/little-endian:
ajustar --label-bits,--scalar-bits,--endian al build real del clúster.
No llamar0.5*span una distancia exacta al centro en celdas deformadas.

Criterios de proyecto PROPUESTOS Y EXPLÍCITOS,no normas universales:
cobertura con capas≥95% del área total y de curva;≥12 capas en≥90% de ambas;
p95 de distancia centro-pared≤12µm y p95 de extensión normal≤24µm.
Se requiere además inspeccionar mapas,terminaciones,borde y valores extremos.
Si no se cumplen,no se habilita el piloto. Ajustar la configuración y volver
a solicitar mallado;no bajar umbrales para aprobar la malla antigua.

Registrar revisión técnica con las evidencias ya obtenidas:
  python3 tools/review.py mesh --case CASO --stats capas.json --distance-stats distancia.json --reviewer NOMBRE --notes 'DESCRIPCION DETALLADA DE LA REVISION ESPACIAL Y EXCEPCIONES'
Las notas deben ser sustantivas. Si falla revisión ampliada,por defecto se
bloquea. Solo pueden exceptuarse flags de concavidad/determinante mediante
--allow-extended-flags,con revisión y justificación escrita de sus ubicaciones;
no permite errores de tets,volúmenes,pirámides o topología. Nunca basta con
cambiar minDeterminant. La revisión incluye hashes y no ejecuta OpenFOAM.

Una vez aceptada la geometría de malla,el piloto autorizado se lanza con:
  python3 tools/run_case.py solve --case casos/validacion/pared_media --np N --cluster-config cluster/real.json --execute
Después se exporta y analiza el y+ del tiempo final0.02:
  python3 tools/wall_stats.py CASO/VTK/espejo/espejo_0.02.vtk --out yplus.json
  python3 tools/review.py wall --case CASO --stats yplus.json --reviewer NOMBRE --notes 'REVISION DETALLADA DE DISTRIBUCION Y TRANSITORIO'
Criterio propuesto:≥95% del área total y curva con y+≤2. Revisar percentiles,
máximos y mapas;el certificado solo valida el piloto para esa malla/formulación,
no la estadística ni el y+ de una simulación larga aún no ejecutada.

6. REUTILIZACIÓN Y ESTUDIOS SECUENCIALES
transferir.py copia solo malla/certificados;jamás tiempos de solución:
  python3 tools/transferir.py mesh --source ORIGEN --target DESTINO
Exige firma de configuración de malla idéntica y revisión aprobada de etapa2.
No admite la malla anterior de etapa1. Úsese entre validación/base/D010
cuando corresponda;temporal debe importar exactamente la malla de malla/media.
Los tres casos temporales no pueden remallarse con estos lanzadores.

Para validar pared en otro dominio/resolución,crear un piloto independiente
DESPUÉS de generar y revisar su propia malla:
  python3 tools/transferir.py pilot --source CASO --target casos/validacion/NUEVO
Los pilotos son carpetas nuevas con0 limpio y misma malla,control adaptativo,
0.02s;requieren su propia ejecución autorizada. No copia una solución previa.
Luego transferir solo la evidencia de pared a producción:
  python3 tools/transferir.py wall --source PILOTO --target PRODUCCION
Exige identidad de malla,configuración,condiciones iniciales,modelo y esquemas.
Así las comparaciones fijas parten del mismo0 definido, no de estados distintos
extraídos de pilotos adaptativos. Si se emplea un campo inicial desarrollado
común deberá prepararse otro protocolo documentado;no está supuesto aquí.

Orden:validación de pared→dominio→selección de dominio→malla→selección de
malla→sensibilidad temporal. Duplicados base/D010 o media/temporal_dt pueden
aprovechar una misma corrida solo si coinciden malla,dt,duración,campos y
ventana analizada;no repetirlos innecesariamente. No ejecutar toda la matriz
de forma automática antes de resolver las decisiones anteriores.

Antes de producción completar una copia de cluster/selection.example.json:
confirmed solo tras la decisión técnica;dominio y extensiones seleccionadas;
dt,endTime y ventana estadística comunes/equivalentes según estudio. Si cambian
valores,regenerar en un destino nuevo. El lanzador compara selección y metadatos.
Ejemplo documental de ejecución futura:
  python3 tools/run_case.py solve --case CASO --np N --cluster-config cluster/real.json --selection cluster/seleccion.json --execute
Sin revisión de malla,validación de pared y selección coherente queda bloqueado.
La máscara de Courant del piloto admite hasta0.735 por lectura previa al ajuste;
para dt fijo se detiene si supera0.7. Revisar la causa antes de cambiar dt o recursos.

7. CONTINUACIÓN Y TRAZABILIDAD
Allresume o acción resume conservan np y particiones originales. Exigen el
mismo último tiempo en todos los ranks y U,p,k,omega,nut presentes/no vacíos.
Comprueban hashes de las mallas de cada rank. No cambian el número de tareas,
no fuerzan descomposición y no borran checkpoints incompletos. Conservar
uniform/time,historial y archivos auxiliares para backward y promedios.
En una interrupción abrupta los archivos pueden existir pero estar truncados:
inspeccionar antes de reanudar;los chequeos de existencia no prueban integridad
numérica completa. Conservar el mismo build/ABI y el entorno registrado.

Los logs no se sobrescriben:artifacts/FECHA_ACCION/,comandos JSON,retornos,
copia de diccionarios,configuración y hashes. SIGINT/SIGTERM solicitan writeNow
cuando el lanzador recibe la señal con tiempo suficiente;no pueden garantizar
un checkpoint ante SIGKILL o cancelación inmediata del gestor. Una parada por
Courant o señal NO se registra como simulación completada. Revisar stopAt y
respaldo antes de reanudar. No se envían ni reenvían trabajos automáticamente.

8. POSPROCESAMIENTO,SIN EJECUTAR CFD
Python3 estándar para preparación/comparación/lectura de logs. NumPy,VTK para
medición geométrica y campos;Matplotlib para PNG. Verificar disponibilidad del
clúster o transferir resultados al PC y analizar allí;esto no ejecuta CFD.
  python3 tools/posprocesar.py CASO --out analisis_NUEVO --plots
Exporta Cd,arrastre de presión/viscoso,Courant,residuos,continuidad,caudales,
y+ de log y gráficas. Elimina ramas antiguas de fuerzas tras reinicios.
Por defecto NO calcula promedios. Solo tras elegir y justificar la ventana:
  python3 tools/posprocesar.py CASO --out analisis_VENTANA --start INICIO --end FIN --plots
Integra en tiempo físico,muestra desviación y deriva entre mitades. No declara
convergencia por obtener una media o residuos pequeños.
  python3 tools/comparar.py CASO_A CASO_B --start INICIO --end FIN --out comparacion_NUEVA.csv
No calcula GCI automáticamente:refinar tangencialmente con pared normal fija
no demuestra las hipótesis de refinamiento isotrópico ni régimen asintótico.

Para UMean,pMean y segundos momentos a partir de una ventana explícita:
  python3 tools/activar_promedio.py --case CASO --start INICIO --end FIN
Solo crea promedioActivo;no ejecuta CFD. Hacerlo antes de pasar esa ventana.
Ventana alineada al dt fijo;conservar estado de fieldAverage al reanudar.

  python3 tools/estela.py CASO/VTK/NOMBRE_TIEMPO.vtk --out estela_NUEVA --plots
Produce perfiles Ux/U∞,p cinemática,cortes U/p y volumen con Ux<0 en
0<x<1.3,|y|,|z|<0.2m. Son indicadores dependientes del dominio de inspección y
la malla;el último centro con Ux<0 no es una longitud exacta de recirculación.
ParaView:abrir VTK internos y VTK/espejo,Slice normal(0 1 0),Surface With Edges,
U Magnitude,p,yPlus,nSurfaceLayers. Nombres VTK incluyen tiempo físico;
no confundir índices de una serie con segundos. p*1.184 es presión relativa
[Pa];Cp requiere una referencia aguas arriba,pInf,medida y documentada.

9. VERIFICACIONES DE ESTA ENTREGA
  python3 tools/verificar_estatico.py --out archivo_NUEVO.json
Ejecuta únicamente foamDictionary -expand,lectura de geometría y comprobaciones
algebraicas de bloques. No llama blockMesh,snappyHexMesh,checkMesh o foamRun.
  python3 tools/verificar_herramientas.py --out archivo_NUEVO.json
Regresiones con datos históricos identificados y cubo geométrico analítico;
planes secos y bloqueos. No son resultados CFD nuevos. Usar antes de generar
mallas:las pruebas comprueban que los casos de esta entrega siguen limpios.

Toda aceptación está vinculada por hashes a la malla/configuración concretas.
Una configuración preparada y legible NO está validada mediante ejecución.
