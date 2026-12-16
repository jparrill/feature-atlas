# Feature Atlas — Revisión del MVP frente al escenario real y al prototipo

**Tarjeta:** TQ-0008 · `review-real-release`  
**Fecha de revisión:** 16 de diciembre de 2026  
**Snapshot:** `c4fdefb3ecd30eb394f4804c42e709224a99848a`  
**Referencia de dominio:** `decisions/validate-domain.md`, 15 de diciembre de 2026.

## 1. Dictamen

**La revisión está completa; la aceptación del MVP queda bloqueada.**

El recorrido controlado demuestra que el portal permite crear una release, descubrir su jerarquía, consultar asociaciones compartidas, ampliar el alcance y actualizar la vista manualmente. La interfaz reúne las tres dimensiones solicitadas: alcance, atención y frescura.

Sin embargo, existen defectos reproducibles de conservación del grafo y actualización independiente, además de reglas de entrega que afirman más de lo que permite la evidencia. La integración con los nueve issues reales de Jira sigue sin verificarse. Ninguna de estas limitaciones requiere modificar los criterios aprobados.

## 2. Evidencias y límites

| Ref. | Evidencia | Resultado |
|---|---|---|
| E1 | `decisions/validate-domain.md`, §§2–3 | Once secciones del prototipo y agenda recorridas en Chromium; inventario Day 1 documentado. |
| E2 | Mismo documento, §§3–4 | Nueve consultas individuales Jira con HTTP 404 ambiguo; catálogos y determinados workflows accesibles. |
| E3 | Mismo documento, §5 | Seis búsquedas GitHub y nueve PRs únicos contrastados en dos repositorios; ejemplo independiente de backport. |
| E4 | `python3 -B -m unittest discover -s tests -q` sobre el candidato | **172 pruebas satisfactorias en 52,389 s**. Hubo avisos de recursos sin cerrar. |
| E5 | Chromium mediante Playwright, servidor real local, SQLite temporal y dobles HTTP de Jira y GitHub | Recorrido de creación, mapa, filtro, ampliación y actualización manual ejecutado. |
| E6 | Diagnóstico HTTP controlado sobre `GithubHttpTestBase` | Pérdida de descendientes ante fallo parcial de Jira y ausencia de actualización GitHub durante caída total de Jira. |
| E7 | Inspección de `app/`, `checks/`, `tests/` y documentación operativa | Contraste de implementación, cobertura y límites de las pruebas. |

La sesión de revisión no disponía de configuración de fuentes `JIRA_*` o `GITHUB_*` para el MVP. Se utilizaron las observaciones reales documentadas en E1–E3 como referencia histórica. No se realizó una nueva autenticación contra las fuentes reales ni se certificó su estado actual.

E4–E6 son comprobaciones locales offline. No se atribuye a la imagen del gate ni a `factory-browser-smoke` una ejecución que no consta en esta revisión.

## 3. Recorrido de validación aislado

### 3.1. Configuración y reproducción

Se utilizó `tests.test_github_http.GithubHttpTestBase`, que inicia el servidor en loopback, bajo `/portal`, con almacenamiento temporal independiente y servidores simulados. Al conjunto de `_issues()` se añadieron CNTRLPLANE-5198 y CNTRLPLANE-5199 como Stories In Progress bajo CNTRLPLANE-5197 para completar las seis tareas de referencia.

El navegador permitió únicamente solicitudes al origen local del servidor de validación. Se introdujeron explícitamente estos datos de prueba:

| Campo | Valor |
|---|---|
| Release | OCP 4.19 |
| Branch Cut | 2026-12-31 |
| Referencia inicial | OCPSTRAT-4135 |
| Incorporación posterior | OSDOCS-24798 como épica |

Estos valores son entradas del escenario controlado, no una selección de release real ni valores predeterminados del dominio.

### 3.2. Observaciones del 16 de diciembre

