<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.speculative_decoder`

SpeculativeDecoder — Decodificacion especulativa para acelerar generacion LLM.

## `VerificationStrategy(Enum)`

Estrategia de verificacion de tokens.

## `SpeculativeResult`

Resultado de una decodificacion especulativa.

## `SpeculativeConfig`

Configuracion del decodificador especulativo.

## `SpeculativeDecoder`

Decodificador especulativo con drafter+verifier.

### `generate(prompt: str, config: SpeculativeConfig \| None = None) -> SpeculativeResult`

Genera texto usando decodificacion especulativa.

**Parámetros:**

- `prompt`: Prompt de entrada.
- `config`: Configuracion opcional.

**Retorna:** SpeculativeResult con texto generado y metricas.

### `get\_stats() -> dict[str, Any]`

Retora estadisticas del decodificador.

**Retorna:** Dict con metricas acumuladas.
