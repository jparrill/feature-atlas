# Feature Atlas

Portal interno para descubrir y supervisar el trabajo asociado a una release
de OpenShift a partir de referencias de Jira.

## Estado

Primer recorrido ejecutable: crear y recuperar una release con su calendario,
descubrimiento del alcance Jira e integración de GitHub (PRs asociados, su
estado, procedencia y cobertura).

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
`pull-requests` cubre la integración de GitHub (TQ-0004):

| Gate | Comando |
|---|---|
| unit | `python3 -m unittest tests.test_pr_associations` |
| integration | `python3 -m unittest tests.test_github_http` |
| build | `make build` |
| deploy | `python3 -m checks.deploy` |
| e2e | `python3 -m checks.browser pull-requests` |
| functional | `python3 -m checks.functional pull-requests` |
| design | `python3 -m checks.design pull-requests` |
