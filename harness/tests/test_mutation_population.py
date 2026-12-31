"""Tests de la poblacion long-standing de mutantes y runner sin fork (SP-17)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from harness.quality import mutation_campaign as campaign
from harness.quality import mutation_generator as generator
from harness.quality import mutation_population as population
from harness.quality import mutation_runner as runner
from scripts import mutation_population as cli

_SOURCE = """\
def classify(value: int) -> str:
    if value > 10:
        return "big"
    return "small"
"""


def _mutants(source: str = _SOURCE, rel: str = "harness/demo/mod.py"):
    """Genera mutantes del fragmento de demostracion."""
    return generator.generate_mutants(source, rel, "harness/demo")


class TestGenerator:
    """Generacion AST determinista."""

    def test_determinista_mismo_orden_e_ids(self):
        """Dos generaciones producen exactamente los mismos ids y orden."""
        first = [item.metadata() for item in _mutants()]
        second = [item.metadata() for item in _mutants()]
        assert first == second
        assert first

    def test_sintaxis_invalida_devuelve_vacio(self):
        """Codigo que no parsea no lanza: lista vacia."""
        assert generator.generate_mutants("def broken(:", "x.py", "harness") == []

    def test_sin_nodos_mutables_devuelve_vacio(self):
        """Un modulo sin expresiones mutables no genera mutantes."""
        assert generator.generate_mutants('"""solo doc."""\n', "x.py", "harness") == []

    def test_metadatos_tienen_hash_y_posicion(self):
        """Cada mutante expone archivo, linea, operador y hash del fragmento."""
        mutant = _mutants()[0]
        meta = mutant.metadata()
        assert meta["file"] == "harness/demo/mod.py"
        assert meta["package"] == "harness/demo"
        assert meta["line"] >= 1
        assert isinstance(meta["operator"], str) and meta["operator"]
        assert len(str(meta["snippet_hash"])) == 12
        assert "source" not in meta

    def test_fuente_mutada_es_valida(self):
        """La fuente mutada compila y difiere de la original."""
        for mutant in _mutants():
            assert mutant.source != _SOURCE
            compile(mutant.source, mutant.file, "exec")

    def test_ids_unicos(self):
        """No hay ids duplicados dentro de un mismo archivo."""
        ids = [item.id for item in _mutants()]
        assert len(ids) == len(set(ids))


class TestPopulationIO:
    """Persistencia y validacion del JSON de poblacion."""

    def test_roundtrip_ordenado(self, tmp_path: Path):
        """write/load preserva registros ordenados y version."""
        path = tmp_path / "population.json"
        records = [
            {"id": "b", "file": "harness/z.py", "package": "harness", "line": 2,
             "operator": "op", "status": "killed"},
            {"id": "a", "file": "harness/a.py", "package": "harness", "line": 1,
             "operator": "op", "status": "survived"},
        ]
        population.write_population(path, records)
        loaded = population.load_population(path)
        assert [item["id"] for item in loaded] == ["a", "b"]
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert payload["schema_version"] == population.POPULATION_SCHEMA_VERSION

    def test_archivo_ausente_devuelve_vacio(self, tmp_path: Path):
        """Sin archivo previo la poblacion arranca vacia."""
        assert population.load_population(tmp_path / "no.json") == []

    def test_version_invalida_lanza(self, tmp_path: Path):
        """Una version desconocida se rechaza con ValueError."""
        path = tmp_path / "population.json"
        path.write_text('{"schema_version": 99, "mutants": []}', encoding="utf-8")
        with pytest.raises(ValueError, match="version_invalida"):
            population.load_population(path)

    def test_estado_invalido_lanza(self, tmp_path: Path):
        """Un estado fuera de killed/survived/stale se rechaza."""
        path = tmp_path / "population.json"
        payload = {
            "schema_version": population.POPULATION_SCHEMA_VERSION,
            "mutants": [
                {"id": "x", "file": "f.py", "package": "p", "line": 1,
                 "operator": "op", "status": "maybe"}
            ],
        }
        path.write_text(json.dumps(payload), encoding="utf-8")
        with pytest.raises(ValueError, match="estado_invalido"):
            population.load_population(path)


def _record(mutant_id: str, status: str, tests_hash: str = "h1") -> dict[str, object]:
    """Construye un registro cacheado minimo para los tests."""
    return {
        "id": mutant_id,
        "file": "harness/demo/mod.py",
        "package": "harness/demo",
        "line": 1,
        "col": 0,
        "operator": "op",
        "snippet_hash": "abc",
        "status": status,
        "tests_hash": tests_hash,
    }


class TestRefreshPlan:
    """Reutilizacion, nuevos y stale."""

    def test_reutiliza_si_id_y_hash_coinciden(self):
        """Un mutante vigente con mismos tests se reutiliza."""
        generated = _mutants()
        cached = [_record(generated[0].id, "killed")]
        plan = population.plan_refresh(
            cached,
            generated,
            selected_files={"harness/demo/mod.py"},
            tests_hash_by_file={"harness/demo/mod.py": "h1"},
        )
        assert len(plan.reused) == 1
        assert len(plan.pending) == len(generated) - 1
        assert plan.stale == ()

    def test_hash_de_tests_cambiado_reejecuta(self):
        """Si cambian los tests, el mutante vuelve a pendiente."""
        generated = _mutants()
        cached = [_record(generated[0].id, "killed", tests_hash="viejo")]
        plan = population.plan_refresh(
            cached,
            generated,
            selected_files={"harness/demo/mod.py"},
            tests_hash_by_file={"harness/demo/mod.py": "nuevo"},
        )
        assert plan.reused == ()
        assert len(plan.pending) == len(generated)

    def test_mutante_eliminado_queda_stale(self):
        """Un id que ya no se genera pasa a stale."""
        generated = _mutants()
        cached = [_record("harness/demo/mod.py:1:0:gone:00000000", "killed")]
        plan = population.plan_refresh(
            cached,
            generated,
            selected_files={"harness/demo/mod.py"},
            tests_hash_by_file={"harness/demo/mod.py": "h1"},
        )
        assert len(plan.stale) == 1
        assert plan.stale[0]["status"] == population.STALE_STATUS
        assert plan.stale[0]["reason"] == "source_changed"

    def test_archivo_no_seleccionado_se_preserva(self):
        """Archivos fuera de la seleccion no cambian."""
        other = {
            "id": "otro",
            "file": "harness/otro/mod.py",
            "package": "harness/otro",
            "line": 1,
            "operator": "op",
            "status": "killed",
        }
        generated = _mutants()
        plan = population.plan_refresh(
            [other],
            generated,
            selected_files={"harness/demo/mod.py"},
            tests_hash_by_file={"harness/demo/mod.py": "h1"},
        )
        assert plan.preserved == (other,)
        assert len(plan.pending) == len(generated)

    def test_resultado_invalido_en_finalize_lanza(self):
        """Un pendiente sin resultado valido no se persiste."""
        generated = _mutants()
        plan = population.plan_refresh(
            [],
            generated,
            selected_files={"harness/demo/mod.py"},
            tests_hash_by_file={"harness/demo/mod.py": "h1"},
        )
        with pytest.raises(ValueError, match="resultado_invalido"):
            population.finalize_records(plan, {}, {"harness/demo/mod.py": "h1"})


class TestReport:
    """Score por paquete y exclusion de stale."""

    def test_stale_fuera_del_score(self):
        """Stale no cuenta en numerador ni denominador."""
        records = [
            _record("a", "killed"),
            _record("b", "survived"),
            _record("c", "stale"),
        ]
        report = population.build_report(
            records, ["harness/demo"], lambda _pkg: 0.5
        )
        pkg = report["packages"]["harness/demo"]
        assert pkg["killed"] == 1
        assert pkg["survived"] == 1
        assert pkg["stale"] == 1
        assert pkg["score"] == pytest.approx(0.5)
        assert report["stale"] == 1
        assert report["failures"] == []

    def test_umbral_incumplido_genera_fallo(self):
        """Score menor que el umbral produce fallo legible."""
        records = [_record("a", "killed"), _record("b", "survived")]
        report = population.build_report(
            records, ["harness/demo"], lambda _pkg: 0.9
        )
        assert report["packages"]["harness/demo"]["passed"] is False
        assert len(report["failures"]) == 1

    def test_sin_mutantes_activos_passed_true(self):
        """Solo stale: no hay score ni fallo de umbral."""
        report = population.build_report(
            [_record("a", "stale")], ["harness/demo"], lambda _pkg: 0.9
        )
        assert report["packages"]["harness/demo"]["score"] is None
        assert report["failures"] == []


class TestCampaign:
    """Campaña con ejecutor inyectado: determinismo y cache."""

    def _run(self, tmp_path: Path, cached, executor):
        """Ejecuta una campana sobre un modulo temporal."""
        source = tmp_path / "harness" / "demo" / "mod.py"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text(_SOURCE, encoding="utf-8")
        test_file = tmp_path / "harness" / "tests" / "test_demo.py"
        test_file.parent.mkdir(parents=True, exist_ok=True)
        test_file.write_text("def test_x():\n    assert True\n", encoding="utf-8")
        return campaign.run_campaign(
            root=tmp_path,
            files=["harness/demo/mod.py"],
            packages=["harness/demo"],
            cached_records=cached,
            package_for=lambda _f: "harness/demo",
            tests_for=lambda _f: ("harness/tests/test_demo.py",),
            run_one=executor,
            threshold_for=lambda _pkg: 0.5,
            baseline_check=lambda _tests: None,
            workers=1,
        )

    def test_determinismo_dos_corridas(self, tmp_path: Path):
        """(AC-MUT1) dos corridas sin cache dan mismo score y set."""
        seen: list[str] = []

        def executor(mutant, _tests):
            """Mata la mitad segun el id para resultado estable."""
            seen.append(mutant.id)
            return "killed" if mutant.line % 2 == 0 else "survived"

        first = self._run(tmp_path, [], executor)
        second = self._run(tmp_path, [], executor)
        assert first.report["score"] == pytest.approx(second.report["score"])
        assert [r["id"] for r in first.records] == [r["id"] for r in second.records]
        assert first.report["new"] == len(first.records)

    def test_segunda_corrida_reutiliza_cache(self, tmp_path: Path):
        """(AC-MUT2) con cache vigente no se ejecuta ningun mutante nuevo."""
        calls = 0

        def executor(_mutant, _tests):
            """Cuenta ejecuciones y devuelve killed."""
            nonlocal calls
            calls += 1
            return "killed"

        first = self._run(tmp_path, [], executor)
        calls_after_first = calls
        second = self._run(tmp_path, list(first.records), executor)
        assert calls == calls_after_first
        assert second.report["new"] == 0
        assert second.report["reused"] == len(first.records)
        assert second.report["score"] == pytest.approx(first.report["score"])

    def test_baseline_rojo_propaga(self, tmp_path: Path):
        """Un baseline fallido aborta antes de ejecutar mutantes."""
        source = tmp_path / "harness" / "demo" / "mod.py"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text(_SOURCE, encoding="utf-8")

        def failing(_tests):
            """Simula baseline rojo."""
            raise RuntimeError("baseline_rojo")

        with pytest.raises(RuntimeError, match="baseline_rojo"):
            campaign.run_campaign(
                root=tmp_path,
                files=["harness/demo/mod.py"],
                packages=["harness/demo"],
                cached_records=[],
                package_for=lambda _f: "harness/demo",
                tests_for=lambda _f: ("harness/tests/test_demo.py",),
                run_one=lambda _m, _t: "killed",
                threshold_for=lambda _pkg: 0.5,
                baseline_check=failing,
            )


class TestRunner:
    """Runner sin fork: comando, entorno y resultado."""

    def test_module_name_for(self):
        """Ruta POSIX .py se convierte en nombre dotted."""
        assert runner.module_name_for("harness/kernel/mailbox.py") == "harness.kernel.mailbox"
        assert runner.module_name_for("harness\\kernel\\mailbox.py") == "harness.kernel.mailbox"
        assert runner.module_name_for("harness/kernel/__init__.py") == "harness.kernel"

    def test_run_mutant_survived_si_tests_pasan(self, tmp_path: Path, monkeypatch):
        """Exit 0 de pytest => survived; el entorno inyecta el mutante."""
        captured: dict[str, object] = {}

        def fake_run(command, **kwargs):
            """Captura entorno y devuelve exit 0."""
            captured["env"] = kwargs["env"]
            captured["command"] = command
            return subprocess.CompletedProcess(command, 0, "", "")

        monkeypatch.setattr(subprocess, "run", fake_run)
        mutant = _mutants()[0]
        status = runner.run_mutant(mutant, ("tests/test_demo.py",), root=tmp_path)
        assert status == "survived"
        env = captured["env"]
        assert env["SWARMIND_MUTANT_MODULE"] == "harness.demo.mod"
        assert "sitecustomize.py" not in env["SWARMIND_MUTANT_FILE"]
        assert "pytest" in captured["command"]
        assert "-x" in captured["command"]

    def test_run_mutant_killed_si_tests_fallan(self, tmp_path: Path, monkeypatch):
        """Exit distinto de 0 => killed."""
        def fake_run(command, **_kwargs):
            """Simula pytest rojo."""
            return subprocess.CompletedProcess(command, 1, "", "")

        monkeypatch.setattr(subprocess, "run", fake_run)
        mutant = _mutants()[0]
        assert runner.run_mutant(mutant, ("tests/test_demo.py",), root=tmp_path) == "killed"

    def test_run_mutant_timeout_es_killed(self, tmp_path: Path, monkeypatch):
        """Un timeout cuenta como mutante muerto."""
        def fake_run(command, **_kwargs):
            """Simula timeout del subproceso."""
            raise subprocess.TimeoutExpired(command, 1)

        monkeypatch.setattr(subprocess, "run", fake_run)
        mutant = _mutants()[0]
        assert runner.run_mutant(mutant, ("tests/test_demo.py",), root=tmp_path) == "killed"

    def test_run_baseline_rojo_lanza(self, tmp_path: Path, monkeypatch):
        """Baseline con exit != 0 lanza RuntimeError accionable."""
        def fake_run(command, **_kwargs):
            """Simula baseline rojo."""
            return subprocess.CompletedProcess(command, 2, "boom", "err")

        monkeypatch.setattr(subprocess, "run", fake_run)
        with pytest.raises(RuntimeError, match="baseline_rojo"):
            runner.run_baseline(("tests/test_demo.py",), root=tmp_path)

    def test_run_baseline_ok_no_lanza(self, tmp_path: Path, monkeypatch):
        """Baseline verde no lanza."""
        def fake_run(command, **_kwargs):
            """Simula baseline verde."""
            return subprocess.CompletedProcess(command, 0, "1 passed", "")

        monkeypatch.setattr(subprocess, "run", fake_run)
        runner.run_baseline(("tests/test_demo.py",), root=tmp_path)


class TestCli:
    """CLI de poblacion de mutantes."""

    def test_workers_invalido_exit_2(self, capsys):
        """--max-workers 0 devuelve error de argumentos (exit 2)."""
        code = cli.main(["--packages", "harness/kernel", "--max-workers", "0"])
        assert code == 2
        assert "max-workers" in capsys.readouterr().err

    def test_poblacion_corrupta_exit_2(self, tmp_path: Path, capsys):
        """Poblacion ilegible => exit 2 con mensaje."""
        path = tmp_path / "bad.json"
        path.write_text("no-json", encoding="utf-8")
        code = cli.main(["--population", str(path), "--packages", "harness/kernel"])
        assert code == 2
        assert "load_population" in capsys.readouterr().err

    def test_gate_incumplido_exit_1(self, tmp_path: Path, monkeypatch, capsys):
        """Con --gate y fallos de umbral => exit 1."""
        outcome = campaign.CampaignOutcome(
            records=(),
            report={
                "packages": {"harness/kernel": {"score": 0.5, "threshold": 0.9}},
                "reused": 0,
                "new": 0,
                "stale": 0,
                "score": 0.5,
                "failures": ["harness/kernel: mutation score 50.0% < 90%"],
            },
        )
        monkeypatch.setattr(cli, "run_campaign", lambda **_kwargs: outcome)
        monkeypatch.setattr(cli, "_mutable_files", lambda _packages: [])
        code = cli.main(
            [
                "--packages", "harness/kernel",
                "--population", str(tmp_path / "p.json"),
                "--gate",
                "--json",
            ]
        )
        assert code == 1
        assert "GATE MUTATION: FAIL" in capsys.readouterr().err

    def test_sin_gate_fallos_exit_0(self, tmp_path: Path, monkeypatch, capsys):
        """Sin --gate los fallos de umbral no bloquean (exit 0)."""
        outcome = campaign.CampaignOutcome(
            records=(),
            report={
                "packages": {"harness/kernel": {"score": 0.5, "threshold": 0.9,
                                                 "killed": 1, "survived": 1,
                                                 "stale": 0, "passed": False}},
                "reused": 0,
                "new": 2,
                "stale": 0,
                "score": 0.5,
                "failures": ["x"],
            },
        )
        monkeypatch.setattr(cli, "run_campaign", lambda **_kwargs: outcome)
        monkeypatch.setattr(cli, "_mutable_files", lambda _packages: [])
        code = cli.main(
            [
                "--packages", "harness/kernel",
                "--population", str(tmp_path / "p.json"),
            ]
        )
        assert code == 0
        assert "mutacion long-standing" in capsys.readouterr().out
