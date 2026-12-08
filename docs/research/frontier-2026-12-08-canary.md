# Frontier Research — Canary de prompts/skills con estadística secuencial (2026-12-08)

- **Entrada:** cerrar el pendiente del ciclo anterior (system design, lección 4:
  desplegar sin romper) aplicando técnicas frontera.
- **Skill:** `frontier-engineering`.
- **Contexto:** `self_update` protege el código, pero no los artefactos que más
  cambian (prompts, skills, reglas). No existe forma de soltar un cambio a una
  fracción de sesiones y decidir con evidencia.

## 1. Research SOTA

| Fuente | URL | Aporte |
|---|---|---|
| Google SRE Workbook, *Canarying Releases* | https://sre.google/workbook/canarying-releases/ | exposición gradual, comparación contra baseline, criterio de abortar |
| Intervalo de Wilson | https://en.wikipedia.org/wiki/Binomial_proportion_confidence_interval | cota de confianza para una proporción con muestras pequeñas |
| Evan Miller, *How Not To Sort By Average Rating* | https://www.evanmiller.org/how-not-to-sort-by-average-rating.html | decidir con la cota inferior, no con la media |

## 2. Hipótesis

| H | Hipótesis | Precisión | Coste | Verificable | Veredicto |
|---|---|---|---|---|---|
| H1 | Promover/rollback con cota de Wilson sobre la tasa de fallo | Alta con n pequeño | O(1) por muestra | Sí (fórmula) | **Aceptada** |
| H2 | Asignación determinista por SHA-256 (misma sesión → cohorte) | Alta (reproducible) | O(1) | Sí | **Aceptada** |
| H3 | Rollback inmediato ante fallo crítico | Alta (fail-safe) | O(1) | Sí | **Aceptada** |
| H4 | Bandit adaptativo (Thompson) | Media | Alto | Difícil sin tráfico | **Aplazada** |
| H5 | LLM judge por cohorte | Media | Muy alto | Parcial | **Rechazada** |

## 3. Diseño

- `bucket(unit_id, salt)` con SHA-256 → `0..99` (determinista entre procesos;
  `hash()` de Python no lo es).
- `assign(unit_id, percent)` = `bucket < percent`.
- `wilson_bounds(failures, samples, z=1.96)`.
- `evaluate_stage`: muestra insuficiente → HOLD; fallo crítico → ROLLBACK;
  cota inferior > umbral → ROLLBACK; cota superior ≤ umbral → PROMOTE; resto
  HOLD.
- `evaluate_plan`: recorre etapas y se detiene en la primera que no promueve.

Complejidad O(1) por muestra y O(S) por plan (S ≤ 4). Sin red ni dependencias.

## 4. Gap analysis

| Capacidad | Estado | Gap |
|---|---|---|
| Rollout gradual de código | `self_update` | no cubre prompts/skills |
| Decisión con poca muestra | inexistente | cota de Wilson |
| Cohortes reproducibles | inexistente | hash determinista |
| Rollback por fallo crítico | inexistente | regla fail-safe |

## 5. Límites

`[UNVERIFIED]`: no hay tráfico real de sesiones en este ciclo; el módulo se
prueba con datos sintéticos y PBT.
