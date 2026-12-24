<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.skill_lift_ci`

skill\_lift\_ci.py — IC95% pareado para el skill lift (SP-10).

## `PairedLiftCI`

Lift pareado con intervalo de confianza.

### `analyze\_pairs(skill: str, pairs: Iterable[tuple[bool, bool]], \*, z: float = 1.96) -> PairedLiftCI`

Calcula lift pareado e IC95% (aprox. normal sobre diferencias).
