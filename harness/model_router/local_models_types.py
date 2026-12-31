"""Tipos, constantes y rutas de la SSOT de modelos locales.

WHAT: define las dataclasses tipadas (``LocalBackend``, ``LocalModel``,
``OpencodeSSOT``, ``LocalModelsConfig``) y las constantes compartidas por la
validacion, el render y los destinos de la flota local.
WHY: separa el contrato de datos de la logica para mantener cada modulo por
debajo de 500 lineas sin alterar la API publica de ``local_models``.
WHERE: ``harness/model_router/local_models.py`` (fachada que re-exporta).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from harness.model_router.backend_config import GpuBudget

#: Ventana anti-TDR (SSOT `GpuBudget`). El `num_ctx` que se publica a opencode se
#: capa a este techo (lo que opencode SOLICITA); llama-swap conserva el ctx de la
#: SSOT (capacidad del server). WHY: el answer guard anti-TDR de deploy_all
#: bloquea re-propagar `num_ctx=16384` (BSOD 0x116); opencode nunca debe pedir
#: mas que la ventana segura. WHERE: local_models._opencode_model_entry.
_SAFE_CTX_MAX = GpuBudget().safe_ctx_max

#: Ruta por defecto de la SSOT (junto a este modulo).
SSOT_PATH = Path(__file__).resolve().parent / "local_models.yaml"

#: Cabecera del YAML de llama-swap generado (marca de artefacto derivado).
LLAMA_SWAP_HEADER = (
    "# GENERADO por scripts/render_local_models.py desde local_models.yaml.\n"
    "# NO editar a mano: editar la SSOT y regenerar (uv run python scripts/render_local_models.py)."
)
#: Valores fijos del proxy llama-swap.
HEALTH_CHECK_TIMEOUT = 300
LOG_LEVEL = "info"
INCLUDE_ALIASES_IN_LIST = True
#: Metadatos npm/servidor del provider local en la config de opencode.
OPENCODE_NPM = "@ai-sdk/openai-compatible"
#: Paquete del provider en forma NATIVA V2: V1 usaba ``npm`` sin prefijo; V2
#: exige ``package`` y las librerias AI SDK llevan el prefijo ``aisdk:``.
OPENCODE_PACKAGE = f"aisdk:{OPENCODE_NPM}"
OPENCODE_PROVIDER_NAME = "llama.cpp (llama-swap local :11434)"
#: Referencia simbolica al oraculo cloud en la SSOT de agentes.
CLOUD_ALIAS = "cloud_oracle"
#: Etiqueta de UI por rol de capacidad.
ROLE_LABELS: Mapping[str, str] = {
    "coding": "coding",
    "reasoning": "reasoning/general",
    "fast": "fast",
    "deep": "deep",
    "data": "data/signals",
    "embedding": "embeddings/RAG",
}
#: Roles que NO exponen tool-calling (embeddings).
TOOLLESS_ROLES = frozenset({"embedding"})
#: Techo VRAM total de la GPU (RTX 4060 8GB; anti-saturacion).
VRAM_BUDGET_MB = 8000
#: Techo de RAM del sistema (16GB fisicos - SO; anti-volcado/OOM).
RAM_BUDGET_MB = 14000
#: Techo seguro de contexto (40960 causo TDR; 36864 medido seguro en 8GB:
#: phi-4-mini 5948MiB, qwen3.5-4b 4925MiB, deepseek-7b 5223MiB, coder-3b 3707MiB).
SAFE_CTX_MAX = 36864
#: Techo de contexto con la KV cache en RAM (perfil CAPACITY, flag `-nkvo`).
#: Sin KV en VRAM el TDR por VRAM no aplica: el limite pasa a ser la RAM
#: (16 GB en esta maquina), no los 8 GB de la GPU.
SAFE_CTX_MAX_RAM_KV = 131072
#: Perfiles de flags que mueven la KV cache a RAM -> habilitan ctx mayor.
RAM_KV_FLAGS = frozenset({"CAPACITY"})
#: Reserva fija para respuesta/sistema (ctx - reserved = max_prompt_tokens).
RESERVED_TOKENS = 2048
#: Concurrencia seriada (1 inferencia a la vez; 2 encolaba y saturaba).
EXPECTED_CONCURRENCY = 1
#: TTL maximo para liberar VRAM rapido (antes 300).
MAX_TTL_S = 180
#: Huella VRAM estimada por modelo (espejo de fleet_manifest/test_opencode).
FALLBACK_VRAM_MB: Mapping[str, int] = {
    #: Con CAPACITY (-nkvo) la KV cache vive en RAM, no en VRAM: la huella de
    #: GPU es solo pesos + buffers de computo.
    "phi-4-mini-reasoning-q4-k-m": 2600,
    "qwen3-4b-thinking-2507-q4-k-m": 2600,
    "mimo-v2-6-distill-qwen-9b-gguf-iq4-xs": 6400,
    "qwen3-embedding-0-6b": 3800,
    #: Ternario 27B: 5700 MB MEDIDO con las flags reales de CAPACITY (-nkvo
    #: mueve la KV a RAM y baja la VRAM de 7789 a 5594 MB netos). 5700+1500 =
    #: 7200 <= 8000 -> CABE con 800 MB de colchon. Reproducir con
    #: CLI_TOOLS/verify_footprints.py (mide y compara declarado vs real).
    #: OJO: sin -nkvo el mismo modelo pide 7789 MB y NO cabe -> el guard lo
    #: rechaza, como debe.
    "ternary-bonsai-2-27b-ptq1-0": 5700,
}


@dataclass(frozen=True)
class LocalBackend:
    """Backend local llama.cpp/llama-swap (rutas y puertos).

    Attributes:
        server_exe: Ruta al binario ``llama-server``.
        host: Host de escucha (loopback).
        port: Puerto del proxy OpenAI (llama-swap).
        swap_exe: Ruta al binario ``llama-swap``.
        swap_config: Ruta del YAML de config de llama-swap (destino del render).
        start_port: Puerto base para los ``llama-server`` hijos.
    """

    server_exe: str
    host: str
    port: int
    swap_exe: str
    swap_config: str
    start_port: int


@dataclass(frozen=True)
class LocalModel:
    """Un modelo de la flota local.

    Attributes:
        id: Nombre corto servido por llama-swap (canonico).
        file: Ruta absoluta al archivo ``.gguf``.
        ctx: Ventana de contexto real (``-c``).
        max_prompt_tokens: Techo de prompt (= ctx - reserved).
        ram_mb: Huella de RAM del sistema (pesos + KV si CAPACITY) anti-OOM.
        flags: Referencia a una clave de ``flags`` (SAFE|SMALL|CAPACITY).
        role: Rol de capacidad (coding|reasoning|fast|deep|embedding).
        aliases: Nombres alternos que llama-swap expone.
        opencode: True (default) para publicar en opencode; False = solo swap.
    """

    id: str
    file: str
    ctx: int
    flags: str
    role: str
    max_prompt_tokens: int = 0
    ram_mb: int = 0
    aliases: tuple[str, ...] = ()
    #: Binario propio del modelo (opcional). Los pesos ternarios requieren el
    #: fork de PrismML; el resto usa el `backend.server_exe` por defecto.
    server_exe: str | None = None
    opencode: bool = True


@dataclass(frozen=True)
class OpencodeSSOT:
    """Cableado de opencode derivado de la SSOT.

    Attributes:
        provider: Id del provider local (p.ej. ``llamacpp``).
        base_url: Base URL OpenAI-compatible del proxy.
        model: Id del modelo por defecto (local, sin prefijo).
        small_model: Id del modelo pequeno (local, sin prefijo).
        cloud_oracle: Referencia completa del oraculo cloud.
        agents: Mapa agente -> id local o ``cloud_oracle``.
    """

    provider: str
    base_url: str
    model: str
    small_model: str
    cloud_oracle: str
    agents: Mapping[str, str]


@dataclass(frozen=True)
class LocalModelsConfig:
    """SSOT completa de la flota local.

    Attributes:
        backend: Backend local llama.cpp/llama-swap.
        flags: Mapa nombre -> cadena de flags de ``llama-server``.
        default_ctx: Contexto por defecto de la flota.
        default_ttl: TTL por defecto del proxy (segundos).
        concurrency_limit: Inferencias simultaneas (1 = seriado).
        safety_margin_mb: VRAM libre que debe quedar siempre.
        reserved_tokens: Reserva para respuesta (ctx - reserved = prompt).
        vram_budget_mb: Techo VRAM total de la GPU.
        safe_ctx_max: Techo seguro de contexto (anti-TDR).
        models: Modelos de la flota.
        opencode: Cableado de opencode.
    """

    backend: LocalBackend
    flags: Mapping[str, str]
    default_ctx: int
    default_ttl: int
    models: tuple[LocalModel, ...]
    opencode: OpencodeSSOT
    concurrency_limit: int = EXPECTED_CONCURRENCY
    safety_margin_mb: int = 1500
    reserved_tokens: int = RESERVED_TOKENS
    vram_budget_mb: int = VRAM_BUDGET_MB
    safe_ctx_max: int = SAFE_CTX_MAX
    ram_budget_mb: int = RAM_BUDGET_MB

