---
id: TQ-0006
title: Actualizar el mapa automáticamente sin perder datos ante fallos parciales
status: todo
priority: normal
assignee: coder
labels:
  - factory-1414b04022e183c3230fe0ede51bb510-0-live-refresh
depends_on:
  - TQ-0004
created: 2026-12-15T23:30:49+01:00
updated: 2026-12-15T23:30:49+01:00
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
