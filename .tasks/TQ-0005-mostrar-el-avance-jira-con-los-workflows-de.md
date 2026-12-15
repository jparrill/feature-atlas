---
id: TQ-0005
title: Mostrar el avance Jira con los workflows de cada tipo de trabajo
status: todo
priority: normal
assignee: coder
labels:
  - factory-1414b04022e183c3230fe0ede51bb510-0-jira-progress
depends_on:
  - TQ-0003
created: 2026-12-15T23:30:49+01:00
updated: 2026-12-15T23:30:49+01:00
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
