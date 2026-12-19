"""T4721 (animent, msg-20260914-213234-animent-7d89): a handler that RAISES must still
answer on stdout under --format=json.

THE DEFECT, in her words and confirmed in this package. `Dome.create_and_run`'s last
arm is:

    except Exception as exc:
        self.logger.error(f"Dome error: {exc}")
        self.logger.debug(traceback.format_exc())
        return 1

It logs to stderr and returns 1, printing NOTHING. The success path a few lines above
does the opposite:

    output_fmt = _normalize_output_format(getattr(config, "format", "json"))
    if output_fmt != "text":
        print(_render_result_payload(_result_payload(result), output_fmt))

So the envelope contract holds for every RETURN and breaks for every RAISE. A JSON
consumer gets rc 1 and zero bytes, which is indistinguishable from a transport failure.

MEASURED BY ANIMENT, 2026-09-14 21:36Z, through the launcher:
    sol animent/domain/wav2lip/lipsync --video=<mp4> --audio=<wav> \
        --output_path=<dir under a regular file>/out.mp4 --format=json
    rc=1  stdout=0 bytes  stderr: "Dome error: [Errno 20] Not a directory: ..."
Her J070 review carries six findings of this one class across five domes (anim-04,
emovar-03, pf-04, w2l-01, wfe-02, golden-01). Every dome in every mentspace inherits
it, so the base class is the only structural place to fix it.

A NOTE ON HOW NOT TO MEASURE THIS. Before writing these tests I tried to demonstrate
the defect with a live dome call that fails -- git.signer.status against a missing
workspace. It returned 852 bytes of perfectly good JSON, because that is a HANDLED
failure taking the Results.fail return path. A polite failure never reaches this arm.
Only an UNHANDLED exception does, which is why these tests construct one (L160: a probe
grounds only the claim it was aimed at).

WHY TWO CASES. The obvious patch reads `config` and `scenario_name` to decide the
output format -- but `register_scenarios` runs at line 3105 and `register_args` at
3107, while `scenario_name` binds at 3130 and `config` at 3154, ALL inside the same
try. An exception in that window reaches the arm with neither name bound, so a patch
that references them directly would raise inside its own error path and turn a silent
rc 1 into a crash -- worse than the defect. Case 2 pins that window.

Written before the fix and watched red.
"""
from __future__ import annotations

import asyncio
import io
import json
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

PKG = Path(__file__).resolve().parents[2]  # .../terra_logic/pkg


def _ensure_pkg_on_path() -> None:
    if str(PKG) not in sys.path:
        sys.path.insert(0, str(PKG))


def _run(probe_cls, argv, name="t4721-probe"):
    """Drive a real dome end to end, exactly as test_minimum_runtime does."""
    _ensure_pkg_on_path()
    import dome

    saved = sys.argv
    sys.argv = argv
    out, err = io.StringIO(), io.StringIO()
    try:
        with redirect_stdout(out), redirect_stderr(err):
            rc = asyncio.run(probe_cls(logger=dome.Colorian(name)).create_and_run(name))
    finally:
        sys.argv = saved
    return rc, out.getvalue(), err.getvalue()


def _envelope(stdout: str):
    i, j = stdout.find("{"), stdout.rfind("}")
    assert i >= 0 and j > i, (
        f"no JSON envelope on stdout for a raising handler: {stdout[:200]!r} -- "
        "the contract holds for every return and breaks for every raise"
    )
    return json.loads(stdout[i:j + 1])


def _raising_probe():
    _ensure_pkg_on_path()
    import dome

    class Probe(dome.DomainDome):
        DOMAIN = "t4721"

        def register_scenarios(self, argx):
            self.add_scenario("probe.boom", self._boom, "raises on purpose", read_only=True)

        def register_args(self, argx):
            pass

        def _boom(self, app):
            raise ValueError("deliberate: the handler raised")

    return Probe


def _probe_that_fails_before_binding():
    _ensure_pkg_on_path()
    import dome

    class Probe(dome.DomainDome):
        DOMAIN = "t4721-early"

        def register_scenarios(self, argx):
            # line 3105 in create_and_run -- BEFORE scenario_name (3130) and config (3154)
            raise RuntimeError("deliberate: raised during registration, before config exists")

        def register_args(self, argx):
            pass

    return Probe


