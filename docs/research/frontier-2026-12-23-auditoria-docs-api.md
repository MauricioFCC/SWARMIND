# Research - Auditoria integral de documentacion y API recursiva (ciclo 11.130)

- Fecha: 2026-12-23
- Alcance: `docs/src/es/api/`, `docs/src/es/{agents,skills,technical,guide,development,reference}`, hubs y enlaces internos de SWARMIND.
- Fuentes leidas y verificadas (2026-12-23):
  - [Diataxis](https://diataxis.fr/): cuatro formas (tutorial, how-to, reference, explanation) y arquitectura por necesidad del lector.
  - [Griffe - Overview](https://mkdocstrings.github.io/griffe/latest/): carga estatica de la API Python, serializacion y generacion de referencia; API de modelos `Module`/`Class`/`Function`.
  - [OpenHands README](https://raw.githubusercontent.com/All-Hands-AI/OpenHands/main/README.md): portada con enlaces rapidos, fronteras del repo y hub de docs.
  - [OpenAI Agents SDK README](https://raw.githubusercontent.com/openai/openai-agents-python/main/README.md): conceptos numerados, quickstart ejecutable y enlaces a docs.
  - [CrewAI README](https://raw.githubusercontent.com/crewAIInc/crewAI/main/README.md): propuesta de valor, capacidades y FAQ.
  - [Aider README](https://raw.githubusercontent.com/Aider-AI/aider/main/README.md): features con enlaces profundos y lenguaje directo.

## 1. Hipotesis

- **H1 (API recursiva):** generar la referencia API de todos los submodulos publicos (no solo el primer nivel) elimina los 143 enlaces rotos detectados y alinea los docs con los 694 modulos publicos reales; coste lineal O(M) en modulos.
- **H2 (CRUD de duplicados):** las paginas individuales de agentes/skills y las fichas tecnicas legacy duplican fuentes generadas (`agents/INDEX.md`, `skills/INDEX.md`, API) y derivan (20 de 26 agentes, 28 skills stub, rutas de tests sin `.py`); borrarlas y dejar una fuente canonica reduce drift.
- **H3 (manual legible):** reemplazar `technical/manual-tecnico.md` (1825 lineas, APIs y backends viejos) por un manual tecnico conciso (~150 lineas) con enlaces a arquitectura, API generada y specs mejora la relacion senal/ruido y la navegacion.

Criterios de evaluacion: exactitud del enlace (validos/total), cobertura de modulos documentados (M_doc/M), legibilidad (lineas y duplicacion) y reproducibilidad (mismo comando regenera y valida).

## 2. Gap analysis (medido antes)

| Hallazgo | Medida |
|---|---|
| Enlaces internos rotos en docs publicos | **143** (todos en `docs/src/es/api/*.md`) |
| Modulos publicos de `harness/` (sin tests/privados) | **694** |
| Archivos API existentes | 79 (mayoria nivel 1; `memory_rag.semantic_cache` con 5 lineas) |
| `gen_docs_api.py` | solo itera miembros directos del paquete (`generate()` sin recursion) |
| Docs individuales agentes | 20 de 26; el resto solo en `INDEX.md` generado |
| Stubs de skills | 28 archivos de 15 lineas + `otras.md` aun dice 35 skills |
| `technical/manual-tecnico.md` | 1825 lineas, referencias a LanceDB y ADRs |
| Fichas `technical/*.md` | 19 fichas de 13 lineas; 16 rutas de tests sin extension inexistentes |
| `docs/src/es/roadmap/estado.md` | 1428 lineas (registro historico; se conserva, solo se agrega el ciclo) |

## 3. Decision de diseno

1. **Recursion en `scripts/gen_docs_api.py`:** `_iter_submodules(module, prefix)` recorre `module.members` en profundidad, omite nombres privados (`_`) y `tests`, y escribe `<full_name>.md` por cada submodulo; `generate()` renderiza indices con enlaces relativos, limpia `.md` obsoletos con cabecera generada y ofrece `--dry-run` para simular sin escribir (los errores de lectura se registran, sin `except` silencioso).
2. **Complejidad:** antes O(T) con T ~ 79 modulos de nivel 1; despues O(M) con M = 694 modulos (carga Griffe O(codigo), escritura O(M * doc_medio)); el chequeo de enlaces es O(L). Sin dependencias nuevas (Griffe ya existe en dev).
3. **CRUD documental:** crear docs API faltantes; actualizar indices/manual; borrar paginas duplicadas de agentes/skills y stubs tecnicos obsoletos; conservar `agents/INDEX.md`, `skills/INDEX.md`, `registry.md`, `tiers.md`, `otras.md` (actualizado a 50 skills) y los 4 cuadrantes Diataxis.
4. **Gate de enlaces ampliado:** validar todos los `.md` de `docs/src/` y docs raiz para que la regresion no vuelva.

## 4. Lo no aplicado (ciclo 11.130)

- No se reescriben los 1428 lineas de `roadmap/estado.md` ni el historial de `docs/specs/`/`docs/research/`: son registros cronologicos y su valor es la trazabilidad.
- No se valida la red en CI para enlaces externos (flaky); solo enlaces internos.
- No se genera sitio HTML ni se publica mdBook en este ciclo.

## 5. Seguimiento 11.131 - Cierre de pendientes

- **`gen_docs_api.py --check`** (gate `docs-api`, 21 gates) y `--dry-run`;
  parser Griffe automatico renderiza Args/Returns/Raises y metodos; tests +
  PBT; mutacion del generador **62/79 (78.5 %)**.
- **Enlaces externos**: `check_docs_links.py --external` con HEAD->GET,
  timeout/workers y fetcher inyectable; 404/4xx definitivos bloquean, 403/429/
  timeouts/5xx se reportan como no verificables; workflow semanal
  `docs-external-links.yml`; medicion real: 202 URLs, 0 fallidos, 7 no
  verificables.
- **Sitio HTML**: `build_docs_site.py` (mdBook 0.5.4, ES primario + EN,
  landing) + `docs.yml`; build local real en `docs/book/{es,en}`.
- **Historicos**: `estado.md` conciso (66 lineas) + `estado-historico.md`;
  indices de specs/research/reference; gate de enlaces sobre 872 docs (0 rotos).