| Paso | Resultado observado |
|---|---|
| Abrir el portal y activar Nueva release | `GET /portal/api/status` informó cero releases antes y después de abrir el formulario. |
| Guardar la configuración | `POST /portal/api/releases`; cabecera OCP 4.19, Branch Cut manual y 15 días restantes. |
| Descubrir el trabajo | OCPSTRAT-4135, CNTRLPLANE-5197 y seis tareas; alcance 8 y un relacionado externo. |
| Consultar avance | 0/6, 0 %; cinco Stories y una Task. Finalización propia de épica e iniciativa separada. |
| Consultar documentación | OSDOCS-24798 identificada como documentación relacionada, inicialmente fuera del alcance. |
| Consultar atención | Tres filtros visibles. El de PRs sin fusionar mostró cinco apariciones con causa y recorrido jerárquico. |
| Consultar PR compartido | `openshift/hypershift#10612` visible desde CNTRLPLANE-5200 y CNTRLPLANE-5276. |
| Ampliar | `POST /portal/api/add-reference` devolvió 201. Tras actualizar, alcance 9 y cero relacionados externos; documentación con indicación manual. |
| Actualizar | Se cambió únicamente el doble Jira de la iniciativa a Release Pending. Actualizar realizó `POST /portal/api/retry` y la vista abierta mostró el nuevo estado. |
| Consultar frescura | Jira y GitHub mostraron timestamps separados y estado «al día» en el escenario satisfactorio. |

El filtro de PRs sin fusionar cuenta apariciones por asociación: #10612 aparece dos veces. El agregado de PRs dispone de deduplicación, pero la etiqueta del filtro podría inducir a interpretar su número como PRs únicos. Debe distinguirse visualmente entre coincidencias y elementos únicos.

### 3.3. Diferencias frente a la referencia real

| Elemento | Referencia disponible | MVP controlado | Interpretación |
|---|---|---|---|
| OCPSTRAT-4135 | Feature In Progress | Raíz navegable; cambio simulado a Release Pending | Estructura reproducida; cambio exclusivamente de prueba. |
| CNTRLPLANE-5197 | Epic In Progress bajo la iniciativa | Épica bajo la raíz | Coincidencia estructural; padre Jira real pendiente. |
| CNTRLPLANE-5198 y 5199 | Stories In Progress | Stories In Progress añadidas al conjunto controlado | Coincidencia de tipo y estado por construcción. |
| CNTRLPLANE-5200 | Story In Progress | Story To Do en el fixture | Diferencia del fixture, no evidencia de evolución real. |
| CNTRLPLANE-5201 y 5202 | Stories To Do | Stories To Do | Coincidencia controlada. |
| CNTRLPLANE-5276 | Task In Progress | Task In Progress con enlace de desarrollo simulado | La procedencia real del enlace sigue pendiente. |
| OSDOCS-24798 | Documentación relacionada; `parent` ambiguo en el prototipo | Relacionada inicialmente, manual después | Cumple el escenario simulado; no resuelve la ambigüedad Jira. |
| hypershift#10612 | Texto comprobado para 5200; enlace observado en el prototipo para 5276 | Dos rutas, evidencias `text` y `dev_link` | El doble no acredita que el enlace real proceda de Development. |
| Conjunto GitHub | Nueve PRs por título: siete abiertos, uno fusionado y uno cerrado sin fusionar | Inventario sintético distinto | No comparar cantidades ni estados como cambios de producción. |

No se ha demostrado una modificación real de la composición de las seis tareas. Tampoco se ha demostrado que el conector del MVP pueda recuperarlas actualmente desde Jira.

## 4. ¿Responde el mapa a las tres preguntas?

| Pregunta | Evidencia | Evaluación |
|---|---|---|
| ¿Qué trabajo pertenece a la release? | E5: alcance, relacionados, árbol, incorporación manual y avance por tipo. | Sí en el conjunto controlado. La pérdida de relaciones ante respuestas parciales impide garantizarlo con fuentes vivas. |
| ¿Qué requiere atención y por qué? | E5 y `tests/test_attention.py`: filtros, motivos y caminos jerárquicos. | Parcial. La presentación es útil, pero las inferencias de obligatoriedad y ausencia de PR pueden producir conclusiones incorrectas. |
| ¿Cuándo se actualizó y es fiable? | E5: timestamps independientes y acción Actualizar. E6: cobertura erróneamente declarada satisfactoria. | Parcial. Se muestran fechas, pero no siempre representan una comprobación completa. |

Las tres respuestas están disponibles desde la misma vista en el escenario satisfactorio. La fiabilidad de las dos primeras depende de corregir la reconciliación y la evaluación de entrega.

