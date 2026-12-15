# Feature Atlas — Especificación funcional del MVP

## 1. Problema

El seguimiento de una release de OpenShift requiere consultar Jira y GitHub por separado, reconstruir manualmente las relaciones entre iniciativas, épicas, tareas y PRs, y comprobar si los datos siguen vigentes.

Esta fragmentación dificulta responder a tres preguntas:

1. ¿Qué trabajo forma parte de la release?
2. ¿Qué elementos necesitan atención y por qué?
3. ¿Cuándo se verificó por última vez la información disponible?

Además, el estado de Jira, la fusión de código y la entrega para una release representan condiciones diferentes. Confundirlas puede producir una percepción incorrecta del avance.

## 2. Solución

Feature Atlas será un portal interno que permita configurar un proyecto de release, proporcionar referencias de Jira y descubrir automáticamente el trabajo asociado mediante consultas de solo lectura a Jira y GitHub.

El resultado será un mapa interactivo y persistente que combinará jerarquía, relaciones, dependencias, PRs, avance Jira, condiciones de entrega, fechas y frescura de la información.

El usuario podrá ampliar el alcance después del descubrimiento inicial. El servicio mantendrá la información actualizada sin exigir reimportaciones ni modificaciones del código.

### 2.1. Primera entrega vertical

La primera entrega deberá permitir configurar una release real y descubrir **OCPSTRAT-4135 — Deterministic LB IP, Day 1**, incluyendo su épica de desarrollo, las seis tareas de referencia, sus PRs y la épica de documentación relacionada.

El mismo comportamiento deberá funcionar con otras referencias compatibles. Los identificadores del escenario de referencia no serán reglas especiales de la aplicación.

### 2.2. Referencia de experiencia de usuario

