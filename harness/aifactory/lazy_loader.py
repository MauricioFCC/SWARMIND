"""Resolucion perezosa de simbolos de ``harness.aifactory``."""

from __future__ import annotations

import importlib
from typing import Any


def resolve_symbol(name: str, symbol_map: dict[str, str]) -> Any:
    """Resuelve e importa un simbolo desde su modulo registrado.

    Args:
        name: Nombre del simbolo a resolver.
        symbol_map: Mapa simbolo -> modulo destino.

    Returns:
        El atributo resuelto desde el modulo destino.

    Raises:
        AttributeError: Si el simbolo no esta registrado o no existe.
    """
    module_path = symbol_map.get(name)
    if module_path is None:
        raise AttributeError(
            f"module 'harness.aifactory' has no attribute '{name}'. "
            f"Simbolos disponibles: {list(symbol_map.keys())}"
        )
    module = importlib.import_module(module_path)
    attr = getattr(module, name, None)
    if attr is None:
        raise AttributeError(
            f"module '{module_path}' no contiene el atributo '{name}'. "
            f"Posible error de definicion en factory.py."
        )
    return attr
