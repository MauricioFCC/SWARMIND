"""Memoria compartida gobernada (PatchBoard/MemClaw/MAPLE-Guard, ADR-0039 #7).

Capa de gobierno para writes/retrieval sobre memoria compartida de agentes:

  - PatchBoard (arXiv 2605.29313): mutaciones validadas contra schema antes de
    aplicarse; los campos no permitidos se limpian (stripping), no se silencian.
  - MemClaw (arXiv 2606.24535): prevencion de provenance collapse — el agente
    origen se conserva y se loguea en cada intento bloqueado.
  - MAPLE-Guard (arXiv 2608.00426): la memoria compartida es un canal de ataque
    durable; gates en write/retrieval con deny-by-default para retrieval.

Semantica MVP:
  - ``guard_write`` sanea el record (elimina campos fuera de schema) y valida;
    si faltan campos requeridos o los tipos no matchean -> ValueError con
    WHAT+WHY+WHERE (la capa llamante decide como manejar el bloqueo).
  - ``validate`` es el diagnostico estricto: reporta TODOS los problemas,
    incluyendo campos extra (sospechosos de poisoning).
  - ``guard_retrieval`` solo permite consultas a colecciones registradas
    (deny-by-default); coleccion desconocida o query vacia -> False + warning.
  - Schema default minimal por coleccion: id, agent, content, timestamp.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

#: Schema default minimal aplicado a cualquier coleccion sin schema registrado.
DEFAULT_SCHEMA: dict[str, type] = {
    "id": str,
    "agent": str,
    "content": str,
    "timestamp": str,
}

#: Tipos declarables en el JSON de esquemas (``load_schemas``).
_TYPE_MAP: dict[str, type] = {
    "str": str,
    "int": int,
    "float": float,
    "bool": bool,
    "list": list,
    "dict": dict,
    "any": object,
}


def _read_schema_json(source: Path) -> Any:
    """Lee y parsea el JSON de esquemas con errores WHAT+WHY+WHERE.

    Args:
        source: Ruta del archivo JSON.

    Returns:
        Contenido parseado del JSON.

    Raises:
        ValueError: Si el archivo no se puede leer o el JSON es invalido.
    """
    try:
        return json.loads(source.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"WHAT: no se pudo leer {source}\nWHY: {exc}\nWHERE: memory_guard.load_schemas()") from exc
    except ValueError as exc:
        raise ValueError(f"WHAT: JSON invalido en {source}\nWHY: {exc}\nWHERE: memory_guard.load_schemas()") from exc


def _resolve_collection_schema(collection: str, fields: Any) -> dict[str, type]:
    """Resuelve los tipos declarados de los campos de una coleccion.

    Args:
        collection: Nombre de la coleccion.
        fields: Mapa campo -> nombre de tipo declarado.

    Returns:
        Mapa campo -> type resuelto.

    Raises:
        ValueError: Si el schema esta vacio o declara un tipo desconocido.
    """
    if not isinstance(fields, dict) or not fields:
        raise ValueError(
            f"WHAT: schema invalido para {collection!r}\n"
            "WHY: cada coleccion necesita un dict de campos no vacio\n"
            "WHERE: memory_guard.load_schemas()"
        )
    resolved: dict[str, type] = {}
    for field, type_name in fields.items():
        key = str(type_name).strip().lower()
        if key not in _TYPE_MAP:
            raise ValueError(
                f"WHAT: tipo desconocido {type_name!r} en {collection!r}.{field}\n"
                f"WHY: soportados={sorted(_TYPE_MAP)}\n"
                "WHERE: memory_guard.load_schemas()"
            )
        resolved[str(field)] = _TYPE_MAP[key]
    return resolved


def load_schemas(path: str | Path) -> dict[str, dict[str, type]]:
    """Carga esquemas declarativos desde un JSON.

    Formato: ``{"coleccion": {"campo": "str|int|float|bool|list|dict|any"}}``.

    Args:
        path: Ruta del archivo JSON.

    Returns:
        Mapeo coleccion -> schema tipado.

    Raises:
        ValueError: Si el archivo no es legible/JSON, el formato no es un dict
            de dicts o un tipo declarado es desconocido (WHAT/WHY/WHERE).
    """
    source = Path(path)
    data = _read_schema_json(source)
    if not isinstance(data, dict):
        raise TypeError(
            f"WHAT: formato invalido en {source}\n"
            "WHY: se esperaba {coleccion: {campo: tipo}}\n"
            "WHERE: memory_guard.load_schemas()"
        )
    schemas: dict[str, dict[str, type]] = {}
    for collection, fields in data.items():
        schemas[str(collection)] = _resolve_collection_schema(collection, fields)
    return schemas


def guard_from_env(env: dict[str, str] | None = None) -> MemoryGuard | None:
    """Construye el write gate opt-in desde el entorno.

    Variables:
        SWARMIND_MEMORY_GUARD: ``1``/``true``/``on``/``opt-in``/``strict``
            activan el guard; cualquier otro valor lo deja apagado.
        SWARMIND_MEMORY_SCHEMAS: ruta al JSON de esquemas (opcional).

    Args:
        env: Entorno a consultar (DI/tests); ``None`` usa ``os.environ``.

    Returns:
        Guard con pass-through para colecciones sin esquema, o ``None`` si la
        variable no lo activa.
    """
    source = os.environ if env is None else env
    flag = str(source.get("SWARMIND_MEMORY_GUARD", "")).strip().lower()
    if flag not in {"1", "true", "on", "opt-in", "strict"}:
        return None
    path = str(source.get("SWARMIND_MEMORY_SCHEMAS", "")).strip()
    schemas = load_schemas(path) if path else {}
    return MemoryGuard(schemas, allow_unknown=True)


class MemoryGuard:
    """Guarda de escritura/lectura sobre memoria compartida por agentes.

    Args:
        schemas: Mapeo opcional coleccion -> schema (SSOT para el proceso).
            Cada schema es ``dict[campo, tipo]`` donde tipo puede ser un type
            o una tupla de types (isinstance acepta cualquiera).
        allow_unknown: Si True, las colecciones sin schema registrado pasan
            sin validacion (modo opt-in de produccion, no rompe memoria
            existente). Si False (default), aplica ``DEFAULT_SCHEMA``.

    Raises:
        TypeError: Si ``schemas`` no es dict.
    """

    def __init__(
        self,
        schemas: dict[str, dict[str, type]] | None = None,
        *,
        allow_unknown: bool = False,
    ) -> None:
        if schemas is not None and not isinstance(schemas, dict):
            raise TypeError(
                f"MemoryGuard.__init__ | WHAT=argumento_invalido | WHY=schemas_no_dict | WHERE=__init__ | tipo={type(schemas).__name__}"
            )
        self._schemas: dict[str, dict[str, type]] = dict(schemas or {})
        self._allow_unknown = bool(allow_unknown)

    def register_schema(self, collection: str, schema: dict[str, type]) -> None:
        """Registra (o reemplaza) el schema de gobierno para una coleccion.

        Args:
            collection: Nombre de la coleccion (non-empty string).
            schema: dict[campo, tipo] con los campos permitidos.

        Raises:
            ValueError: Si ``collection`` es vacia o ``schema`` no es dict.
        """
        if not isinstance(collection, str) or not collection.strip():
            raise ValueError(
                "MemoryGuard.register_schema | WHAT=argumento_invalido | "
                f"WHY=collection_vacia | WHERE=register_schema | collection={collection!r}"
            )
        if not isinstance(schema, dict) or not schema:
            raise ValueError(
                "MemoryGuard.register_schema | WHAT=argumento_invalido | "
                f"WHY=schema_vacio | WHERE=register_schema | collection={collection!r}"
            )
        self._schemas[collection] = dict(schema)

    def get_schema(self, collection: str) -> dict[str, type]:
        """Schema efectivo de una coleccion: registrado o default minimal.

        Args:
            collection: Nombre de la coleccion.

        Returns:
            dict[campo, tipo] con el schema de gobierno aplicable.
        """
        return self._schemas.get(collection, DEFAULT_SCHEMA)

    def guard_write(
        self,
        collection: str,
        record: dict,
        schema: dict[str, type] | None = None,
    ) -> dict:
        """Valida y limpia un record antes de escribirlo en memoria compartida.

        Args:
            collection: Coleccion destino.
            record: dict a escribir.
            schema: Schema override; None usa el registrado o el default.

        Returns:
            dict limpio con solo los campos permitidos.

        Raises:
            ValueError: Si el record no pasa la validacion (WHAT+WHY+WHERE).
            TypeError: Si ``record`` no es dict.
        """
        active_schema = self._resolve_schema(collection, schema)
        if not isinstance(record, dict):
            self._raise_non_dict_record(collection, record)
        if self._allow_unknown and schema is None and collection not in self._schemas:
            return dict(record)
        cleaned = self._strip_unknown_fields(collection, record, active_schema)
        errors = self._validate_clean(cleaned, active_schema)
        if errors:
            self._raise_validation_blocked(collection, record, errors)
        return cleaned

    @staticmethod
    def _raise_non_dict_record(collection: str, record: object) -> None:
        """Registra y lanza TypeError cuando el record no es un dict.

        Args:
            collection: Coleccion destino.
            record: Valor recibido como record.

        Raises:
            TypeError: Siempre, con detalle WHAT+WHY+WHERE.
        """
        detail = (
            "MemoryGuard.guard_write | WHAT=write_bloqueado | WHY=record_no_dict | "
            f"WHERE=guard_write | collection={collection!r} | tipo={type(record).__name__}"
        )
        logger.warning(detail)
        raise TypeError(detail)

    @staticmethod
    def _raise_validation_blocked(collection: str, record: dict, errors: list[str]) -> None:
        """Registra y lanza ValueError con el agente origen y los errores.

        Args:
            collection: Coleccion destino.
            record: Record original (para extraer agente origen).
            errors: Lista de errores de validacion.

        Raises:
            ValueError: Siempre, con detalle WHAT+WHY+WHERE.
        """
        origin = MemoryGuard._origin_agent(record)
        detail = (
            "MemoryGuard.guard_write | WHAT=write_bloqueado | WHY=validacion_fallida | "
            f"WHERE=guard_write | collection={collection!r} | agent={origin!r} | "
            f"errores={errors}"
        )
        logger.warning(detail)
        raise ValueError(detail)

    def guard_retrieval(self, collection: str, query: str) -> bool:
        """Decide si un retrieval sobre la coleccion esta permitido.

        Deny-by-default (MAPLE-Guard): solo colecciones registradas y queries
        no vacias son permitidas; los bloqueos se loguean como warning.

        Args:
            collection: Coleccion consultada.
            query: Texto de consulta (o JSON con contexto de origen).

        Returns:
            True si el retrieval esta permitido; False en caso contrario.
        """
        valid_query = isinstance(query, str) and bool(query.strip())
        if not isinstance(collection, str) or not collection.strip():
            self._log_retrieval_blocked(collection, "collection_invalida", None)
            return False
        if not valid_query:
            self._log_retrieval_blocked(collection, "query_vacia", query)
            return False
        if collection not in self._schemas:
            self._log_retrieval_blocked(collection, "coleccion_no_gobernada", query)
            return self._allow_unknown
        return True

    def _log_retrieval_blocked(
        self, collection: str, why: str, query: str | None
    ) -> None:
        """Registra en warning un retrieval bloqueado con su motivo.

        Args:
            collection: Coleccion consultada.
            why: Codigo del motivo de bloqueo.
            query: Query original o None si la coleccion es invalida.
        """
        message = (
            "MemoryGuard.guard_retrieval | WHAT=retrieval_bloqueado | "
            f"WHY={why} | WHERE=guard_retrieval | collection={collection!r}"
        )
        if query is not None:
            message = f"{message} | agent={self._origin_from_query(query)!r}"
        logger.warning(message)

    def validate(
        self,
        collection: str,
        record: dict,
        schema: dict[str, type] | None = None,
    ) -> list[str]:
        """Diagnostico estricto: lista todos los errores del record vs schema.

        A diferencia de ``guard_write``, tambien reporta campos extra.

        Args:
            collection: Coleccion destino (informativa para el mensaje).
            record: dict a diagnosticar.
            schema: Schema override; None -> registrado o default minimal.

        Returns:
            list[str] con errores legibles; vacia si el record es valido.
        """
        active_schema = self._resolve_schema(collection, schema)
        if self._allow_unknown and schema is None and collection not in self._schemas:
            return []
        if not isinstance(record, dict):
            return [self._record_type_error(record)]
        errors = list(self._validate_clean(record, active_schema))
        extras = sorted(set(record) - set(active_schema))
        errors.extend(f"campo_no_permitido={field}" for field in extras)
        return errors

    @staticmethod
    def _record_type_error(record: object) -> str:
        """Mensaje de error para un record que no es dict.

        Args:
            record: Valor recibido como record.

        Returns:
            Mensaje legible WHAT+WHY+WHERE.
        """
        return (
            "MemoryGuard.validate | WHAT=record_invalido | "
            f"WHY=record_no_dict | WHERE=validate | tipo={type(record).__name__}"
        )

    # ------------------------------------------------------------------
    # Helpers internos
    # ------------------------------------------------------------------

    def _resolve_schema(self, collection: str, schema: dict[str, type] | None) -> dict[str, type]:
        """Schema efectivo: override explicito > registrado > default minimal."""
        if schema is not None:
            return schema
        return self._schemas.get(collection, DEFAULT_SCHEMA)

    @staticmethod
    def _strip_unknown_fields(collection: str, record: dict, schema: dict[str, type]) -> dict:
        """Copia el record descartando campos no permitidos por el schema.

        Los campos extra se loguean como warning (sospecha de poisoning).
        """
        cleaned = {key: value for key, value in record.items() if key in schema}
        extras = sorted(set(record) - set(schema))
        if extras:
            logger.warning(
                "MemoryGuard._strip_unknown_fields | WHAT=poisoning_mitigado | "
                "WHY=campos_fuera_de_schema | WHERE=guard_write | "
                f"collection={collection!r} | campos={extras}"
            )
        return cleaned

    @staticmethod
    def _validate_clean(record: dict, schema: dict[str, type]) -> list[str]:
        """Errores estructurales del record: requeridos ausentes o tipos invalidos."""
        errors: list[str] = []
        for field, expected in schema.items():
            if field not in record:
                errors.append(f"campo_requerido_ausente={field}")
                continue
            value = record[field]
            expected_types = expected if isinstance(expected, tuple) else (expected,)
            if not isinstance(value, expected_types):
                errors.append(
                    f"tipo_invalido={field}: esperado={MemoryGuard._type_names(expected_types)}, "
                    f"recibido={type(value).__name__}"
                )
        return errors

    @staticmethod
    def _type_names(expected_types: tuple[type, ...]) -> str:
        """Nombres legibles de los tipos esperados, p.ej. (str, int) -> 'str|int'."""
        return "|".join(t.__name__ for t in expected_types)

    @staticmethod
    def _origin_agent(record: dict[str, Any]) -> str | None:
        """Agente origen desde meta.agent o agent top-level, si existe."""
        meta = record.get("meta")
        if isinstance(meta, dict) and isinstance(meta.get("agent"), str):
            return meta["agent"]
        if isinstance(record.get("agent"), str):
            return record["agent"]
        return None

    @staticmethod
    def _origin_from_query(query: str) -> str | None:
        """Agente origen incrustado en un query JSON (o None)."""
        if not isinstance(query, str) or not query.strip():
            return None
        if query.lstrip().startswith("{"):
            try:
                payload: Any = json.loads(query)
                if isinstance(payload, dict):
                    meta = payload.get("meta")
                    if isinstance(meta, dict) and isinstance(meta.get("agent"), str):
                        return meta["agent"]
                    if isinstance(payload.get("agent"), str):
                        return payload["agent"]
            except (ValueError, TypeError) as exc:
                # Query no-JSON: no hay origen que extraer, no es un error.
                logger.debug(
                    "memory_guard: WHAT=query no-JSON; WHY=%s; "
                    "WHERE=_origin_from_query",
                    exc,
                )
                return None
        return None
