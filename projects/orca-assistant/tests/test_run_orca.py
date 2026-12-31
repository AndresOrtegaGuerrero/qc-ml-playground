from pathlib import Path
import pytest
from agent import tools
from agent.results import ToolRetry

FAILURES = Path(__file__).parent / "failures"


@pytest.fixture
def replay(monkeypatch, tmp_path):
    """Run the job "job" with a script in place of ORCA."""
    monkeypatch.setattr(tools, "RUNS", tmp_path)
    (tmp_path / "job").mkdir()
    (tmp_path / "job" / "job.inp").write_text("")
    def run(script):
        monkeypatch.setattr(tools, "ORCA", str(script))
        return tools.run_orca("job")
    return run


@pytest.mark.parametrize("failure, cause", [
    ("scf_not_converged", "SCF did not converge"),
    ("opt_not_converged", "Geometry optimization did not converge"),
])
def test_failure_names_the_cause(replay, tmp_path, failure, cause):
    out = replay(FAILURES / f"{failure}.sh")
    assert out.status == "failed"
    assert cause in out.summary
    assert out.paths == [str(tmp_path / "job" / "job.out")]


def test_converged_run_is_ok(replay, tmp_path):
    script = tmp_path / "good.sh"
    script.write_text("#!/bin/sh\necho 'FINAL SINGLE POINT ENERGY   -1.5'\necho '****ORCA TERMINATED NORMALLY****'\n")
    script.chmod(0o755)
    out = replay(script)
    assert out.status == "ok"
    assert "-1.5" in out.summary


def test_missing_input_can_be_fixed(replay):
    with pytest.raises(ToolRetry, match="prepare_job"):
        tools.run_orca("other")


def test_broken_bytes_do_not_crash(replay, tmp_path):
    (tmp_path / "raw").write_bytes(b"CANNOT OPEN FILE" + b"\xff" * 600)
    script = tmp_path / "bad.sh"
    script.write_text(f"#!/bin/sh\ncat '{tmp_path}/raw'\n")
    script.chmod(0o755)
    out = replay(script)
    assert out.status == "failed"
    assert len(out.summary) < 500