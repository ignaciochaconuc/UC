ETAPA3 — SOLO VERIFICACIÓN GEOMÉTRICA Y AUDITORÍA DE ARCHIVOS

Estado:ADAPTACIÓN CFD Y SLURM PENDIENTE. No hay casos de cálculo nuevos.
Leer DIAGNOSTICO_GEOMETRIA_Y_FALTANTES.txt y RECUPERAR_DEL_CLUSTER.txt.

entradas/:ZIP extraído intacto,STL de referencia y generador proporcionado.
figuras/:PDF/PNG geométricos y fragmento LaTeX. No contienen resultados de flujo.
auditoria/:logs de surfaceCheck,métricas,búsqueda histórica,hashes y scripts
copiados del commit1925ec6. Los resúmenes antiguos encontrados son Foundation14.
tools/geometria.py:lectura de STL,métricas y contraste de la fórmula1.4.
tools/figuras.py:figuras científicas a partir de los STL,sin resolver el flujo.
cluster/:no se generaron scripts nuevos de ejecución.

Los JSON/logs de geometría ya existen. geometria.py se niega a sobrescribir su
JSON:conservar una copia antes de regenerar auditorías. figuras.py regenera
figuras derivadas;respaldarlas antes de repetir si se desean conservar versiones.
Requieren NumPy/SciPy para métricas,VTK/Matplotlib para figuras. El generador
original requiere también trimesh y no se ejecutó en esta revisión.
No se instalaron paquetes,no se cambió el STL ni se generó malla volumétrica.
