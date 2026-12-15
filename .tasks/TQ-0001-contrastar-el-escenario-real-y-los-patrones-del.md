---
id: TQ-0001
title: Contrastar el escenario real y los patrones del prototipo
status: done
priority: normal
assignee: architect
labels:
  - factory-1414b04022e183c3230fe0ede51bb510-0-validate-domain
created: 2026-12-15T23:30:49+01:00
updated: 2026-12-15T23:39:08+01:00
---

## Feature purpose

Establecer una referencia verificable para el descubrimiento, los workflows y la presentación del mapa antes de implementar sus reglas.

## Description

Revisar las once secciones del prototipo, especialmente #lb y la agenda. Contrastar OCPSTRAT-4135 con Jira y GitHub mediante acceso autorizado de solo lectura. Documentar las evidencias del dominio, las diferencias respecto al escenario de la entrevista y las limitaciones de acceso. Resolver las decisiones técnicas mediante evidencia y conservar explícitamente como provisionales las reglas de negocio que no puedan demostrarse.

## Acceptance criteria

- Existe una comparación documentada de las once secciones del prototipo, con los patrones de navegación, jerarquía, indicadores, calendario, frescura y presentación de PRs que se conservarán en el MVP.
- Se contrastan OCPSTRAT-4135, CNTRLPLANE-5197, CNTRLPLANE-5198, CNTRLPLANE-5199, CNTRLPLANE-5200, CNTRLPLANE-5201, CNTRLPLANE-5202, CNTRLPLANE-5276 y OSDOCS-24798, registrando cualquier diferencia actual respecto al escenario aceptado.
- Se documentan los identificadores y nombres comprobados de tipos, estados, campos de objetivos, jerarquía, relaciones dirigidas y enlaces de desarrollo de Jira. Los campos inaccesibles quedan identificados como no verificados.
- Se comprueba la evidencia disponible para openshift/hypershift#10612, sus dos asociaciones y los PRs de openshift/hypershift y openshift/release, incluyendo las limitaciones de cobertura de búsqueda.
- Se documentan las convenciones verificables de ramas y backports y la evidencia disponible para distinguir PRs necesarios, sustituidos y trabajo legítimamente sin PR. Las situaciones ambiguas conservarán el resultado «no verificable».
- Se registra como supuesto pendiente de aprobación el avance sobre tareas hoja únicas, la exclusión únicamente de cancelaciones identificables y aprobadas y el mensaje «Sin tareas computables» cuando corresponda.
- La evidencia diferencia observaciones del prototipo, comprobaciones contra fuentes reales y supuestos pendientes. No contiene credenciales ni exportaciones innecesarias de información interna.

---

## Notes

- 2026-12-15T23:39:08+01:00 — Verified commit ad19d5603d0742a035aada43080423de48c5ea6d
  Contrastadas las once secciones y la agenda del prototipo, los metadatos Jira accesibles y nueve PRs de GitHub. Documentadas las dos asociaciones de #10612, un backport real y las decisiones provisionales. Los nueve issues Jira devolvieron 404; su verificación directa queda pendiente, sin interpretar el fallo como ausencia.
