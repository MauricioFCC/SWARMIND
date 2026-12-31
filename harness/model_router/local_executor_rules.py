"""Constantes, reglas de tarea cerrada y resultado del ``LocalExecutor``.

WHAT: allowlist/regex, gates de VRAM y ``LocalExecutionResult``.
WHY: separar reglas puras de la fachada ``local_executor`` (SP-18).
WHERE: importado por la fachada y sus mixins.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from harness.model_router.vram_guard import fits_in_vram, footprint_mb, free_vram_mb


def _tier_keep_alive(tiers: Any, tier: object) -> str:
    """keep_alive del tier (default "5m" si el router no lo expone).

    Args:
        tiers: Router con keep_alive_for() opcional.
        tier: Tier decidido.

    Returns:
        keep_alive ("0" descarga inmediata en tiers grandes).
    """
    getter = getattr(tiers, "keep_alive_for", None)
    if getter is None:
        return "5m"
    try:
        return str(getter(tier))
    except (KeyError, AttributeError, TypeError):
        return "5m"


def _fits_vram_for(model: str) -> bool:
    """True si hay VRAM para el modelo (desconocida = permitir).

    Args:
        model: Tag del modelo.

    Returns:
        True si cabe con margen o no hay dato de GPU.
    """
    return fits_in_vram(footprint_mb(model), free_vram_mb())

#: Salida minima aceptable (MetaRoute: verificar al final de la ruta).
MIN_LOCAL_OUTPUT_CHARS = 8
#: Ratio maximo del caracter dominante (degeneracion tipica SLM: "aaaa...").
MAX_REPEAT_RATIO = 0.5
#: Techo de generacion por tarea cerrada (anti-desborde KV: la reserva del
#: gate es RESPONSE_RESERVE_TOKENS; las cerradas son resumentes/cortas).
CLOSED_TASK_NUM_PREDICT = 512
#: Sin reasoning en cerradas: el <think> consume el presupuesto y relentiza
#: (medido: MiniCPM5 vuelca CoT antes de responder); la respuesta directa basta.
CLOSED_TASK_THINK = False
#: Prefijo de tarea cerrada: suprime chachara meta (que agota num_predict
#: y deja la respuesta truncada); el modelo va directo al contenido.
CLOSED_TASK_PREFIX = "Responde de forma directa y breve, sin rodeos: "
#: Tiers generativos validos como destino de degradacion anti-TDR (excluye
#: embedding/vision: no sirven para tareas de texto).
_LOCAL_TEXT_TIERS: tuple[str, ...] = ("fast", "quality", "coding", "reasoning")


def _is_degenerate_output(output: str) -> bool:
    """True si la salida es vacia, enana o repetitiva (verificacion final).

    Barata y sin LLM: las tareas cerradas exigen contenido real; una
    salida degenerada predice alucinacion y debe escalar a cloud.

    Args:
        output: Texto ya generado por el modelo local.

    Returns:
        True si debe descartarse (vacia, <8 chars o repeticion >50%).
    """
    from collections import Counter

    text = output.strip()
    if len(text) < MIN_LOCAL_OUTPUT_CHARS:
        return True
    top_count = Counter(text).most_common(1)[0][1]
    return top_count / len(text) > MAX_REPEAT_RATIO

#: Allowlist de tareas cerradas (substrings ES/EN, documentacion y tests).
CLOSED_TASK_PATTERNS: tuple[str, ...] = (
    "resum", "formatea", "format", "extrae", "extract", "traduce",
    "translat", "cuenta", "count", "convierte", "convert", "lista",
    "list files", "renombra",
)
#: Regex de matching endurecido (B3): exige limite de palabra en el verbo para
#: no matchear por substring ("presume" contiene "resum", pero sin "\b" antes).
_CLOSED_TASK_RE = re.compile(
    r"\b(resum\w*|formate\w*|format\w*|extrae\w*|extract\w*|traduc\w*|"
    r"translat\w*|cuent\w*|count\w*|conviert\w*|convert\w*|list\w*|renombr\w*)\b"
)
#: Falsos positivos conocidos: contienen el verbo como substring sin ser tarea
#: cerrada ("presume", "cuentagotas").
_CLOSED_TASK_FALSE_POSITIVES: tuple[str, ...] = ("presume", "cuentagotas")
#: Senales de contexto financiero/quant: una tarea de dominio financiero NO es
#: cerrada. Sin esto, "position sizing para la cuenta" (donde "cuenta" matchea
#: "cuent\w*" = contar) se clasificaba como cerrada y descartaba TODAS las
#: skills (falso positivo de la sonda adversarial del coordinator).
_FINANCE_CONTEXT_SIGNALS: tuple[str, ...] = (
    "position sizing", "capital", "portfolio", "riesgo", "mandato",
    "stop loss", "drawdown", "alpha", "factor", "backtest", "rebalanceo",
    "asignacion", "asignación",
)
#: Contexto que convierte "cuenta/cuentas" en sustantivo financiero (frente al
#: verbo contar): solo entonces desactiva la clasificacion cerrada.
_FINANCE_ACCOUNT_CONTEXT: tuple[str, ...] = ("fondo", "cartera", "cuenta de")
#: "cuenta"/"cuentas" como palabra (no el verbo "contar\w*").
_FINANCE_ACCOUNT_RE = re.compile(r"\bcuentas?\b")


def _has_finance_context(lowered: str) -> bool:
    """True si la tarea tiene contexto financiero/quant (no es cerrada).

    Desactiva la clasificacion cerrada en tareas de dominio financiero: ni el
    verbo "contar" ni "cuenta" como sustantivo (junto a fondo/cartera/cuenta
    de) deben descartar skills de position sizing, riesgo o cartera.

    Args:
        lowered: Tarea normalizada a minusculas.

    Returns:
        True si aparece una senal financiera, o "cuenta/cuentas" acompanada de
        fondo/cartera/cuenta de.
    """
    if any(signal in lowered for signal in _FINANCE_CONTEXT_SIGNALS):
        return True
    if _FINANCE_ACCOUNT_RE.search(lowered) is None:
        return False
    return any(context in lowered for context in _FINANCE_ACCOUNT_CONTEXT)


@dataclass(frozen=True)
class LocalExecutionResult:
    """Resultado de un intento de ejecucion local.

    Attributes:
        output: Texto del modelo local ("" si no se ejecuto).
        executed_locally: True si se ejecuto en local (0 tokens cloud).
        model: Modelo local usado ("" si no se ejecuto).
        cloud_tokens: Tokens cloud consumidos (0 si local).
        reason: Motivo legible (modelo, fallback o causa).
    """

    output: str
    executed_locally: bool
    model: str = ""
    cloud_tokens: int = 0
    reason: str = ""


def is_closed_task(task: str) -> bool:
    """Detecta si la tarea es cerrada (segura para ejecucion local).

    Matching endurecido (B3): el verbo debe respetar limite de palabra, de
    modo que "presume" (contiene "resum") o "cuentagotas" (contiene "cuenta")
    no disparen falsos positivos; ademas se excluyen los conocidos. El
    contexto financiero/quant (position sizing, capital, riesgo, etc.)
    desactiva la clasificacion: "cuenta" como sustantivo no debe marcar como
    cerrada una tarea substantiva y descartar sus skills.

    Args:
        task: Descripcion de la tarea (case-insensitive).

    Returns:
        True si matchea la allowlist de tareas cerradas sin contexto financiero.
    """
    lowered = task.lower()
    if _CLOSED_TASK_RE.search(lowered) is None:
        return False
    if any(false_positive in lowered for false_positive in _CLOSED_TASK_FALSE_POSITIVES):
        return False
    return not _has_finance_context(lowered)
