---
id: TQ-0005
title: Mostrar el avance Jira con los workflows de cada tipo de trabajo
status: done
priority: normal
assignee: coder
labels:
  - factory-1414b04022e183c3230fe0ede51bb510-0-jira-progress
depends_on:
  - TQ-0003
created: 2026-12-15T23:30:49+01:00
updated: 2026-12-16T04:10:42+01:00
---

## Feature purpose

Proporcionar un indicador de avance interpretable que dependa exclusivamente de Jira.

## Description

Aplicar los identificadores y nombres de workflow comprobados a los indicadores del proyecto y a los estados propios de los nodos. Como supuesto provisional sujeto a revisión humana, utilizar tareas hoja únicas para el porcentaje global y separar la finalización propia de épicas e iniciativas. La exclusión de trabajo cancelado o descartado solo se aplicará cuando exista una regla identificable y aprobada. Los tipos adicionales sin regla permanecerán explícitamente pendientes de clasificación.

## Acceptance criteria

- Las historias y tareas se consideran completadas exclusivamente en Closed. Done y Verified no completan una historia.
- Las épicas se consideran completadas en Dev Complete, Testing, Release Pending o Closed. Los OCPSTRAT se consideran completados en Release Pending o Closed.
- Los OCPBUGS se consideran completados en Done o Verified utilizando el workflow correspondiente.
- Cada indicador muestra completados, total y porcentaje, con una explicación del conjunto computado. Los estados propios de épicas e iniciativas son distinguibles del avance de sus descendientes.
- Las tareas compartidas se cuentan una sola vez en un agregado común. Los enlaces relacionados y las dependencias externas no alteran el porcentaje por sí solos.
- Los tipos y estados desconocidos quedan señalados para revisión y no se clasifican silenciosamente como completados.
- Cuando no hay tareas computables se muestra el estado «Sin tareas computables» conforme al supuesto provisional, sin inventar un porcentaje.
- Los escenarios controlados comprueban numeradores, denominadores y porcentajes esperados para workflows mixtos y rutas duplicadas. Los datos ajenos a Jira no intervienen en el cálculo.
- La documentación de usuario describe las reglas por tipo, el denominador aplicado, sus limitaciones y el tratamiento del trabajo sin clasificar. Los objetivos make build y make test permanecen actualizados.

## Quality gates

- unit: `["python3","-m","unittest","tests.test_progress"]`
- integration: `["python3","-m","unittest","tests.test_progress_http"]`
- build: `["make","build"]`
- deploy: `["python3","-m","checks.deploy"]`
- e2e: `["python3","-m","checks.browser","progress"]`
- functional: `["python3","-m","checks.functional","progress"]`
- design: `["python3","-m","checks.design","progress"]`

---

## Notes

- 2026-12-16T04:10:42+01:00 — Verified commit 59c3273632227426b861ff05911a44211b698e86
  Implemented the jira-progress vertical slice: a Jira-only progress indicator in the Feature Atlas. New pure domain module app/progress.py applies the verified per-type completion rules (Story/Task: Closed only; Epic: Dev Complete/Testing/Release Pending/Closed; OCPSTRAT/Feature: Release Pending/Closed; OCPBUGS/Bug: Done/Verified), computes the provisional global percentage over unique leaf tasks, separates the own completion state of epics and initiatives from their descendants, flags unknown types/statuses for review (never silently completed), and returns the 'Sin tareas computables' state when there are no leaf tasks. Progress is wired into /api/projects via build_project_data (refresh_project and _projects pass it), and rendered in the frontend (progress section in the page, renderProgress in app.js, progress styles in app.css). Covered by unit tests (tests/test_progress.py, 17), integration tests over the real HTTP server (tests/test_progress_http.py, 5), and gate scenarios: functional (run_progress verifies numerators/denominators/percentages for a mixed-workflow graph, the own-state separation, and review flagging for an unknown type), browser E2E (run_progress verifies the rendered section), and design (progress scenario accepted). User-facing docs updated: docs/user-guide.md gains an 'Avance Jira' section (rules per type, the leaf-task denominator as a provisional assumption, unclassified/cancelled work, the no-tasks state, limitations) and README.md lists the progress gates. All 109 tests pass and all 7 approved gates (unit, integration, build, deploy, e2e, functional, design) pass. make build and make test remain working. Files left in place for the supervisor to commit; no Git commit made.

  unit: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/jira-progress/1/checks-1/unit.log)
  integration: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/jira-progress/1/checks-1/integration.log)
  build: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/jira-progress/1/checks-1/build.log)
  deploy: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/jira-progress/1/checks-1/deploy.log)
  e2e: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/jira-progress/1/checks-1/e2e.log)
  functional: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/jira-progress/1/checks-1/functional.log)
  design: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/jira-progress/1/checks-1/design.log)
  makefile: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/jira-progress/1/checks-1/makefile.log)