## 5. Contraste de navegación y presentación

La línea base es el recorrido de las once secciones registrado en E1. El contraste utiliza E5 y la inspección de `app/static/app.js`. No se exige reproducir el contenido editorial del prototipo.

| Sección del prototipo | Patrón relevante | Resultado en el MVP |
|---|---|---|
| Mapa · `#overview` | Resumen, navegación y calendario | Cabecera y resumen disponibles; falta navegación directa equivalente entre iniciativas. |
| Deterministic LB IP · `#lb` | Jerarquía, Day 1/Day 2, PR compartido | Árbol y dos rutas de #10612 comprobados. Sin índice interno equivalente ni navegación por fragmento. |
| AWS v1 → v2 · `#OCPSTRAT-3955` | Acceso directo y avance no disponible | Estado sin tareas contemplado; acceso directo pendiente. |
| DR · `#dr` | Separación de dos iniciativas | Admite varias raíces. No se ha comprobado una agrupación equivalente con dos árboles reales. |
| Autoscaler · `#OCPSTRAT-3951` | Backport identificable | Rama y motivos representables; clasificación real de backport pendiente. |
| ROSA/HCP · `#OCPSTRAT-4071` | Revisiones junto al PR | Presentación prevista en `prRow`; datos vivos de revisión no contrastados. |
| Migración QE · `#OCPSTRAT-4009` | Densidad y navegación extensa | Ramas contraíbles e indicadores compactos; sin validación visual con 54 enlaces. |
| TTL · `#OCPSTRAT-3679` | Varios PRs y señales individuales | Soporte por tarea; falta contraste con el volumen real. |
| Sharding etcd · `#OCPSTRAT-3150` | Jerarquía y actividad conjunta | Patrón general disponible; actividad real no comprobada. |
| AWS EFA · `#OCPSTRAT-3232` | Desarrollo sin porcentaje disponible | Indicadores independientes; combinación visual pendiente de validación. |
| Métricas CSR · `#OCPSTRAT-3968` | Iniciativa pequeña y compacta | Presentación general compatible con una raíz pequeña. |

### Agenda e indicadores

La cabecera observada conserva Branch Cut, cuenta atrás, próximo hito y procedencia manual. Los hitos vencidos están cubiertos por pruebas de calendario. No incorpora sprints. La fecha del prototipo, 23 de abril de 2027 para OCP 5.2, no se ha trasladado como configuración obligatoria.

La comparación identifica dos carencias respecto a los patrones útiles: acceso directo a iniciativas y conservación del contexto visual después de refrescar. La función `render` reconstruye el mapa; no consta persistencia de ramas abiertas o filtros desplegados.

## 6. Impedimentos de aceptación

### B1. Un fallo parcial elimina descendientes y aparece como éxito

**Afecta a AC-07, AC-45 y AC-46. Evidencia E6; reproducido.**

1. Crear la release con el fixture de `tests/test_github_http.py`.
2. Confirmar CNTRLPLANE-5197 en `map`.
3. Durante `POST /api/retry`, sustituir `JiraClient.list_children` mediante `unittest.mock.patch.object` con `side_effect=TimeoutError`.
4. Comparar el mapa y `sync.sources.jira` antes y después.

Resultado: la épica estaba presente antes y ausente después. Jira informó `state=ok`, `error=null` y un nuevo `last_ok_at`.

`app/scope.py` absorbe el error de hijos y `app/server.py:320–345` reemplaza el grafo cuando existe algún issue verificado. `app/jira.py:138–163` solicita una sola página de hasta 200 resultados sin comprobar el total.

**Cierre:** conservar las relaciones del ámbito no comprobado, registrar cobertura incompleta y permitir retiradas solo tras una enumeración satisfactoria y completa del mismo ámbito.

### B2. GitHub no se actualiza cuando Jira falla completamente

**Afecta a AC-44. Evidencia E6 y E7.**

Crear un proyecto válido con ambas fuentes, activar `jira.fail=True` y ejecutar `POST /api/retry`. El estado GitHub permaneció idéntico. `app/server.py` condiciona el descubrimiento GitHub a `if verified`, aunque ya haya un grafo persistido.

La prueba `test_jira_down_keeps_hierarchy_github_updates` comprueba la conservación de Jira y el error, pero no introduce ni verifica un cambio GitHub.

