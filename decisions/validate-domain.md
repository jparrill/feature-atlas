# Feature Atlas — Validación del dominio y del prototipo

**Tarjeta:** TQ-0001 · `validate-domain`  
**Fecha del contraste:** 15 de diciembre de 2026  
**Referencia:** diseño y especificación del snapshot `b15a2f9172e582af721a83dd727008258cbdc14c`.

## 1. Resultado y calidad de la evidencia

Se han recorrido las once secciones del [prototipo](http://100.108.82.122:8452/#lb) mediante Chromium y Playwright, consultado su agenda, inspeccionado su lógica de presentación y contrastado sus datos con los metadatos accesibles de Jira y los PRs de GitHub.

La estructura del escenario coincide con la entrevista en el último mapa disponible. GitHub confirma nueve PRs distintos asociados por título a tres historias. La lectura directa de los nueve issues de Jira devuelve HTTP 404 por inexistencia o falta de permisos; por tanto, su jerarquía actual, sus campos individuales y sus enlaces de desarrollo originales siguen sin verificación independiente.

Se emplean cuatro niveles de evidencia:

| Nivel | Significado |
|---|---|
| **P — Prototipo** | Observación de la interfaz, su código de presentación o su snapshot. |
| **J — Jira** | Respuesta directa de la API de Jira, limitada a la visibilidad disponible. |
| **G — GitHub** | Respuesta directa de la API de GitHub. |
| **S — Supuesto** | Decisión de negocio pendiente de validación o aprobación. |

La indisponibilidad de un dato no acredita su ausencia. La validación no requiere modificar los criterios funcionales aprobados.

## 2. Comparación de las once secciones

### 2.1. Recorrido observado — P

Se utilizó la navegación de la aplicación en un navegador real, permitiendo únicamente solicitudes GET al origen del prototipo. Para cada enlace se esperó a que estuviera visible el panel correspondiente. Los porcentajes siguientes son los indicadores observados en el prototipo, no resultados del futuro cálculo de Feature Atlas. Los enlaces a PR son apariciones en el panel, no necesariamente PRs únicos.

| Sección | Fragmento | Avance observado | Enlaces PR | Patrón que conservar |
|---|---|---:|---:|---|
| Mapa | `#overview` | 52 % | 0 | Resumen navegable, agrupación visual del trabajo, acceso a iniciativas y calendario. |
| Deterministic LB IP | `#lb` | 7 % | 21 | Índice interno Day 1/Day 2, jerarquía de issues y PR compartido visible en ambas rutas. |
| AWS v1 → v2 | `#OCPSTRAT-3955` | — | 2 | Acceso directo a una iniciativa y representación de avance no disponible. |
| DR | `#dr` | 76 % | 25 | Índice interno para dos iniciativas de restauración y separación de sus árboles. |
| Autoscaler 4.20.z | `#OCPSTRAT-3951` | — | 1 | Iniciativa pequeña con trabajo de backport identificable y acceso al PR. |
| ROSA/HCP y Seaplane | `#OCPSTRAT-4071` | 20 % | 5 | Contexto de revisión junto al trabajo correspondiente. |
| Migración de QE | `#OCPSTRAT-4009` | 61 % | 54 | Navegación de árboles extensos e indicadores compactos para reducir la carga visual. |
| TTL de eventos | `#OCPSTRAT-3679` | 29 % | 30 | Múltiples PRs por conjunto de tareas, con señales individuales de desarrollo. |
| Sharding de etcd | `#OCPSTRAT-3150` | 67 % | 12 | Lectura conjunta de jerarquía y actividad de varios PRs. |
| AWS EFA | `#OCPSTRAT-3232` | — | 2 | Información de desarrollo visible aunque el indicador de avance no tenga porcentaje. |
| Métricas de CSR | `#OCPSTRAT-3968` | — | 2 | Presentación compacta de iniciativas con pocos elementos. |

Los once paneles se abrieron satisfactoriamente. El recorrido comprobó la navegación y el contenido renderizado; no constituye una prueba de actualización de las fuentes ni de todos los estados de error.

### 2.2. Patrones transversales — P

| Aspecto | Observación | Decisión para el MVP |
|---|---|---|
| Navegación | Barra lateral con sección y porcentaje, selector alternativo y fragmentos de URL. | Conservar acceso directo, selección visible y navegación de vuelta al resumen. Generar las secciones desde el proyecto. |
| Agrupación | `#lb` agrupa OCPSTRAT-4135 y OCPSTRAT-3926; `#dr` agrupa OCPSTRAT-2180 y OCPSTRAT-2181. | Permitir recorrer iniciativas sin convertir las agrupaciones editoriales del prototipo en relaciones Jira. |
| Jerarquía | Árbol por iniciativa, épica y tarea; enlaces a PR junto al issue. | Proyectar el grafo mediante ramas expandibles, diferenciando expansión y apertura de la fuente. |
| Identidad | Clave, título, estado y enlaces visibles. | Mantener identidad canónica, contexto y procedencia incluso en resultados filtrados. |
| Indicadores | Porcentajes en navegación, detalle de completitud y pendientes. | Mostrar completados, total y porcentaje cuando exista denominador validado. Separar estado propio y avance descendiente. |
| PRs | Repositorio y número, señales de CI, revisión, conflictos, bloqueo, etiquetas y procedencia. | Conservar señales compactas, añadir rama destino y distinguir draft, abierto, fusionado y cerrado sin fusionar. |
| Frescura | Barra con estado y hora diferenciados para Jira y GitHub, advertencias y acción Actualizar. | Mantener la barra y distinguir última consulta satisfactoria, actualización en curso, cobertura parcial y datos antiguos. |
| Densidad | Algunas iniciativas contienen decenas de enlaces PR. | Cargar el resumen antes del detalle, permitir contraer ramas y preservar el contexto al filtrar. |

El prototipo utiliza `relatedRoot` o `parent` para construir su árbol y combina enlaces de issues con asociaciones GitHub. Esa representación no demuestra por sí misma la pertenencia formal al alcance.

### 2.3. Agenda y calendario — P

La [agenda de release](http://100.108.82.122:8452/ocp52-release-agenda.html) presenta una cuenta atrás de Branch Cut, una cronología de sprints y una sección de hitos críticos. La fecha de Target Branch Cut observada es **23 de abril de 2027** para OCP 5.2.

Se conservarán la cuenta atrás, la fecha destacada, el próximo hito y la identificación de vencimientos. Release y fechas procederán exclusivamente del formulario. OCP 5.2 y la fecha observada son ejemplos del prototipo, no valores predeterminados. La cronología de sprints queda fuera del MVP.

## 3. Contraste del escenario Day 1

### 3.1. Referencia disponible — P

El endpoint de lectura `/api/snapshot` del prototipo comunicó las siguientes comprobaciones:

| Fuente | `checkedAt` UTC | Advertencias comunicadas |
|---|---|---:|
| Jira | 2026-12-15 21:21:04 | 0 |
| GitHub | 2026-12-15 21:21:28 | 0 |

Son timestamps declarados por el prototipo. No garantizan cobertura completa ni sustituyen la comprobación directa.

### 3.2. Inventario de issues — P + J

| Issue | Tipo y estado en el prototipo | Relación observada | Contraste directo Jira |
|---|---|---|---|
| OCPSTRAT-4135 | Feature · In Progress | Raíz Day 1 | 404 · no verificable |
| CNTRLPLANE-5197 | Epic · In Progress | Padre OCPSTRAT-4135 | 404 · no verificable |
| CNTRLPLANE-5198 | Story · In Progress | Padre CNTRLPLANE-5197 | 404 · no verificable |
| CNTRLPLANE-5199 | Story · In Progress | Padre CNTRLPLANE-5197 | 404 · no verificable |
| CNTRLPLANE-5200 | Story · In Progress | Padre CNTRLPLANE-5197 | 404 · no verificable |
| CNTRLPLANE-5201 | Story · To Do | Padre CNTRLPLANE-5197 | 404 · no verificable |
| CNTRLPLANE-5202 | Story · To Do | Padre CNTRLPLANE-5197 | 404 · no verificable |
| CNTRLPLANE-5276 | Task · In Progress | Padre CNTRLPLANE-5197 | 404 · no verificable |
| OSDOCS-24798 | Epic · New | Referencia de padre OCPSTRAT-4135 y vínculo de documentación | 404 · no verificable |

La composición observada conserva la épica de desarrollo, las cinco Stories, la Task y la épica documental descritas en la especificación. No se detectan diferencias de composición respecto a la entrevista en esta instantánea. No puede afirmarse que Jira mantenga actualmente todas esas relaciones.

**Documentación:** OCPSTRAT-4135 contiene `is documented by` hacia OSDOCS-24798 y esta contiene `documents` en sentido inverso. La presencia simultánea de `parent` en el prototipo sigue siendo ambigua. El escenario de aceptación debe presentar la documentación como relacionada, sin incrementar el alcance salvo incorporación manual. Antes de generalizar la clasificación se comprobará la relación de origen en Jira; no se codificará una excepción por número de issue.

**Relaciones adicionales:** OCPSTRAT-4135 muestra vínculos `blocks` y `relates to`; CNTRLPLANE-5197 contiene `split from`; CNTRLPLANE-5200 y CNTRLPLANE-5276 presentan una relación genérica recíproca. Estas relaciones no son evidencia de descendencia.

### 3.3. Limitación de Jira — J

Se consultaron individualmente los nueve issues mediante `GET /rest/api/3/issue/{key}`, solicitando tipo, estado, padre, enlaces y versiones. Jira respondió HTTP 404 con un mensaje que no distingue inexistencia de falta de permisos. Una consulta adicional mediante la API v2 para la raíz devolvió igualmente 404 y la búsqueda JQL por clave no devolvió resultados visibles.

La lectura de metadatos generales y de determinados workflows sí fue posible. La visibilidad de ese catálogo no acredita acceso a cada issue. El proyecto OSDOCS tampoco devolvió su catálogo de estados en la consulta realizada.

**Consecuencia técnica:** registrar los nueve resultados individuales como no verificables. No interpretar el resultado JQL vacío como retirada de la iniciativa ni sustituir información persistida por conjuntos vacíos.

## 4. Inventario Jira comprobado

### 4.1. Tipos y workflows — J

Se consultaron los catálogos `issuetype`, `status` y `project/{projectKey}/statuses` de la API REST v3. Los siguientes identificadores se han observado directamente en los metadatos accesibles.

| Proyecto / tipo | ID de tipo | Estados aprobados de finalización | Verificación del workflow |
|---|---:|---|---|
| CNTRLPLANE · Story | 10009 | Closed `6` | Confirmado en el catálogo del proyecto. |
| CNTRLPLANE · Task | 10014 | Closed `6` | Confirmado en el catálogo del proyecto. |
| CNTRLPLANE · Epic | 10000 | Dev Complete `10155`, Testing `10156`, Release Pending `10158`, Closed `6` | Los cuatro estados están disponibles. |
| OCPSTRAT · Feature | 10142 | Release Pending `10158`, Closed `6` | Ambos estados están disponibles. Feature coincide con el tipo observado para la raíz en el prototipo. |
| OCPBUGS · Bug | 10016 | Done `10014`, Verified `10157` | Verified está disponible. Done existe en el catálogo global, pero no aparece en el workflow Bug consultado. |

Otros estados observados: New `10142`, To Do `10017` e In Progress `3`. Los identificadores de tipos y estados pertenecen a catálogos diferentes, aunque sus valores numéricos puedan coincidir.

**Diferencia relevante:** el workflow accesible de Bug en OCPBUGS incluye POST, Closed, MODIFIED, Verified, ON_QA, ASSIGNED, Release Pending y New. No incluye Done. No se sustituirá Done por Closed, ni se ampliará automáticamente la regla de finalización. Se mantiene la regla funcional aprobada Done o Verified y se registra Done como estado pendiente de corroboración en el contexto aplicable. La presencia de Closed en este workflow no le concede por sí misma valor de finalización.

El proyecto CNTRLPLANE también dispone de Bug con un workflow distinto. El tipo Bug por sí solo no permite aplicar la regla de OCPBUGS. Los tipos y estados sin correspondencia validada deberán aparecer identificados para revisión.

### 4.2. Campos — J

| ID API | Nombre comprobado | Uso y grado de verificación |
|---|---|---|
| `issuetype` | Issue Type | Identidad del tipo; catálogo confirmado. |
| `status` | Status | Estado Jira; catálogo confirmado. |
| `parent` | Parent | Candidato para jerarquía formal. Valores del escenario no accesibles. |
| `customfield_10014` | Epic Link | Campo de jerarquía disponible en el catálogo; aplicabilidad actual sin verificar. |
| `customfield_10018` | Parent Link | Campo de jerarquía disponible; aplicabilidad sin verificar. |
| `issuelinks` | Linked Issues | Relaciones explícitas y dirigidas. Valores individuales no accesibles. |
| `customfield_10855` | Target Version | Tipo array. Candidato a objetivos múltiples; uso por proyecto sin verificar. |
| `customfield_10886` | Target Release | Tipo version. Candidato a objetivo de release; uso por proyecto sin verificar. |
| `customfield_10776` | Internal Target Release and Milestone | Campo distinto del objetivo anterior; semántica pendiente. |
| `customfield_10495` | BZ Target Release | Campo específico disponible; no asumir equivalencia. |
| `fixVersions` | Fix versions | Versiones de corrección; no asumir que sean el objetivo funcional. |
| `customfield_10000` | Development | Campo de desarrollo identificado. Estructura, permisos y contenido del escenario sin verificar. |

El catálogo confirma nombres e identificadores, no qué campo utiliza cada proyecto para sus objetivos. La aplicación deberá resolver la correspondencia por contexto Jira validado y conservar los valores originales. Un campo ausente de la respuesta no equivale a una lista de objetivos vacía.

### 4.3. Relaciones dirigidas — J + P

| ID | Nombre Jira | Sentido saliente | Sentido entrante | Tratamiento |
|---|---|---|---|---|
| 10000 | Blocks | `blocks` | `is blocked by` | Dependencia dirigida; mostrar bloqueo sobre el elemento afectado cuando el bloqueador siga abierto. |
| 10079 | Document | `documents` | `is documented by` | Documentación relacionada; no implica alcance por el vínculo. |
| 10077 | Related | `relates to` | `is related to` | Asociación contextual, sin inferir bloqueo. |
| 10120 | Work item split | `split to` | `split from` | Conservar la relación y dirección sin inferir descendencia ni sustitución automática. |

Los nombres y sentidos proceden de `GET /rest/api/3/issueLinkType`. Coinciden con las etiquetas relevantes del mapa observado. La instancia concreta de cada vínculo sigue pendiente de lectura directa.

## 5. GitHub: asociaciones, cobertura y ramas

### 5.1. Método — G

Se ejecutaron búsquedas por cada una de las seis claves CNTRLPLANE de referencia, restringidas a `openshift/hypershift` y `openshift/release`, con `is:pr in:title,body`. Después se consultó individualmente cada PR encontrado mediante `GET /repos/{owner}/{repo}/pulls/{number}`.

Las seis búsquedas comunicaron `incomplete_results=false`. Los resultados devueltos cubrieron sus respectivos `total_count`: 2, 2, 5, 0, 0 y 0. La búsqueda en estos dos repositorios no demuestra cobertura de otros repositorios, referencias únicamente presentes en Jira, comentarios, repositorios inaccesibles ni contenido todavía no indexado.

### 5.2. PRs comprobados — P + G

Todos los PRs de esta tabla tienen como rama destino `main`. Los nueve títulos contienen la clave indicada; los nueve son no draft en la observación realizada.

| Issue por título | PR canónico | Estado observado |
|---|---|---|
| CNTRLPLANE-5198 | [openshift/hypershift#10562](https://github.com/openshift/hypershift/pull/10562) | Abierto |
| CNTRLPLANE-5198 | [openshift/release#90168](https://github.com/openshift/release/pull/90168) | Abierto |
| CNTRLPLANE-5199 | [openshift/hypershift#10573](https://github.com/openshift/hypershift/pull/10573) | Abierto |
| CNTRLPLANE-5199 | [openshift/release#90231](https://github.com/openshift/release/pull/90231) | Abierto |
| CNTRLPLANE-5200 | [openshift/hypershift#10612](https://github.com/openshift/hypershift/pull/10612) | Abierto |
| CNTRLPLANE-5200 | [openshift/hypershift#10624](https://github.com/openshift/hypershift/pull/10624) | Abierto |
| CNTRLPLANE-5200 | [openshift/hypershift#10561](https://github.com/openshift/hypershift/pull/10561) | Fusionado |
| CNTRLPLANE-5200 | [openshift/release#90159](https://github.com/openshift/release/pull/90159) | Abierto |
| CNTRLPLANE-5200 | [openshift/release#90520](https://github.com/openshift/release/pull/90520) | Cerrado sin fusionar |

El conjunto coincide con las asociaciones por título del snapshot para estas seis tareas: **nueve PRs únicos, siete abiertos, uno fusionado y uno cerrado sin fusionar**. El resultado representa una observación temporal, no una expectativa permanente de estado.

Las búsquedas de CNTRLPLANE-5201, CNTRLPLANE-5202 y CNTRLPLANE-5276 devolvieron cero coincidencias textuales en el ámbito consultado. Esto no demuestra que esas tareas carezcan de PR.

### 5.3. PR compartido: hypershift#10612

| Asociación | Evidencia | Resultado |
|---|---|---|
| CNTRLPLANE-5200 → #10612 | G: clave en título y cuerpo. P: asociación `title`. | Asociación textual comprobada. |
| CNTRLPLANE-5276 → #10612 | P: URL del PR en `jira.issues[CNTRLPLANE-5276].links` y asociación `linked`. G: sin coincidencia textual para 5276. | Enlace observado en el prototipo; origen Jira exacto no verificable directamente. |

El PR aparece dos veces al recorrer `#lb`. Debe conservarse una sola identidad de PR con dos asociaciones y sus evidencias independientes. La ausencia de CNTRLPLANE-5276 en el título o cuerpo no invalida el enlace observado.

El prototipo admite enlaces presentes en descripciones y comentarios de Jira, además de búsqueda por clave. Un enlace de ese tipo no se etiquetará automáticamente como vínculo del panel Development sin comprobar su origen.

### 5.4. Ramas y backports — G

- Los nueve PRs del escenario verificados apuntan a `main`, tanto en `openshift/hypershift` como en `openshift/release`.
- Como contraste independiente, [openshift/hypershift#10510](https://github.com/openshift/hypershift/pull/10510) está fusionado en `release-4.20`. Su título contiene `[release-4.20]` y su descripción identifica un backport manual de `#10260` a dicha rama.
- Se verifica así un ejemplo real de rama de mantenimiento y referencia explícita al PR original en HyperShift. No se ha demostrado una regla universal para todas las releases ni una convención equivalente en `openshift/release`.

**Decisión técnica:** conservar repositorio, número, `base.ref`, identidad del PR original cuando exista evidencia, estado y procedencia del vínculo de backport. La rama real prevalece sobre una etiqueta textual. Un backport constituye otro PR, no una modificación de la identidad del original.

`main` no acredita automáticamente la entrega en cualquier release. La correspondencia entre release configurada y destinos válidos requiere evidencia específica del repositorio y del ciclo de release.

### 5.5. PRs necesarios, sustituidos y trabajo sin PR

Existe un contraejemplo comprobado a la regla «todo PR asociado es obligatorio»: `openshift/release#90520` está cerrado sin fusionar y la conversación del PR contiene la indicación explícita de que se trata exclusivamente de un ensayo que no debe fusionarse, relacionado con `#90159`.

Esto demuestra que una asociación textual y el estado cerrado no bastan para determinar obligatoriedad. Tampoco demuestran por sí mismos que otro PR lo sustituya.

| Situación | Tratamiento compatible con la especificación |
|---|---|
| PR asociado por título o cuerpo | Mostrar asociación descubierta y procedencia; no inferir obligatoriedad. |
| PR con enlace explícito Jira | Mantener la evidencia del vínculo; evaluar separadamente su necesidad. |
| PR de ensayo expresamente identificado | Conservarlo visible y registrar la evidencia; no convertir su falta de fusión en obligación automática. |
| PR cerrado sin fusionar | No acreditar entrega mediante ese PR. Si su necesidad es desconocida, indicar no verificable. |
| PR sustituido | Exigir evidencia explícita de sustitución y relación con el sucesor. No inferirla por similitud ni por orden temporal. |
| Tarea sin resultados de búsqueda | No verificable respecto a la necesidad de PR. |
| Tarea legítimamente sin desarrollo | Cuando se disponga de evidencia de dominio suficiente, finalizar al completar Jira sin marca manual adicional. |
| Backport necesario pendiente | Mantener entrega pendiente e identificar el destino o PR que falta. |
| Rama válida o conjunto obligatorio desconocidos | Entrega no verificable; mantener visible el estado Jira. |

No se obtuvo evidencia suficiente para establecer un clasificador general de tareas legítimamente sin PR, sustituciones o conjuntos obligatorios. Estas reglas permanecen provisionales.

## 6. Decisiones técnicas derivadas

### 6.1. Identidad, alcance y procedencia

1. Identificar cada issue por instancia e ID estable Jira cuando se haya resuelto. Conservar su clave y URL canónica; normalizar provisionalmente por instancia y clave antes de resolver el ID.
2. Identificar cada PR por instancia GitHub, identidad del repositorio y número. Mantener el nombre del repositorio para presentación y enlaces.
3. Separar la pertenencia explícita al proyecto de las relaciones descubiertas. Calcular el alcance desde las incorporaciones explícitas y la jerarquía formal comprobada.
4. Representar una única asociación lógica por origen, destino y tipo, admitiendo varias evidencias: jerarquía, vínculo Jira, Development, URL Jira, título, descripción o incorporación manual.
5. Conservar la dirección de las dependencias. Una referencia de documentación, una relación genérica y una coincidencia de release no son descendencia.
6. Deduplicar por identidad dentro de cada agregado y controlar ciclos durante la expansión. La presentación puede mostrar varias rutas al mismo nodo.
7. Los identificadores de la entrevista se utilizarán exclusivamente como datos de verificación.

### 6.2. Cobertura y reconciliación

Registrar por fuente y ámbito consultado el instante, resultado, cobertura de páginas, repositorios visibles, evidencia obtenida y causa de fallo cuando corresponda.

| Estado | Condición |
|---|---|
| No comprobado | Todavía no se ha ejecutado la consulta correspondiente. |
| Verificado | Existe evidencia positiva identificable. |
| No encontrado | Consulta satisfactoria y suficientemente completa dentro del ámbito indicado, sin coincidencias. |
| No verificable | Error, permisos insuficientes, cobertura parcial o incertidumbre sobre la visibilidad. |

La búsqueda textual de CNTRLPLANE-5276 es el caso de control: cero coincidencias textuales en dos repositorios puede coexistir con un vínculo Jira observado. No se retirará una evidencia de otro origen por ese resultado.

Una sincronización parcial puede añadir observaciones verificadas, pero únicamente una comprobación completa del mismo origen y ámbito puede retirar una evidencia anterior. Se conservarán las demás rutas y las incorporaciones manuales.

### 6.3. Presentación y avance

No reutilizar literalmente la clasificación de completitud del prototipo, que presenta tareas hoja y señala Release Pending. Aplicar las reglas de Jira por proyecto, tipo y estado validados. Conservar visibles los estados reales y los desconocidos.

Las señales de GitHub, incluidas revisiones, CI, conflictos y estado de fusión, pertenecen al diagnóstico de entrega y atención. Nunca alterarán el porcentaje Jira. La falta de datos de una señal no se representa como resultado satisfactorio.

## 7. Decisiones provisionales para revisión

| ID | Resultado del contraste | Estado |
|---|---|---|
| D-01 | El prototipo utiliza tareas hoja. Se propone calcular sobre tareas hoja únicas en alcance y mostrar separadamente la finalización propia de épicas e iniciativas. | **Pendiente de aprobación del denominador.** |
| D-02 | El prototipo excluye determinadas resoluciones y estados. Excluir únicamente cancelaciones o descartes identificables de forma fiable y cuya política haya sido aprobada. | **Pendiente de aprobación.** |
| D-03 | Se observan indicadores sin porcentaje. Propuesta: «Sin tareas computables», evitando 0 % o 100 % artificiales. | **Pendiente de aprobación.** |
| D-04 | Las búsquedas sin resultados no demuestran trabajo legítimamente sin PR. | Evidencia de clasificación pendiente; no verificable. |
| D-05 | El PR de ensayo #90520 demuestra que asociación no equivale a obligatoriedad. | Clasificación general de necesarios y sustituidos pendiente. |
| D-06 | `main` observado en ambos repositorios y `release-4.20` comprobado como destino de backport en HyperShift. | Correspondencia completa release-rama pendiente. |
| D-07 | Catálogos de campos, tipos, estados y relaciones accesibles; issues individuales inaccesibles. Done no aparece en el workflow Bug de OCPBUGS consultado. | Validación parcial; completar por contexto antes de automatizar reglas no demostradas. |
| D-08 | Bug puede pertenecer a workflows distintos según proyecto. | Tipos adicionales sin regla aprobada se identifican para revisión. |
| D-09 | Cobertura textual comprobada para seis claves y dos repositorios. | Cobertura global no demostrada; comunicar límites. |
| D-12 | Once secciones recorridas y agenda contrastada. | Referencia visual documentada; contraste final pendiente de disponer del MVP. |

Se mantienen Branch Cut como fecha límite inicial y la introducción manual de release y fechas. La tecnología de persistencia y actualización de la aplicación corresponde a las tarjetas de implementación.

## 8. Verificación reproducible y pendientes de integración

### 8.1. Evidencia obtenida en esta tarjeta

| Comprobación | Resultado |
|---|---|
| Navegación de los once paneles mediante Chromium/Playwright | Comprobada; once paneles visibles tras seleccionar su sección. |
| Agenda y calendario del prototipo | HTML y cuenta atrás configurada contrastados. |
| Snapshot del prototipo | Nueve issues de referencia localizados; vínculo compartido observado. |
| Jira REST v3, catálogos generales | Campos, tipos, estados y relaciones consultados. |
| Jira REST v3, workflows de proyecto | CNTRLPLANE, OCPSTRAT y OCPBUGS consultados; OSDOCS no accesible. |
| Jira REST v3, nueve issues | Nueve respuestas 404; datos individuales no verificables. |
| GitHub, seis búsquedas de PRs | Nueve resultados únicos; sin indicación de búsqueda incompleta en esas consultas. |
| GitHub, detalle de PRs | Nueve PRs del escenario y un ejemplo independiente de backport contrastados. |

No se ejecutó una prueba del MVP ni una prueba del gate offline. El navegador se utilizó directamente sobre el prototipo accesible. No se solicitaron actualizaciones ni escrituras en las fuentes.

### 8.2. Procedimiento para cerrar las limitaciones de dominio

Antes de implementar las reglas de descubrimiento dependientes de campos concretos, repetir en un entorno autorizado de solo lectura:

1. Consultar los nueve issues mediante `GET /rest/api/3/issue/{key}` con los campos seleccionados y expansión de nombres y esquemas.
2. Comprobar `parent`, Epic Link y Parent Link contra una consulta completa de descendientes, incluyendo todas sus páginas. Conservar la relación original de OSDOCS-24798 para resolver la ambigüedad del prototipo.
3. Identificar el campo de objetivos realmente utilizado por cada contexto y distinguir valores vacíos, múltiples y no visibles.
4. Verificar de dónde procede el vínculo de CNTRLPLANE-5276 a #10612: Development, descripción, comentario u otro registro explícito. Mantener la procedencia específica.
5. Comprobar la disponibilidad de Done en los contextos aplicables de OCPBUGS sin establecer equivalencias con Closed.
6. Repetir las búsquedas GitHub con los repositorios y permisos autorizados, comprobar paginación y registrar diferencias respecto a las observaciones anteriores.
7. Contrastar la release introducida por el usuario con las ramas reales de los repositorios y obtener ejemplos inequívocos de sustitución y trabajo sin desarrollo antes de automatizar esas decisiones.

Conservar únicamente identificadores, campos relevantes, relaciones, estados, marcas temporales y resultados de cobertura. Las credenciales, cabeceras de autenticación, respuestas completas y datos personales innecesarios quedan fuera de la documentación y los fixtures.

### 8.3. Escenarios de regresión derivados

- Cinco Stories y una Task bajo la épica de desarrollo; documentación inicialmente relacionada y posterior incorporación manual persistente.
- #10612 accesible desde dos tareas, con evidencias distintas y un único cómputo en el agregado común.
- Búsqueda textual vacía para una tarea que tiene vínculo registrado por otra fuente.
- PR de ensayo cerrado sin fusionar frente a PR fusionado y PR abierto.
- Backport con rama de mantenimiento explícita y fusión únicamente en destino incompatible.
- Workflow Bug distinto de Story y estado global no observado en el workflow del proyecto.
- Respuesta Jira 404 ambigua, sin pérdida del grafo anterior ni falsa confirmación de ausencia.
- Cambio exclusivo de GitHub sin alteración del avance Jira.

Estos escenarios son una base para pruebas controladas posteriores. Los estados de las fuentes vivas no deben fijarse como invariantes de las pruebas automatizadas.

## 9. Conclusión

La referencia visual, el escenario observado, los catálogos Jira accesibles y las asociaciones GitHub quedan documentados con su nivel de evidencia. La principal limitación es la falta de lectura directa de los nueve issues Jira. La planificación puede utilizar el inventario comprobado, conservando explícitamente como no verificables las relaciones y reglas todavía no demostradas. No se requiere modificar el comportamiento aprobado.
