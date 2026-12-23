"""
Tests para harness/scheduler.py — sistema de schedulers (SimpleScheduler, LanceScheduler).

Cubre: ScheduledJob dataclass, JobStore mixin, SimpleScheduler (add/remove/list/get/
stop/run_due/run_loop/_compute_next_run), LanceScheduler (add/remove/list/get/
stop/run_scheduler/_scheduler_loop/_register_with_schedule/_register_cron/
_execute_job/_execute_job_once/_log_execution), backward-compat aliases.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture
def mock_logger():
    """Parchea el logger del modulo scheduler."""
    with patch("harness.scheduler.logger") as m:
        yield m

class TestScheduledJob:
    """Tests para ScheduledJob dataclass."""

    def test_default_created_at(self):
        """Si created_at no se provee, debe auto-generarse."""
        from harness.scheduler import ScheduledJob
        job = ScheduledJob(name="test_job")
        assert job.created_at != ""
        datetime.fromisoformat(job.created_at)

    def test_to_dict_omits_empty(self):
        """to_dict debe omitir campos vacios excepto name y enabled."""
        from harness.scheduler import ScheduledJob
        job = ScheduledJob(name="test")
        d = job.to_dict()
        assert "name" in d
        assert "enabled" in d
        assert "cron_expr" not in d
        assert "run_count" not in d
        assert "trigger" not in d

    def test_to_dict_includes_non_empty(self):
        """to_dict debe incluir campos con valores no-vacios."""
        from harness.scheduler import ScheduledJob
        job = ScheduledJob(name="test", command="echo hi", trigger="cron",
                           trigger_value="0 * * * *", max_retries=3, run_count=5)
        d = job.to_dict()
        assert d["command"] == "echo hi"
        assert d["trigger"] == "cron"
        assert d["trigger_value"] == "0 * * * *"
        assert d["max_retries"] == 3
        assert d["run_count"] == 5

    def test_from_dict_full(self):
        """from_dict debe reconstruir un job completo."""
        from harness.scheduler import ScheduledJob
        data = {
            "name": "full_job", "cron_expr": "0 */2 * * *",
            "task_description": "run backup", "run_count": 10,
            "created_at": "2026-01-01T00:00:00+00:00",
            "trigger": "cron", "trigger_value": "0 */2 * * *",
            "command": "backup.sh", "max_retries": 3,
            "enabled": False, "last_run": "2026-01-02", "next_run": "2026-01-03",
        }
        job = ScheduledJob.from_dict(data)
        assert job.name == "full_job"
        assert job.cron_expr == "0 */2 * * *"
        assert job.task_description == "run backup"
        assert job.run_count == 10
        assert job.trigger == "cron"
        assert job.enabled is False
        assert job.last_run == "2026-01-02"

    def test_from_dict_minimal(self):
        """from_dict con datos minimos debe usar defaults."""
        from harness.scheduler import ScheduledJob
        job = ScheduledJob.from_dict({"name": "minimal"})
        assert job.name == "minimal"
        assert job.cron_expr == ""
        assert job.run_count == 0
        assert job.enabled is True
        assert job.max_retries == 5

class TestJobStore:
    """Tests para JobStore mixin — persistencia de jobs."""

    @pytest.fixture
    def store_class(self):
        """Crea una clase concreta que hereda de JobStore."""
        from harness.scheduler import JobStore

        class ConcreteStore(JobStore):
            def __init__(self, path):
                self._jobs_path = str(path)
                self._jobs: dict[str, Any] = {}
                self._load_jobs()

        return ConcreteStore

    def test_load_empty_file(self, tmp_path, store_class):
        """_load_jobs con archivo nuevo debe crear estructura vacia."""
        p = tmp_path / "empty.json"
        s = store_class(p)
        assert p.is_file()
        assert s._jobs == {}

    def test_save_and_load_json(self, tmp_path, store_class):
        """Guardar y recargar jobs debe preservar datos (JSON)."""
        from harness.scheduler import ScheduledJob
        p = tmp_path / "test_jobs.json"
        s1 = store_class(p)
        job = ScheduledJob(name="persist_test", command="echo ok",
                           trigger="interval", trigger_value="30m")
        s1._jobs["persist_test"] = job
        s1._save_jobs()

        s2 = store_class(p)
        assert "persist_test" in s2._jobs
        assert s2._jobs["persist_test"].command == "echo ok"

    def test_detect_format_json(self, tmp_path):
        """_detect_format debe retornar 'json' para .json."""
        from harness.scheduler import JobStore

        class S(JobStore):
            pass

        s = S()
        s._jobs_path = str(tmp_path / "jobs.json")
        assert s._detect_format() == "json"

    def test_detect_format_yaml(self, tmp_path):
        """_detect_format debe retornar 'yaml' para .yaml/.yml."""
        from harness.scheduler import JobStore

        class S(JobStore):
            pass

        s = S()
        s._jobs_path = str(tmp_path / "jobs.yaml")
        assert s._detect_format() == "yaml"
        s._jobs_path = str(tmp_path / "jobs.yml")
        assert s._detect_format() == "yaml"

    def test_serialize_deserialize_list(self, tmp_path):
        """_serialize_jobs / _deserialize_jobs con formato lista."""
        from harness.scheduler import JobStore, ScheduledJob

        class S(JobStore):
            pass

        s = S()
        s._jobs_path = str(tmp_path / "j.json")
        s._jobs = {
            "a": ScheduledJob(name="a", command="cmd1"),
            "b": ScheduledJob(name="b", command="cmd2"),
        }
        data = s._serialize_jobs()
        assert isinstance(data, list)
        assert len(data) == 2

        s2 = S()
        s2._jobs_path = str(tmp_path / "j.json")
        s2._jobs = {}
        s2._deserialize_jobs(data)
        assert "a" in s2._jobs
        assert s2._jobs["b"].command == "cmd2"

    def test_serialize_deserialize_dict(self, tmp_path):
        """_deserialize_jobs con formato dict[name, dict]."""
        from harness.scheduler import JobStore

        class S(JobStore):
            pass

        s = S()
        s._jobs_path = str(tmp_path / "j.json")
        s._jobs = {}
        s._deserialize_jobs({
            "x": {"command": "echo x", "trigger": "cron"},
            "y": {"command": "echo y", "trigger": "interval", "trigger_value": "1h"},
        })
        assert "x" in s._jobs
        assert s._jobs["y"].trigger_value == "1h"

    def test_load_failure_logs_warning(self, tmp_path, mock_logger):
        """Si _load_jobs falla, debe loggear warning."""
        from harness.scheduler import JobStore

        class S(JobStore):
            def __init__(self, path):
                self._jobs_path = str(path)
                self._jobs = {}
                self._load_jobs()

        # Crear archivo primero para que _load_jobs llame a _read_file
        p = tmp_path / "bad.json"
        p.write_text("[]", encoding="utf-8")

        original = JobStore._read_file
        JobStore._read_file = MagicMock(side_effect=Exception("IO error"))
        try:
            S(p)
        finally:
            JobStore._read_file = original
        mock_logger.warning.assert_called()

    def test_save_failure_logs_warning(self, tmp_path, mock_logger):
        """Si _save_jobs falla, debe loggear warning."""
        from harness.scheduler import JobStore, ScheduledJob

        class S(JobStore):
            pass

        s = S()
        s._jobs_path = str(tmp_path / "no_perms.json")
        s._jobs = {"test": ScheduledJob(name="test")}
        with patch.object(s, '_write_file', side_effect=Exception("Write error")):
            s._save_jobs()
        mock_logger.warning.assert_called()

    def test_default_empty_data(self, tmp_path):
        """_default_empty_data debe retornar lista vacia."""
        from harness.scheduler import JobStore

        class S(JobStore):
            pass

        s = S()
        assert s._default_empty_data() == []

class TestSimpleScheduler:
    """Tests para SimpleScheduler — scheduler basado en cron con JSON persistence."""

    @pytest.fixture
    def scheduler(self, tmp_path):
        """SimpleScheduler con path temporal."""
        from harness.scheduler import SimpleScheduler
        p = tmp_path / "simple_jobs.json"
        s = SimpleScheduler(jobs_path=str(p))
        return s

    def test_init_creates_jobs_file(self, tmp_path):
        """__init__ debe crear el archivo de jobs si no existe."""
        from harness.scheduler import SimpleScheduler
        p = tmp_path / "new_jobs.json"
        assert not p.is_file()
        SimpleScheduler(jobs_path=str(p))
        assert p.is_file()

    def test_add_job(self, scheduler):
        """add_job debe agregar un job y retornarlo."""
        job = scheduler.add_job("test_job", "0 */2 * * *", "Run backup")
        assert job.name == "test_job"
        assert job.cron_expr == "0 */2 * * *"
        assert job.task_description == "Run backup"
        assert job.name in scheduler._jobs

    def test_add_duplicate_job_raises(self, scheduler):
        """add_job con nombre duplicado debe lanzar ValueError."""
        scheduler.add_job("dup", "0 * * * *", "task1")
        with pytest.raises(ValueError, match="already exists"):
            scheduler.add_job("dup", "*/5 * * * *", "task2")

    def test_remove_job_exists(self, scheduler):
        """remove_job debe eliminar job existente y retornar True."""
        scheduler.add_job("to_remove", "0 * * * *", "desc")
        result = scheduler.remove_job("to_remove")
        assert result is True
        assert "to_remove" not in scheduler._jobs

    def test_remove_job_not_found(self, scheduler):
        """remove_job con nombre inexistente debe retornar False."""
        result = scheduler.remove_job("no_existe")
        assert result is False

    def test_list_jobs(self, scheduler):
        """list_jobs debe retornar todos los jobs."""
        scheduler.add_job("a", "0 * * * *", "A")
        scheduler.add_job("b", "*/5 * * * *", "B")
        jobs = scheduler.list_jobs()
        assert len(jobs) == 2
        names = {j.name for j in jobs}
        assert names == {"a", "b"}

    def test_get_job_found(self, scheduler):
        """get_job debe retornar el job si existe."""
        scheduler.add_job("target", "0 9 * * 1-5", "weekday task")
        job = scheduler.get_job("target")
        assert job is not None
        assert job.name == "target"

    def test_get_job_not_found(self, scheduler):
        """get_job debe retornar None si no existe."""
        assert scheduler.get_job("ghost") is None

    def test_stop(self, scheduler):
        """stop debe poner _running en False."""
        scheduler._running = True
        scheduler.stop()
        assert scheduler._running is False

    def test_compute_next_run_with_croniter(self, scheduler):
        """_compute_next_run con croniter disponible debe retornar ISO datetime."""
        mock_cron = MagicMock()
        mock_cron.get_next.return_value = datetime(2026, 7, 20, 10, 0, 0,
                                                    tzinfo=UTC)
        with patch("harness.scheduler.croniter", return_value=mock_cron,
                   create=True), \
             patch("harness.scheduler.HAS_CRONITER", True):
            result = scheduler._compute_next_run("0 * * * *")
        assert "2026" in result

    def test_compute_next_run_invalid_cron(self, scheduler):
        """_compute_next_run con cron invalido debe retornar ''."""
        mock_cron = MagicMock()
        mock_cron.get_next.side_effect = ValueError("bad cron")
        with patch("harness.scheduler.croniter", return_value=mock_cron,
                   create=True), \
             patch("harness.scheduler.HAS_CRONITER", True):
            result = scheduler._compute_next_run("invalid-cron")
        assert result == ""

    def test_compute_next_run_no_croniter(self, scheduler):
        """_compute_next_run sin croniter debe retornar ''."""
        with patch("harness.scheduler.HAS_CRONITER", False):
            result = scheduler._compute_next_run("0 * * * *")
        assert result == ""

    def test_run_due_no_jobs(self, scheduler):
        """run_due sin jobs debe retornar lista vacia."""
        executed = scheduler.run_due()
        assert executed == []

    def test_run_due_disabled_job(self, scheduler):
        """run_due debe saltar jobs deshabilitados."""
        scheduler.add_job("disabled_job", "* * * * *", "task")
        scheduler._jobs["disabled_job"].enabled = False
        scheduler._jobs["disabled_job"].next_run = "2020-01-01T00:00:00+00:00"
        executed = scheduler.run_due()
        assert executed == []

    def test_run_due_no_next_run(self, scheduler):
        """run_due debe saltar jobs sin next_run."""
        scheduler.add_job("no_next", "* * * * *", "task")
        scheduler._jobs["no_next"].next_run = ""
        executed = scheduler.run_due()
        assert executed == []

    def test_run_due_execute(self, scheduler):
        """run_due debe ejecutar jobs cuya hora haya pasado."""
        scheduler.add_job("due_job", "0 * * * *", "task")
        past = datetime(2020, 1, 1, tzinfo=UTC).isoformat()
        scheduler._jobs["due_job"].next_run = past

        with patch.object(scheduler, '_execute_job') as mock_exec:
            executed = scheduler.run_due()

        assert "due_job" in executed
        mock_exec.assert_called_once()

    def test_run_due_invalid_next_run(self, scheduler):
        """run_due con next_run invalido debe saltar el job."""
        scheduler.add_job("bad_date", "0 * * * *", "task")
        scheduler._jobs["bad_date"].next_run = "not-a-date"
        executed = scheduler.run_due()
        assert executed == []

    def test_run_loop_blocking(self, scheduler):
        """run_loop debe iterar hasta stop."""
        scheduler._running = True

        def stop_after_one(*args):
            scheduler.stop()

        with patch.object(scheduler, 'run_due', return_value=[], side_effect=stop_after_one), \
             patch("harness.scheduler.time.sleep"):
            scheduler.run_loop(poll_interval=1)
        assert scheduler._running is False

    def test_run_loop_error_graceful(self, scheduler, mock_logger):
        """run_loop debe capturar excepciones y detenerse."""
        scheduler._running = True

        def stop_after(*args):
            scheduler.stop()

        # run_due lanza excepcion, sleep se llama en except -> stop
        with patch.object(scheduler, 'run_due',
                          side_effect=[Exception("Unexpected")]), \
             patch("harness.scheduler.time.sleep", side_effect=stop_after):
            scheduler.run_loop(poll_interval=1)
        assert scheduler._running is False

    def test_run_loop_custom_poll(self, scheduler):
        """run_loop debe usar poll_interval personalizado."""
        scheduler._running = True
        with patch.object(scheduler, 'run_due', return_value=[]), \
             patch("harness.scheduler.time.sleep",
                   side_effect=lambda *a: scheduler.stop()):
            scheduler.run_loop(poll_interval=30)
        assert scheduler._poll_interval == 30

    def test_execute_job_logs(self, scheduler, mock_logger):
        """_execute_job debe loggear la ejecucion."""
        from harness.scheduler import ScheduledJob
        job = ScheduledJob(name="log_test", task_description="test task",
                           cron_expr="0 * * * *")
        scheduler._execute_job(job)
        mock_logger.info.assert_called_with(
            "Executing scheduled job '%s': %s", "log_test", "test task",
        )

    def test_persistence_across_instances(self, tmp_path):
        """Jobs deben persistir entre instancias de SimpleScheduler."""
        from harness.scheduler import SimpleScheduler
        p = tmp_path / "persist.json"
        s1 = SimpleScheduler(jobs_path=str(p))
        s1.add_job("persistent_job", "0 */6 * * *", "Run every 6h")

        s2 = SimpleScheduler(jobs_path=str(p))
        job = s2.get_job("persistent_job")
        assert job is not None
        assert job.cron_expr == "0 */6 * * *"
