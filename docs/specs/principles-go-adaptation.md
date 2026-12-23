# Spec — Adaptación de la filosofía de ingeniería de Go a los principios universales

> Estado: **implementada** (2026-11-30, ciclo frontera GO/KISS; ampliada 2026-12-23 con `LBM`).
> Dueño: `.opencode/core/base_principles*.md` + `harness/tests/test_principles_*`.
> Research: `docs/research/frontier-2026-11-30-go-principles.md`.

## 1. Objetivo

Incorporar a la SSOT de principios (`base_principles`) los **deltas** de la
filosofía de ingeniería de Go que hoy no están cubiertos, sin duplicar los
códigos existentes ni aumentar el N1 más de lo necesario (KISS).

## 2. Problema

La doctrina de CQE (`go-engineering-philosophy.md`) define 10 principios
(GO1..GO10) atados a gates. Al auditarlos contra el N1 de SWARMIND, 6 de 10 ya
existen (`SPE`, `DEC`, `CMP`, `ERR`, `SVE`, `GATE`), pero faltan cinco
criterios que sí cambian decisiones:

1. **Claridad > astucia** (proverbio: *clear is better than clever*).
2. **Ortogonalidad / interfaces pequeñas** (*the bigger the interface, the
   weaker the abstraction*).
3. **Dependencia mínima y aburrida** (*a little copying is better than a little
   dependency*), contrapeso a `UPG`.
4. **Tooling determinista** (*gofmt's style is no one's favorite, yet gofmt is
   everyone's favorite*).
5. **Less can be more** (Go: *less can be more*; menos superficie, estado y
   dependencias, la solución mínima que cumple el contrato).

## 3. Diseño

### 3.1 Códigos nuevos (delta, una regla atómica por línea)

```
CLR: claridad > astucia | optimiza para el lector | el codigo se lee mas de lo que se escribe
ORT: ortogonalidad | una pieza = una responsabilidad | interfaces pequenas | combinar sin solapes
STD: stdlib y tecnologia aburrida primero | cada dependencia se justifica | copiar poco > depender mucho
AUT: automatiza lo mecanico | formato/lint/migraciones deterministas | no se debate en review
LBM: Less can be more | la minima que cumple
```

### 3.2 Mapeo del resto (sin duplicar)

| Go | Código existente |
|---|---|
| GO1 problema medible | `FDE` + `RSF` + `SPE` |
| GO2 spec antes | `SPE` |
| GO3 alternativas registradas | `DEC` + `FAIL` |
| GO4 no congelar API | `SVE` + `DEC` |
| GO6 composición | `CMP` + `SOL` |
| GO7 errores como valores | `ERR` + `FST` |
| GO8 tooling determinista | `AUT` (delta) |
| GO9 compatibilidad aditiva | `SVE` |
| GO10 declarar lo no aplicado | `DEC` + `GATE` |

### 3.3 Taxonomía y versión

- `CLR`, `ORT`, `STD`, `LBM` → categoría `ARC` (arquitectura y código).
- `AUT` → categoría `PRC` (proceso e investigación).
- N1: 47 → **52 códigos**; versión **4.2.0** (minor: aditivo).
- `_full.md` mantiene solo N3 y la misma versión (anti-drift).

## 4. Criterios de aceptación

- **AC-GO1** — `base_principles.md` y `base_principles.min.md` contienen
  `CLR`, `ORT`, `STD`, `AUT`, `LBM` con sus palabras clave (lector, ortogonalidad,
  dependencia, mecanico, less can be more).
- **AC-GO2** — La taxonomía sigue siendo una biyección exacta con el N1 (52
  códigos, sin fantasmas ni ausentes) y cada código nuevo aparece en una sola
  categoría.
- **AC-GO3** — La versión `4.2.0` es idéntica en `base`, `min` y `_full`.
- **AC-GO4** — El presupuesto N1 se respeta: ≤60 líneas y ≤4 500 caracteres.
- **AC-GO5** — La spec documenta el mapeo GO1..GO10 → códigos y declara los
  no-objetivos (features de Go no importadas).
- **AC-GO6** — Un mutante que borra `CLR` del N1 rompe el test; duplicar un
  código en dos categorías rompe la biyección.

## 5. Propiedades (PBT / mutantes)

- **P1 (idempotencia del checker)**: `n1_codes(text)` aplicado dos veces al
  mismo texto da el mismo conjunto (parser puro).
- **P2 (biyección)**: `taxonomy_map` y `n1_codes` tienen el mismo cardinal y
  diferencia vacía en ambos sentidos.
- **Mutantes**: borrar una línea N1 nueva; añadir un código fantasma a la
  tabla; desincronizar la versión. Los tres deben fallar.

## 6. Complejidad

- Runtime: **O(1)** (cambio documental; no hay ruta de datos).
- Checker: **O(C)** con C = 52 códigos (constante).
- Contexto: +4 líneas y ≈+300 caracteres en el N1 (medido: 4 138 → 4 4xx).

## 7. No aplicado (honesto)

- **GO1..GO10 literales**: se mapean a códigos existentes; añadirlos duplicaría
  reglas (`IDP`) y aumentaría el contexto sin cambiar decisiones.
- **Anexo solo en `AGENTS.md`**: no entra en la biyección ni en los tests de
  drift; `SMP` ya cubre el proceso táctico de simplicidad.
- **Skill `go-philosophy`**: doctrina duplicada que se olvida; la SSOT es el N1.
- **Features de Go** (goroutines, GC, interfaces implícitas): no aplican a un
  harness Python; el equivalente es `asyncio`, DI explícita y `Protocol`.
