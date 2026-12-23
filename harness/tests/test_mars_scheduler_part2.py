"""Tests para MARSScheduler — planificador multi-agente con Q-learning.

Cubre:
- Validacion de parametros del constructor
- Registro de agentes con validacion de skills
- Planificacion de tareas (asignacion, encolado, errores)
- Registro de outcomes y aprendizaje Q
- Estadisticas del sistema y la cola
- Habilitar/deshabilitar agentes
- Hilos concurrentes (thread-safety)
"""


from __future__ import annotations

import threading

from harness.orchestrator.mars_scheduler import (
    AgentProfile,
    Assignment,
    MARSScheduler,
    TaskSpec,
)


class TestMARSSchedulerThreadSafety:
    """Verifica que el scheduler es seguro bajo concurrencia."""

    def test_concurrent_register_agents(self):
        """Multiples hilos registrando agentes sin corrupcion."""
        s = MARSScheduler()
        threads = []
        for i in range(10):
            t = threading.Thread(
                target=s.register_agent,
                args=(f"agent_{i}",),
                kwargs={"skills": {"code": 0.5}},
            )
            threads.append(t)
            t.start()
        for t in threads:
            t.join()
        assert len(s._agents) == 10

    def test_concurrent_schedule_tasks(self):
        """Multiples hilos planificando tareas sin race conditions."""
        s = MARSScheduler(exploration_rate=0.0)
        s.register_agent("a", skills={"code": 1.0}, max_load=100)
        s.register_agent("b", skills={"code": 0.9}, max_load=100)

        results = []
        lock = threading.Lock()

        def schedule(i: int):
            task = TaskSpec(
                task_id=f"t{i}", task_type="code",
                value=10, skills_needed={"code": 0.5},
            )
            a = s.schedule_task(task)
            with lock:
                results.append(a)

        threads = [threading.Thread(target=schedule, args=(i,)) for i in range(20)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # Todos los hilos deben haber obtenido un Assignment
        assert len(results) == 20
        assert all(r is not None for r in results)


class TestMARSDataClasses:
    """Tests de dataclasses auxiliares."""

    def test_agent_profile_defaults(self):
        """AgentProfile con defaults razonables."""
        ap = AgentProfile(agent_id="a", skill_vector={"x": 0.5})
        assert ap.enabled is True
        assert ap.current_load == 0
        assert ap.total_tasks == 0
        assert ap.max_load == 3

    def test_task_spec_defaults(self):
        """TaskSpec con defaults razonables."""
        t = TaskSpec(task_id="t", task_type="x", value=10, skills_needed={})
        # Verifica campos reales del dataclass
        assert t.estimated_duration == 60.0
        assert t.max_cost == 1000.0
        assert t.priority == 0
        assert t.context == {}

    def test_assignment_has_timestamp(self):
        """Assignment asigna timestamp al crearse."""
        a = Assignment(
            task_id="t", agent_id="a",
            match_score=0.5, expected_success=0.8,
            expected_cost=10, expected_latency=1.0,
        )
        assert a.assigned_at > 0
