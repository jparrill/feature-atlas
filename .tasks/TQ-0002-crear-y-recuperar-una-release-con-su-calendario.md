---
id: TQ-0002
title: Crear y recuperar una release con su calendario y descubrimiento inicial
status: todo
priority: normal
assignee: coder
labels:
  - factory-1414b04022e183c3230fe0ede51bb510-0-release-project
depends_on:
  - TQ-0001
created: 2026-12-15T23:30:49+01:00
updated: 2026-12-15T23:30:49+01:00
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
