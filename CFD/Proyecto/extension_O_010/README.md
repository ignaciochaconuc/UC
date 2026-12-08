# Continuación local exploratoria de O hasta 0,10 s

Ejecución finalizada: continuación desde 0,05 s, cuatro MPI, 648,75 s de solver, máximo RSS agregado observado 699,63 MiB, sin alarmas. No ejecutar nuevamente el runner sin una nueva autorización.

Consultar [informe completo](INFORME_O_010.md), [Cd completo](figuras/Cd_completo.png) y [estado final](resultados/ESTADO_FINAL.json). La media exploratoria de Cd en 0,08–0,10 s es 0,35199258; no constituye un promedio definitivo ni demuestra convergencia estadística.

- `caso_O_extension/`: copia independiente, campos originales y nuevos, cuatro subdominios, reconstrucciones y exportaciones; `logs_extension/` contiene el registro íntegro del solver y supervisión.
- `auditoria/`: autorización, hashes originales, diferencia de control, verificación final y manifiesto de conservación.
- `resultados/`: series completas, ventanas ponderadas por tiempo, diagnóstico estadístico y espacial.
- `figuras/`: PNG y PDF para exportación.
- `scripts/`: preparación, ejecución supervisada y análisis utilizados. Los scripts de preparación y ejecución son una constancia del procedimiento; no deben ejecutarse de nuevo para inspeccionar esta entrega. Los análisis leen también registros y utilidades de etapas anteriores locales.

Los resultados previos permanecen en sus carpetas originales. No se ejecutaron A/B/C, no se regeneró ninguna malla ni se utilizó el clúster. El informe recomienda un horizonte futuro de planificación, sujeto a autorización posterior.
