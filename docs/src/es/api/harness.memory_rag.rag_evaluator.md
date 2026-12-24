<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.rag_evaluator`

rag\_evaluator.py — Regla de las 20 preguntas (Search 9-13, ADR-0081).

## `FailureKind(enum.Enum)`

Tipo de fallo de una pregunta (enum inmutable).

## `QuestionOutcome`

Resultado de evaluar una pregunta.

## `SuiteSummary`

Agregado de la suite (mutable durante la evaluacion).

### `add(outcome: QuestionOutcome) -> None`

Acumula un resultado.

### `evaluate\_question(question: str, retriever\_fn: Callable[[str], list[str]], model\_answer: str = '') -> QuestionOutcome`

Evalua una pregunta y clasifica su fallo.

### `evaluate\_suite(questions: list[str] \| tuple[str, ...], retriever\_fn: Callable[[str], list[str]], model\_fn: Callable[[str], str] \| None = None) -> SuiteSummary`

Evalua la suite completa y agrega por tipo de fallo.
