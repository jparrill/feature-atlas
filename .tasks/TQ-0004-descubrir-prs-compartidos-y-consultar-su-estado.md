---
id: TQ-0004
title: Descubrir PRs compartidos y consultar su estado desde el mapa
status: done
priority: normal
assignee: coder
labels:
  - factory-1414b04022e183c3230fe0ede51bb510-0-github-pr-map
depends_on:
  - TQ-0003
created: 2026-12-15T23:30:49+01:00
updated: 2026-12-16T03:35:06+01:00
---

## Feature purpose

Mostrar el trabajo de implementación asociado a cada ticket, su procedencia y sus posibles obstáculos sin consultar GitHub por separado.

## Description

Incorporar consultas GitHub de solo lectura desde el servidor, utilizando enlaces de desarrollo de Jira y búsqueda de referencias exactas en títulos y descripciones de PRs. Integrar los resultados en el mapa existente con identidad por repositorio y PR, procedencia por asociación y cobertura visible. Limitar la búsqueda a repositorios autorizados y documentar sus límites. Una coincidencia textual aporta evidencia de asociación, pero no determina por sí sola que un PR sea obligatorio.

## Acceptance criteria

- El escenario de referencia muestra los PRs verificables de openshift/hypershift y openshift/release sin introducirlos manualmente.
- openshift/hypershift#10612 puede consultarse desde CNTRLPLANE-5200 por evidencia textual y desde CNTRLPLANE-5276 por enlace explícito, conservando ambas procedencias y contando una sola vez en el agregado común.
- Las referencias en título y cuerpo se identifican como descubiertas, respetando los límites exactos de las claves Jira para evitar coincidencias parciales.
- Cuando una asociación tiene varias evidencias, se conserva una única relación lógica sin perder la procedencia de cada evidencia.
- Cada PR presenta repositorio, número, enlace canónico, rama destino, estado draft, abierto, fusionado o cerrado sin fusionar y la información disponible de revisión, CI, conflictos y bloqueos.
- Los backports se presentan como PRs independientes con su propia rama y estado. Una fusión en otra rama no se presenta como entrega de la release.
- La vista distingue asociación no comprobada, ausencia confirmada, asociación verificada y asociación no verificable. Una búsqueda limitada, parcial o sin permisos nunca se presenta como ausencia confirmada.
- Las consultas externas son de lectura, respetan límites de peticiones y no exponen credenciales en el navegador ni en registros, también ante errores.
- Las pruebas offline utilizan respuestas HTTP representativas y comprueban mediante el proyecto real los enlaces compartidos, las ramas, los cuatro estados de PR, la cobertura limitada y las evidencias múltiples.
- La documentación de usuario explica la procedencia, la cobertura, los estados de PR y la lectura de revisiones, CI y backports. Los objetivos make build y make test permanecen actualizados.

## Quality gates

- unit: `["python3","-m","unittest","tests.test_pr_associations"]`
- integration: `["python3","-m","unittest","tests.test_github_http"]`
- build: `["make","build"]`
- deploy: `["python3","-m","checks.deploy"]`
- e2e: `["python3","-m","checks.browser","pull-requests"]`
- functional: `["python3","-m","checks.functional","pull-requests"]`
- design: `["python3","-m","checks.design","pull-requests"]`

---

## Notes

- 2026-12-16T03:35:06+01:00 — Verified commit ed9b084a99714180ee41196d11806138e7008929
  Implemented github-pr-map: read-only GitHub client (app/github.py) restricted to authorized repos, Jira dev-link extraction, and a pure PR-association domain (app/pr.py) with exact word-boundary Jira-key matching, dev_link/text provenance, multi-evidence merging into one logical association, and the four association states (unverified/absent/unverifiable/verified) where a limited/partial/unauthorized search is never 'absent'. PRs are discovered from Jira dev links plus exact title/body references, attached to the existing map with per-issue pr_state, and rendered with repo/number/canonical link/base branch/four states (draft, open, merged, closed) and available review/CI/conflict/block signals (None when unavailable). A shared PR keeps one identity per repo#number and is counted once. Reference scenario shows hypershift and release PRs without manual entry; hypershift#10612 is reachable from CNTRLPLANE-5200 (text) and CNTRLPLANE-5276 (dev link). Offline tests use representative mock HTTP (mock_github.py) through the real project covering shared links, branches, four states, limited coverage and multiple evidences. User/operations docs updated; make build/test pass. All 7 approved gates pass (unit 28, integration 5, build, deploy, e2e, functional, design) with no regression to release/scope gates. No git repo in workspace; files left in place for the factory to commit.

  unit: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/github-pr-map/1/checks-1/unit.log)
  integration: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/github-pr-map/1/checks-1/integration.log)
  build: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/github-pr-map/1/checks-1/build.log)
  deploy: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/github-pr-map/1/checks-1/deploy.log)
  e2e: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/github-pr-map/1/checks-1/e2e.log)
  functional: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/github-pr-map/1/checks-1/functional.log)
  design: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/github-pr-map/1/checks-1/design.log)
  makefile: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/github-pr-map/1/checks-1/makefile.log)
