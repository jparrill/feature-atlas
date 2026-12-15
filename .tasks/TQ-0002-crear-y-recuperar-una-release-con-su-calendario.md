---
id: TQ-0002
title: Crear y recuperar una release con su calendario y descubrimiento inicial
status: done
priority: normal
assignee: coder
labels:
  - factory-1414b04022e183c3230fe0ede51bb510-0-release-project
depends_on:
  - TQ-0001
created: 2026-12-15T23:30:49+01:00
updated: 2026-12-16T00:39:00+01:00
---

## Feature purpose

Permitir que el usuario configure una release y vea inmediatamente su planificación y el estado de consulta de sus iniciativas.

## Description

Implementar el primer recorrido ejecutable del portal: formulario, persistencia, consulta inicial de las referencias Jira y cabecera de proyecto. Utilizar Python con biblioteca estándar, SQLite persistente, HTML, CSS y JavaScript servido localmente. El servidor escuchará en el puerto 8080 y respetará FACTORY_APP_PATH. Incorporar desde esta tarjeta el entorno de pruebas offline con fuentes HTTP locales controladas, almacenamiento temporal y Selenium con Chromium y ChromeDriver instalados. Los comandos de gates indicados deben implementarse en el repositorio y ejecutarse desde su raíz. La release y sus fechas siempre procederán del formulario. Branch Cut será inicialmente el deadline; la selección de otros deadlines queda diferida.

## Acceptance criteria

- El usuario puede crear una release indicando nombre o versión, Branch Cut, Feature Freeze y Code Freeze opcionales y uno o varios OCPSTRAT mediante clave o URL de Jira.
- La interfaz indica los errores de fecha, formato y campos obligatorios junto al campo correspondiente. Las referencias equivalentes se normalizan sin duplicarse y únicamente se interpretan referencias de fuentes admitidas.
- Una configuración válida se conserva antes del descubrimiento y sobrevive a reinicios, incluso si Jira está inaccesible.
- La primera apertura muestra la sincronización en curso y después las iniciativas recuperadas con clave, título, estado y enlace canónico, o un error de verificación recuperable con acción de reintento.
- La cabecera muestra la release, Branch Cut, el próximo hito aplicable, días restantes o de retraso y procedencia manual. Los hitos vencidos siguen visibles y no se inventan hitos futuros.
- La página inicial proporciona el control #new-project y, al activarlo, muestra #project-form con el encabezado #project-form-title cuyo texto es «Nueva release», sin crear datos persistentes.
- El servicio, los recursos estáticos, la navegación y GET api/status funcionan bajo un prefijo de aplicación configurable. El endpoint devuelve estado operativo útil sin exponer datos sensibles.
- El Containerfile utiliza una imagen Python disponible localmente, permite construcción offline sin descargas, escucha en 0.0.0.0:8080 y permite montar el almacenamiento persistente fuera de la imagen.
- Las consultas se realizan desde el servidor con credenciales de solo lectura configuradas externamente. Las respuestas al navegador y los registros no contienen secretos.
- Existe un Makefile raíz con make build y make test operativos offline. El build prepara y valida la aplicación ejecutable y el test ejecuta la suite disponible.
- Los gates arrancan la aplicación real con un prefijo no vacío y fuentes locales independientes; Selenium completa la creación, comprueba los resultados visibles y verifica la recuperación tras reinicio. El gate de diseño comprueba jerarquía, etiquetas, navegación por teclado y ausencia de solapamientos en dos anchuras.
- La documentación de usuario explica cómo crear y volver a abrir una release, configurar fechas, corregir referencias y reintentar una consulta. La documentación operativa cubre ejecución, almacenamiento, prefijo y configuración segura de fuentes.

## Quality gates

- unit: `["python3","-m","unittest","tests.test_release"]`
- integration: `["python3","-m","unittest","tests.test_release_http"]`
- build: `["make","build"]`
- deploy: `["python3","-m","checks.deploy"]`
- e2e: `["python3","-m","checks.browser","release"]`
- functional: `["python3","-m","checks.functional","release"]`
- design: `["python3","-m","checks.design","release"]`

---

## Notes

- 2026-12-16T00:39:00+01:00 — Verified commit 3aa48dae177c311e6e2c0d64a56aa11c8718218c
  Vertical slice 'release-project' implemented and verified: portal form creates a release with name/version, Branch Cut (initially the deadline), optional Feature Freeze/Code Freeze and one or more OCPSTRAT Jira references (key or URL). Validation errors render beside fields; equivalent references normalize without duplication; config persists to SQLite before discovery and survives restarts even when Jira is down. First open shows sync-in-progress then recovered initiatives with key, title, status and canonical link, or a recoverable verification error with retry. Header shows release, Branch Cut, next applicable milestone, days remaining/overdue and manual provenance; past milestones stay visible. #new-project toggles #project-form titled 'Nueva release' without persisting data. App, statics and api/status work under a configurable prefix (FACTORY_APP_PATH) on port 8080; status is operational without secrets; Jira queries run server-side with externally configured read-only credentials. Containerfile uses a local Python image, builds offline, listens on 0.0.0.0:8080 with persistent volume mount. Root Makefile has working .PHONY build/test targets; all seven gates pass: unit (20 tests OK), integration (9 tests OK), build, deploy, e2e (Selenium+Chromium full create/verify/restart recovery), functional, and design (hierarchy, labels, keyboard nav, no overlaps at two widths). Offline test environment with controlled local HTTP sources, temp storage, and Selenium/Chromium/ChromeDriver is in place. User and operations docs cover creating/reopening releases, date config, reference correction, retry, execution, storage, prefix and secure source configuration.

  unit: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/release-project/1/checks-2/unit.log)
  integration: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/release-project/1/checks-2/integration.log)
  build: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/release-project/1/checks-2/build.log)
  deploy: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/release-project/1/checks-2/deploy.log)
  e2e: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/release-project/1/checks-2/e2e.log)
  functional: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/release-project/1/checks-2/functional.log)
  design: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/release-project/1/checks-2/design.log)
  makefile: passed (/home/jparrill/.local/state/software-factory-pilot/runs/1414b04022e183c3230fe0ede51bb510/release-project/1/checks-2/makefile.log)
