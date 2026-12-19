"""T10427 (channent c6fd): dome.call('ledger.record', yapply=False, inprocess=True) wrote a false row to her publish ledger. The
consent gate is in the CLI path; _call_inprocess calls the handler directly, so yapply=False was only a kwarg (POL041, T5625)."""
import sys
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parents[1] / "pkg"
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))
from dome import resolve  # noqa: E402

DOME = '''
from pathlib import Path
from dome import Dome, Results
class Sample(Dome):
    def __init__(self, logger=None):
        super().__init__("sample", logger=logger)
    def register_scenarios(self, argx):
        self.add_scenario("sample.write", self.write, "writes", mutating=True)
        self.add_scenario("sample.preview", self.preview, "previews itself", mutating=True, preview=True)
        self.add_scenario("sample.read", self.read, "reads", read_only=True)
    def register_args(self, argx):
        pass
    def write(self, app=None):
        Path(app.config.target).write_text("written")
        return Results.ok("wrote", {"applied": True})
    def preview(self, app=None):
        return Results.ok("preview", {"applied": bool(getattr(app.config, "yapply", False))})
    def read(self, app=None):
        return Results.ok("read", {"value": 1})
'''


@pytest.fixture
def script(tmp_path):
    path = tmp_path / "sample_do.py"
    path.write_text(DOME, encoding="utf-8")
    return path


def test_a_mutating_verb_called_in_process_without_consent_writes_nothing(script, tmp_path):
    target = tmp_path / "row"
    with pytest.raises(resolve.DomeCallError) as refused:
        resolve._call_inprocess("sample.write", script, yapply=False, target=str(target))
    assert not target.exists(), "the verb wrote with yapply=False"
    assert "yapply" in str(refused.value)


def test_no_consent_word_at_all_is_no_consent(script, tmp_path):
    target = tmp_path / "row"
    with pytest.raises(resolve.DomeCallError):
        resolve._call_inprocess("sample.write", script, target=str(target))
    assert not target.exists()


def test_consent_still_writes(script, tmp_path):
    target = tmp_path / "row"
    out = resolve._call_inprocess("sample.write", script, yapply=True, target=str(target))
    assert target.read_text() == "written" and out["success"] is True


def test_a_verb_that_previews_itself_still_answers_and_a_read_still_reads(script):
    assert resolve._call_inprocess("sample.preview", script, yapply=False)["data"]["applied"] is False
    assert resolve._call_inprocess("sample.read", script)["data"]["value"] == 1
