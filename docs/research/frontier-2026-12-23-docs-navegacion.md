# Research - Navegacion y organizacion de documentacion (ciclo 11.129)

- Fecha: 2026-12-23
- Alcance: README raiz, hub de documentacion, guias raiz, CONTRIBUTING, SECURITY
  y contratos de docs de SWARMIND.
- Fuentes verificadas con `webfetch` (raw README, 2026-12-23):
  - OpenHands: https://raw.githubusercontent.com/All-Hands-AI/OpenHands/main/README.md
  - OpenAI Agents SDK: https://raw.githubusercontent.com/openai/openai-agents-python/main/README.md
  - CrewAI: https://raw.githubusercontent.com/crewAIInc/crewAI/main/README.md
  - Aider: https://raw.githubusercontent.com/Aider-AI/aider/main/README.md

## 1. Hipotesis

- **H1:** un README corto con propuesta de valor, enlaces rapidos y quickstart
  reduce el tiempo hasta el primer comando util.
- **H2:** un mapa de documentacion por rol (nuevo, operador, contribuidor) y por
  cuadrante Diataxis evita duplicar guias y ayuda a encontrar el siguiente paso.
- **H3:** los conteos y claims deben venir de una unica fuente y verificarse con
  gates; cifras viejas (49 skills, 7.7k tests, LanceDB como backend) erosionan
  la confianza.
- **H4:** las guias raiz extensas (`GUIA_SWARMIND.md`, `SETUP.md`) deben ser
  concisas y enlazar a la documentacion canonica en vez de repetirla.

## 2. Patrones observados en repos similares

| Repo | Patron util | Aplicacion en SWARMIND |
|---|---|---|
| OpenHands | Hero + barra de enlaces (`Quickstart`, `Docs`, `Self-Hosting`) + diagrama de fronteras del repo + `More documentation` | Barra de enlaces rapidos en README y `docs/README.md` como hub; mapa de repo claro |
| OpenAI Agents SDK | Lista numerada de `Core concepts` enlazada + `Get started` con variantes venv/uv + ejemplos ejecutables | `What is inside`, quickstart y tabla `Common commands`; comandos reales del CLI |
| CrewAI | Cabecera visual, enlaces a docs/comunidad, secciones de capacidades y FAQ | Tono de producto en README; guia rapida y mapa de docs sin duplicar la referencia |
| Aider | Secciones de features con enlaces profundos y linguaje directo | Tabla de comandos y enlaces directos a guia, setup, roadmap y arquitectura |

## 3. Hallazgos en SWARMIND (antes)

- `README.md`, `docs/src/es/README.md` y `docs/src/en/README.md` declaraban
  **49 skills** y **7.7k tests**; el repo real tiene 50 skills y ~8.8k tests.
- README, docs hub y guias mencionaban **LanceDB** como memoria; el runtime
  usa RuscaDB local-first (el adaptador legacy solo queda para importacion).
- `docs/README.md` enlazaba `docs/adr/` (solo local, no versionado): enlace
  roto en GitHub; se retiro de la documentacion publica.
- `GUIA_SWARMIND.md` (888 lineas) y `SETUP.md` repetian instrucciones viejas
  (`setup_swarmind.py`, `deploy_all.py`, LanceDB) y no eran faciles de escanear.
- `CONTRIBUTING.md` pedia Python 3.10+ y `SECURITY.md` declaraba soporte 0.1.x.
- `docs/src/es/guide/agentes-y-skills.md` citaba principios v4.1.0 (actual v4.2.0).
- El gate de enlaces no cubria `GUIA_SWARMIND.md`, `SETUP.md`, `harness/README.md`
  ni `.opencode/README.md`.

## 4. Cambios aplicados

1. README con enlaces rapidos, tabla de comandos, conteos reales (26 agentes,
   50 skills, 8.8k tests) y RuscaDB como memoria por defecto.
2. `docs/README.md` reorganizado por rol + Diataxis + documentos del repo;
   sin enlaces a ADR local.
3. `docs/src/es/README.md` y `docs/src/en/README.md` alineados con los conteos
   y con el flujo de inicio; `SUMMARY.md` actualizado a 50 skills.
4. `GUIA_SWARMIND.md` reescrita como guia rapida (~120 lineas) y `SETUP.md`
   como guia operativa paso a paso; ambas enlazan a la documentacion canonica.
5. `CONTRIBUTING.md` (Python 3.12+, rama default, gates y docs) y
   `SECURITY.md` (version 11.x, branch protection) actualizados.
6. `harness/README.md` con ~8.8k tests, 20 gates y comandos `map`/`run`/
   `test --changed`; sin claims legacy.
7. Gate `check_docs_links.py` ampliado a 12 documentos raiz; contratos de tests
   actualizados (8.8k, v4.2.0, 50 skills) y nuevo test de hubs sin claims viejos.

## 5. Verificacion

- `pytest harness/tests/test_docs_image.py harness/tests/test_docs_consistency.py
  harness/tests/test_opencode_commands_contract.py -q`
- `python scripts/check_docs_links.py`
- `python scripts/check_docs_consistency.py`
- `python scripts/xtask.py check --skip tests`

## 6. Limites honestos

- Los documentos tecnicos de arquitectura/referencia pueden mencionar clases o
  modulos historicos por nombre (`LanceVectorStore`); se priorizo la fachada
  publica y las guias de uso. Un barrido profundo de `docs/src/es/reference/`
  y `technical/` queda como deuda documental futura.
