# Spec: política «compilar solo al final» (CPL) en AGENTS.md

- **Fecha:** 2026-12-22
- **Estado:** propuesta → implementación esta sesión
- **Research:** `docs/research/frontier-2026-12-22-compile-last-agents.md`
- **Motivo (Δquality > 0 ∧ Δcost < 0):** reduce round-trips de compilación
  de `O(N)` a `O(U)` por unidad de trabajo en repos compilados (evidencia
  Bun 2026), sin añadir coste de contexto a los agentes (secciones < 10
  líneas; repos stub heredan del global sin duplicación).

## 1. Diseño (trade-offs)

| Opción | Round-trips | Ruido de errores | Adopción |
|---|---|---|---|
| H1 check por paso | `O(N)` | bajo | humanos |
| H2 lote sin compilar | `O(1)` | alto en lotes pequeños | migraciones masivas |
| **H3 híbrido (elegida)** | `O(U + N_err)` | acotado | **repos diarios** |

H3 separa **fase de escritura** (batch: código + tests completos, 0
compilaciones) de **fase de corrección** (1 error a la vez + `cargo check`
tras cada fix, regla de skills.sh). Verificación acotada: `check -p <crate>`
→ `clippy -p` → `test -p`, nunca `build`/`--all-features` de rutina.

Redacción conforme a AGENTS.md best practices: imperativa, corta, motivo
junto a la regla, sin prosa genérica.

## 2. Difusión

| Alcance | Mecanismo | Edición |
|---|---|---|
| Global (todos los lenguajes) | `SWARMIND/AGENTS.md` (SSOT) → `~/.config/opencode/AGENTS.md` via `sync_opencode_global.py` | nueva regla `CPL` en bloque + sección |
| Baseline-Architecture-Repo, core-quant-engine, Misellium-Edge-AI, RuscaDB (Rust con doctrina propia) | sección propia en su AGENTS.md | sí |
| de_0_a_Alfa, Historia Clinica, LITIBRIOSO (Rust con stub `SWARMIND:generated`) | heredan del global (SSOT; editarlos sería pisado por `deploy_all.py`) | **no** |
| `de_0_a_Alfa/Libro_de_0_a_Alfa/rust-examples` (el de ejemplo) | AGENTS.md nuevo corto | sí |

## 3. Criterios de aceptación (testeables)

- **AC-CPL-01:** el AGENTS.md global contiene la regla `CPL` en el bloque de
  reglas y una sección «Compilación diferida» que exige: escribir código y
  tests en su totalidad, compilar una sola vez al cerrar la unidad de
  trabajo, prohibido compilar por archivo/paso.
- **AC-CPL-02:** la regla distingue fase de escritura (batch) de fase de
  corrección (un error a la vez con `cargo check`).
- **AC-CPL-03:** los 4 repos Rust con doctrina propia contienen una sección
  de compilación diferida con el patrón `cargo check -p`.
- **AC-CPL-04:** `rust-examples` tiene un `AGENTS.md` propio con la política.
- **AC-CPL-05:** los 3 repos con stub generan/verifican la herencia: el stub
  declara que la doctrina vive en el AGENTS.md global (sin duplicar).
- **AC-CPL-06:** la copia global queda sincronizada con el canon
  (`sync_opencode_global.py` + igualdad de hash).
- **AC-CPL-07:** el diff no contiene datos privados ni rutas personales
  (solo rutas estándar de repos).

## 4. Verificación

```bash
# AC1-AC4 y AC5: presencia del patrón por archivo
python scripts/... o verificación determinista por grep de "Compilación diferida"
# AC6: hashes
sync_opencode_global.py + comparación sha256 SWARMIND/AGENTS.md vs global
```

## 5. No aplicado

- TDD/PBT/mutantes: política documental (prosa), no código; el oráculo es el
  grep determinista de ACs.
- Benchmark de latencia propio: los números de round-trips provienen de la
  fuente externa (Bun 2026), no de mediciones locales.
- MEM feedback: el catálogo falla en `KnowledgeGraph.__init__`; sin registro.
