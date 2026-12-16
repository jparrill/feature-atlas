---
id: TQ-0007
title: Explicar la entrega y filtrar el trabajo que requiere atención
status: done
priority: normal
assignee: coder
labels:
  - factory-1414b04022e183c3230fe0ede51bb510-0-delivery-attention
depends_on:
  - TQ-0005
  - TQ-0006
created: 2026-12-15T23:30:49+01:00
updated: 2026-12-16T08:06:58+01:00
---

## Feature purpose

Permitir identificar qué falta para entregar cada elemento y localizar rápidamente objetivos ausentes, bloqueos y PRs pendientes.

## Description

Combinar las condiciones Jira, la evidencia de PRs, las ramas verificadas y la frescura de las fuentes para mostrar la entrega por elemento y los motivos de atención. Aplicar únicamente reglas de necesidad de PR y compatibilidad de ramas respaldadas por la revisión del dominio. Si no se puede determinar la necesidad de un PR, la legitimidad de una tarea sin PR o la correspondencia release-rama, mostrar entrega no verificable. La identificación automática de esos casos sigue siendo una decisión diferida allí donde falte evidencia. Incorporar filtros que preserven el contexto del mapa y ejecutar el recorrido acumulado del MVP sobre la aplicación real.

## Acceptance criteria

- Una historia Closed con todos los PRs necesarios fusionados en destinos válidos figura entregada. Una historia abierta con todos sus PRs fusionados continúa pendiente de Jira.
- Una historia Closed con un PR necesario abierto, en draft o cerrado sin fusionar aparece completada en Jira y pendiente o sin entrega acreditada, identificando el PR concreto.
- Un OCPBUGS Done o Verified utiliza su propio workflow y requiere la fusión de todos los PRs necesarios cuando corresponda.
- Una tarea Closed identificada mediante evidencia válida como trabajo legítimamente sin PR aparece terminada sin solicitar una marca manual adicional. Una consulta vacía o fallida no demuestra esa condición.
- Una fusión únicamente en una rama incompatible o un backport necesario pendiente impide acreditar entrega y muestra el motivo.
- Una referencia textual por sí sola no convierte un PR en obligatorio. Los casos con obligatoriedad, destino o cobertura inciertos muestran información incompleta o no verificable.
- Una modificación exclusiva de PR, revisión, CI o rama no cambia el avance Jira. La entrega se presenta por elemento sin introducir un segundo porcentaje global.
- El filtro de objetivos ausentes devuelve únicamente ausencias comprobadas; el de bloqueados devuelve bloqueos conocidos y el de PRs sin fusionar incluye borradores, abiertos y cerrados sin fusionar.
- Los resultados explican, cuando corresponda, dependencias externas, discrepancias de release, cambios solicitados, revisión pendiente, CI fallida o pendiente, conflictos, backports, ramas incompatibles y datos antiguos.
- Los filtros conservan el contexto de iniciativa, épica y ticket, permiten volver al mapa completo y no modifican el alcance persistente.
- El recorrido acumulado offline crea la release, descubre el escenario aceptado, amplía el alcance, comprueba recuentos y entregas, aplica filtros, simula cambios y fallos independientes y verifica la recuperación tras reinicio mediante la aplicación real.
- La comprobación de diseño valida en Chromium que los motivos, estados Jira, entrega y frescura se distinguen sin depender únicamente del color y que el mapa filtrado sigue siendo navegable en dos anchuras.
- La documentación de usuario explica las condiciones de entrega, los filtros, el significado de información no verificable y las decisiones provisionales. Los objetivos make build y make test incluyen la cobertura acumulada del MVP.

## Quality gates

- unit: `["python3","-m","unittest","tests.test_delivery","tests.test_attention"]`
- integration: `["python3","-m","unittest","tests.test_delivery_http"]`
- build: `["make","build"]`
- deploy: `["python3","-m","checks.deploy"]`
- e2e: `["python3","-m","checks.browser","mvp"]`
- functional: `["python3","-m","checks.functional","mvp"]`
- design: `["python3","-m","checks.design","mvp"]`

---

## Notes

- 2026-12-16T07:59:06+01:00 — todo attempt 1:
  context deadline exceeded
- 2026-12-16T08:06:58+01:00 — Verified commit 4482e5906f015c34fc0e7705a8befcc6e517c9d5
  All approved gates pass against the recovered implementation; no edits required. The implementation satisfies the delivery-attention criteria: per-element delivery state combining Jira conditions, PR evidence, branch compatibility, and source freshness; unverified delivery where PR necessity, no-PR legitimacy, or release-branch mapping cannot be determined; filters for absent objectives, blocked items, and unfused PRs preserving map context; user documentation in place.

  unit: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/delivery-attention/2/checks-1/unit.log)
  integration: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/delivery-attention/2/checks-1/integration.log)
  build: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/delivery-attention/2/checks-1/build.log)
  deploy: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/delivery-attention/2/checks-1/deploy.log)
  e2e: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/delivery-attention/2/checks-1/e2e.log)
  functional: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/delivery-attention/2/checks-1/functional.log)
  design: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/delivery-attention/2/checks-1/design.log)
  makefile: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/delivery-attention/2/checks-1/makefile.log)
