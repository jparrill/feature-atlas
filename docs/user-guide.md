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

## Mantener el mapa actualizado

El portal actualiza el proyecto de forma automática y también te deja
verificarlo manualmente. No es necesario reimportar, editar ni redesplegar
para ver los cambios de Jira o GitHub: la vista abierta refleja los
resultados nuevos al terminar cada actualización.

### Actualización manual

En la vista del proyecto, el botón **Actualizar** solicita una
sincronización inmediata. Si ya hay una actualización en curso, la solicitud
se **agrupa** con ella: no se ejecutan dos sincronizaciones a la vez para el
mismo proyecto. Una referencia que añadas durante una actualización se
procesará en esa misma ejecución o en la siguiente, sin perder la
incorporación.

### Estados de frescura

Bajo «Mapa del trabajo» se muestra la frescura de cada fuente por
separado (Jira y GitHub): la **última consulta satisfactoria**, si está
**al día**, **antiguo** o sin verificar, y el **motivo del fallo** cuando
esté disponible. El estado global solo es satisfactorio cuando todas las
fuentes relevantes están al día; si alguna permanece antigua o sin
verificar, el estado global lo indica (p. ej. «Datos antiguos» o
«Actualización parcial»).

### Fallos y recuperación

- **GitHub cae y Jira responde:** Jira se actualiza; los PRs anteriores
  permanecen visibles con su timestamp original y una advertencia de
  antigüedad.
- **Jira cae y GitHub responde:** se conserva la jerarquía Jira anterior y
  se actualizan los PRs verificables.
- **Ambas caen con datos previos:** se conserva el último mapa válido y
  ambas fuentes aparecen desactualizadas.
- **Primera sincronización sin datos:** se muestra el fallo, la fuente
  afectada y el botón **Reintentar consulta** para volver a actualizar.
- **Recuperación:** cuando una fuente vuelve a responder, sus datos y su
  timestamp se actualizan y desaparece su advertencia.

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

## PRs asociados y su estado

Tras el descubrimiento, el mapa muestra los **pull requests** asociados a cada
ticket, descubiertos desde el servidor mediante consultas de solo lectura a
GitHub, sin que el navegador exponga credenciales.

### Cómo se descubre un PR

Un PR se asocia a un ticket por dos vías, conservando su procedencia:

- **Enlace explícito** (procedencia `dev_link`): el ticket registra un enlace de
  desarrollo a ese PR en Jira.
- **Referencia textual** (procedencia `descubierta por texto`): el título o la
  descripción del PR contiene la clave exacta del ticket. La coincidencia se
  hace respetando los límites exactos de la clave: `CNTRLPLANE-520` no
  coincide con `CNTRLPLANE-5200`, y viceversa.

Una coincidencia textual aporta **evidencia** de asociación, pero no
determina por sí sola que el PR sea obligatorio para la entrega. Cuando un PR
se asocia a varios tickets, conserva una única identidad (repositorio +
número) y se cuenta una sola vez en el agregado común, aunque se consulte
desde cada uno de ellos.

### Qué muestra cada PR

Cada PR presenta:

- **Repositorio** y **número**, con su **enlace canónico** a GitHub.
- **Rama destino** (`base`) y rama origen.
- **Estado**, diferenciando siempre cuatro valores: **borrador** (draft),
  **abierto**, **fusionado** y **cerrado sin fusionar**.
- **Revisión**, **CI**, **conflictos** y **bloqueos**, solo cuando la
  información está disponible: lo no disponible **no** se presenta como
  satisfactorio.

### Backports

Los backports se presentan como **PRs independientes**, cada uno con su propia
rama destino y su propio estado. Una fusión en una rama que no corresponde a
la release **no** se presenta como entrega de la release.

### Cobertura y estados de asociación

La vista distingue cuatro estados para la asociación de PRs de cada ticket:

