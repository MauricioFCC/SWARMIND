# Frontier Research — Evidencia del harness: harness card y SSOT de docs (2026-12-18)

- **Entrada:** análisis de la mesa adversarial con 12 specs (SP-01…SP-12) sobre
  evidencia end-to-end, ablación, sandbox y economía de tokens.
- **Skill:** `frontier-engineering` (load → research → design → spec → TDD →
  docs).
- **Regla:** sin fuente leída no hay claim; lo no implementado se documenta con
  motivo y coste.

## 1. Load / verificación de las afirmaciones

Auditoría directa del repo (2026-12-18, HEAD `654424b`, versión 11.112.1):

| Afirmación de la mesa | Verificación | Estado |
|---|---|---|
| `harness/README.md` dice 21 agentes / 19 skills / Python 3.10 / LanceDB | leído: 690 líneas, sigue diciendo 21 agentes, 19 skills, 3.10+ y «LanceDB obligatorio» | **confirmado (drift)** |
| README raíz dice 26 agentes / 50 skills / Python 3.12 | leído: correcto; reales 26/50 verificados en `.opencode/` | correcto |
| «RuscaDB única memoria» | 11.102 retiró LanceDB del runtime (ADR-0111) | correcto |
| Roadmap parado en noviembre | falso hoy: ciclos hasta 11.112.1 (12-09) | corregido |
| Tokens estimados por chars en `end_of_iteration` | grep sin coincidencias en `harness/scripts/end_of_iteration` ni `run_commands` | `[UNVERIFIED]` |
| DLL versionadas en el repo | `git ls-files` no lista `.dll`/`.so` | no confirmado |
| HITL por patrones (no sandbox OS) | `harness/orchestrator/hitl_guard.py` con `_get_patterns` | confirmado |
| 14 gates xtask y suite amplia | `xtask check` 14 gates; 8382 tests | correcto |

### Citas verificadas (2026-12-18)

- arXiv:2605.23950 — *Stop Comparing LLM Agents Without Disclosing the Harness*
- arXiv:2607.12227 — *Rethinking the Evaluation of Harness Evolution for Agents*
- arXiv:2610.40917 — *Towards Portable Specification of the Agent Harness*
- arXiv:2602.12670 — *SkillsBench*
- arXiv:2609.01222 — *Context Privilege Escalation Attacks against AI Agent Harness*
- arXiv:2607.22688 — *Co-Harness*
- arXiv:2605.12131 — *Rollout Cards*
- arXiv:2510.04618 — *Agentic Context Engineering (ACE)*
- https://www.anthropic.com/research/effective-harnesses-for-long-running-agents
- https://www.anthropic.com/research/harness-design-long-running-apps

## 2. Hipótesis

| H | Spec | Δcalidad | Δcoste | Verificable | Veredicto |
|---|---|---|---|---|---|
| H1 | **SP-09**: gate de consistencia de docs + reescritura de `harness/README.md` | Alta (credibilidad) | Bajo (O(n) texto) | Sí (exit code) | **Aceptada** |
| H2 | **SP-01**: `HARNESS.json` por run (8 componentes, hashes, límites, journal) | Alta (disclosure) | Bajo (O(1)) | Sí (schema) | **Aceptada** |
| H3 | **SP-02**: suite locked-harness 50 tareas × trials con IC95% | Alta | Alto ($ y contenedores) | Sí | **Aplazada** (requiere presupuesto y CI con modelos) |
| H4 | **SP-04**: sandbox de SO + capacidades por tarea | Alta en seguridad | Alto (Windows job objects/WSL2) | Sí | **Aplazada** (infra) |
| H5 | **SP-03/05/06/07/08/10/11/12** | Media-Alta | Medio-Alto | Parcial | **Aplazadas**: necesitan corpus real de runs y/o modelo servido |

## 3. Diseño (H1 + H2)

### 3.1 H1 — `scripts/check_docs_consistency.py`

- Detecta conteos reales de `.opencode/agents` (26) y `.opencode/skills` (50) y
  la versión de `pyproject.toml`.
- Falla si:
  - `README.md` declara otro número de agentes/skills o Python < 3.12;
  - `harness/README.md` reintroduce claims legacy (`LanceDB` como memoria,
    `21 agentes`, `19 skills`, `Python 3.10`).
- `harness/README.md` se reescribe corto (≤100 líneas) y veraz; apunta al
  README raíz y a `docs/` como SSOT.
- Gate `docs-consistency` en `xtask` (tipo gate, entra en pre-commit `--fast`).

Coste: O(|docs|) tiempo, sin dependencias.

### 3.2 H2 — `harness/observability/harness_card.py`

`HARNESS.json` por run:

```python
@dataclass(frozen=True)
class Component: name, band, artifact  # 8 componentes, 3 bandas
@dataclass(frozen=True)
class Mutation: target, before_sha, after_sha, at
@dataclass(frozen=True)
class HarnessCard:
    schema_version, card_id, repo_commit, harness_version, model
    components, skills_digest, limits, mcp_servers, mutations
build_card(...) -> HarnessCard
card_id(card) -> sha256 del contenido (sin mutaciones)
verify_card(data) -> list[str]
add_mutation(card, target, before, after) -> HarnessCard
write_card(card, path) / load_card(path)
```

- `components` fijos: cognitive (orchestration, context, tools, knowledge),
  control (sandbox, permissions), assurance (verification, runtime).
- `card_id` estable: sha256 sobre JSON canónico de los campos base (sin
  `mutations`), de modo que un run con las mismas entradas produce el mismo id.
- `verify_card` comprueba schema, 8 componentes, 3 bandas y tipos.
- CLI `scripts/harness_card.py [--out HARNESS.json] [--model M] [--verify F]`.

Coste: O(1) por tarjeta; hash de skills O(|skills|).

## 4. Gap analysis (SP-01…SP-12)

| Spec | Estado este ciclo | Motivo |
|---|---|---|
| SP-09 docs SSOT | **implementada** | rápido y de credibilidad |
| SP-01 harness card | **implementada** | disclosure versionado, sin dependencias |
| SP-02 e2e locked bench | aplazada | requiere presupuesto $, contenedores y modelo servido |
| SP-03 baseline iso-presupuesto | aplazada | depende de SP-02 |
| SP-04 sandbox de capacidades | aplazada | infraestructura de SO/Windows |
| SP-05 ablación + lite | aplazada | depende de SP-02 |
| SP-06 longrun handoff | aplazada | producto nuevo, fuera de alcance |
| SP-07 evaluator separado | aplazada | depende de SP-02/05 |
| SP-08 routing medido | aplazada | requiere proxy de tokens del modelo |
| SP-10 skills lift | aplazada | depende de SP-02 |
| SP-11 memory ACE | parcial (ReflectionMemory/ExpeL ya existen) | falta job sleep-time con presupuesto |
| SP-12 supply chain | aplazada | sin DLL versionada hoy; CI de release |

## 5. Fuentes

Las 8 arXiv y las 2 URLs de Anthropic listadas en §1, verificadas el
2026-12-18. `[UNVERIFIED]`: estimador de tokens por chars y DLL en el repo (no
localizados).
