---
id: TQ-0003
title: Explorar el alcance Jira y ampliar una release existente
status: todo
priority: normal
assignee: coder
labels:
  - factory-1414b04022e183c3230fe0ede51bb510-0-jira-scope-map
depends_on:
  - TQ-0002
created: 2026-12-15T23:30:49+01:00
updated: 2026-12-15T23:30:49+01:00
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