**Cierre:** consultar GitHub utilizando las identidades conocidas del último grafo válido, conservar Jira y demostrar un cambio efectivo de PR, revisión o CI durante la caída.

### B3. Apertura lenta y actualización automática incompleta

**Afecta a AC-37, AC-38, AC-39 y AC-42. Evidencia E7.**

- `_projects` prepara el estado anterior pero llama a `request_refresh` antes de enviar la respuesta. El coordinador ejecuta `run_refresh` de forma síncrona si obtiene el bloqueo.
- `app/static/app.js` carga al iniciar y al completar acciones explícitas; no se observa sondeo periódico, eventos de servidor ni otro mecanismo que actualice una vista abierta tras finalizar un trabajo autónomo.
- El planificador comprueba proyectos pendientes o fuera de la ventana de frescura. Con cadencia de 1.500 segundos y ventana de 3.600 segundos, una ejecución periódica no implica necesariamente una consulta cada 25 minutos.

**Cierre:** desacoplar la entrega de la caché del trabajo de red; demostrar con una fuente lenta que la respuesta precede a la finalización y que la vista recibe el resultado sin recarga. Verificar por separado la cadencia y la ventana de frescura.

### B4. La entrega puede afirmarse o bloquearse sin evidencia suficiente

**Afecta a AC-22–AC-28. Evidencia E3, E4 y E7.**

En `app/delivery.py`, `assess_delivery` utiliza todas las asociaciones cuando no existe una lista explícita de PRs necesarios. También devuelve `without_pr` para trabajo cerrado sin asociaciones cuando la búsqueda figura como completa.

Ambas inferencias contradicen las condiciones de evidencia de la especificación. La prueba `test_textual_reference_associated_pr_counts_as_required` consolida la primera inferencia. El recorrido `checks.browser` del MVP presupone la segunda.

El PR real `openshift/release#90520`, identificado como ensayo que no debía fusionarse, demuestra por qué una coincidencia textual no basta para decidir obligatoriedad. CNTRLPLANE-5276 demuestra por qué una búsqueda textual vacía tampoco demuestra ausencia de trabajo de desarrollo.

**Cierre:** cuando falte evidencia de necesidad, exención o destino, mostrar entrega no verificable y conservar el estado Jira. Mantener el caso legítimo sin PR sin exigir marca manual. No introducir una nueva política de negocio para conseguir que las pruebas pasen.

### B5. Cobertura GitHub y límites de consulta

**Afecta a AC-16, AC-28, AC-45 y AC-50. Evidencia E7.**

`app/github.py:159–179` consulta 30 resultados por repositorio, detecta algunos casos de truncamiento mediante `total_count`, pero no comprueba `incomplete_results` y omite determinadas respuestas 404 sin invalidar la cobertura. La consulta tampoco especifica explícitamente `in:title,body` como en E3.

No se ha comprobado una política completa de espera y reintentos respetando los límites de Jira y GitHub. Las consultas de detalle, revisión y CI requieren su propia indicación de cobertura.

**Cierre:** acreditar paginación, repositorios consultados, errores de permisos y resultados incompletos; impedir que esas condiciones acrediten ausencia, retirada o entrega. Probar límites y recuperación con dobles offline.

### B6. Contraste real incompleto

**Afecta especialmente a AC-07, AC-08, AC-15 y AC-18. Evidencia E2 y E3.**

El HTTP 404 de los nueve issues no permite distinguir inexistencia y permisos. Los nombres de campos y catálogos no certifican los valores utilizados en el proyecto. El origen Jira del vínculo de CNTRLPLANE-5276 y la jerarquía de OSDOCS-24798 siguen pendientes.

Este impedimento es de evidencia de integración. No debe registrarse como cambio real de alcance ni como defecto específico de los conectores sin una lectura directa comparable.

## 7. Trazabilidad de aceptación

**Estados:** `O` = comportamiento comprobado offline dentro del escenario indicado; `P` = evidencia parcial o insuficiente; `F` = incumplimiento identificado; `NV` = comprobación necesaria no disponible. Ningún `O` sustituye la validación real de campos o permisos.

