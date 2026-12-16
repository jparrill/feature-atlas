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

## Integration settings

Open **Configuración** (`/admin/settings` under the application prefix) to
configure the Jira site and account, or GitHub and its allowed repositories.
Both integrations use read-only tokens. The next refresh uses the saved
settings without restarting the server. An empty token field retains the
current token for the same destination and account. Use **Usar entorno** to
remove that integration's saved override and use its environment settings.

The administrator username is `admin`. Set `FA_ADMIN_PASSWORD`, or create
`admin-password` in the data volume with mode `0600`. Use a random password
of at least 24 characters. Until it is provisioned the panel is disabled.
Access the panel over HTTPS or through a private local tunnel. The panel
does not grant access to data from Jira or GitHub: keep the application
endpoint restricted to readers authorized to see the cached results.

The app never returns stored tokens to the browser. The server stores
overrides in `integration-settings.json` with mode `0600`, in the same data
volume as the database. Keep that volume mounted across container
replacements and treat its backups as containing credentials. An anonymous
volume created from the Containerfile alone does not carry data to a new
container.

Jira Cloud (`https://redhat.atlassian.net`) and the legacy Red Hat Jira site
are selectable in the panel. Use a Jira credential supported by the selected
site's Basic authentication. GitHub panel settings use `https://api.github.com`;
the environment still supports an operator-supplied API endpoint. The app
queries only the configured `owner/name` repositories and reports incomplete
search coverage as unverified.

| Environment fallback | Purpose |
|---|---|
| `JIRA_BASE_URL` | Jira site URL |
| `JIRA_USER` | Jira read-only account |
| `JIRA_TOKEN` | Jira read-only token |
| `GITHUB_API_URL` | GitHub API URL |
| `GITHUB_TOKEN` | GitHub read-only token |
| `GITHUB_REPOS` | Comma-separated list of allowed `owner/name` repositories |

## Actualización y frescura

El servicio mantiene cada proyecto actualizado con un coordinador por
proyecto que consulta Jira y GitHub de forma independiente y persiste el
último estado válido de cada fuente (spec §4.12–4.14).

| Variable | Descripción | Por defecto |
|---|---|---|
| `FA_REFRESH_CADENCE` | Cadencia (en segundos) de la actualización periódica en segundo plano. | `1500` (25 minutos) |
| `FA_FRESH_WINDOW` | Ventana de frescura (en segundos): por debajo de este umbral un proyecto se considera vigente y no se reactualiza al abrirlo. | `3600` (1 hora) |

- **Arranque:** se encolan los proyectos nunca sincronizados o cuya última
  consulta satisfactoria exceda la ventana de frescura; los vigentes no se
  tocan.
- **Apertura:** un proyecto vigente se sirve de inmediato; un proyecto
  antiguo muestra el último mapa válido y lanza una actualización en segundo
  plano.
- **Persistencia por fuente:** cada fuente (Jira, GitHub) guarda su última
  consulta satisfactoria, su error actual y su cobertura. Si una fuente
  falla, los datos de la otra se actualizan y los de la que falló se
  conservan con su timestamp original y una advertencia. Sin datos previos,
  se preserva la configuración y se ofrece reintento.
- **Deduplicación:** las solicitudes simultáneas (manual o programada) no
  ejecutan dos sincronizaciones a la vez para el mismo proyecto; una
  incorporación tardía se recoge en la ejecución en curso o en la siguiente.
- **Reconciliación segura:** una relación descubierta solo se retira cuando
  una consulta completa y satisfactoria confirma su desaparición; una página
  incompleta, un error de permisos o un límite de peticiones conserva las
  evidencias afectadas e indica cobertura incompleta.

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

El `Containerfile` usa una imagen Python disponible localmente
(`docker.io/library/python:3.12-slim`), se construye **offline sin descargas**, expone el puerto 8080 y
permite montar el almacenamiento persistente fuera de la imagen
(`/var/lib/feature-atlas`).
