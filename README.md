# Feature Atlas

Portal interno para descubrir y supervisar el trabajo asociado a una release
de OpenShift a partir de referencias de Jira.

## Estado

Primer recorrido ejecutable: crear y recuperar una release con su calendario,
descubrimiento del alcance Jira, indicador de avance basado exclusivamente en
Jira (spec §6.1), integración de GitHub (PRs asociados, su estado, procedencia
y cobertura) y actualización en vivo (actualización en segundo plano al abrir,
cadencia periódica configurable, actualización manual, fallos parciales
independientes por fuente y reconciliación segura, spec §4.12–4.14).

## Puesta en marcha

```bash
python3 -m app.server            # escucha en 0.0.0.0:8080
```

Ver la [guía del usuario](docs/user-guide.md) para crear una release y la
[documentación operativa](docs/operations.md) para ejecución, almacenamiento,
prefijo y configuración segura de fuentes.

## Build y tests (offline)

```bash
make build   # prepara y valida la aplicación ejecutable
make test    # ejecuta la suite de tests
```

## Gates

Los gates se ejecutan desde la raíz del repositorio. El escenario
`pull-requests` cubre la integración de GitHub (TQ-0004) y el escenario
`progress` cubre el avance Jira (jira-progress):

| Gate | pull-requests | progress | refresh |
|---|---|---|---|
| unit | `python3 -m unittest tests.test_pr_associations` | `python3 -m unittest tests.test_progress` | `python3 -m unittest tests.test_refresh` |
| integration | `python3 -m unittest tests.test_github_http` | `python3 -m unittest tests.test_progress_http` | `python3 -m unittest tests.test_refresh_http` |
| build | `make build` | `make build` | `make build` |
| deploy | `python3 -m checks.deploy` | `python3 -m checks.deploy` | `python3 -m checks.deploy` |
| e2e | `python3 -m checks.browser pull-requests` | `python3 -m checks.browser progress` | `python3 -m checks.browser refresh` |
| functional | `python3 -m checks.functional pull-requests` | `python3 -m checks.functional progress` | `python3 -m checks.functional refresh` |
| design | `python3 -m checks.design pull-requests` | `python3 -m checks.design progress` | `python3 -m checks.design refresh` |