Los nombres de módulos de la tabla son relativos a `tests/`. Se reproducen con `python3 -B -m unittest tests.<módulo> -v`. La suite completa corresponde a E4.

| AC | Estado | Evidencia y limitación |
|---|---|---|
| AC-01 | O | `test_release_http`, E5: creación, configuración y descubrimiento. |
| AC-02 | O | `test_release`, `test_release_http`: normalización de clave y URL. |
| AC-03 | O | `test_release`, `test_release_http`: fechas, referencias y obligatorios. |
| AC-04 | O | `test_release_http`: Jira caído, configuración conservada y error recuperable. |
| AC-05 | O | `test_jira_http` y E5: incorporación de iniciativa, bug y épica. |
| AC-06 | O | `test_release_http`, `test_jira_http`, `test_refresh_http`: persistencia y reinicio controlado. |
| AC-07 | P | E5 reproduce seis tareas; E2 impide verificar descubrimiento real. B1 afecta su conservación. |
| AC-08 | P | `test_scope`, `test_jira_http`, E5: documentación externa. Padre Jira real sin resolver. |
| AC-09 | O | E5 y `test_jira_http`: incorporación explícita, actualización y persistencia. |
| AC-10 | O | `test_scope`: bug por dos rutas con una identidad. |
| AC-11 | O | `test_scope`: dirección del bloqueo y dependencia externa. |
| AC-12 | O | `test_scope`: compartir release no incorpora al alcance. |
| AC-13 | O | `test_pr_associations`, `test_github_http`: texto y procedencia. |
| AC-14 | O | `test_pr_associations`, `test_github_http`, E5: identidad única y dos rutas. |
| AC-15 | P | E3 confirma texto de 5200; E5 y `test_github_http` reproducen dos procedencias. Origen real de 5276 pendiente. |
| AC-16 | P | `test_pr_associations` distingue cuatro estados. B5 limita la fiabilidad de la cobertura real. |
| AC-17 | P | E5 comprueba expansión y contexto; `checks/browser.py` contiene comprobaciones de enlaces. Navegación canónica completa no ejecutada contra fuentes vivas. |
| AC-18 | P | `test_progress`, E2: catálogos parcialmente validados; Done no corroborado en OCPBUGS. |
| AC-19 | O | `test_progress`: Story requiere Closed. |
| AC-20 | O | `test_progress`: Testing y Release Pending por tipo. |
| AC-21 | O | `test_delivery`, `test_delivery_http` y separación del cálculo Jira en `app/progress.py`. |
| AC-22 | P | `test_delivery`: PR necesario pendiente. B4 impide garantizar la identificación del conjunto necesario. |
| AC-23 | O | `test_delivery`: Jira abierto con PRs fusionados. |
| AC-24 | P | `test_delivery`: fusión en destinos válidos con evidencia suministrada; clasificación real pendiente. |
| AC-25 | P | `test_delivery`: Verified y PR fusionado; aplicabilidad real del destino pendiente. |
| AC-26 | P | `test_delivery`: existe resultado sin PR, pero el clasificador confunde ausencia con exención. B4. |
| AC-27 | P | `test_delivery`: rama incompatible y backport simulado; correspondencia real pendiente. |
| AC-28 | F | B4: inferencias de obligatoriedad y trabajo sin PR sin evidencia suficiente. |
| AC-29 | O | `test_progress`: tipos y estados desconocidos identificados para revisión. |
| AC-30 | O | `test_release` y E5: deadline, fechas opcionales, próximo hito y procedencia. |
| AC-31 | O | `test_release`: vencimientos, retraso y ausencia de hito futuro. |
| AC-32 | O | `test_scope`: objetivo ausente, incompatible y múltiple. |
| AC-33 | O | `test_scope` y E5: campo no disponible distinto de ausencia. |
| AC-34 | P | Actualización del estado Jira comprobada; falta demostrar dos objetivos sucesivos manteniendo la release configurada. |
| AC-35 | P | `test_attention` cubre tres filtros; E5 comprobó visualmente resultados de PRs y contexto. Faltan resultados positivos de los otros dos en navegador. |
| AC-36 | O | `test_refresh`: selección de proyectos nunca sincronizados, antiguos y vigentes. |
| AC-37 | P | `test_refresh_http` incluye primera apertura; no se ha demostrado la transición visible durante una creación lenta. |
| AC-38 | F | B3: actualización síncrona antes de responder al navegador. |
| AC-39 | P | `test_refresh` y planificador existentes; cadencia efectiva independiente de frescura pendiente. |
| AC-40 | O | `test_refresh`, `test_refresh_http`: exclusión de ejecuciones concurrentes por proyecto. |
| AC-41 | O | `test_refresh`, `test_refresh_http`: incorporación durante una ejecución y pasada posterior. |
| AC-42 | F | E5 demuestra actualización manual de estado; B3 identifica ausencia de recepción autónoma en vista abierta. Falta el escenario combinado de objetivo, nuevo PR y revisión/CI. |
| AC-43 | O | `test_refresh_http`: GitHub caído, conservación de PRs y actualización Jira. |
| AC-44 | F | E6 y B2: el conector GitHub queda condicionado al éxito Jira. |
| AC-45 | F | E6 y B1: pérdida reproducida ante fallo parcial. B5 añade límites de cobertura. |
| AC-46 | P | Existen sustitución del grafo y persistencia manual; falta demostrar retirada confirmada, cobertura completa y conservación de rutas alternativas en una misma secuencia. |
| AC-47 | O | `test_refresh`, `test_refresh_http`: recuperación, timestamp y limpieza de error. |
| AC-48 | O | `test_refresh`: fallo inicial recuperable y configuración conservada; comprobar presentación completa con dos fuentes reales sigue pendiente. |
| AC-49 | P | `test_release_http`, `test_github_http`, E7: tokens sintéticos ausentes de respuestas. Falta inspección exhaustiva de registros de éxito y fallo del despliegue autorizado. |
| AC-50 | P | E7: conectores de lectura y repositorios configurables. B5: límites y reintentos no acreditados completamente. |