El [prototipo existente](http://100.108.82.122:8452/#lb) constituye la referencia de navegación y presentación.

La entrevista registra la revisión de sus once secciones. Durante esta especificación se han consultado además la página principal, la agenda, el comportamiento de presentación y los datos disponibles del mapa.

Se conservarán los patrones útiles observados:

- Navegación por secciones y acceso directo a cada iniciativa.
- Identidad visible de los tickets mediante clave, título y enlace.
- Jerarquía visual entre iniciativas, épicas, tareas y PRs.
- Indicadores compactos de estado, avance y elementos pendientes.
- Información de revisión, CI, bloqueos y procedencia junto al PR correspondiente.
- Estado de actualización diferenciado por fuente y acción de actualización manual.
- Resumen de fechas relevantes y cuenta atrás.

La disposición definitiva se contrastará con el prototipo antes de aprobar la interfaz. El MVP no necesita replicar todas sus secciones ni su contenido editorial.

## 3. Historias de usuario

### Configuración del proyecto

1. Como responsable de una release, quiero crear un proyecto indicando su nombre o versión OCP para establecer explícitamente qué release estoy supervisando.
2. Como responsable de una release, quiero introducir manualmente la fecha de Branch Cut para establecer la fecha límite inicial.
3. Como responsable de una release, quiero registrar opcionalmente Feature Freeze y Code Freeze para anticipar hitos relevantes.
4. Como responsable de una release, quiero proporcionar uno o varios OCPSTRAT mediante claves o URLs de Jira para iniciar el descubrimiento.
5. Como usuario, quiero recibir errores comprensibles cuando una referencia o fecha sea inválida para poder corregirla.
6. Como usuario, quiero que la configuración sobreviva a reinicios del servicio para continuar el seguimiento sin recrear el proyecto.
7. Como responsable de una release, quiero añadir OCPSTRAT, épicas y bugs posteriormente para incorporar trabajo nuevo.
8. Como responsable de una release, quiero incorporar explícitamente un ticket relacionado al alcance para reflejar decisiones de planificación que Jira no representa mediante su jerarquía.

### Descubrimiento y alcance

9. Como usuario, quiero descubrir automáticamente los descendientes formales de Jira para evitar registrar cada ticket manualmente.
10. Como usuario, quiero distinguir los hijos jerárquicos de los enlaces relacionados para comprender qué trabajo pertenece realmente al alcance.
11. Como usuario, quiero ver las épicas de documentación relacionadas sin que alteren automáticamente los totales de desarrollo.
12. Como usuario, quiero identificar dependencias externas abiertas para conocer los riesgos que afectan al trabajo.
13. Como usuario, quiero que una dependencia externa no incremente el alcance de mi release por el mero hecho de bloquearla.
14. Como usuario, quiero que una incorporación manual sobreviva a las sincronizaciones para conservar mis decisiones.
15. Como usuario, quiero que un bug descubierto por varias rutas conserve todas sus relaciones sin duplicarse en los agregados.
16. Como usuario, quiero conocer la procedencia de cada asociación para evaluar su fiabilidad.
17. Como usuario, quiero distinguir una asociación inexistente de otra todavía no comprobada o imposible de verificar para interpretar correctamente la información incompleta.

### Mapa y navegación

18. Como usuario, quiero expandir y contraer ramas del mapa para explorar el detalle sin perder la visión general.
19. Como usuario, quiero navegar directamente a una iniciativa para localizar rápidamente el trabajo relevante.
20. Como usuario, quiero abrir la URL canónica de cada issue o PR para consultar su fuente original.
21. Como usuario, quiero ver el estado y los objetivos de release de cada épica para identificar desviaciones.
22. Como usuario, quiero consultar los PRs y dependencias de cada historia para comprender qué falta por resolver.
23. Como usuario, quiero ver los bugs dentro de su épica o como incorporaciones directas según corresponda.
24. Como usuario, quiero identificar cuándo un mismo PR implementa varias historias para comprender el impacto de su estado.

### GitHub y entrega

25. Como desarrollador, quiero descubrir PRs asociados mediante enlaces explícitos de Jira para consultar el trabajo de implementación.
26. Como desarrollador, quiero encontrar PRs que mencionen una clave Jira en su título o descripción para detectar asociaciones ausentes en Jira.
27. Como desarrollador, quiero distinguir una asociación descubierta por texto de una asociación explícita para valorar su evidencia.
28. Como desarrollador, quiero conocer el repositorio, número y rama de destino de cada PR para verificar dónde se integrará el cambio.
29. Como desarrollador, quiero distinguir PRs en borrador, abiertos, fusionados y cerrados sin fusionar para interpretar su situación.
30. Como desarrollador, quiero ver revisiones, CI, conflictos y bloqueos disponibles para saber qué acción requiere un PR.
31. Como responsable de entrega, quiero identificar los backports necesarios y su estado para saber si el cambio alcanza la release objetivo.
32. Como responsable de entrega, quiero que una fusión en una rama incorrecta no acredite la entrega para mi release.
33. Como responsable de entrega, quiero que todos los PRs necesarios estén fusionados antes de considerar entregada una historia que requiere desarrollo.
34. Como usuario, quiero que una tarea legítimamente sin PR quede terminada al alcanzar su estado de finalización en Jira sin exigir una marca manual adicional.
35. Como usuario, quiero que la aplicación explique cuándo no dispone de evidencia suficiente para acreditar una entrega.

### Avance Jira

36. Como responsable de una release, quiero que el porcentaje de avance dependa exclusivamente de Jira para respetar el workflow del equipo.
37. Como responsable de una release, quiero que cada tipo de issue aplique sus propios estados de finalización para evitar equivalencias incorrectas.
38. Como usuario, quiero ver elementos completados, total y porcentaje para comprender cómo se obtiene cada indicador.
39. Como usuario, quiero identificar tipos y estados desconocidos para evitar que se consideren completados silenciosamente.
40. Como usuario, quiero distinguir una historia completada en Jira de una entrega pendiente para conocer ambas situaciones simultáneamente.

### Calendario y atención

41. Como responsable de una release, quiero ver Branch Cut, el próximo hito y los días restantes en la cabecera para evaluar el margen disponible.
42. Como usuario, quiero identificar hitos vencidos para reconocer retrasos.
43. Como usuario, quiero conocer la procedencia manual de las fechas para saber quién establece la planificación.
44. Como usuario, quiero detectar épicas sin release objetivo para corregir omisiones de planificación.
45. Como usuario, quiero identificar objetivos incompatibles o múltiples para contrastarlos con la release configurada.
46. Como usuario, quiero que un cambio en Jira no modifique automáticamente la release de mi proyecto.
47. Como usuario, quiero filtrar objetivos ausentes, elementos bloqueados y PRs sin fusionar para concentrarme en el trabajo pendiente.
48. Como usuario, quiero conservar el contexto jerárquico al filtrar para saber a qué iniciativa pertenece cada resultado.

### Sincronización y fiabilidad

49. Como usuario, quiero ver el progreso de la sincronización inicial para distinguir una consulta en curso de un proyecto vacío.
50. Como usuario, quiero abrir inmediatamente el último grafo válido para consultar el proyecto aunque las fuentes respondan lentamente.
51. Como usuario, quiero que abrir un proyecto desactualizado inicie una actualización automática para obtener información reciente.
52. Como usuario, quiero que el servicio actualice periódicamente los proyectos para evitar comprobaciones manuales constantes.
53. Como usuario, quiero solicitar una actualización manual cuando necesite verificar un cambio reciente.
54. Como usuario, quiero que la vista abierta refleje los resultados nuevos sin tener que reimportar el proyecto.
55. Como usuario, quiero conocer la última sincronización satisfactoria de Jira y GitHub por separado para valorar la vigencia de cada dato.
56. Como usuario, quiero conservar los últimos PRs conocidos durante una caída de GitHub para continuar consultando el proyecto.
57. Como usuario, quiero que Jira siga actualizándose aunque GitHub falle, y viceversa.
58. Como usuario, quiero que las relaciones desaparezcan únicamente cuando una consulta completa confirme su retirada para evitar pérdidas provocadas por errores transitorios.
59. Como usuario, quiero que las solicitudes simultáneas de actualización no generen trabajo duplicado.
60. Como responsable del servicio, quiero que las consultas externas se realicen desde el servidor con credenciales de solo lectura para proteger los datos internos y las fuentes originales.

## 4. Decisiones de implementación

### 4.1. Límites funcionales

La aplicación se organizará alrededor de cinco responsabilidades:

| Responsabilidad | Contrato observable |
|---|---|
| Configuración de proyectos | Crear y recuperar proyectos, validar referencias y conservar incorporaciones manuales. |
| Conectores Jira y GitHub | Consultar registros y relaciones, informando de su procedencia y cobertura. |
| Descubrimiento y reconciliación | Construir el grafo, determinar el alcance y preservar identidades y relaciones válidas. |
| Sincronización y persistencia | Mantener el último grafo válido, coordinar actualizaciones y comunicar la frescura por fuente. |
| Presentación | Mostrar el mapa, indicadores, calendario, filtros, motivos de atención y resultados de actualización. |

Estas responsabilidades son límites conceptuales. No obligan a desplegar servicios independientes ni a utilizar una tecnología concreta.

### 4.2. Configuración de un proyecto

| Campo | Obligatorio | Comportamiento |
|---|---|---|
| Nombre o versión OCP | Sí | Define la release objetivo del proyecto. |
| Branch Cut | Sí | Fecha límite inicial, introducida manualmente. |
| Feature Freeze | No | Hito manual adicional. |
| Code Freeze | No | Hito manual adicional. |
| OCPSTRAT iniciales | Sí | Una o varias claves o URLs de Jira compatibles. |

La aplicación normalizará claves y URLs equivalentes para reconocer referencias repetidas.

Una configuración válida se conservará antes de iniciar el descubrimiento. Una indisponibilidad de las fuentes no deberá obligar al usuario a volver a introducirla.

Los errores de formato se indicarán junto al dato correspondiente. Una referencia inaccesible o no verificable se distinguirá de una referencia sintácticamente inválida.

Después de crear el proyecto será posible añadir OCPSTRAT, épicas, bugs y tickets relacionados seleccionados explícitamente. Cada incorporación deberá iniciar su descubrimiento sin reconstruir el proyecto desde cero.

### 4.3. Modelo conceptual

| Entidad | Información y responsabilidad |
|---|---|
| Proyecto | Identidad, release objetivo, configuración y referencias de alcance. |
| Hito | Nombre, fecha y procedencia. |
| Referencia de alcance | Identidad Jira incorporada, origen de la incorporación y pertenencia al proyecto. |
| Issue Jira | Identidad estable, clave, tipo, título, estado, objetivos, URL y datos de verificación. |
| Pull request | Identidad estable de repositorio y PR, URL, rama, estado, revisiones, CI y bloqueos. |
| Relación | Origen, destino, tipo, dirección, procedencia y estado de verificación. |
| Sincronización | Proyecto, fuente, ejecución, cobertura, resultado y última consulta satisfactoria. |

La identidad de un elemento será independiente de las rutas por las que se descubre. Las relaciones manuales y la pertenencia explícita al proyecto se conservarán separadas de las relaciones obtenidas automáticamente.

El mapa será una proyección navegable de este grafo. Las relaciones compartidas y los ciclos no deberán producir duplicaciones de cómputo ni expansiones infinitas.

### 4.4. Reglas de alcance

| Evidencia | Representación | Cuenta en alcance |
|---|---|---|
| Referencia introducida directamente | Raíz del proyecto | Sí |
| Descendiente de la jerarquía formal Jira | Hijo | Sí |
| Issue vinculado fuera de la jerarquía | Enlace relacionado | No, salvo incorporación manual |
| Épica de documentación vinculada | Enlace relacionado | No, salvo incorporación manual |
| Dependencia externa | Dependencia dirigida | No por esa relación |
| Incorporación manual | Elemento de alcance explícito | Sí |
| Coincidencia de release Jira | Información contextual | No por sí sola |
| PR asociado a varios tickets | Nodo compartido | Una vez por agregado de PRs |

Un elemento podrá conservar simultáneamente una relación de dependencia y una pertenencia al alcance obtenida por otra vía.

Las dependencias deberán respetar su dirección: un ticket que bloquea a otro no equivale a un ticket bloqueado por este. Una relación genérica no se convertirá automáticamente en un bloqueo.

La retirada de una relación descubierta no eliminará un elemento del alcance cuando exista otra ruta válida o una incorporación manual.

### 4.5. Descubrimiento y procedencia

El descubrimiento utilizará las siguientes evidencias, conservando su significado:

1. Jerarquía formal de Jira.
2. Relaciones explícitas entre issues.
3. Enlaces de desarrollo y referencias explícitas a PRs disponibles en Jira.
4. Referencias a claves Jira en títulos o descripciones de PRs de GitHub.

Una coincidencia textual se identificará como asociación descubierta e indicará su origen. Cuando existan varias evidencias para la misma asociación, se conservará una única relación lógica sin perder la evidencia relevante.

La ausencia de un vínculo deberá poder distinguirse entre:

- **No comprobado:** todavía no se ha consultado la fuente correspondiente.
- **No encontrado:** una consulta satisfactoria y con cobertura suficiente no encontró la asociación.
- **No verificable:** la comprobación no pudo completarse por permisos, indisponibilidad, límites o respuesta parcial.
- **Verificado:** existe evidencia de la asociación y se conoce su procedencia.

Una asociación descubierta mediante texto no determina por sí sola que el PR sea obligatorio para la entrega.

### 4.6. Contraste con el escenario real

Antes de implementar las reglas de descubrimiento se validarán en Jira y GitHub los campos de jerarquía, objetivos de release, tipos de relación, enlaces de desarrollo, estados y ramas relevantes.

La consulta del mapa disponible en el prototipo ha permitido concretar el conjunto de referencia:

| Elemento | Evidencia observada en el prototipo |
|---|---|
| OCPSTRAT-4135 | Iniciativa Day 1. |
| CNTRLPLANE-5197 | Épica bajo OCPSTRAT-4135. |
| CNTRLPLANE-5198 | Story. |
| CNTRLPLANE-5199 | Story. |
| CNTRLPLANE-5200 | Story. |
| CNTRLPLANE-5201 | Story. |
| CNTRLPLANE-5202 | Story. |
| CNTRLPLANE-5276 | Task. |
| OSDOCS-24798 | Relación de documentación `is documented by`. |

El escenario contiene además un caso real de PR compartido: **openshift/hypershift#10612** aparece asociado a CNTRLPLANE-5200 mediante el título y a CNTRLPLANE-5276 mediante un enlace.

La referencia también contiene PRs de los repositorios `openshift/hypershift` y `openshift/release`, lo que permite comprobar la identificación de PRs entre repositorios.

El mapa del prototipo representa OSDOCS-24798 con una referencia de padre y también mediante la relación de documentación. Esta representación no constituye prueba suficiente de la jerarquía formal en Jira. La integración deberá contrastar la relación original y respetar la decisión funcional de presentar la épica de documentación como relacionada en el escenario aceptado.

Estos datos son evidencia del prototipo, no una verificación independiente del estado actual de Jira y GitHub. Si las fuentes reales han evolucionado, se documentarán las diferencias antes de utilizar el escenario como prueba de aceptación.

### 4.7. Presentación del mapa

La navegación principal seguirá el recorrido Release → OCPSTRAT → Epic → Story, tarea o bug → PR, admitiendo raíces adicionales y relaciones transversales.

| Nodo | Información mínima visible o accesible al expandir |
|---|---|
| Release | Nombre, versión objetivo, fecha límite, próximo hito, avance y frescura. |
| OCPSTRAT | Clave, título, estado Jira, alcance y objetivos disponibles. |
| Epic | Clave, título, estado, objetivos de release, tareas, bloqueos y discrepancias. |
| Story o tarea | Clave, título, estado, objetivo cuando exista, PRs y dependencias abiertas. |
| Bug | Clave, título, estado, objetivo, épica relacionada cuando exista y PRs. |
| PR | Repositorio, número, rama destino, estado, revisión, CI, bloqueos y procedencia. |

Cada issue y PR ofrecerá acceso a su URL canónica. La expansión del mapa y la apertura de la fuente original deberán ser acciones distinguibles.

Los PRs mostrarán separadamente los estados de borrador, abierto, fusionado y cerrado sin fusionar. Las señales disponibles de revisión, CI, conflictos y bloqueo se presentarán junto al PR. Los datos no disponibles no se mostrarán como satisfactorios.

Los backports conservarán su propia identidad, estado y rama de destino.

### 4.8. Avance Jira

El avance se calculará exclusivamente a partir de Jira. Una modificación de PR, revisión, CI o rama no cambiará por sí sola el porcentaje.

| Tipo de trabajo | Estados que acreditan finalización Jira |
|---|---|
| User Story / tarea | Closed |
| Epic | Dev Complete, Testing, Release Pending, Closed |
| OCPSTRAT | Release Pending, Closed |
| OCPBUGS | Done, Verified |

Los identificadores y nombres reales de tipos y estados deberán comprobarse contra los workflows de Jira. No se utilizará una categoría genérica de finalización como sustituto de estas reglas.

Los estados o tipos no reconocidos se identificarán para revisión y no se contabilizarán silenciosamente como completados.

Cada indicador de avance mostrará completados, total y porcentaje. El conjunto exacto de elementos computables queda sujeto a la decisión de agregación documentada en los supuestos provisionales.

El estado propio de una épica o un OCPSTRAT y el avance de sus descendientes serán datos distinguibles.

### 4.9. Entrega

La entrega será una condición observable por elemento, independiente del avance Jira.

Para una historia o tarea que requiere desarrollo, deberán cumplirse ambas condiciones:

1. El estado Jira es Closed.
2. Todos los PRs necesarios para la release están fusionados en destinos válidos para ella.

Para OCPBUGS, la condición Jira será Done o Verified. Una tarea que legítimamente no requiere PR quedará terminada al alcanzar su estado de finalización Jira, sin exigir una marca manual adicional.

| Evidencia | Resultado presentado |
|---|---|
| Story Closed y todos los PRs necesarios fusionados en destinos válidos | Entregada. |
| Story Closed y algún PR necesario abierto o en draft | Completada en Jira; entrega pendiente. |
| Story abierta y PRs necesarios fusionados | Pendiente de Jira. |
| Story Closed y PR necesario cerrado sin fusionar | Entrega no acreditada; indicar el PR. |
| Tarea Closed que legítimamente no necesita PR | Terminada. |
| OCPBUGS Done o Verified con los PRs necesarios fusionados | Entregado. |
| Fusión únicamente en una rama incompatible | Entrega no acreditada para la release objetivo. |
| Backport necesario pendiente | Entrega pendiente de backport. |
| Evidencia de PRs incompleta o inaccesible | Entrega no verificable o basada en información desactualizada. |

Una consulta fallida o la ausencia de vínculos no demostrarán por sí mismas que una tarea no necesita PR. La identificación de PRs necesarios, tareas sin PR y ramas compatibles deberá concretarse durante la validación del dominio.

No se requiere un segundo porcentaje global de entrega.

### 4.10. Calendario y objetivos de release

El proyecto utilizará inicialmente Branch Cut como fecha límite. Feature Freeze y Code Freeze serán hitos opcionales. Todas estas fechas procederán del usuario.

La cabecera mostrará:

- Release objetivo configurada.
- Fecha límite de Branch Cut.
- Próximo hito configurado que todavía no haya vencido, cuando exista.
- Días restantes o de retraso.
- Procedencia manual de las fechas.

Los hitos vencidos permanecerán identificables. Si no existen hitos futuros, la vista no inventará una fecha siguiente.

La release del proyecto será independiente de los objetivos Jira. Para cada épica se distinguirán al menos las siguientes situaciones:

| Situación Jira | Presentación |
|---|---|
| Incluye la release del proyecto | Objetivo compatible. |
| No tiene objetivo y la consulta fue completa | Objetivo ausente. |
| Tiene objetivos que no incluyen la release del proyecto | Discrepancia de release. |
| Tiene varios objetivos | Mostrar todos e indicar si incluyen el objetivo del proyecto. |
| El objetivo no pudo consultarse | Objetivo no verificable. |

Una modificación posterior en Jira actualizará la información observada sin cambiar la release configurada ni escribir en Jira.

### 4.11. Filtros y motivos de atención

La vista del proyecto incluirá como mínimo:

| Filtro | Resultado esperado |
|---|---|
| Objetivos ausentes | Épicas cuya ausencia de objetivo se ha podido comprobar. |
| Elementos bloqueados | Trabajo con bloqueos conocidos, incluyendo dependencias externas que lo bloquean. |
| PRs sin fusionar | PRs en borrador, abiertos o cerrados sin fusionar, mostrando su estado concreto. |

Cada resultado conservará el contexto suficiente para identificar su iniciativa, épica o ticket asociado, cuando exista.

La vista explicará los motivos disponibles de atención: dependencia bloqueante, objetivo diferente, revisión pendiente, cambios solicitados, CI fallida o pendiente, conflicto, backport pendiente, rama incompatible o información desactualizada.

La falta de evidencia no se presentará como un bloqueo confirmado. Los filtros no modificarán el alcance persistente del proyecto.

### 4.12. Sincronización y frescura

El servicio conservará de forma persistente el último grafo válido y el resultado de las últimas consultas de Jira y GitHub.

| Evento | Comportamiento requerido |
|---|---|
| Arranque del servicio | Encolar proyectos nunca sincronizados o cuya última sincronización satisfactoria exceda la ventana de frescura configurada. |
| Creación del proyecto | Iniciar el descubrimiento de las referencias iniciales. |
| Primera apertura sin datos | Mostrar sincronización inicial en curso mientras se ejecuta. |
| Apertura con datos vigentes | Mostrar inmediatamente el mapa disponible. |
| Apertura con datos antiguos | Mostrar inmediatamente el último grafo válido y solicitar actualización en segundo plano. |
| Servicio en ejecución | Actualizar periódicamente con una cadencia configurable, inicialmente de aproximadamente 20–30 minutos. |
| Actualización manual | Solicitar una sincronización desde la propia vista. |
| Incorporación de una referencia | Descubrir el trabajo añadido e integrarlo en el grafo existente. |
| Finalización de la actualización | Reflejar los nuevos resultados en la vista abierta sin reimportación. |

No habrá sincronizaciones simultáneas duplicadas para el mismo proyecto. Una incorporación realizada durante una ejecución se procesará en esa ejecución o en la siguiente actualización destinada a recogerla.

La ventana de frescura y la cadencia serán configurables. El intervalo exacto no es un requisito de producto.

Cada sincronización revisará registros y relaciones: descendientes, vínculos retirados o nuevos, objetivos Jira, estados, dependencias, PRs, revisiones, CI, ramas y backports.

### 4.13. Reconciliación segura

Una relación descubierta podrá retirarse únicamente cuando una consulta satisfactoria y suficientemente completa confirme que ya no existe en la fuente correspondiente.

La cobertura de la consulta deberá permitir distinguir un resultado vacío válido de datos incompletos por paginación, acceso limitado, error o interrupción.

Cuando desaparezca una evidencia se conservarán las demás evidencias válidas. La reconciliación automática nunca eliminará una incorporación manual.

Una ejecución parcialmente satisfactoria podrá incorporar información verificada, pero no deberá declarar vigente una cobertura que no consiguió comprobar.

### 4.14. Fallos y recuperación

Jira y GitHub mantendrán estados independientes de sincronización.

Para cada fuente se mostrará la última consulta satisfactoria, el estado actual de actualización, la indicación de antigüedad o indisponibilidad y un motivo comprensible cuando esté disponible.

| Situación | Resultado observable |
|---|---|
| GitHub falla y Jira responde | Se actualiza Jira; se conservan los PRs anteriores con su timestamp y advertencia de antigüedad. |
| Jira falla y GitHub responde | Se conserva la jerarquía Jira anterior y se actualizan los PRs verificables. |
| Ambas fuentes fallan con datos previos | Se conserva el último mapa válido y ambas fuentes aparecen desactualizadas o no disponibles. |
| Primera sincronización falla sin datos previos | Se muestra el fallo, la fuente afectada y la posibilidad de volver a actualizar. |
| Respuesta parcial o paginación incompleta | Se indica cobertura incompleta y se preservan las relaciones no verificadas. |
| Permisos insuficientes | Los datos afectados aparecen como no verificables. |
| Límite de peticiones | Se conserva la información anterior y se reintenta de manera controlada respetando el límite. |
| Recuperación de una fuente | Se actualizan sus datos y timestamp tras una consulta satisfactoria y desaparece la advertencia correspondiente. |

El sistema no mostrará un estado global de actualidad satisfactoria cuando alguna fuente relevante permanezca desactualizada o sin verificar.

### 4.15. Seguridad y operación

- Todas las consultas externas se realizarán desde el servidor.
- Las credenciales de Jira y GitHub tendrán permisos de solo lectura.
- Las credenciales y secretos no se enviarán al navegador ni se incluirán en registros de ejecución.
- Las referencias introducidas se interpretarán como identificadores de las fuentes admitidas.
- Los datos de trabajo y la caché permanecerán en un entorno autorizado.
- Las consultas respetarán los límites de las fuentes y utilizarán reintentos controlados.
- La configuración y las incorporaciones manuales se guardarán localmente en el portal, sin escribir en Jira ni GitHub.

## 5. Criterios de aceptación observables

### 5.1. Configuración y ampliación

| ID | Escenario | Resultado esperado |
|---|---|---|
| AC-01 | Crear un proyecto con release, Branch Cut y OCPSTRAT válidos. | Se conserva la configuración y comienza el descubrimiento. |
| AC-02 | Introducir la misma referencia mediante clave y URL. | Se reconoce el mismo issue y no se duplica su cómputo. |
| AC-03 | Omitir un campo obligatorio o introducir una fecha o clave inválida. | Se indica el error concreto y no se inicia un proyecto inválido. |
| AC-04 | Crear el proyecto mientras Jira está inaccesible. | La configuración válida se conserva; el fallo de verificación queda visible y permite reintentar. |
| AC-05 | Añadir un OCPSTRAT, una épica y un bug después de la sincronización inicial. | Se descubren y aparecen en el mismo proyecto sin perder el trabajo previo. |
| AC-06 | Reiniciar el servicio. | Se recuperan release, fechas, referencias explícitas y último grafo válido. |

### 5.2. Descubrimiento y alcance

| ID | Escenario | Resultado esperado |
|---|---|---|
| AC-07 | Descubrir OCPSTRAT-4135 usando las evidencias del escenario de referencia. | Aparecen CNTRLPLANE-5197, las seis tareas de referencia y sus PRs verificables sin introducir individualmente cada vínculo. |
| AC-08 | Consultar OSDOCS-24798 en el escenario de referencia. | Aparece como documentación relacionada y no incrementa los totales por defecto. |
| AC-09 | Incorporar manualmente OSDOCS-24798 y volver a sincronizar. | Permanece en el alcance y se contabiliza una sola vez. |
| AC-10 | Descubrir un bug previamente añadido como raíz bajo una épica. | Se mantienen ambas rutas con una única identidad y un único cómputo en el agregado común. |
| AC-11 | Una historia depende de otra externa que la bloquea. | La dependencia y el bloqueo son visibles; el elemento externo no aumenta el alcance. |
| AC-12 | Un ticket externo comparte release Jira con el proyecto sin pertenecer a su jerarquía. | No se incorpora automáticamente al alcance. |
| AC-13 | Un PR menciona una clave Jira en su título o descripción sin vínculo explícito. | Aparece como asociación descubierta y se indica la procedencia. |
| AC-14 | El mismo PR está asociado a dos historias. | Se puede consultar desde ambas y se cuenta una sola vez en el agregado común. |
| AC-15 | Consultar openshift/hypershift#10612 en el conjunto de referencia. | Se conservan las asociaciones con CNTRLPLANE-5200 y CNTRLPLANE-5276, diferenciando sus evidencias. |
| AC-16 | Una consulta de asociaciones devuelve resultados vacíos, pendientes o fallidos. | La vista distingue ausencia confirmada, consulta pendiente e imposibilidad de verificación. |
| AC-17 | Expandir el mapa y abrir issues y PRs. | La navegación conserva el contexto y cada enlace conduce al recurso canónico correspondiente. |

### 5.3. Avance y entrega

| ID | Escenario | Resultado esperado |
|---|---|---|
| AC-18 | Evaluar los workflows validados de Story, Task, Epic, OCPSTRAT y OCPBUGS. | Cada tipo utiliza exclusivamente los estados de finalización definidos para él. |
| AC-19 | Una Story está en Done o Verified, pero no en Closed. | No se considera completada por aplicar el workflow de OCPBUGS. |
| AC-20 | Una épica pasa a Testing y un OCPSTRAT pasa a Release Pending. | Ambos muestran su condición propia de finalización Jira. |
| AC-21 | Cambian exclusivamente la revisión, CI o estado de un PR. | El avance Jira permanece idéntico. |
| AC-22 | Una Story Closed tiene dos PRs necesarios y uno permanece abierto. | Jira aparece completado y la entrega pendiente, identificando el PR. |
| AC-23 | Una Story sigue abierta con todos los PRs necesarios fusionados. | La entrega permanece pendiente de Jira. |
| AC-24 | Una Story Closed tiene todos los PRs necesarios fusionados en destinos válidos. | Se acredita la entrega. |
| AC-25 | Un OCPBUGS Verified tiene todos los PRs necesarios fusionados. | Se acredita la entrega utilizando el workflow de bugs. |
| AC-26 | Se cierra una tarea identificada legítimamente como trabajo sin PR. | Aparece terminada sin solicitar una marca manual adicional. |
| AC-27 | Un PR se fusiona únicamente en una rama incompatible o falta un backport necesario. | No se acredita la entrega y se explica el motivo. |
| AC-28 | No se puede verificar la existencia o necesidad de los PRs. | No se afirma una entrega sin evidencia suficiente; el estado Jira permanece visible. |
| AC-29 | Jira devuelve un estado o tipo no reconocido. | La condición queda identificada para revisión y no se marca silenciosamente como completada. |

### 5.4. Calendario y atención

| ID | Escenario | Resultado esperado |
|---|---|---|
| AC-30 | Configurar Branch Cut y dos hitos opcionales. | La cabecera muestra Branch Cut como deadline, el siguiente hito aplicable, los días correspondientes y la procedencia manual. |
| AC-31 | Transcurre la fecha de un hito o de Branch Cut. | Se identifica el vencimiento y el retraso sin inventar fechas futuras. |
| AC-32 | Una épica carece de objetivo, tiene un objetivo incompatible o tiene varios objetivos. | Cada situación se identifica con sus valores reales y compatibilidad. |
| AC-33 | No se consigue consultar el objetivo de una épica. | Se muestra como no verificable y no como objetivo ausente confirmado. |
| AC-34 | Jira modifica el objetivo de una épica. | La siguiente sincronización refleja el cambio; la release configurada permanece intacta. |
| AC-35 | Aplicar los filtros de objetivos ausentes, bloqueos y PRs sin fusionar. | Cada filtro devuelve los elementos adecuados, explica el motivo y conserva el contexto jerárquico. |

### 5.5. Sincronización y recuperación

| ID | Escenario | Resultado esperado |
|---|---|---|
| AC-36 | Arrancar el servicio con proyectos nuevos, antiguos y vigentes. | Se encolan los nuevos y antiguos según la ventana configurada. |
| AC-37 | Abrir por primera vez un proyecto sin datos. | Se muestra la sincronización inicial, no un mapa vacío definitivo. |
| AC-38 | Abrir un proyecto antiguo mientras las fuentes responden lentamente. | Se muestra primero el último grafo válido y se inicia la actualización en segundo plano. |
| AC-39 | Transcurre la cadencia configurada. | El proyecto se actualiza sin intervención manual. |
| AC-40 | Solicitar actualización manual repetidamente durante otra ejecución. | No se ejecutan trabajos simultáneos duplicados para el proyecto. |
| AC-41 | Añadir una referencia durante una sincronización. | La referencia se procesa en la ejecución actual o en la siguiente actualización correspondiente. |
| AC-42 | Cambiar un objetivo Jira, añadir un PR y modificar su revisión o CI. | Tras sincronizar, los cambios aparecen en la vista abierta sin reimportar, editar ni redesplegar la aplicación. |
| AC-43 | GitHub falla mientras Jira responde correctamente. | Los PRs anteriores continúan visibles con su timestamp y advertencia de antigüedad; Jira refleja sus cambios. |
| AC-44 | Jira falla mientras GitHub responde correctamente. | Se conserva la jerarquía Jira anterior y se actualizan los PRs verificables. |
| AC-45 | Una consulta devuelve una página incompleta, un error de permisos o un límite de peticiones. | Se conserva la evidencia anterior afectada y se indica la cobertura incompleta. |
| AC-46 | Una consulta completa confirma la retirada de una relación descubierta. | Desaparece esa relación sin eliminar rutas alternativas ni incorporaciones manuales. |
| AC-47 | Una fuente se recupera después de fallar. | Se actualizan sus datos y su último timestamp satisfactorio; desaparece la advertencia correspondiente. |
| AC-48 | Fallan ambas fuentes en la primera sincronización. | Se muestra un estado de error recuperable, con la configuración conservada y una acción para reintentar. |

### 5.6. Seguridad

| ID | Escenario | Resultado esperado |
|---|---|---|
| AC-49 | Inspeccionar las respuestas al navegador y los registros de una sincronización satisfactoria o fallida. | No aparecen credenciales ni secretos de las fuentes. |
| AC-50 | Crear, ampliar y actualizar un proyecto. | Las operaciones externas se limitan a consultas de lectura y respetan los límites de las fuentes. |

## 6. Decisiones de prueba

### 6.1. Estrategia

La costura principal de prueba será el **comportamiento público del proyecto de release**: crear, abrir, ampliar, actualizar y consultar el mapa resultante.

Las pruebas verificarán resultados visibles y persistentes, no la estructura interna del grafo, las consultas concretas, el número de componentes o la tecnología elegida.

El repositorio contiene el diseño funcional y la estructura inicial del proyecto. Todavía no dispone de una aplicación ni de una suite de pruebas que establezca convenciones reutilizables. El prototipo y el escenario aceptado constituyen el precedente funcional.

### 6.2. Costuras de prueba

| Costura | Propósito | Evidencia observable |
|---|---|---|
| Proyecto de release mediante la interfaz pública de la aplicación | Cubrir el recorrido principal y las reglas de negocio. | Configuración conservada, alcance, mapa, totales, estados de entrega, filtros y frescura. |
| Frontera de lectura de Jira y GitHub | Reproducir respuestas completas, cambios, errores y datos parciales sin modificar las fuentes reales. | Asociaciones, procedencia, cobertura, reconciliación y recuperación. |
| Tiempo controlado en los escenarios de sincronización | Verificar vencimientos, ventanas de frescura y cadencia sin esperar intervalos reales. | Inicio de actualizaciones, timestamps, hitos vencidos y días restantes. |

Las dos últimas costuras sirven de apoyo a la prueba principal. Se preferirá ejercerlas a través del comportamiento público del proyecto.

### 6.3. Pruebas deterministas

Se preparará un conjunto controlado de respuestas representativas que incluya:

- Una iniciativa, una épica y las seis tareas del escenario de referencia.
- Una épica de documentación relacionada.
- Una dependencia externa dirigida.
- Un bug alcanzable mediante varias rutas.
- Un PR compartido con dos procedencias diferentes.
- PRs de varios repositorios y ramas.
- PRs en draft, abiertos, fusionados y cerrados sin fusionar.
- Backports pendientes y fusiones en ramas incompatibles.
- Tareas sin PR legítimo y asociaciones no verificables.
- Objetivos Jira ausentes, múltiples, incompatibles e inaccesibles.
- Estados Jira conocidos y desconocidos.
- Respuestas sucesivas que añaden, modifican y retiran relaciones.
- Fallos independientes de Jira y GitHub, respuestas parciales y recuperación.

Las pruebas de sincronización deberán comparar dos o más observaciones consecutivas del mismo proyecto para demostrar que los datos cambian correctamente y que las asociaciones manuales sobreviven.

### 6.4. Verificación con fuentes reales

La validación de integración se realizará en un entorno autorizado y con credenciales de solo lectura.

1. Contrastar OCPSTRAT-4135 y CNTRLPLANE-5197 con Jira.
2. Verificar la jerarquía y las seis tareas del escenario, documentando cualquier cambio real.
3. Identificar los campos y valores reales de objetivos, estados, tipos y relaciones.
4. Contrastar la asociación de OSDOCS-24798.
5. Verificar las asociaciones explícitas y textuales con GitHub, incluido el caso compartido de hypershift#10612 cuando siga disponible.
6. Contrastar las ramas y los backports relevantes para la release introducida por el usuario.
7. Comparar el recorrido implementado con la navegación y presentación del prototipo.

Las pruebas automatizadas no dependerán de que los tickets reales mantengan indefinidamente el mismo estado. Los cambios de las fuentes se reproducirán mediante escenarios controlados, sin escribir en Jira ni GitHub para provocar resultados de prueba.

### 6.5. Condición de aceptación del MVP

El MVP estará preparado para revisión cuando:

- El recorrido de creación, descubrimiento, ampliación y actualización funcione de extremo a extremo.
- Los criterios de aceptación aplicables estén verificados mediante pruebas reproducibles.
- Se haya contrastado el escenario real y documentado cualquier desviación.
- La interfaz permita identificar alcance, motivos de atención y frescura sin consultar cada fuente por separado.
- Las reglas que dependen de evidencia de dominio hayan sido validadas o permanezcan explícitamente identificadas como no verificables.
- Los fallos parciales no provoquen pérdidas de relaciones ni falsas afirmaciones de actualidad o entrega.

## 7. Fuera de alcance

- Dashboards de portfolio y comparativas entre releases.
- Notificaciones y alertas externas.
- Escritura o modificación de tickets, estados, objetivos y relaciones en Jira.
- Escritura, revisión o fusión de PRs desde el portal.
- Planificación de sprints.
- Importación automática de calendarios oficiales.
- Selección automática de la release objetivo desde Jira.
- Publicación pública de información interna.
- Un segundo porcentaje global obligatorio de entrega.
- Automatización de decisiones de entrega sin evidencia suficiente.
- Reproducción completa de las once secciones del prototipo.
- Importación genérica de extractos con formatos todavía no definidos.

## 8. Notas adicionales

### 8.1. Supuestos provisionales y decisiones diferidas

Los siguientes puntos deben quedar visibles durante la revisión humana. No constituyen decisiones confirmadas adicionales.

| ID | Punto pendiente | Tratamiento provisional recomendado |
|---|---|---|
| D-01 | Denominador del avance global | Conservar el cálculo del prototipo sobre tareas hoja únicas y presentar por separado la finalización propia de épicas y OCPSTRAT. Validar antes de aprobar la regla definitiva. |
| D-02 | Trabajo cancelado o descartado | Excluirlo del avance únicamente cuando pueda reconocerse de forma fiable mediante Jira y se apruebe esa política. |
| D-03 | Ausencia de tareas computables | Mostrar «Sin tareas computables» en lugar de asignar un porcentaje artificial. |
| D-04 | Identificación de tareas sin PR | Determinar qué evidencia permite reconocer trabajo legítimamente sin desarrollo. No exigir una marca manual adicional ni inferirlo de una consulta fallida. |
| D-05 | PRs necesarios para una release | Validar cómo distinguir PRs obligatorios, sustituidos, descartados o destinados a otras releases. En caso de incertidumbre, mostrar entrega no verificable. |
| D-06 | Correspondencia release-rama | Contrastar las convenciones reales de repositorios, ramas y backports antes de automatizar la clasificación. |
| D-07 | Campos y workflows Jira | Obtener y comprobar identificadores y nombres reales para jerarquía, objetivos, tipos, estados y relaciones de desarrollo. |
| D-08 | Tipos de issue adicionales | Identificarlos explícitamente hasta disponer de una regla de finalización validada. |
| D-09 | Cobertura de descubrimiento GitHub | Confirmar los repositorios consultables y la cobertura real de búsqueda y permisos. Una cobertura limitada deberá ser visible. |
| D-10 | Otros deadlines | Mantener Branch Cut como fecha límite inicial. Posponer la selección alternativa de Feature Freeze o Code Freeze. |
| D-11 | Primera release y fechas concretas | El usuario las proporcionará mediante el formulario. La versión y las fechas del prototipo no serán valores obligatorios ni predeterminados del dominio. |
| D-12 | Diseño visual definitivo | Contrastar la implementación con el prototipo antes de cerrar las decisiones visuales y de navegación. |
| D-13 | Tecnología y persistencia | Seleccionar durante la planificación técnica el almacenamiento, framework y mecanismo de actualización de la vista, manteniendo los contratos observables de esta especificación. |

### 8.2. Secuencia propuesta de tickets para revisión humana

Esta secuencia delimita el trabajo previsto. No constituye una aprobación de tickets ni convierte los supuestos provisionales en requisitos confirmados.

| Orden | Ticket propuesto | Resultado verificable | Decisiones asociadas |
|---|---|---|---|
| 1 | Validar fuentes, escenario real y referencia visual | Inventario comprobado de campos, workflows, relaciones, PRs, ramas y patrones del prototipo. | D-04 a D-09, D-12 |
| 2 | Configurar y conservar proyectos de release | Creación mediante formulario, validación, persistencia e incorporación posterior de referencias. | D-11, D-13 |
| 3 | Descubrir el alcance Jira | Jerarquía formal, enlaces relacionados, documentación, dependencias y pertenencia manual sin duplicaciones. | D-07, D-08 |
| 4 | Incorporar GitHub y asociaciones compartidas | PRs explícitos y descubiertos, procedencia, ramas, revisiones, CI y bloqueos. | D-05, D-06, D-09 |
| 5 | Sincronizar y reconciliar el grafo persistentemente | Arranque, apertura, cadencia, actualización manual, fallos parciales, deduplicación y recuperación. | D-13 |
| 6 | Presentar el mapa y la cabecera de release | Navegación expandible, URLs canónicas, calendario manual, discrepancias y frescura por fuente. | D-10, D-12 |
| 7 | Mostrar avance Jira, entrega y motivos de atención | Workflows validados, indicadores, condiciones de entrega y filtros con contexto. | D-01 a D-08 |
| 8 | Verificar el recorrido completo | Evidencia de aceptación del escenario real y de los escenarios controlados de cambios, duplicados y fallos. | Revisión de decisiones aplicables |

Los tickets que incorporen una regla pendiente deberán identificarla expresamente para revisión antes de implementar una interpretación definitiva.

### 8.3. Glosario

| Término | Definición |
|---|---|
| Proyecto | Espacio persistente de seguimiento de una release objetivo. |
| Release objetivo | Versión OCP que el usuario configura explícitamente en el portal. |
| Objetivo Jira | Release o conjunto de releases registrado en un issue de Jira. |
| Referencia inicial | OCPSTRAT proporcionado por el usuario para iniciar el descubrimiento. |
| Alcance | Conjunto de elementos que pertenecen al trabajo supervisado para una release. |
| Incorporación manual | Decisión explícita de incluir un elemento en el alcance del proyecto. |
| Enlace relacionado | Asociación relevante que por sí sola no determina la pertenencia al alcance. |
| Dependencia externa | Trabajo ajeno al alcance que puede condicionar su ejecución o entrega. |
| Nodo compartido | Elemento con una identidad única y múltiples relaciones dentro del grafo. |
| Asociación descubierta | Vínculo identificado mediante evidencia indirecta, como una clave Jira presente en un PR. |
| Avance Jira | Proporción de trabajo completado conforme a los estados Jira aplicables a cada tipo de issue. |
| Entrega | Finalización Jira y fusión de todos los PRs necesarios para la release, cuando sean aplicables. |
| Backport | Incorporación de un cambio a otra rama de destino para una release determinada. |
| Branch Cut | Hito de separación de la rama de release y fecha límite inicial del proyecto. |
| Frescura | Grado de actualidad de la información según la última consulta satisfactoria de cada fuente. |
| Cobertura | Parte de los registros y relaciones que una consulta ha podido comprobar de manera fiable. |
| Último grafo válido | Información conservada a partir de las últimas consultas satisfactorias de cada fuente. |