| Estado | Significado |
|---|---|
| **Asociación no comprobada** | todavía no se ha consultado GitHub para ese ticket. |
| **Ausencia confirmada** | una consulta satisfactoria y con cobertura suficiente no encontró PRs. |
| **Asociación verificada** | existe evidencia de asociación y se conoce su procedencia. |
| **Asociación no verificable** | la comprobación no pudo completarse (permisos, indisponibilidad, límites o respuesta parcial). |

Una búsqueda **limitada, parcial o sin permisos nunca** se presenta como
ausencia confirmada: se muestra como no verificable, y se conservan los PRs
conocidos con su antigüedad.

### Límites de la búsqueda

La búsqueda de GitHub se limita a los **repositorios autorizados** configurados
para el servicio. Los PRs de repositorios no autorizados no se consultan ni se
muestran. Esta limitación es visible: si la cobertura de la búsqueda es
parcial, el estado resultante es «no verificable», no «ausencia confirmada».

## Entrega por elemento

Además del avance Jira (un porcentaje que depende exclusivamente de Jira), el
portal muestra una **condición de entrega** **por elemento**, independiente del
avance y sin introducir un segundo porcentaje global de entrega.

La entrega de una historia o tarea que requiere desarrollo exige **ambas**
condiciones:

1. El estado Jira es su estado de finalización (`Closed` para historias y
   tareas; `Done` o `Verified` para los bugs OCPBUGS, con su propio
   workflow).
2. Todos los PRs necesarios para la release están fusionados en destinos
   válidos para ella.

### Estados de entrega

| Estado | Significado |
|---|---|
| **entregada** | Jira completado y todos los PRs necesarios fusionados en destinos válidos. |
| **terminada (sin PR)** | Tarea completada en Jira que legítimamente no requiere PR (consulta completa sin PRs). No se exige ninguna marca manual. |
| **pendiente de Jira** | Los PRs necesarios están fusionados pero el estado Jira todavía no es de finalización. |
| **entrega pendiente** | Jira completado pero algún PR necesario sigue abierto, en borrador o cerrado sin fusionar; se identifica el PR concreto. |
| **backport pendiente** | Falta fusionar un PR necesario en la rama de release correspondiente. |
| **rama incompatible** | La fusión solo se produjo en una rama que no corresponde a la release objetivo. |
| **no verificable** | No hay evidencia suficiente para acreditar la entrega: no se puede determinar la necesidad de un PR, la legitimidad de una tarea sin PR, o la correspondencia release-rama. El estado Jira permanece visible. |

### Qué convierte en «no verificable»

- **Una referencia textual por sí sola no convierte un PR en obligatorio.**
  La asociación (textual o por enlace explícito) es evidencia de una
  relación, no una decisión de necesidad.
- **Una consulta vacía o fallida no demuestra que una tarea no necesita
  PR.** Solo una consulta completa y con cobertura suficiente que no
  encuentre PRs acredita que el trabajo es legítimamente sin PR.
- **Sin evidencia de correspondencia release-rama** no se establece un
  destino válido: una fusión en un destino no contrastado no acredita
  entrega.

Estas reglas (necesidad de PR, tareas sin PR y correspondencia release-rama)
están **respaldadas por la revisión del dominio** y permanecen
**provisionales, sujetas a revisión humana** donde falte evidencia (decisiones
diferidas D-04, D-05, D-06). La aplicación solo aplica la evidencia que se le
proporciona y reporta «no verificable» donde esa evidencia falta; nunca
afirma una entrega sin ella.

### Correspondencia release-rama (configurable)

La correspondencia entre la release configurada y las ramas destino válidas
se proporciona mediante la variable de entorno
`FA_BRANCH_CORRESPONDENCE` (JSON: `{"repositorio": {"release": "rama"}}`).
Mientras no se establezca, los destinos no se clasifican como válidos y la
entrega cae en «no verificable» cuando es necesario.

## Filtros de atención

