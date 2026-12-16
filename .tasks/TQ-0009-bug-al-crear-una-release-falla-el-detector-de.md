---
id: TQ-0009
title: 'Bug: Al crear una release, falla el detector de links en el text box'
status: done
priority: normal
assignee: coder
labels:
  - factory-1414b04022e183c3230fe0ede51bb510-0-follow-up-101
created: 2026-12-16T10:15:22+01:00
updated: 2026-12-16T11:23:15+01:00
---

## Feature purpose

Cuando agrego una serie de links al text box del formulario inicial, falla y me da el error:

Fuente no admitida: solo se aceptan referencias de Jira admitidas

Mientras que los links agregados son:
https://redhat.atlassian.net/browse/OCPSTRAT-4135
https://redhat.atlassian.net/browse/OCPSTRAT-3926
https://redhat.atlassian.net/browse/OCPSTRAT-3955
https://redhat.atlassian.net/browse/OCPSTRAT-2180
https://redhat.atlassian.net/browse/OCPSTRAT-3951
https://redhat.atlassian.net/browse/OCPSTRAT-4071
https://redhat.atlassian.net/browse/OCPSTRAT-4009
https://redhat.atlassian.net/browse/OCPSTRAT-3679
https://redhat.atlassian.net/browse/OCPSTRAT-3150
https://redhat.atlassian.net/browse/OCPSTRAT-3232
https://redhat.atlassian.net/browse/OCPSTRAT-3968

## Description

Esos son links validos, ademas de que deberian pasar la validacion del formulario, tienen que estar cubierto a nivel de test unitario

## Acceptance criteria

- validacion frontend via playwright

## Quality gates

- unit: `["make","test"]`
- integration: `["python3","-m","unittest","tests.test_delivery_http"]`
- build: `["make","build"]`
- deploy: `["python3","-m","checks.deploy"]`
- e2e: `["python3","-m","checks.browser","mvp"]`
- functional: `["python3","-m","checks.functional","mvp"]`
- design: `["python3","-m","checks.design","mvp"]`

---

## Notes

- 2026-12-16T10:15:23+01:00 — blocked attempt 0: needs-user
  The card differs from the approved plan. Restore its approved content or revise the design before resuming.
- 2026-12-16T10:16:49+01:00 — todo attempt 0: needs-user
  No difiere del plan inicial. El plan inicial era que tu podias pasarle identificadores de Jira o URLs completas, cuando le paso esas URLs falla y son URLs licitas
- 2026-12-16T10:38:54+01:00 — blocked attempt 0: needs-architect
  The card differs from the approved plan. Restore its approved content or revise the design before resuming.
- 2026-12-16T10:39:15+01:00 — todo attempt 0:
  Devolver follow-up-101 al coder. Admitir redhat.atlassian.net como host Jira válido, conservando el host existente, la normalización por clave, la deduplicación y el rechazo de fuentes no autorizadas. Añadir pruebas unitarias con las once URLs del ticket y una prueba Playwright que las introduzca juntas en el formulario y confirme la creación con las once referencias. Conservar los siete gates originales, incluido el E2E Selenium existente, sin sustituir el requisito de Playwright. No requiere rediseño ni nueva aprobación.
- 2026-12-16T10:39:39+01:00 — Architect review of attempt 0
  Return follow-up-101 to the coder after the Factory integrity recheck. Accept redhat.atlassian.net as an additional trusted Jira host, preserving existing URLs, key normalization, deduplication and rejection of unauthorized sources. Add unit coverage for all eleven reported URLs and a Playwright regression that pastes them together into the initial form and verifies creation with eleven distinct references. Retain all seven original gates, including the existing browser E2E check. No redesign or further human approval is required.

  the integration HEAD no longer matches the last verified commit
- 2026-12-16T10:44:16+01:00 — todo attempt 0:
  Devolver follow-up-101 al coder. En app/release.py, admitir redhat.atlassian.net como host Jira adicional, conservando el host actual, la normalización por clave, la deduplicación y el rechazo de fuentes no autorizadas. Añadir pruebas unitarias para las once URLs y una regresión Playwright que las pegue juntas en el formulario y confirme la creación con once referencias distintas. Mantener los siete gates originales, incluido el E2E Selenium existente.
- 2026-12-16T11:05:49+01:00 — blocked attempt 1: needs-architect
  ticket did not pass after 3 attempt(s); checkpoint: /home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/follow-up-101/1/candidate; last result: invalid final JSON: invalid character 'A' looking for beginning of value
- 2026-12-16T11:06:24+01:00 — todo attempt 1:
  Devolver TQ-0009 al coder. Aceptar redhat.atlassian.net como host Jira autorizado, conservando el host anterior, la normalización, la deduplicación y el rechazo de fuentes ajenas. Cubrir las once URLs mediante pruebas unitarias y una prueba Playwright que envíe el bloque multilínea desde el formulario y compruebe la creación con once referencias distintas. Mantener los siete checks originales. Entregar el resultado del worker exclusivamente como JSON válido. No requiere rediseño ni otra consulta al usuario.
- 2026-12-16T11:15:55+01:00 — blocked attempt 2: needs-architect
  ticket did not pass after 3 attempt(s); checkpoint: /home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/follow-up-101/2/candidate; last result: invalid final JSON: invalid character 'A' looking for beginning of value
- 2026-12-16T11:16:32+01:00 — todo attempt 2:
  Devolver TQ-0009 al coder. Conservar la corrección del host Jira adicional, la normalización por clave, la deduplicación y el rechazo de fuentes ajenas. Mantener las pruebas unitarias de las once URLs y añadir una regresión Playwright real que pegue el bloque multilínea en el formulario y confirme la creación con once referencias distintas. Conservar y ejecutar los siete gates originales, incluido el E2E Selenium existente. El worker debe devolver exclusivamente un objeto JSON válido conforme a su contrato. No requiere rediseño ni nueva aprobación.
- 2026-12-16T11:23:15+01:00 — Verified commit ec6ed87c24526cc2e415ea25bf2c5e78e33cd624
  The recovered implementation already satisfies TQ-0009/follow-up-101: app/release.py admits both jira.svc.redhat.com and redhat.atlassian.net hosts, normalizes references by key with deduplication, and rejects foreign sources. The 11 unit tests covering the ticket's redhat.atlassian.net URLs and the Playwright regression (multilínea block pasted into the form, creation confirmed with 11 distinct references) are present. All 7 approved gates pass against the existing files: make test (174 tests OK), python3 -m unittest tests.test_delivery_http (9 OK), make build (build OK), python3 -m checks.deploy (deploy OK), python3 -m checks.browser mvp (browser OK), python3 -m checks.functional mvp (functional OK), python3 -m checks.design mvp (design OK). No edits were required; files left in place.

  unit: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/follow-up-101/3/checks-1/unit.log)
  integration: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/follow-up-101/3/checks-1/integration.log)
  build: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/follow-up-101/3/checks-1/build.log)
  deploy: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/follow-up-101/3/checks-1/deploy.log)
  e2e: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/follow-up-101/3/checks-1/e2e.log)
  functional: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/follow-up-101/3/checks-1/functional.log)
  design: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/follow-up-101/3/checks-1/design.log)
  makefile: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/follow-up-101/3/checks-1/makefile.log)
