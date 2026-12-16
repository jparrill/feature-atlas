---
id: TQ-0008
title: Contrastar el MVP con el escenario real y el prototipo
status: done
priority: normal
assignee: architect
labels:
  - factory-1414b04022e183c3230fe0ede51bb510-0-review-real-release
depends_on:
  - TQ-0007
created: 2026-12-15T23:30:49+01:00
updated: 2026-12-16T08:12:02+01:00
---

## Feature purpose

Verificar que el portal responde a las tres preguntas del usuario con datos reales y que las decisiones provisionales son visibles antes de la aceptación.

## Description

Revisar el recorrido implementado en un entorno autorizado con credenciales de solo lectura y una release de validación configurada explícitamente. Comparar el resultado con la evidencia inicial y el prototipo. Utilizar un proyecto de validación aislado para evitar modificar proyectos existentes. Registrar diferencias y limitaciones sin presentar como verificadas las comprobaciones que no puedan realizarse. Las pruebas automatizadas permanecerán offline.

## Acceptance criteria

- Se documenta el recorrido de creación, descubrimiento, ampliación y actualización con OCPSTRAT-4135, indicando la fecha de comprobación y las diferencias respecto a las seis tareas y relaciones de referencia.
- Se contrasta la presentación de CNTRLPLANE-5197, OSDOCS-24798 y openshift/hypershift#10612 con las fuentes disponibles, distinguiendo cambios reales de defectos de descubrimiento.
- Se verifica que el mapa permite identificar el alcance, las causas de atención y la frescura sin necesitar consultas separadas para interpretar los resultados.
- Se compara la interfaz implementada con los patrones relevantes de las once secciones del prototipo, especialmente #lb, los indicadores, las relaciones compartidas y la agenda sin sprints.
- Existe trazabilidad de AC-01 a AC-50 hacia evidencias reproducibles o comprobaciones reales, con las limitaciones y criterios no verificables identificados expresamente.
- Se revisan los supuestos D-01 a D-13 y se distinguen las decisiones validadas de las aún provisionales, especialmente denominador, cancelaciones, tareas sin PR, obligatoriedad de PRs, ramas y cobertura GitHub.
- Se confirma que los datos y secretos permanecen en el entorno autorizado, que no hay escrituras en Jira o GitHub y que el recorrido público de smoke no modifica proyectos.
- La revisión deja constancia de cualquier impedimento de aceptación sin convertir la falta de acceso o evidencia en un resultado satisfactorio.

---

## Notes

- 2026-12-16T08:12:02+01:00 — Verified commit 0d0b62b7e90fa6affad272ef6e598e574d969412
  Revisión documentada con trazabilidad AC-01–AC-50 y D-01–D-13. Pasaron 172 pruebas offline y se ejecutó el recorrido aislado en Chromium. La aceptación queda bloqueada por defectos de reconciliación, sincronización y entrega, además de la validación Jira real pendiente.