La vista incluye tres filtros que localizan rápidamente el trabajo que
requiere atención. Cada resultado **conserva el contexto jerárquico**
(iniciativa › épica › ticket) y permite volver al mapa completo: los filtros
son vistas puras y **no modifican el alcance persistente** del proyecto.

| Filtro | Devuelve |
|---|---|
| **Objetivos ausentes** | Solo las ausencias **comprobadas**: una consulta completa que no encontró objetivo. No incluye discrepancias, múltiples objetivos ni objetivos no verificables. |
| **Bloqueados** | Elementos con bloqueos conocidos, incluyendo dependencias externas que los bloquean. |
| **PRs sin fusionar** | PRs en **borrador**, **abiertos** y **cerrados sin fusionar**, cada uno con su estado concreto y el ticket asociado. |

La falta de evidencia **no** se presenta como un bloqueo o ausencia
confirmados.

## Motivos de atención

El resultado explica, cuando corresponde, los motivos disponibles de
atención: dependencia externa bloqueante, discrepancia de release, cambios
solicitados, revisión pendiente, CI fallida o pendiente, conflictos de
fusión, backports pendientes, ramas incompatibles y datos antiguos (frescura
de la fuente). Los motivos se muestran junto al elemento o PR afectado.

## Avance Jira

El portal calcula un indicador de **avance** que depende exclusivamente del
estado de Jira: los PRs, las revisiones, CI y los bloqueos **no** modifican el
porcentaje (spec §6.1). Cada indicador muestra **completados**, **total** y
**porcentaje**, con una explicación del conjunto computado.

### Reglas de finalización por tipo de trabajo

Los estados que representan finalización dependen del tipo de trabajo. No se
asumen equivalencias entre workflows diferentes:

| Tipo | Estados considerados completados |
|---|---|
| User Story / Task (historia / tarea) | `Closed` |
| Epic (épica) | `Dev Complete`, `Testing`, `Release Pending`, `Closed` |
| OCPSTRAT (Feature / iniciativa) | `Release Pending`, `Closed` |
| OCPBUGS (Bug) | `Done`, `Verified` |

En particular, **`Done` y `Verified` no completan una historia ni una
tarea**: solo `Closed` las completa.

### El denominador del porcentaje global (supuesto provisional)

Como supuesto provisional, sujeto a revisión humana, el porcentaje global se
calcula sobre un conjunto de **tareas hoja** (Story/Task sin hijos de
jerarquía): una identidad por tarea hoja, contada una sola vez aunque se
alcance por varias rutas. La finalización propia de **épicas** e
**iniciativas** se muestra **separada y distinguible** del avance de sus
descendientes: nunca entra en el porcentaje global.

### Trabajo sin clasificar y trabajo cancelado

- Un **tipo de trabajo desconocido** (fuera de la tabla) o un **estado
  desconocido** quedan **señalados para revisión** y **no** se clasifican
  silenciosamente como completados. La sección de avance muestra la línea
  «Pendiente de revisión» con las claves y la razón de cada una.
- La **exclusión de trabajo cancelado o descartado** solo se aplicará cuando
  exista una regla identificable y aprobada. Mientras no la haya, ese trabajo
  permanece explícitamente pendiente de clasificación.
- Los **tipos adicionales sin regla** permanecen pendientes de clasificación.

### Sin tareas computables

Cuando no hay tareas computables (no hay tareas hoja en el conjunto), el
indicador global muestra el estado **«Sin tareas computables»** conforme al
supuesto provisional, **sin inventar un porcentaje**.

### Limitaciones

- El porcentaje es una aproximación interpretativa del avance, no una medida
  de entrega: la entrega es una condición distinta (spec §6.2).
- El denominador global (tareas hoja) es un supuesto provisional: la revisión
  humana puede cambiarlo.
- Los datos ajenos a Jira (PRs, GitHub) no intervienen en el cálculo.
