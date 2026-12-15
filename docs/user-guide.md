# Guía del usuario — Feature Atlas

Feature Atlas es un portal interno para configurar una release de OCP y
supervisar el trabajo asociado a partir de referencias de Jira.

## Crear una release

1. Abre la página inicial del portal.
2. Pulsa **Nueva release** (control `#new-project`). Se muestra el formulario
   `#project-form` con el encabezado «Nueva release». Abrir el formulario no
   crea ningún dato persistente.
3. Rellena los campos:
   - **Nombre o versión de la release** (obligatorio): por ejemplo `OCP 4.19`.
   - **Branch Cut** (obligatorio): fecha límite inicial de la release, en
     formato `AAAA-MM-DD`.
   - **Feature Freeze** y **Code Freeze** (opcionales): fechas adicionales de
     hito cuando estén disponibles.
   - **OCPSTRAT** (obligatorio, uno o varios): claves o URLs de Jira, una por
     línea. Se aceptan claves como `OCPSTRAT-4135` y URLs como
     `https://jira.svc.redhat.com/browse/OCPSTRAT-4135`.
4. Pulsa **Crear release**.

### Errores de validación

Los errores de fecha, formato o campos obligatorios se muestran **junto al
campo correspondiente**, sin enviar el formulario si hay errores:

- Campo vacío obligatorio → «…es obligatorio».
- Fecha mal formada → «Fecha no válida (formato AAAA-MM-DD)».
- Referencia con formato incorrecto o de una fuente no admitida → mensaje en
  el campo de referencias.

### Referencias equivalentes

Una clave y su URL canónica son la misma referencia: se **normalizan sin
duplicarse**. Solo se interpretan referencias de fuentes admitidas (Jira);
cualquier otro origen se rechaza con un mensaje junto al campo.

## Volver a abrir una release

La configuración de la release se guarda **antes** de iniciar la consulta a
Jira, por lo que sobrevive a reinicios del servicio, incluso si Jira estaba
inaccesible en el momento de crearla. Al volver a abrir el portal verás la
release configurada con su calendario e iniciativas.

## Configurar fechas

Las fechas de hito (Branch Cut, Feature Freeze, Code Freeze) son siempre
manuales: el portal no las deduce de Jira ni de ningún calendario externo.
Branch Cut se utiliza como fecha límite inicial.

## Cabecera de la release

La cabecera muestra:

- La release (nombre o versión).
- La fecha de Branch Cut (fecha límite).
- El **próximo hito aplicable** configurado.
- Los **días restantes** hasta el hito, o los **días de retraso** si ha
  vencido.
- La **procedencia manual** de las fechas.

Los hitos vencidos siguen siendo visibles (marcados como vencidos). El portal
**no inventa hitos futuros**: solo se muestran fechas configuradas.

## Reintentar una consulta

Si la consulta inicial a Jira falla (fuente inaccesible, error de red, etc.),
la interfaz muestra un **error de verificación recuperable** con un botón
**Reintentar consulta**. Al pulsarlo se vuelve a consultar Jira sin perder la
configuración de la release. Mientras la consulta está en curso se muestra el
estado «Sincronización en curso…».

## Iniciativas recuperadas

Tras una consulta satisfactoria se listan las iniciativas (OCPSTRAT) con:

- **Clave** (enlace canónico a Jira).
- **Título** del issue.
- **Estado** en Jira.
