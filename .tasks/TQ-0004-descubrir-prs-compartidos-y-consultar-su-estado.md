---
id: TQ-0004
title: Descubrir PRs compartidos y consultar su estado desde el mapa
status: todo
priority: normal
assignee: coder
labels:
  - factory-1414b04022e183c3230fe0ede51bb510-0-github-pr-map
depends_on:
  - TQ-0003
created: 2026-12-15T23:30:49+01:00
updated: 2026-12-15T23:30:49+01:00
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
