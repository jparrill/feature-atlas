# Documentación operativa — Feature Atlas

## Ejecución

La aplicación es un servidor Python (biblioteca estándar) que escucha en
`0.0.0.0:8080`.

```bash
python3 -m app.server
```

El puerto es fijo en 8080. Para ejecutar varios ejemplares usa contenedores
con puertos huésped distintos.

## Almacenamiento persistente

Los datos (release, hitos, referencias, resultados de la última consulta) se
guardan en una base de datos SQLite bajo el directorio indicado por la
variable de entorno `FA_DATA_DIR` (por defecto `/var/lib/feature-atlas`).

- El directorio se crea si no existe.
- En el contenedor, **monta un volumen en `/var/lib/feature-atlas`** para que
  los datos sobrevivan a reinicios y actualizaciones de la imagen:

  ```bash
  docker run -d -p 8080:8080 \
    -v /host/data:/var/lib/feature-atlas \
    feature-atlas
  ```

La base de datos es `feature-atlas.db` dentro de ese directorio.

## Prefijo de aplicación

Todas las rutas (página, recursos estáticos y API) se sirven bajo el prefijo
de aplicación configurado con `FACTORY_APP_PATH`:

```bash
FACTORY_APP_PATH=/portal python3 -m app.server
```

Con el ejemplo anterior:

- Página: `http://host:8080/portal/`
- Estado: `http://host:8080/portal/api/status`
- Estáticos: `http://host:8080/portal/static/app.js`

Si `FACTORY_APP_PATH` está vacío o ausente, la aplicación se sirve en la raíz
(`/`). El prefijo se normaliza: se garantiza la barra inicial y se elimina la
barra final.

`GET api/status` devuelve un estado operativo útil (versión, prefijo,
número de releases, si Jira está configurado y hora de servidor) **sin
exponer datos sensibles**.

## Configuración segura de fuentes

Las consultas a Jira y GitHub se realizan **desde el servidor** con
credenciales de solo lectura configuradas externamente, nunca desde el
navegador:

| Variable | Descripción |
|---|---|
| `JIRA_BASE_URL` | URL base de Jira, p. ej. `https://jira.svc.redhat.com` |
| `JIRA_USER` | Usuario de solo lectura de Jira |
| `JIRA_TOKEN` | Token de solo lectura de Jira |
| `GITHUB_API_URL` | URL base de la API de GitHub, p. ej. `https://api.github.com` |
| `GITHUB_TOKEN` | Token de solo lectura de GitHub |
| `GITHUB_REPOS` | Lista (separada por comas) de repositorios `owner/name` autorizados para la búsqueda |

- Los secretos **no se envían al navegador** ni se incluyen en los registros
  de ejecución: los clientes eliminan las cabeceras de autenticación de todo
  lo que loguean y las respuestas a la API solo contienen resúmenes
  sanitizados.
- Usa siempre credenciales de **solo lectura**; el portal no escribe en Jira
  ni en GitHub.
- Define estas variables en el entorno del proceso o en un gestor de
  secretos; no las escribas en archivos versionados.
- La búsqueda de GitHub se **limita a los repositorios autorizados** en
  `GITHUB_REPOS`. Si la cobertura de la búsqueda es parcial o sin permisos, el
  estado resultante es «no verificable», nunca «ausencia confirmada».

## Build y tests offline

Desde la raíz del repositorio:

```bash
make build   # prepara y valida la aplicación ejecutable (offline)
make test    # ejecuta la suite de tests disponible (offline)
```

`make build` compila los módulos, ejecuta los tests unitarios y comprueba que
los artefactos necesarios (Containerfile, estáticos) están presentes. Todo se
ejecuta sin acceso a la red.

## Containerfile

El `Containerfile` usa una imagen Python disponible localmente (UBI9
python-312), se construye **offline sin descargas**, expone el puerto 8080 y
permite montar el almacenamiento persistente fuera de la imagen
(`/var/lib/feature-atlas`).
