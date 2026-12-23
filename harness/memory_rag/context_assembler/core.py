"""Clase principal ``ContextAssembler`` para el paquete homonimo.

Extraido mecanicamente de ``context_assembler.py`` (regla AGR < 500
lineas). Contiene la API publica (``__init__``, ``assemble``,
``assemble_async``). Los helpers de retrieval, instrucciones y
presupuesto se componen via mixins.
"""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from typing import Any, cast

from harness.memory_rag.lance_vector_store import LanceVectorStore

from .budget import _TokenBudgetMixin
from .models import ContextAssembly
from .retrieval import _RetrievalMixin

logger = logging.getLogger("harness.memory_rag.context_assembler")


# ---------------------------------------------------------------------------
# ContextAssembler
# ---------------------------------------------------------------------------


class ContextAssembler(_RetrievalMixin, _TokenBudgetMixin):
    """
    Assembles structured context for agents by fusing RAG results,
    task history, and conversation state.

    Typical usage::

        store = LanceVectorStore()
        assembler = ContextAssembler(store)
        ctx = assembler.assemble(
            message="What is the current market regime?",
            agent_role="quant_analyst",
            max_tokens=2000,
        )
    """

    def __init__(
        self,
        vector_store: LanceVectorStore | None = None,
        embedding_fn: Callable[[str], Any] | None = None,
    ) -> None:
        """
        Args:
            vector_store: A ``LanceVectorStore`` instance.  If ``None``, a
                default one is created.
            embedding_fn: Optional callable that maps ``str -> np.ndarray``.
                If omitted, a simple TF-IDF-like bag-of-characters fallback
                is used so that the assembler works without an external model.
        """
        self.store = vector_store or LanceVectorStore()
        self._embedding_fn = embedding_fn or self._default_embedding

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def assemble(
        self,
        message: str,
        agent_role: str,
        max_tokens: int = 2000,
        domain_filter: str | None = None,
        tipo_doc_filter: str | None = None,
    ) -> ContextAssembly:
        """
        Build a structured context from a user message and agent role.

        Wrapper sync que delega en ``assemble_async()``. La version async
        ejecuta RAG + task context en PARALELO para reducir latencia.

        Args:
            message: The user's input message.
            agent_role: Role identifier (e.g. ``"quant_dev"``, ``"data_architect"``).
            max_tokens: Maximum token budget for the assembled context.
            domain_filter: Optional domain to filter by.
            tipo_doc_filter: Optional doc type filter.

        Returns:
            A ``ContextAssembly`` instance.
        """
        return asyncio.run(
            self.assemble_async(
                message, agent_role, max_tokens, domain_filter, tipo_doc_filter,
            )
        )

    @staticmethod
    def _build_filters(
        domain_filter: str | None, tipo_doc_filter: str | None,
    ) -> dict[str, str]:
        """Construye los filtros de busqueda no vacios.

        Args:
            domain_filter: Dominio opcional.
            tipo_doc_filter: Tipo de documento opcional.

        Returns:
            Diccionario de filtros a aplicar en la busqueda.
        """
        filters: dict[str, str] = {}
        if domain_filter:
            filters["domain"] = domain_filter
        if tipo_doc_filter:
            filters["tipo_doc"] = tipo_doc_filter
        return filters

    async def _gather_sources(
        self,
        query_vec: Any,
        keywords: list[str],
        filters: dict[str, str],
        agent_role: str,
    ) -> tuple[list[Any], Any]:
        """Ejecuta las busquedas RAG y de tareas en paralelo.

        Args:
            query_vec: Vector de consulta.
            keywords: Palabras clave extraidas.
            filters: Filtros de busqueda.
            agent_role: Rol del agente.

        Returns:
            Tupla ``(raw_chunks, task_context)``.
        """
        chunks_task = asyncio.to_thread(
            self._search_rag_chunks, query_vec, keywords, 20, filters
        )
        tasks_task = asyncio.to_thread(
            self._fetch_task_context, agent_role, 10
        )
        return cast("tuple[list[Any], Any]", await asyncio.gather(chunks_task, tasks_task))

    @staticmethod
    def _build_metadata(
        agent_role: str,
        keywords: list[str],
        max_tokens: int,
        raw_chunks: list[Any],
        domain_filter: str | None,
        tipo_doc_filter: str | None,
    ) -> dict[str, Any]:
        """Construye los metadatos de la respuesta ensamblada.

        Args:
            agent_role: Rol del agente.
            keywords: Palabras clave extraidas.
            max_tokens: Presupuesto maximo de tokens.
            raw_chunks: Chunks recuperados antes de priorizar.
            domain_filter: Dominio opcional.
            tipo_doc_filter: Tipo de documento opcional.

        Returns:
            Diccionario de metadatos.
        """
        return {
            "agent_role": agent_role,
            "keywords": keywords,
            "max_tokens": max_tokens,
            "total_chunks_retrieved": len(raw_chunks),
            "domain_filter": domain_filter,
            "tipo_doc_filter": tipo_doc_filter,
            "parallel_execution": True,
        }

    async def assemble_async(
        self, message: str, agent_role: str, max_tokens: int = 2000,
        domain_filter: str | None = None, tipo_doc_filter: str | None = None,
    ) -> ContextAssembly:
        """Version async de assemble() con RAG y tareas en paralelo.

        Args:
            message: Mensaje de entrada del usuario.
            agent_role: Identificador del rol.
            max_tokens: Presupuesto maximo de tokens.
            domain_filter: Dominio opcional.
            tipo_doc_filter: Tipo de documento opcional.

        Returns:
            Una instancia ``ContextAssembly``.
        """
        keywords = self.extract_keywords(message)
        query_vec = self._make_query_vector(message, keywords)
        filters = self._build_filters(domain_filter, tipo_doc_filter)
        raw_chunks, task_context = await self._gather_sources(query_vec, keywords, filters, agent_role)
        ranked_chunks = self.prioritize_chunks(raw_chunks, agent_role, filters=filters)
        instructions = self._build_instructions(agent_role, message)
        metadata = self._build_metadata(
            agent_role, keywords, max_tokens, raw_chunks, domain_filter, tipo_doc_filter,
        )
        assembly = ContextAssembly(
            instructions=instructions, relevant_docs=ranked_chunks,
            task_context=task_context, metadata=metadata,
        )
        return self._apply_token_budget(assembly, int(max_tokens * 0.9))
