# Research - Limites de formulas, benchmark N/2N/4N y skips (ciclo 11.134)

- Fecha: 2026-12-30
- Tarea: evaluar viabilidad de adaptar/limpiar los limites honestos del ciclo
  11.133 y seguir mejorando el harness SWARMIND.
- Fuentes verificadas con peticion HTTP real (2026-12-30):
  - [pytest - Skipping](https://docs.pytest.org/en/stable/how-to/skipping.html)
    (HTTP 200): `skip`/`skipif` para tests que no pueden correr en el entorno;
    conviene que la causa sea explicita y no ocultar fallos.
  - [Goodhart's law](https://en.wikipedia.org/wiki/Goodhart%27s_law) (HTTP 200):
    "When a measure becomes a target, it ceases to be a good measure"; una
    metrica no sustituye el fenomeno ni la medicion real.
  - Reutilizadas fuentes ya verificadas en
    `docs/research/frontier-2026-12-28-principles-metrics-formulas.md` (Big O,
    Amdahl, Little, Shannon, OWASP, etc.).
- `[UNVERIFIED]`: la pagina de Goal-Question-Metric devolvio HTTP 404 en la
  URL probada; no se usa como evidencia de este ciclo.

## 1. Hipotesis

- **H1 (formulas como modelos):** la limitacion no es eliminable (una formula
  sin entradas medidas/declaradas sigue siendo una estimacion). **Adaptacion
  viable:** conservar la regla `[UNVERIFIED]` y blindarla con test de contrato
  documental; no se finge certeza.
- **H2 (O(·) vs N/2N/4N):** la formula del gate de complejidad y
  `principle_metrics` estaban duplicadas (`check_complexity._effective_ratio`
  vs `scaling_ratio`). **Adaptacion viable:** extraer
  `effective_doubling_ratio(times, scales)` en `principle_metrics.py` y hacer
  que `check_complexity.py` la use (SSOT); testeable con ratios lineal=2,
  cuadratico=4, base cero=inf y PBT geometrico.
- **H3 (stdlib puro):** no es un limite a eliminar sino un invariante de
  seguridad/portabilidad. **Adaptacion viable:** test AST que comprueba que
  todos los imports del modulo pertenecen a `sys.stdlib_module_names`.
- **H4 (13 skips):** parte son evitables con tests hermeticos; otros son
  condiciones reales de entorno. **Adaptacion viable:** eliminar 6 skips
  (5 de `auto/` al filtrar solo directorios con `SKILL.md` en `test_skill_pec`;
  1 de symlink simulando `Path.is_symlink` sin privilegios) y documentar los 7
  restantes (4 Ollama local-only, 1 ACL/chmod Windows, 2 contratos manuales
  curados).

## 2. Gap analysis (antes)

| Limite | Evidencia | Veredicto |
|---|---|---|
| Formulas requieren medicion | N2/N3 con `[UNVERIFIED]`; no habia test que lo fijara | No eliminable; adaptar con test |
| O(·) no sustituye N/2N/4N | Formula duplicada en `scripts/check_complexity.py` (`math.log2`) | Viable unificar en `principle_metrics` |
| Sin dependencias externas | `principle_metrics.py` solo importa `math`, `collections.abc` | Viable verificar con AST test |
| 13 skips | 5 por `.opencode/skills/auto/` sin SKILL.md + 1 symlink Windows + 4 Ollama + 1 chmod + 2 manuales | Viable bajar a 7 |

## 3. Diseno

- `principle_metrics.effective_doubling_ratio(times, scales=None)`:
  `ratio = (t_last / t_first) ** (1 / log2(scale_last / scale_first))`;
  devuelve `inf` si el tiempo base es <=0 y `1.0` si hay una sola escala.
  Complejidad O(k) con k escalas (k=4 en el gate).
- `scripts/check_complexity._effective_ratio` delega en la funcion anterior;
  se conserva su contrato (tests existentes y monkeypatch de `SCALES`).
- Tests nuevos: `effective_doubling_ratio` + equivalencia con gate + PBT de
  escala geometrica + AST stdlib + contrato `[UNVERIFIED]`/`N/2N/4N`.
- Skips: `test_propagation` simula symlink con `monkeypatch.setattr(Path,
  "is_symlink", ...)`; `test_skill_pec._all_skill_dirs` exige `SKILL.md`.

## 4. Limites honestos restantes

- Las formulas siguen siendo modelos; el test garantiza la regla
  `[UNVERIFIED]`, no la convierte en medicion.
- `O(·)` sigue siendo cota asintotica; el gate N/2N/4N mide tiempos reales y
  puede variar por ruido de maquina (se mantiene N/2N/4N con baseline).
- Quedan 7 skips: 4 de flota local Ollama, 1 de ACL Windows y 2 de contratos
  manuales curados; se documentan y no se ocultan.
