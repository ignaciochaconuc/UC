# Piloto B simplificada preparado; CFD pendiente de autorización

El caso `casos/B/` contiene la malla de 146.806 celdas, el STL original, campos iniciales uniformes y la misma física/modelo/BC/esquemas que B anterior. No contiene estados CFD nuevos ni campos interpolados de la malla de 162.744 celdas.

Propuesta para revisar antes de autorizar: 0→0,002 s, cuatro procesos MPI locales, máximo **10 minutos de solver** y **4 GiB de RSS agregado**. Es un presupuesto futuro propuesto, distinto del ensayo de mallado ya autorizado de cinco minutos. Estimación condicionada del piloto: aproximadamente 5,3–5,9 min; puede variar por Δt e iteraciones.

`Allrun_pendiente` sin argumentos sólo muestra el plan. El modo de ejecución exige dos acciones deliberadas: una autorización posterior del usuario registrada en `auditoria/AUTORIZACION_CFD.json` con `CFD_authorized=true`, y el argumento `--ejecutar`. **Ese archivo habilitante no existe.** La plantilla `AUTORIZACION_CFD_PENDIENTE.json` tiene autorización falsa y no debe renombrarse ni modificarse sin nueva autorización.

Tras autorización, el procedimiento previsto particiona la malla existente con `decomposePar` y utiliza el supervisor conservado de las ejecuciones locales: Courant, residuos, continuidad, no finitos, bounding persistente, fuerzas/Cd, coherencia dimensional, memoria y tiempo. No regenera mallas. Requiere OpenFOAM Foundation 14 local y conserva los archivos anteriores. Una parada no se reintenta ni se fuerza automáticamente.

Antes de continuar más allá del piloto hay que revisar Δt y coste por paso, campos finitos, Co espacial en el borde/transiciones, fuerzas, y+, cobertura efectiva y estabilidad. No considerar el éxito del piloto una validación de precisión o equivalencia de malla.