El resultado satisfactorio de las 172 pruebas acredita su ejecución, no la conformidad de todos los criterios. B1, B2 y B4 muestran concretamente por qué ambas conclusiones son distintas.

## 8. Revisión de decisiones D-01 a D-13

| ID | Estado | Decisión o evidencia |
|---|---|---|
| D-01 | Provisional implementada | Indicador global sobre Story/Task hoja únicas; E5 mostró 0/6. Denominador definitivo y tratamiento de bugs pendientes de aprobación. |
| D-02 | Provisional | No se ha validado una política de exclusión de cancelaciones o descartes. No inferirla de un estado genérico. |
| D-03 | Provisional implementada | Presentación sin tareas computables cubierta en `test_progress` y `test_progress_http`; evita porcentajes artificiales. |
| D-04 | No validada | Cero asociaciones no acredita trabajo legítimamente sin PR. La inferencia actual debe corregirse. |
| D-05 | No validada | #90520 constituye un contraejemplo real a la obligatoriedad por asociación. Sustituciones y ensayos necesitan evidencia específica. |
| D-06 | Parcial | `main` observado en dos repositorios y `release-4.20` en un backport de HyperShift. `FA_BRANCH_CORRESPONDENCE` es un mecanismo configurable, no una validación de sus valores. |
| D-07 | Parcial | Tipos y estados contrastados en catálogos; campos concretos de objetivos, desarrollo y jerarquía no contrastados en los nueve issues. Done no aparece en el workflow OCPBUGS consultado. |
| D-08 | Tratamiento conservador | Tipos desconocidos identificados para revisión; no extender automáticamente reglas entre proyectos. |
| D-09 | Parcial | E3 acredita búsquedas históricas en dos repositorios, no cobertura global. B5 impide afirmar completitud general. |
| D-10 | Confirmada | Branch Cut es el deadline inicial. Otros deadlines permanecen diferidos. |
| D-11 | Confirmada | Release y fechas introducidas explícitamente. OCP 4.19 es únicamente el ejemplo de revisión. |
| D-12 | Parcial | Once secciones y agenda documentadas; contraste funcional del MVP disponible. Pendientes acceso directo, densidad y conservación del contexto. |
| D-13 | Tecnología seleccionada | Servidor Python de biblioteca estándar, SQLite en `FA_DATA_DIR`, interfaz JavaScript y API HTTP. Persistencia comprobada; actualización autónoma de vista pendiente de completar. |

