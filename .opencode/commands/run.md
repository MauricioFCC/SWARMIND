---
description: Ejecuta un comando y comprime su salida para ahorrar tokens
---

Comando: $ARGUMENTS

Ejecuta `python scripts/swarmind.py run -- $ARGUMENTS` (o `--json` si quieres
metricas). Reporta: exit code, salida comprimida y chars/tokens antes-despues.
Si el comando falla, conserva su exit code; no uses shell interactivo.
