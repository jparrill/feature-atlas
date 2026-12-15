# Feature Atlas — Diseño funcional del MVP

## 1. Objetivo

Feature Atlas será un portal interno para descubrir y supervisar el trabajo asociado a una release de OpenShift a partir de referencias de Jira, combinando información actualizada de Jira y GitHub.

La aplicación debe responder, desde una única vista, a tres preguntas:

1. ¿Qué trabajo forma parte de esta release?
2. ¿Qué historias, bugs y PRs requieren atención y por qué?
3. ¿Cuándo se actualizó la información y hasta qué punto es fiable?

El usuario configura la release y proporciona las referencias iniciales. La aplicación descubre automáticamente el trabajo asociado y mantiene sus relaciones actualizadas.

## 2. Referencia de experiencia de usuario

Referencia: [prototipo existente](http://100.108.82.122:8452/), especialmente la vista `#lb`.

La entrevista previa registra la revisión de las once secciones del prototipo, su agenda y los datos que alimentan el mapa. El prototipo será la referencia para la disposición de la información, navegación, jerarquía visual, indicadores e interacciones.

Antes de implementar la interfaz definitiva se deberá contrastar el diseño con el prototipo accesible, prestando atención a cómo presenta la información cada sección. El objetivo es trasladar los patrones útiles a una aplicación alimentada por datos vivos.

No se requiere reproducir todas sus secciones en el MVP.

## 3. Flujo principal

### 3.1. Crear un proyecto de release

El usuario introduce explícitamente en un formulario:

- Nombre o versión de la release OCP.
- Fecha de Branch Cut, inicialmente utilizada como fecha límite.
- Fechas adicionales de Feature Freeze y Code Freeze, cuando estén disponibles.
- Uno o varios OCPSTRAT iniciales, mediante clave o URL de Jira.

La aplicación valida las referencias, guarda la configuración e inicia el descubrimiento automático.

La release objetivo y las fechas proceden del usuario. No se deducen automáticamente de Jira ni de un calendario externo.

### 3.2. Descubrimiento inicial

A partir de las referencias proporcionadas, el servicio consulta Jira y GitHub para construir el grafo de trabajo:

```text
Release OCP
└── OCPSTRAT
    ├── Epic
    │   ├── User Story
    │   │   ├── PR
    │   │   └── PR de backport
    │   └── Bug
    │       └── PR
    └── Enlaces relacionados
        └── Epic de documentación
```

Esta representación es una proyección visual del grafo. Un mismo elemento puede estar relacionado con varios nodos.

Durante la primera sincronización se mostrará su estado de ejecución, evitando presentar un mapa vacío como resultado definitivo.

### 3.3. Ampliar una release existente

Una vez creado el proyecto, el usuario podrá incorporar:

- Nuevos OCPSTRAT.
- Épicas directamente.
- Bugs directamente, incluidos OCPBUGS.
- Tickets relacionados que decida incorporar explícitamente al alcance.

Cada incorporación inicia el descubrimiento correspondiente y actualiza el mapa existente, sin recrear el proyecto ni perder asociaciones anteriores.

Un bug podrá aparecer como descendiente de una épica o como incorporación directa a la release. Si se alcanza por ambos caminos, se contabilizará una sola vez.

## 4. Alcance y relaciones

### 4.1. Reglas de inclusión

| Relación | Presentación | Cuenta en el alcance |
|---|---|---|
| Referencia introducida directamente | Raíz del proyecto | Sí |
| Descendiente de la jerarquía formal de Jira | Hijo | Sí |
| Ticket vinculado fuera de la jerarquía | Enlace relacionado | No, salvo incorporación manual |
| Épica de documentación vinculada | Enlace relacionado | No, salvo incorporación manual |
| Dependencia externa | Dependencia | No |
| Incorporación manual | Elemento de alcance manual | Sí |
| PR asociado a varios tickets | Nodo compartido | Una vez por agregado |

La pertenencia al alcance no se deduce únicamente de compartir una versión de Jira.

Las dependencias externas deben permanecer visibles cuando afecten a la entrega, aunque no formen parte del trabajo contabilizado.

### 4.2. Procedencia de las asociaciones

El descubrimiento priorizará:

1. Jerarquía formal de Jira.
2. Relaciones explícitas entre issues.
3. Enlaces de desarrollo registrados en Jira.
4. Referencias a claves Jira encontradas en títulos o descripciones de PRs.

Las asociaciones encontradas mediante texto se etiquetarán como descubiertas, indicando su procedencia. No se presentarán como relaciones explícitas de Jira.

Las asociaciones manuales se conservarán independientemente de las asociaciones descubiertas. Una sincronización no podrá eliminarlas.

El portal distinguirá entre una asociación inexistente, una asociación todavía no comprobada y una asociación que no se ha podido verificar por errores o permisos.

## 5. Información del mapa

El mapa será expandible y permitirá explorar las relaciones sin abandonar la vista del proyecto. Cada nodo ofrecerá acceso a su URL canónica en Jira o GitHub.

| Nodo | Información mínima |
|---|---|
| Release | Nombre, versión objetivo, fecha límite, próximo hito, avance y frescura |
| OCPSTRAT | Clave, título, estado Jira, alcance y objetivos de release disponibles |
| Epic | Estado Jira, releases objetivo, tareas asociadas, bloqueos y discrepancias |
| Story o tarea | Estado Jira, release cuando exista, PRs asociados y dependencias abiertas |
| Bug | Clave, estado Jira, release, épica relacionada y PRs asociados |
| PR | Repositorio, número, rama destino, estado, revisiones, CI y bloqueos disponibles |

Los PRs mostrarán de forma diferenciada los estados draft, abierto, fusionado y cerrado sin fusionar. Las ramas destino y los backports serán visibles individualmente.

La interfaz conservará las relaciones compartidas sin duplicar los totales.

## 6. Avance y entrega

### 6.1. Avance basado exclusivamente en Jira

El porcentaje de avance se calculará utilizando únicamente el estado de Jira. Los PRs, las revisiones y CI no modificarán este porcentaje.

Los estados que representan finalización dependen del tipo de trabajo:

| Tipo | Estados considerados completados |
|---|---|
| User Story / tarea | Closed |
| Epic | Dev Complete, Testing, Release Pending, Closed |
| OCPSTRAT | Release Pending, Closed |
| OCPBUGS | Done, Verified |

Antes de implementar estas reglas se comprobarán los identificadores y nombres reales de los estados y tipos de issue en Jira. No se asumirán equivalencias entre workflows diferentes.

Cada indicador de avance mostrará completados, total y porcentaje. Un estado desconocido deberá quedar identificado para revisión, evitando clasificarlo silenciosamente como completado.

### 6.2. Entrega del trabajo

La entrega es una condición distinta del avance Jira.

Para una historia o tarea que requiere desarrollo:

- Debe estar en Closed en Jira.
- Todos los PRs necesarios para la release deben estar fusionados.

Para un OCPBUGS se aplicará la misma condición sobre los PRs, utilizando Done o Verified como condición Jira.

Una tarea que legítimamente no necesita PR se considera terminada al alcanzar su estado de finalización en Jira, sin exigir una marca manual adicional.

Una fusión en una rama que no corresponde a la release no acredita su entrega. Si se necesita un backport y permanece pendiente, la entrega también permanece pendiente.

| Situación | Avance Jira | Entrega |
|---|---|---|
| Story Closed con todos los PRs necesarios fusionados | Completada | Entregada |
| Story Closed con un PR necesario abierto | Completada | Pendiente |
| Story abierta con todos los PRs fusionados | Pendiente | Pendiente de Jira |
| Tarea Closed que no requiere PR | Completada | Terminada |
| Bug Verified con PR necesario fusionado | Completado | Entregado |
| PR fusionado únicamente en una rama incorrecta | Según Jira | No acreditada para la release |
| No se pueden verificar los PRs | Según Jira | Información incompleta o desactualizada |

El MVP mostrará las condiciones de entrega y sus motivos en los elementos correspondientes. No se presupone un segundo porcentaje global de entrega.

## 7. Calendario de release

Las fechas se configuran manualmente para cada proyecto.

| Hito | Uso inicial |
|---|---|
| Feature Freeze | Hito configurable |
| Code Freeze | Hito configurable |
| Branch Cut | Fecha límite inicial |

La cabecera mostrará la release objetivo, la fecha límite, el próximo hito configurado y los días restantes o de retraso.

Se señalarán los hitos vencidos y se identificará la procedencia manual de las fechas.

No se incluirán sprints en la planificación del proyecto.

### Discrepancias de release

La release configurada en el portal se mantendrá independiente de los objetivos registrados en Jira.

Se mostrarán explícitamente:

- Épicas sin release objetivo.
- Épicas cuyo objetivo no incluye la release del proyecto.
- Épicas con múltiples releases objetivo.
- Cambios posteriores de los objetivos Jira.
- Objetivos que no han podido consultarse.

El portal no modificará Jira ni cambiará automáticamente la release configurada.

## 8. Elementos que requieren atención

La vista del proyecto incluirá, como mínimo, filtros para:

- Objetivos de release ausentes.
- Elementos bloqueados.
- PRs sin fusionar.

Los resultados deberán expresar el motivo de atención, por ejemplo:

- Dependencia externa abierta que bloquea el trabajo.
- Release objetivo diferente.
- PR en draft.
- Revisión pendiente o cambios solicitados.
- CI fallida o pendiente.
- Backport necesario pendiente.
- Rama destino incompatible.
- Información no verificable o desactualizada.

Los filtros deberán conservar suficiente contexto jerárquico para identificar a qué épica y OCPSTRAT pertenece cada resultado.

## 9. Sincronización y frescura

El portal será una vista viva respaldada por una caché persistente del último grafo válido.

### 9.1. Cuándo sincronizar

| Evento | Comportamiento |
|---|---|
| Arranque del servicio | Encolar proyectos nunca sincronizados o fuera de la ventana de frescura |
| Primera apertura sin datos | Mostrar sincronización inicial en curso |
| Apertura con datos vigentes | Mostrar inmediatamente el mapa disponible |
| Apertura con datos antiguos | Mostrar el último mapa válido e iniciar actualización en segundo plano |
| Servicio en ejecución | Sincronización periódica configurable, inicialmente cada 20–30 minutos |
| Actualización manual | Solicitar sincronización desde la vista del proyecto |
| Incorporación de una referencia | Descubrir el trabajo asociado y actualizar el proyecto |

Se evitarán trabajos simultáneos duplicados para un mismo proyecto. Las referencias añadidas durante una sincronización deberán quedar incluidas en esa ejecución o en la siguiente actualización programada para procesarlas.

La vista abierta reflejará los nuevos resultados al terminar la sincronización, sin exigir una reimportación.

### 9.2. Qué actualizar

Cada sincronización revisará tanto registros como relaciones:

- Altas y bajas de descendientes.
- Nuevas asociaciones y asociaciones retiradas.
- Estados y objetivos de Jira.
- Dependencias y bloqueos.
- PRs nuevos o previamente desconocidos.
- Estados de PR, revisiones, CI, ramas y backports.

Una relación descubierta solo podrá retirarse tras una consulta satisfactoria y suficientemente completa que confirme su desaparición. Se conservará cualquier otro camino válido hacia el mismo elemento.

### 9.3. Fallos parciales

Jira y GitHub tendrán estados de sincronización independientes.

Para cada fuente se mostrará:

- Última sincronización satisfactoria.
- Estado de actualización.
- Indicación de datos antiguos o fuente no disponible.
- Motivo del fallo cuando esté disponible.

Si GitHub falla, el usuario seguirá viendo los últimos PRs conocidos, identificados como desactualizados. Jira podrá actualizarse de manera independiente, y viceversa.

Una interrupción, un error de permisos, una respuesta parcial o un límite de peticiones no deberán interpretarse como eliminación de datos.

## 10. Diseño técnico propuesto

La aplicación se organizará alrededor de cinco responsabilidades:

1. **Configuración de proyectos:** release, hitos, referencias iniciales e incorporaciones manuales.
2. **Conectores de solo lectura:** consulta de Jira y GitHub desde el servidor.
3. **Descubrimiento y reconciliación:** construcción del grafo, identificación de relaciones y conservación de su procedencia.
4. **Sincronización y almacenamiento:** ejecución de actualizaciones y conservación del último estado válido por fuente.
5. **Presentación:** mapa, calendario, avance, filtros y estado de frescura.

### Modelo conceptual de datos

| Entidad | Responsabilidad |
|---|---|
| Proyecto | Agrupar la configuración y el alcance de una release |
| Hito | Registrar nombre, fecha y procedencia |
| Referencia de alcance | Identificar una incorporación explícita del usuario |
| Issue Jira | Conservar identidad, tipo, estado, objetivos y URL |
| Pull request | Conservar identidad, repositorio, rama y estado de desarrollo |
| Relación | Conectar elementos indicando tipo, procedencia y verificación |
| Sincronización | Registrar ejecución, cobertura, resultado y frescura por fuente |

La identidad de los elementos deberá permitir múltiples relaciones sin duplicar registros ni cómputos. La pertenencia a un proyecto y las relaciones manuales se conservarán separadas de los resultados del descubrimiento automático.

La elección concreta de tecnologías, almacenamiento y mecanismo de actualización de la interfaz queda para la planificación técnica.

## 11. Seguridad y operación

- Todas las consultas externas se realizarán desde el servidor.
- Las credenciales de Jira y GitHub serán de solo lectura.
- Los secretos no se expondrán al navegador ni se incluirán en registros de ejecución.
- Los datos de trabajo permanecerán en un entorno autorizado.
- Se respetarán los límites de peticiones de ambas fuentes y se aplicarán reintentos controlados.
- El MVP no realizará escrituras en Jira o GitHub ni ofrecerá publicación pública de datos de trabajo.

## 12. Caso real de referencia

El primer escenario de verificación será **OCPSTRAT-4135 — Deterministic LB IP, Day 1**.

La referencia aceptada durante la entrevista incluye:

- OCPSTRAT-4135 como raíz.
- CNTRLPLANE-5197 como épica.
- Las seis tareas identificadas en el escenario de referencia.
- OSDOCS-24798 como épica de documentación relacionada.
- Los PRs asociados al trabajo.

Antes de implementar el descubrimiento se deberá contrastar este escenario con Jira y GitHub reales para identificar los campos, tipos de relación, estados y enlaces de desarrollo disponibles.

Estos identificadores son datos de verificación, no reglas especiales de la aplicación. Si el escenario real ha evolucionado, se documentarán las diferencias respecto a la referencia de la entrevista.

## 13. Criterios de aceptación

### Configuración y descubrimiento

- [ ] Se puede crear una release indicando explícitamente versión, fechas y OCPSTRAT.
- [ ] Se aceptan claves y URLs de Jira.
- [ ] OCPSTRAT-4135 descubre automáticamente su jerarquía y sus PRs verificables.
- [ ] CNTRLPLANE-5197 y las tareas del escenario se muestran bajo su jerarquía real.
- [ ] OSDOCS-24798 aparece como enlace relacionado y no altera los totales por defecto.
- [ ] Se pueden añadir OCPSTRAT, épicas y bugs a una release existente sin recrearla.
- [ ] La incorporación manual de un elemento relacionado persiste después de sincronizar.

### Grafo y alcance

- [ ] Un PR compartido permanece vinculado a ambas historias y se cuenta una sola vez en el agregado común.
- [ ] Un bug añadido directamente y descubierto después bajo una épica no se duplica.
- [ ] Las dependencias externas se muestran y pueden señalar bloqueos sin aumentar el alcance.
- [ ] Cada nodo permite abrir su referencia canónica.
- [ ] Las asociaciones descubiertas mediante texto se distinguen de las explícitas y manuales.

### Avance y entrega

- [ ] Los estados de finalización se validan contra identificadores y nombres reales de Jira.
- [ ] Una modificación exclusiva del estado de un PR no cambia el avance Jira.
- [ ] Una historia Closed con un PR necesario pendiente aparece completada en Jira y pendiente de entrega.
- [ ] Una tarea Closed que no requiere PR se considera terminada.
- [ ] Done y Verified se aplican a OCPBUGS, no como criterio general de historias.
- [ ] Una fusión en una rama incorrecta no acredita entrega en la release objetivo.
- [ ] Un backport necesario pendiente impide acreditar la entrega.

### Calendario y atención

- [ ] Branch Cut se muestra como fecha límite inicial, con su procedencia manual.
- [ ] El próximo hito y las fechas vencidas se identifican claramente.
- [ ] Una épica sin objetivo o con una release diferente queda resaltada.
- [ ] Los filtros de objetivos ausentes, bloqueos y PRs sin fusionar funcionan sobre el mapa.

### Sincronización

- [ ] Un cambio de objetivo Jira, un nuevo PR y un cambio de revisión o CI aparecen tras sincronizar, sin reimportar ni redesplegar.
- [ ] Abrir un proyecto antiguo inicia una actualización en segundo plano y muestra inmediatamente el último grafo válido.
- [ ] La primera carga sin datos muestra una sincronización en curso.
- [ ] Una caída de GitHub conserva los últimos PRs conocidos, indica su antigüedad y permite actualizar Jira.
- [ ] Una respuesta incompleta no elimina relaciones existentes.
- [ ] Una retirada confirmada en una consulta completa actualiza el grafo sin eliminar asociaciones manuales.
- [ ] Las solicitudes simultáneas de actualización no generan trabajos duplicados.

## 14. Supuestos provisionales y decisiones diferidas

Los siguientes puntos no quedaron completamente resueltos en la entrevista. Se documentan como propuestas para revisión durante la planificación, no como requisitos confirmados.

| Punto | Supuesto provisional o decisión pendiente |
|---|---|
| Agregación del avance | Se propone conservar el cálculo sobre tareas hoja del prototipo para el porcentaje global y mostrar los estados de finalización propios de épicas y OCPSTRAT por separado. Falta confirmar el denominador exacto. |
| Trabajo cancelado o descartado | Se propone conservar su exclusión del cálculo cuando Jira permita identificarlo de forma fiable. |
| Ausencia de tareas computables | Se propone mostrar «Sin tareas computables» en lugar de un porcentaje artificial. |
| Tareas sin PR | Está confirmado que una tarea legítimamente sin PR termina al cerrar Jira. Queda por determinar cómo identificar esa situación frente a un enlace ausente o una consulta incompleta, sin añadir una marca manual obligatoria. |
| PRs necesarios | Falta concretar cómo identificar los PRs obligatorios, sustituidos, descartados o destinados a otras releases. No se acreditará una entrega cuando la evidencia disponible sea insuficiente. |
| Correspondencia release-rama | Se deberá verificar la convención real de ramas y backports de los repositorios implicados antes de automatizar esta clasificación. |
| Campos Jira | Los campos de jerarquía, release, desarrollo e identificadores de workflow se determinarán mediante inspección del caso real. |
| Otros tipos de issue | Los tipos sin una regla de finalización acordada se identificarán explícitamente hasta validar su tratamiento. |
| Otros hitos como deadline | Branch Cut será el deadline inicial. La selección futura de Feature Freeze o Code Freeze como fecha límite alternativa queda diferida. |
| Fecha y versión del primer proyecto | Las proporcionará el usuario mediante el formulario. No se presupone una versión ni una fecha concreta. |
| Diseño visual definitivo | Se concretará contrastando las vistas implementadas con el prototipo existente. |

## 15. Secuencia propuesta para la planificación de tickets

Esta secuencia delimita el trabajo que posteriormente se someterá a revisión humana.

1. **Validar las fuentes y el prototipo.** Contrastar el escenario real, documentar campos Jira, workflows, relaciones, PRs, ramas y patrones visuales.
2. **Configurar proyectos de release.** Crear y conservar release, fechas, referencias iniciales e incorporaciones posteriores.
3. **Descubrir el alcance Jira.** Construir la jerarquía, relaciones externas, dependencias e incorporaciones manuales.
4. **Integrar GitHub.** Descubrir PRs, conservar procedencia, representar relaciones compartidas y consultar revisiones, CI y ramas.
5. **Implementar sincronización persistente.** Actualización inicial, periódica, manual y al abrir; recuperación ante fallos parciales y reconciliación segura de relaciones.
6. **Implementar el mapa y la cabecera.** Navegación, expansión, enlaces canónicos, calendario, discrepancias y frescura.
7. **Implementar avance y atención.** Reglas Jira validadas, condiciones de entrega y filtros operativos, dentro de las decisiones confirmadas.
8. **Verificar el recorrido completo.** Ejecutar los criterios de aceptación con el escenario real y pruebas controladas de cambios, duplicados y fallos de fuentes.

Las decisiones pendientes que afecten a una regla de negocio deberán quedar identificadas en el ticket correspondiente antes de aprobar su implementación.

## 16. Fuera del MVP

- Dashboards de portfolio y comparativas entre releases.
- Notificaciones y alertas externas.
- Escritura en Jira o GitHub.
- Planificación de sprints.
- Importación automática de calendarios oficiales.
- Publicación pública de información interna.
- Automatización de decisiones de release sin evidencia suficiente.
- Reproducción completa de todas las secciones del prototipo.

## 17. Glosario

| Término | Definición |
|---|---|
| Proyecto | Espacio de seguimiento del trabajo asociado a una release objetivo. |
| Release objetivo | Versión de OCP que el usuario quiere supervisar. |
| Objetivo Jira | Release o conjunto de releases registrado en un issue de Jira. |
| Referencia inicial | OCPSTRAT proporcionado por el usuario para iniciar el descubrimiento. |
| Alcance | Conjunto de elementos que forman parte del trabajo supervisado para una release. |
| Incorporación manual | Decisión explícita del usuario de incluir un elemento en el alcance. |
| Enlace relacionado | Asociación relevante que por sí sola no determina la pertenencia al alcance. |
| Dependencia externa | Trabajo ajeno al alcance que puede condicionar su ejecución o entrega. |
| Nodo compartido | Elemento relacionado con varios elementos del grafo que mantiene una única identidad. |
| Asociación descubierta | Relación identificada a partir de evidencias indirectas, como una referencia Jira en un PR. |
| Avance Jira | Proporción de trabajo completado según los estados de Jira correspondientes a cada tipo de issue. |
| Entrega | Finalización del trabajo en Jira y fusión de todos los PRs necesarios para la release, cuando sean aplicables. |
| Backport | Incorporación de un cambio a una rama de destino distinta de aquella en la que se integró originalmente. |
| Branch Cut | Hito de creación o separación de la rama de release, utilizado inicialmente como fecha límite. |
| Frescura | Grado de actualidad de la información según la última consulta satisfactoria de cada fuente. |
| Último grafo válido | Información conocida y conservada tras las últimas consultas satisfactorias de las fuentes. |
