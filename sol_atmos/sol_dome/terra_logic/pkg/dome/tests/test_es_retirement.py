"""Regression proofs for the 2026-07 record-store suffix dissolution."""

from pathlib import Path
from types import SimpleNamespace

from dome import Dome
from dome import transitional_j179 as _j179_t   # the owner's lib, through the declared binding
_focus = _j179_t.load_owner_package("cognition").focus
FOCUS_RETIRED_MESSAGE, FocusMixin = _focus.FOCUS_RETIRED_MESSAGE, _focus.FocusMixin
from dome.paths import ws_transport_dir


def test_mediated_accessors_read_and_write_the_file_and_record_nothing(tmp_path, monkeypatch):
    """es_write/es_read do their file job — and no longer write an edge (J179 W3 4.5, T3235).

    They used to record `write`/`read` edges into the fleet ledger. That ledger left the runtime for its owner
    (common/projection) on DEC107's minimum-runtime rule, and the writer went with it — measured, not preferred: the
    ledger held ONE write edge and ONE read edge in its entire history, both from 2026-07-23, and no caller of either
    accessor exists in the custodian's source. This asserts both halves, so the subtraction cannot rot into a
    surprise: the file round-trips, and the ledger directory is never created.
    """
    solar = tmp_path / "solar"
    source_root = solar / "sourcement"
    record = solar / "targetment" / "sol_work" / "sol_notes" / "records" / "N001.md"
    record.parent.mkdir(parents=True)
    ledger = tmp_path / "coupling" / "edges.jsonl"
    source_root.mkdir(parents=True)
    monkeypatch.chdir(source_root)
    monkeypatch.setenv("DOME_COUPLING_LEDGER", str(ledger))

    dome = Dome("source")
    dome.es_write(record, "observed\n")
    assert dome.es_read(record) == "observed\n"
    assert record.read_text(encoding="utf-8") == "observed\n"
    assert not ledger.parent.exists(), "the runtime must not write the edge ledger any more"


def test_retired_focus_mixin_never_resolves_or_creates_a_store(tmp_path, monkeypatch):
    class LegacyFocus(FocusMixin):
        SUBSTRATE_DIR = "retired-focus-store"

    monkeypatch.chdir(tmp_path)
    focus = LegacyFocus()
    focus._focus_init()

    result = focus._focus_handlers.show()
    assert focus._focus_store is None
    assert result == {"success": False, "message": FOCUS_RETIRED_MESSAGE, "data": {}}
    assert not (tmp_path / LegacyFocus.SUBSTRATE_DIR).exists()


def test_record_path_helpers_resolve_current_substrates(tmp_path):
    # J179 W1: the agenda_dir / tasks_dir halves of this proof moved with their subjects to
    # sol_work/sol_tasks/terra_logic/tests/test_vtr_lib.py. What remains here is what the runtime still owns.
    ctx = SimpleNamespace(workspace=tmp_path)   # noqa: F841 - kept: the moved half constructs one too
    messages = tmp_path / "sol_work" / "sol_messages" / "terra_data" / "records"
    messages.mkdir(parents=True)

    # J179 W1: the inbox half moved with its subject to work/messages; what the runtime still owns is the path.
    assert ws_transport_dir(tmp_path) == messages


def test_dead_record_store_names_are_absent_from_runtime_sources():
    package_root = Path(__file__).resolve().parents[1]
    retired_names = (
        "sol_ag" + "_es",
        "sol_tasks" + "_es",
        "sol_messages" + "_es",
        "sol_notes" + "_es",
        "sol_focus" + "_es",
        "sol_methodology" + "_es",
        "sol_test" + "_es",
        "sol_daemon" + "_es",
        "sol_pkg" + "_es",
    )

    hits = []
    for path in package_root.rglob("*.py"):
        if path == Path(__file__).resolve():
            continue
        text = path.read_text(encoding="utf-8")
        hits.extend(f"{path}:{name}" for name in retired_names if name in text)

    assert hits == []
