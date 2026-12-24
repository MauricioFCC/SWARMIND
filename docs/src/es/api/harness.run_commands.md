<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.run_commands`

run\_commands â command handlers del Harness CLI (paquete <500L).

## Submódulos

- [`harness.run_commands.colors`](harness.run_commands.colors.md)
- [`harness.run_commands.command_runner`](harness.run_commands.command_runner.md)
- [`harness.run_commands.handlers_extra`](harness.run_commands.handlers_extra.md)
- [`harness.run_commands.handlers_iteration`](harness.run_commands.handlers_iteration.md)
- [`harness.run_commands.handlers_other`](harness.run_commands.handlers_other.md)
- [`harness.run_commands.handlers_ruscadb`](harness.run_commands.handlers_ruscadb.md)

### `run\_command(cmd: str, harness\_root: Path \| None = None, \*\*kwargs: Any) -> Any`

Despachador principal de comandos ``!`` del CLI.

**Parámetros:**

- `cmd`: Comando completo (p. ej. ``"!iteration end --quick"``).
- `harness\_root`: Raiz del harness (requerido por comandos de iteracion).
- `\*\*kwargs`: ``store`` inyecta el vector store; ``bus`` (opcional) publica
``command.start/end/error`` con ``trace\_id`` correlacionado;
``trace\_id`` fija la correlacion (si se omite se genera).

**Retorna:** Lo que retorne el handler (normalmente None).

**Lanza:**

- `ValueError`: si el comando no esta en la tabla canonica
(WHAT desconocido / WHY sin handler asociado / WHERE tabla).
