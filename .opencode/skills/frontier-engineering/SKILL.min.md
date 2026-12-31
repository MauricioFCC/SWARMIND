---
name: frontier-engineering
description: "Usar cuando el usuario pida ciclo frontera: cargar skills/agentes + tarea explícita, investigación web SOTA/papers, arquitecturas y algoritmos O(n²)→O(n), fórmulas, spec/SDD, TDD adversarial mutante y docs. Alcance: ciclo completo; para gates pre-merge ver agent-rigor. | UPG·NAM·FRS"
license: MIT
---

# Frontier Engineering (min)

Ciclo que dispara la petición explícita de frontera:

> "Carga skills, agentes, **<tarea explícita>**. Investigación web frontera,
> papers/artículos/técnicas, arquitecturas óptimas, algoritmos, complejidad
> O(n²)→O(n), fórmulas, spec (mejorar/reimplementar si aplica), SDD, TDD
> adversarial mutante, actualiza Docs."

Atajo: `/frontera <tarea explícita>`.

## Fases (no saltar gates)

1. **Load** — detecta stack/lenguaje y convenciones (`AGENTS.md`, CI, docs, manifiestos); manifest de skills/agentes/specs/memoria; IDP.
2. **Research** — `docs/research/frontier-<fecha>-<tema>.md` o docs del proyecto; URLs leídas o `[UNVERIFIED]`; ≥3 hipótesis comparadas.
3. **Design** — arquitectura + trade-offs + invariantes; `O(·)`/fórmulas solo si aplica (algorítmico/numérico).
4. **Spec/SDD** — spec/ADR/FDD o diff + rationale según convención del repo; ACs testeables.
5. **TDD adversarial** — gates del stack y de AGENTS/CI; rojo→verde, oráculo congelado, mutantes si aplica; no corras gates de otro lenguaje.
6. **Docs** — README/docs reales; CHANGELOG/roadmap/MEJORAS/ADR solo si existen; `publish.py`/CI/push si existe.

Detalle de adaptación: `reference/project-adaptation.md`.

## Reglas duras

- RSF/FRS: sin fuente no hay claim.
- VER: gates/evidencia real del stack; el `O(n²)→O(n)` se mide (N/2N/4N) y se prueba contra oráculo si aplica.
- Si el test de equivalencia falla, auditar el oráculo **antes** que la implementación.
- Alcance honesto: técnica o gate no aplicable se documenta con motivo.

## Checklist

- [ ] Tarea explícita acotada
- [ ] Research con URLs verificadas
- [ ] Complejidad antes→después medida
- [ ] Spec/SDD + tests adversariales
- [ ] Gates verdes + docs + `publish.py`
- [ ] Sin datos privados ni rutas personales