# ---- case 1: the handler raises -------------------------------------------------
def test_a_raising_handler_prints_a_failure_envelope_and_exits_one():
    """THE PIN. rc 1 is right; zero bytes is not."""
    rc, out, err = _run(_raising_probe(), ["probe", "-x", "probe.boom", "--format=json"])
    assert rc == 1, f"a raising handler must still exit non-zero, got {rc}"
    env = _envelope(out)
    assert env.get("success") is False, env
    assert "ValueError" in json.dumps(env), (
        f"the envelope must name the exception type so a consumer can act on it: {env}")
    assert "deliberate: the handler raised" in json.dumps(env), env


def test_the_envelope_reaches_stdout_at_all():
    """The half of the J179 W0 separation this test can honestly measure.

    IT ASSERTS STDOUT ONLY, DELIBERATELY. The companion claim -- that the
    human-readable log goes to stderr -- is NOT asserted here, because it cannot be
    measured reliably from inside pytest. Colorian binds its stderr handler at
    construction (dome/__init__.py:622, `UnicodeStreamHandler(sys.stderr)`), and
    pytest's default capture replaces the underlying file descriptors before
    `redirect_stderr` ever nests on them, so the record lands somewhere a StringIO
    never sees. Measured 2026-09-14: this assertion passes under `-s` and fails
    under default capture, on identical code. An assertion whose verdict is decided
    by the capture mode is not evidence about the dome -- it would go red or green
    for reasons unrelated to the defect, and a later reader could not tell which.
    The stderr routing is already covered by test_minimum_runtime's round trip.
    """
    _rc, out, _err = _run(_raising_probe(), ["probe", "-x", "probe.boom", "--format=json"])
    assert out.strip(), "stdout is empty; a JSON consumer cannot tell this from a transport failure"


def test_text_format_keeps_its_legacy_silence():
    """--format=text must NOT gain an envelope: the success path prints none either,
    so the fix must be symmetric with what it is repairing, not broader."""
    rc, out, _err = _run(_raising_probe(), ["probe", "-x", "probe.boom", "--format=text"])
    assert rc == 1
    assert "{" not in out, f"text format must stay envelope-free, got {out[:160]!r}"


# ---- case 2: the raise happens before config/scenario_name exist ----------------
def test_a_raise_before_config_binds_does_not_crash_the_error_path():
    """THE FALSIFIER FOR THE FIX ITSELF.

    register_scenarios runs at 3105; scenario_name binds at 3130 and config at 3154.
    A patch that reads those names directly would raise NameError inside the handler
    for the original exception -- converting a silent rc 1 into a crash. This asserts
    the error path survives its own worst input.

    THIS PASSES ON UNPATCHED CODE TODAY, and that is expected: the current arm
    references no local names, so nothing can NameError. It becomes a falsifier the
    moment the arm starts reading config/scenario_name -- if that read is done
    directly rather than through locals().get(), this test goes red with an empty
    stdout and a crash in the handler for the original exception. Do not read its
    green as evidence the defect is fixed; case 1 is what measures that.

    Asserted on stdout and rc only, for the reason given in
    test_the_envelope_reaches_stdout_at_all: captured stderr is decided by pytest's
    capture mode, not by the dome.
    """
    rc, out, _err = _run(_probe_that_fails_before_binding(),
                         ["probe", "-x", "probe.anything", "--format=json"])
    assert rc == 1, f"an early raise must still exit 1, got {rc}"
    # STRICT, AND TIGHTENED BEFORE THE FIX ON PURPOSE. The permissive form of this
    # assertion (`if out.strip():`) passed both before the fix AND after a fix that
    # routes the early envelope to stderr -- because _early_json sets
    # sys.stdout = sys.stderr before registration, and the `finally` that restores it
    # belongs to handler execution, which an early raise never reaches. A test
    # tightened AFTER the patch would only ever agree with whatever the patch did
    # (L229), so it is tightened here, and watched red, first.
    assert out.strip(), (
        "an early raise produced no envelope on the REAL stdout -- the arm must print "
        "to the saved stdout, not to the one _early_json redirected to stderr")
    env = _envelope(out)
    assert env.get("success") is False, env
    assert "RuntimeError" in json.dumps(env) or "deliberate" in json.dumps(env), (
        f"the envelope must carry the original exception, not the error path's own: {env}")
