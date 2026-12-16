---
id: TQ-0003
title: Explorar el alcance Jira y ampliar una release existente
status: done
priority: normal
assignee: coder
labels:
  - factory-1414b04022e183c3230fe0ede51bb510-0-jira-scope-map
depends_on:
  - TQ-0002
created: 2026-12-15T23:30:49+01:00
updated: 2026-12-16T02:12:23+01:00
---

## Feature purpose

Descubrir la jerarquía real de las iniciativas y distinguir el trabajo incluido de los enlaces relacionados y los bloqueos externos.

## Description

Extender el descubrimiento inicial hasta obtener la jerarquía Jira, las relaciones explícitas, las dependencias dirigidas y los objetivos de release. Presentar un mapa expandible conforme a los patrones del prototipo. Permitir añadir OCPSTRAT, épicas, bugs y tickets relacionados al proyecto existente. Conservar identidades compartidas y pertenencias manuales independientes del descubrimiento. Utilizar los campos contrastados en la revisión del dominio y mantener como no verificable cualquier dato sin cobertura suficiente.

## Acceptance criteria

- Partiendo únicamente de OCPSTRAT-4135, el escenario controlado descubre CNTRLPLANE-5197 y las seis tareas de referencia sin introducirlas individualmente. Otra iniciativa con identificadores diferentes funciona mediante las mismas reglas.
- OSDOCS-24798 aparece como documentación relacionada y queda fuera de los totales iniciales. Compartir release o tener una relación genérica tampoco incorpora automáticamente un ticket.
- Un bloqueo externo muestra su dirección, estado y motivo sin aumentar el alcance. Una relación genérica o inversa no se presenta como bloqueo entrante.
- El usuario puede añadir otra iniciativa, una épica y un bug directamente, así como incorporar un ticket relacionado al alcance. Cada operación inicia su descubrimiento sin recrear el proyecto.
- Una incorporación manual persiste tras actualizar y reiniciar. Un bug alcanzado como raíz y como descendiente conserva ambas rutas y una única identidad en los totales comunes.
- El mapa admite expansión, contracción y acceso directo a iniciativas. Las relaciones compartidas y los ciclos no provocan expansiones infinitas ni duplicación de cómputos.
- Cada issue muestra clave, título, estado, objetivos disponibles y un enlace canónico independiente de la acción de expansión.
- Los objetivos de épicas distinguen compatibilidad, ausencia confirmada, discrepancia, múltiples valores e imposibilidad de verificación. Una actualización de Jira no modifica la release configurada.
- Las verificaciones offline comparan el mapa y los recuentos públicos con expectativas independientes, incluyendo jerarquías distintas del ejemplo, dependencias inversas y referencias repetidas.
- La documentación de usuario explica la navegación, la ampliación de alcance, las relaciones excluidas y las discrepancias de release. Los objetivos make build y make test permanecen actualizados.

## Quality gates

- unit: `["python3","-m","unittest","tests.test_scope"]`
- integration: `["python3","-m","unittest","tests.test_jira_http"]`
- build: `["make","build"]`
- deploy: `["python3","-m","checks.deploy"]`
- e2e: `["python3","-m","checks.browser","scope"]`
- functional: `["python3","-m","checks.functional","scope"]`
- design: `["python3","-m","checks.design","scope"]`

---

## Notes

- 2026-12-16T02:09:02+01:00 — todo attempt 1:
  context deadline exceeded
- 2026-12-16T02:12:23+01:00 — Verified commit eba62985c7c9d3df109a0874b397254a85c03eca
  Resumed from the recovered implementation; no edits were required. Verified all approved gates offline: python3 -m unittest tests.test_scope (18 OK), tests.test_jira_http (7 OK), make build (build OK), python3 -m checks.deploy (deploy OK), checks.browser scope (browser OK), checks.functional scope (functional OK), checks.design scope (design OK). The existing app implements Jira scope discovery (hierarchy from OCPSTRAT-4135 including CNTRLPLANE-5197 and the six reference tasks, related links like OSDOCS-24798 excluded from totals, external blockers with direction/state/reason, manual additions of initiatives/epics/bugs/related tickets with discovery per addition, shared identities and manual memberships independent of discovery, expandable/collapsible map with canonical links, epics goal states including unverifiable, release not mutated by Jira updates, and offline verifications of maps and public counts). Makefile has working .PHONY build and test targets and user documentation covers navigation, scope extension, excluded relations, and release discrepancies.

  unit: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/jira-scope-map/2/checks-1/unit.log)
  integration: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/jira-scope-map/2/checks-1/integration.log)
  build: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/jira-scope-map/2/checks-1/build.log)
  deploy: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/jira-scope-map/2/checks-1/deploy.log)
  e2e: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/jira-scope-map/2/checks-1/e2e.log)
  functional: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/jira-scope-map/2/checks-1/functional.log)
  design: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/jira-scope-map/2/checks-1/design.log)
  makefile: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/jira-scope-map/2/checks-1/makefile.log)
