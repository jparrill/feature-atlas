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

## Mapa del trabajo y navegación

Tras el descubrimiento, la sección **Mapa del trabajo** muestra el grafo
descubierto como un árbol expandible:

- Cada **issue** muestra su **clave** (enlace canónico a Jira, siempre
  independiente de la acción de expandir), **título**, **tipo**, **estado** y
  sus **objetivos de release** disponibles.
- Las ramas se **expanden** y **contraen** con el control ▸/▾ junto a cada
  nodo. Expandir un nodo no modifica los datos; solo revela su rama.
- Los **descendientes de la jerarquía formal** de Jira (hijos de una
  iniciativa o épica) se anidan bajo su padre y forman parte del **alcance**.
- Los **enlaces relacionados** (documentación, relaciones genéricas,
  divisiones) se muestran junto al nodo de alcance al que se refieren, pero
  **no entran en el alcance** salvo incorporación manual.
- Los **bloqueos externos** se muestran sobre el elemento afectado con su
  dirección, estado y motivo. Un ticket que bloquea a otro no equivale a uno
  bloqueado por él, y una relación genérica o inversa **no** se presenta como
  bloqueo entrante.
- La línea de recuentos muestra el total del **alcance** y el de
  **relacionados** (fuera de alcance). Cada issue se cuenta **una sola vez**
  en los totales comunes, aunque se alcance por varias rutas.

## Ampliar el alcance de una release existente

Una vez creado el proyecto, la sección **Ampliar el alcance** permite
incorporar trabajo nuevo sin recrear el proyecto:

- **Otra iniciativa (OCPSTRAT)**: se añade como raíz adicional del mapa.
- **Épica**: se incorpora directamente y se descubre su jerarquía.
- **Bug**: se incorpora directamente; si además es descendiente de una épica
  del proyecto, conserva una única identidad y se cuenta una sola vez.
- **Incorporar ticket relacionado al alcance**: convierte un ticket que antes
  era solo «relacionado» en elemento de alcance explícito.

Cada operación normaliza la referencia, registra la pertenencia manual y
**inicia su propio descubrimiento** integrando el resultado en el mapa
existente, sin perder asociaciones anteriores.

## Relaciones excluidas del alcance

No todo lo que aparece en el mapa forma parte del trabajo contabilizado:

| Evidencia | Presentación | Cuenta en el alcance |
|---|---|---|
| Referencia introducida directamente | Raíz | Sí |
| Descendiente de la jerarquía formal Jira | Hijo | Sí |
| Épica de documentación vinculada | Relacionado | No, salvo incorporación manual |
| Relación genérica (`relates to`) | Relacionado | No, salvo incorporación manual |
| Dependencia externa (`blocks` / `is blocked by`) | Bloqueo dirigido | No |
| Compartir release Jira con el proyecto | Contexto | No por sí solo |
| Incorporación manual | Alcance explícito | Sí |

Compartir una release Jira con el proyecto o tener una relación genérica no
incorpora automáticamente un ticket: la pertenencia requiere jerarquía formal
o una decisión manual.

## Discrepancias de release

La release configurada en el portal es **independiente** de los objetivos
registrados en Jira: una actualización de Jira nunca modifica la release del
proyecto. Para cada issue se evalúan sus objetivos de release y se presenta:

- **Objetivo compatible**: incluye la release del proyecto.
- **Objetivo ausente**: la consulta fue completa y el issue no tiene objetivo.
- **Discrepancia de release**: tiene objetivos que no incluyen la release del
  proyecto.
- **Múltiples objetivos**: se muestran todos y se indica si incluyen el
  objetivo del proyecto.
- **Objetivo no verificable**: el objetivo no pudo consultarse (campo ausente,
  permisos o respuesta parcial). No se presenta como ausencia confirmada.
