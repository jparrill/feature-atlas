---
id: TQ-0009
title: 'Bug: Al crear una release, falla el detector de links en el text box'
status: blocked
priority: normal
assignee: coder
labels:
  - factory-1414b04022e183c3230fe0ede51bb510-0-follow-up-101
  - needs-user
created: 2026-12-16T10:15:22+01:00
updated: 2026-12-16T10:16:50+01:00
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