Las decisiones provisionales continúan siendo provisionales aunque existan pruebas que ejerciten una interpretación concreta.

## 9. Seguridad, aislamiento y smoke público

### Evidencia disponible

- El recorrido E5 se ejecutó en loopback con base temporal propia, sin reutilizar proyectos existentes ni consultar fuentes reales.
- Las solicitudes observadas al abrir el portal fueron GET de página, CSS, JavaScript y `api/projects`. Abrir Nueva release no generó un POST y el contador permaneció en cero.
- Los POST de creación, incorporación y actualización se realizaron únicamente después de acciones explícitas sobre el proyecto temporal. Estos pasos pertenecen al recorrido de validación aislado, no al smoke público.
- Los conectores inspeccionados en `app/jira.py` y `app/github.py` emplean solicitudes de lectura desde el servidor. No se identificaron operaciones de escritura externa.
- Las pruebas HTTP comprueban que los tokens sintéticos no aparecen en las respuestas. No se incluyen credenciales en este informe.

### Límites de la confirmación

La apertura de un proyecto antiguo mediante `GET /api/projects` puede iniciar una sincronización y modificar la caché. Por ello, comprobar únicamente que no hubo POST no garantiza la inmutabilidad de una instalación con proyectos existentes.

Para el smoke público utilizar una instancia aislada sin proyectos o limitar la comprobación a recursos cuya lectura no desencadene sincronización, como `api/status`. Comparar inventario y configuración antes y después. No enviar formularios, añadir referencias ni solicitar reintentos contra una instancia compartida.

Quedan sin acreditar la custodia efectiva de secretos del despliegue real, los permisos de las credenciales desplegadas, la inspección completa de logs y la ejecución del smoke público sobre ese despliegue. La evidencia local no se extrapola a producción.

## 10. Cierre de la validación real

Una vez corregidos los impedimentos técnicos, repetir el recorrido en un entorno autorizado con almacenamiento exclusivo y credenciales de solo lectura:

1. Registrar fecha UTC, snapshot, release y fechas introducidas expresamente. Verificar que la base de validación está vacía y separada de proyectos operativos.
2. Consultar los nueve issues de referencia con sus identificadores, padres, objetivos, enlaces y desarrollo. Registrar únicamente metadatos necesarios y cobertura de todas las páginas.
3. Crear la release desde OCPSTRAT-4135 sin introducir los descendientes. Comparar el conjunto descubierto con las cinco Stories, la Task y la épica de desarrollo.
4. Contrastar OSDOCS-24798 en la fuente original antes de incorporarla manualmente. Comprobar el agregado antes y después de su incorporación y de una nueva sincronización.
5. Consultar los dos repositorios autorizados, comprobar paginación y `incomplete_results`, y verificar por separado título, descripción y enlace Jira de #10612. Registrar el origen exacto del vínculo de 5276.
6. Comparar PRs, objetivos, revisión, CI, bloqueos y ramas con observaciones fechadas. Una diferencia corroborada directamente es evolución de los datos; una diferencia con respuestas completas equivalentes es candidata a defecto del conector; una consulta inaccesible queda como no verificable.
7. Recorrer las tres preguntas desde el mapa, comprobar acción manual y actualización autónoma, y comparar navegación, densidad e indicadores con `#lb` y la agenda.
8. Confirmar permisos y métodos de lectura, revisar respuestas y logs sanitizados y comprobar que el smoke público no modifica proyectos.
9. Actualizar la matriz AC con evidencias fechadas. Reproducir cambios, fallos y retiradas únicamente mediante escenarios controlados offline, sin modificar Jira o GitHub para producir resultados.

## 11. Conclusión

La experiencia básica del mapa está demostrada con datos controlados. La ejecución offline es satisfactoria, pero no acredita todavía el comportamiento completo del MVP.

La aceptación requiere corregir la pérdida de relaciones ante cobertura parcial, la dependencia de GitHub respecto al éxito Jira, la actualización de la vista abierta y las inferencias de entrega sin evidencia. También requiere completar el contraste autorizado de Jira, verificar cobertura y límites GitHub y cerrar las comprobaciones operativas pendientes.

Se mantienen intactos el diseño funcional y los criterios AC-01 a AC-50. La falta de acceso o evidencia queda registrada como limitación, nunca como resultado satisfactorio.
