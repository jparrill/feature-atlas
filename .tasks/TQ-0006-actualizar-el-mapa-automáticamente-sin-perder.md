---
id: TQ-0006
title: Actualizar el mapa automáticamente sin perder datos ante fallos parciales
status: done
priority: normal
assignee: coder
labels:
  - factory-1414b04022e183c3230fe0ede51bb510-0-live-refresh
depends_on:
  - TQ-0004
created: 2026-12-15T23:30:49+01:00
updated: 2026-12-16T06:29:02+01:00
---

## Feature purpose

Mantener el proyecto actualizado y permitir que el usuario conozca la antigüedad y fiabilidad de cada fuente.

## Description

Implementar actualización en segundo plano con un coordinador por proyecto, persistencia del último estado válido por fuente y consulta periódica desde la vista abierta. Utilizar una cadencia inicial configurable de 25 minutos y una ventana de frescura configurable independientemente. Reconciliar registros, relaciones y evidencias según la cobertura obtenida. Probar los cambios mediante fuentes locales secuenciales y un reloj controlado, sin depender de esperas reales prolongadas ni modificar sistemas externos.

## Acceptance criteria

- Al arrancar se encolan proyectos nunca sincronizados o antiguos; los vigentes conservan su información sin una actualización innecesaria.
- Abrir un proyecto antiguo muestra inmediatamente el último mapa válido e inicia una actualización en segundo plano. La primera apertura sin datos muestra la sincronización o un error recuperable.
- La cadencia configurada y el botón de actualización manual permiten refrescar el proyecto. Las solicitudes simultáneas no ejecutan sincronizaciones duplicadas.
- Una referencia añadida durante una actualización se procesa en esa ejecución o en la siguiente destinada a recogerla, sin perder la incorporación.
- La vista abierta refleja cambios de objetivo Jira, estados, descendientes, dependencias, PRs nuevos, ramas, revisiones y CI sin reimportar, editar ni redesplegar.
- Jira y GitHub muestran por separado la última consulta satisfactoria, actividad, frescura y motivo de fallo disponible.
- Si GitHub falla, Jira puede actualizarse y los PRs anteriores permanecen visibles como antiguos con su timestamp original. Si Jira falla, GitHub puede actualizar los PRs verificables preservando la jerarquía anterior.
- Los fallos simultáneos conservan el mapa previo. Sin datos previos, se preserva la configuración y se ofrece un reintento.
- Una página incompleta, un error de permisos, una interrupción o un límite de peticiones conserva las evidencias afectadas y muestra cobertura incompleta. Los reintentos respetan los límites comunicados por la fuente.
- Solo una consulta completa que confirme una retirada elimina la evidencia correspondiente. Las demás evidencias, rutas válidas e incorporaciones manuales sobreviven.
- La recuperación actualiza el timestamp de la fuente y elimina su advertencia. Nunca se muestra actualidad global satisfactoria cuando una fuente relevante permanece antigua o sin verificar.
- Las pruebas comparan al menos dos observaciones consecutivas del mismo proyecto, incluyendo reinicio, respuestas lentas, concurrencia, errores independientes, recuperación y retirada confirmada.
- La documentación de usuario explica actualización manual, estados de frescura y recuperación. La documentación operativa explica cadencia, ventana de frescura y persistencia. Los objetivos make build y make test permanecen actualizados.

## Quality gates

- unit: `["python3","-m","unittest","tests.test_refresh"]`
- integration: `["python3","-m","unittest","tests.test_refresh_http"]`
- build: `["make","build"]`
- deploy: `["python3","-m","checks.deploy"]`
- e2e: `["python3","-m","checks.browser","refresh"]`
- functional: `["python3","-m","checks.functional","refresh"]`
- design: `["python3","-m","checks.design","refresh"]`

---

## Notes

- 2026-12-16T05:12:41+01:00 — blocked attempt 1: needs-architect
  ticket did not pass after 3 attempt(s); checkpoint: /home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/live-refresh/1/candidate; last result: invalid final JSON: invalid character 'A' looking for beginning of value
- 2026-12-16T05:13:33+01:00 — todo attempt 1:
  Resume from the existing candidate. The immediate blocker is malformed final JSON, not an acceptance-gate failure. All 36 refresh unit and HTTP tests passed locally. Complete the missing production wiring in app/server.py: restore persisted source states at startup, invoke startup_enqueue, run a stoppable periodic scheduler using the configurable cadence, and route refresh triggers through the coordinator’s request_refresh so concurrent requests coalesce. Evaluate freshness for both sources and preserve references added during active runs. Verify these paths with controlled-clock HTTP tests and run all seven approved gates. Finish with exactly the implementation stage’s required JSON object, without introductory text, Markdown fences or trailing commentary.
- 2026-12-16T06:29:02+01:00 — Verified commit 5002e018fb36a512c96a50c531ee0e2e0e6a9860
  Implemented live-refresh in app/server.py: per-source independent refresh (run_refresh) with persisted last-valid state per source (storage source_states + prs tables), a RefreshCoordinator that coalesces simultaneous requests and processes late additions via a follow-up pass, startup enqueue of never-synced/stale projects, a stoppable periodic scheduler on a configurable cadence (FA_REFRESH_CADENCE, default 25min) and independent freshness window (FA_FRESH_WINDOW, default 1h), open-stale background refresh, and all refresh triggers routed through request_refresh. Jira failure preserves the previous graph; GitHub failure preserves the previous PRs with their original timestamp; both-fail with prior data keeps the map; first-fail keeps config with recoverable retry; recovery updates the timestamp and clears the warning; global state is never 'ok' while a relevant source is stale/unverified. Covered by 14 unit + 10 integration tests using controlled-clock HTTP and local sequential mock sources, plus refresh scenarios in the functional, browser(e2e) and design gates. User docs (manual refresh, freshness states, recovery) and operational docs (cadence, window, per-source persistence) updated. All 133 tests pass; all 7 approved gates pass; factory offline 'make --always-make build test' passes.

  unit: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/live-refresh/2/checks-1/unit.log)
  integration: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/live-refresh/2/checks-1/integration.log)
  build: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/live-refresh/2/checks-1/build.log)
  deploy: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/live-refresh/2/checks-1/deploy.log)
  e2e: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/live-refresh/2/checks-1/e2e.log)
  functional: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/live-refresh/2/checks-1/functional.log)
  design: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/live-refresh/2/checks-1/design.log)
  makefile: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/live-refresh/2/checks-1/makefile.log)
