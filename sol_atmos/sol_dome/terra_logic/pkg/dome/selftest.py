"""selftest -- the dome framework's validity-question engine (P044), moved here from work/proving (W1041 step 01).

A dome runs its validity catalog with `from dome import selftest; selftest.run(self.dome, "do-<dome>-questions.yaml")`.
The catalog is the DOME'S OWN: <dome>/terra_data/records/catalogs/selftest/<file>, resolved from the dome's module.
The canon (atmos, common) therefore reads no catalog from another dimension and imports nothing from work or mind:
the engine imports only the standard library and yaml. work/proving keeps a thin shim over this engine for the domes
whose catalogs are still central, with its own resolver passed in through `run(..., resolve=...)`.
"""
from __future__ import annotations

import sys
import os
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Tuple

import yaml as _yaml


def _dome_dirs(dome) -> List[Path]:
    """Where the dome lives, most reliable first. `sol` runs a dome as __main__, so its class's module file is the runner
    (measured 2026-09-29: inspect.getfile gave <mentspace>/do.py); a method's compiled filename is the dome's own file."""
    import inspect
    files: List[Path] = []
    for value in vars(type(dome)).values():
        code = getattr(value, "__code__", None)
        if code is not None:
            files.append(Path(code.co_filename))
            break
    try:
        files.append(Path(inspect.getfile(type(dome))))
    except (TypeError, OSError):
        pass
    dirs: List[Path] = []
    for f in files:
        for parent in f.resolve().parents:
            if parent.name == "terra_logic":
                dirs.append(parent.parent)
                break
    base = getattr(dome, "base_path", None)
    if base:
        dirs.append(Path(base))
    return dirs


def _resolve_questions_path(dome, filename: str) -> Path:
    """The dome's own catalog: <dome>/terra_data/records/catalogs/selftest/<filename>. A missing catalog is returned as
    the first dome-local path, so the caller's 'questions file not found' names where it should be."""
    candidates = [d / "terra_data" / "records" / "catalogs" / "selftest" / filename for d in _dome_dirs(dome)]
    for c in candidates:
        if c.is_file():
            return c
    return candidates[0] if candidates else Path(filename)


def _list_scenarios(dome) -> List[str]:
    """Enumerate non-alias scenarios registered on the dome."""
    scenarios = sorted(dome._scenarios.keys())
    return [
        s for s in scenarios
        if not (dome._scenarios[s].get("alias_for"))
    ]


def _render_multiline(log, prefix: str, text: str, continuation_indent: str = "       ") -> None:
    """Render a multi-line block with first-line prefix + indented continuations."""
    lines = [ln.strip() for ln in (text or "").split("\n") if ln.strip()]
    if not lines:
        return
    log.info(f"    {prefix}: {lines[0]}")
    for ln in lines[1:]:
        log.info(f"{continuation_indent}{ln}")


def _render_evidence(log, evidence: Dict[str, Any]) -> str:
    """Render a single evidence entry. Returns the coherence verdict."""
    ts = evidence.get("timestamp", "?")
    outcome = evidence.get("outcome", "?")
    coherence = evidence.get("coherence")
    log.info(f"    E: [{ts}] {outcome} — coherence: {coherence}")
    out_summary = (evidence.get("output_summary") or "").strip()
    if out_summary:
        for ln in out_summary.split("\n"):
            log.info(f"       | {ln}")
    notes = (evidence.get("coherence_notes") or "").strip()
    if notes:
        log.info("       coherence_notes:")
        for ln in notes.split("\n"):
            log.info(f"         {ln.strip()}")
    if outcome == "EVIDENCE_DEFERRED":
        reason = (evidence.get("reason") or "").strip()
        if reason:
            log.info(f"       deferred: {reason.split(chr(10))[0]}")
    return coherence


def _status_for(latest_coherence, has_answer: bool) -> str:
    """Compute Status string from latest coherence + answer presence."""
    if latest_coherence in ("matches", "partial", "diverges"):
        return f"verified-{latest_coherence}"
    if latest_coherence == "partial-needs-shape":
        return "verified-partial-needs-shape"
    if latest_coherence == "pending":
        return "pending-evidence-deferred"
    if has_answer:
        return "unverified-articulated"
    return "unverified-bare"


def classify(evidence: Dict, expected_shape: Dict, scenario: str = "",
             cognitive_answer: str = "") -> Tuple[str, str]:
    """Compare evidence against expected_shape, return (verdict, reason).

    Shape schema (declarative — preferred):
        rc: int                          — required exit code (default 0)
        output_must_contain: [str, ...]  — all substrings must appear
        output_must_not_contain: [str, ...] — none must appear
        output_min_length: int           — min chars after ANSI strip
        output_max_length: int           — max chars
        outcome: "SUCCESS" | "FAILED"    — required outcome marker
        predicate: "sol <address> [args]" — a declared read, run as a --read_only_call (T5673;
                                           the "module.func" form is retired)

    Returns:
        ("matches", reason)              — all checks passed
        ("partial", reason)              — partial check or shape gap
        ("diverges", reason)             — definitive mismatch
        ("partial-needs-shape", reason)  — no expected_shape declared

    The structural rule (per C089): default for unshaped scenarios is
    NOT matches — it is partial-needs-shape. Cognitive answers without
    expected_shape have not committed to a falsifiable claim, so the
    classifier cannot confirm matches.
    """
    if not expected_shape:
        return ("partial-needs-shape",
                "no expected_shape declared — cognitive answer not falsifiable")

    out = evidence.get("output_summary", "") or ""
    rc = evidence.get("rc", evidence.get("returncode", -1))
    outcome = evidence.get("outcome", "")

    # rc check
    expected_rc = expected_shape.get("rc")
    if expected_rc is not None and rc != expected_rc:
        return ("diverges",
                f"rc={rc}, expected={expected_rc}")

    # outcome check
    expected_outcome = expected_shape.get("outcome")
    if expected_outcome and outcome != expected_outcome:
        return ("diverges",
                f"outcome={outcome!r}, expected={expected_outcome!r}")

    # length checks
    out_stripped = out.strip()
    min_len = expected_shape.get("output_min_length")
    if min_len is not None and len(out_stripped) < min_len:
        return ("partial",
                f"output {len(out_stripped)} chars — under min={min_len}")
    max_len = expected_shape.get("output_max_length")
    if max_len is not None and len(out_stripped) > max_len:
        return ("partial",
                f"output {len(out_stripped)} chars — over max={max_len}")

    # must_contain checks
    must = expected_shape.get("output_must_contain") or []
    missing = [s for s in must if s not in out]
    if missing:
        return ("diverges",
                f"missing required substring(s): {missing[:3]}")

    # must_not_contain checks
    must_not = expected_shape.get("output_must_not_contain") or []
    found = [s for s in must_not if s in out]
    if found:
        return ("diverges",
                f"contains forbidden substring(s): {found[:3]}")

    # T5673 (POL041): a predicate is a sol READ the framework bounds -- "sol <address> [args]" runs as a
    # --read_only_call, which reaches only a scenario declared read_only -- never code imported by a name in data.
    # The "module.func" form is retired; it answers partial with what replaces it (measured 2026-10-06: the only two
    # such predicates fleet-wide named a module that no longer exists, so they already answered partial).
    predicate_ref = str(expected_shape.get("predicate") or "").strip()
    if predicate_ref:
        if not predicate_ref.startswith("sol "):
            return ("partial",
                    f"predicate {predicate_ref!r}: the module.func form is retired (T5673) -- "
                    "express the check as a declared read, predicate: 'sol <address> [args]'")
        import json as _json
        import shlex as _shlex
        import shutil as _shutil
        sol = _shutil.which("sol") or "sol"
        try:
            argv = [sol, *_shlex.split(predicate_ref)[1:], "--format=json", "--read_only_call"]
            proc = subprocess.run(argv, capture_output=True, text=True, timeout=120)
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            return ("partial", f"predicate {predicate_ref!r} could not run: {exc}")
        out = proc.stdout or ""
        try:
            env = _json.loads(out[out.find("{"):out.rfind("}") + 1]) if "{" in out else {}
        except ValueError:
            env = {}
        message = str(env.get("message") or proc.stderr or out)[-200:]
        if proc.returncode == 0 and env.get("success") is True:
            return ("matches", f"predicate {predicate_ref!r}: {message}")
        return ("diverges", f"predicate {predicate_ref!r}: {message}")

    return ("matches", "all declarative checks passed")


def run(dome, filename: str, *, dome_label: str = None,
        skip_self: List[str] = None, resolve=None) -> Dict[str, Any]:
    """Render the validity catalog for a dome and return a structured result.

    Args:
        dome: the SelfDome / DomainDome instance (provides _scenarios + logger)
        filename: question yaml filename resolved by slug under the flat
                  L-series knowledge root
        dome_label: display name for the dome (e.g. "do.self", "do.ag");
                    defaults to dome class name
        skip_self: scenario names to skip (typically the self_test scenario
                   itself to avoid recursion in summaries)

    Returns:
        dict with: covered, missing, with_answer, without_answer,
        uncertain_answers, by_severity, by_kind, by_coherence,
        diverges_list, partial_list, missing_list, without_answer_list,
        uncertain_list, questions_path
    """
    log = dome.logger
    skip_self = skip_self or []
    label = dome_label or type(dome).__name__

    questions_path = (resolve or _resolve_questions_path)(dome, filename)
    if not questions_path.is_file():
        # Caller's Results.fail wrapping; helper returns the diagnostic dict
        return {
            "error": f"questions file not found: {questions_path}",
            "questions_path": str(questions_path),
        }

    try:
        questions = _yaml.safe_load(questions_path.read_text(encoding="utf-8")) or {}
    except Exception as exc:
        return {
            "error": f"failed to parse questions yaml: {exc}",
            "questions_path": str(questions_path),
        }

    scenarios = _list_scenarios(dome)

    log.info(f"{label}.self_test — validity questions (P044)")
    log.info("")
    log.info(f"  source: {questions_path}")
    log.info(f"  scenarios registered: {len(scenarios)}")
    log.info("")

    covered = 0
    missing = 0
    with_answer = 0
    without_answer = 0
    uncertain_answers = 0
    severity_counts: Dict[str, int] = {"high": 0, "medium": 0, "low": 0}
    kind_counts: Dict[str, int] = {"ro": 0, "mutate": 0}
    coherence_counts: Dict[str, int] = {
        "matches": 0, "partial": 0, "diverges": 0, "pending": 0,
        "partial-needs-shape": 0,
    }
    missing_list: List[str] = []
    without_answer_list: List[str] = []
    uncertain_list: List[str] = []
    diverges_list: List[str] = []
    partial_list: List[str] = []

    for scn in scenarios:
        if scn in skip_self:
            continue
        entry = questions.get(scn)
        if entry is None:
            log.info(f"  {scn}")
            log.info("    Q: MISSING_QUESTION — author the validity question for this scenario.")
            log.info("    Status: unverified")
            log.info("")
            missing += 1
            missing_list.append(scn)
            continue

        kind = entry.get("kind", "?")
        sev = entry.get("severity", "?")
        q = (entry.get("question") or "").strip()
        a = (entry.get("cognitive_answer") or "").strip()
        log.info(f"  {scn}  [{kind}, severity={sev}]")
        _render_multiline(log, "Q", q)
        if a:
            _render_multiline(log, "A", a)

        evidences = entry.get("computational_evidence") or []
        latest_coherence = None
        if evidences:
            latest = evidences[-1]
            # Per C089: re-classify using expected_shape if present.
            # The stored 'coherence' from build-evidence is the legacy
            # binary verdict; classify() applies the schema-driven
            # comparison. If expected_shape is absent, returns
            # partial-needs-shape rather than defaulting to matches.
            expected = entry.get("expected_shape")
            if expected:
                v, reason = classify(latest, expected, scenario=scn,
                                     cognitive_answer=a)
                latest["coherence"] = v
                latest.setdefault("classifier_reason", reason)
            elif latest.get("coherence") not in ("pending",):
                # Mutate-pending entries keep their pending verdict;
                # ro entries without expected_shape default to
                # partial-needs-shape.
                if entry.get("kind") == "ro":
                    latest["coherence"] = "partial-needs-shape"
                    latest.setdefault(
                        "classifier_reason",
                        "no expected_shape declared (C089 default)",
                    )
            latest_coherence = _render_evidence(log, latest)

        log.info(f"    Status: {_status_for(latest_coherence, bool(a))}")
        log.info("")

        covered += 1
        if sev in severity_counts:
            severity_counts[sev] += 1
        if kind in kind_counts:
            kind_counts[kind] += 1
        if a:
            with_answer += 1
            if "UNCERTAIN" in a:
                uncertain_answers += 1
                uncertain_list.append(scn)
        else:
            without_answer += 1
            without_answer_list.append(scn)
        if latest_coherence in coherence_counts:
            coherence_counts[latest_coherence] += 1
        if latest_coherence == "diverges":
            diverges_list.append(scn)
        elif latest_coherence == "partial":
            partial_list.append(scn)

    log.info("─" * 60)
    log.info(f"Coverage: {covered}/{covered + missing} scenarios have authored questions")
    log.info(f"  by severity: high={severity_counts['high']}, "
             f"medium={severity_counts['medium']}, low={severity_counts['low']}")
    log.info(f"  by kind:     ro={kind_counts['ro']}, mutate={kind_counts['mutate']}")
    log.info(f"  cognitive answers: {with_answer} articulated "
             f"({uncertain_answers} marked UNCERTAIN), "
             f"{without_answer} bare-question only")
    log.info(f"  coherence: matches={coherence_counts['matches']}, "
             f"partial={coherence_counts['partial']}, "
             f"diverges={coherence_counts['diverges']}, "
             f"pending={coherence_counts['pending']}, "
             f"needs-shape={coherence_counts['partial-needs-shape']}")
    if diverges_list:
        log.info(f"  DIVERGES ({len(diverges_list)}) — self-delusion gaps surfaced; HIGH-priority repair:")
        for s in diverges_list:
            log.info(f"    - {s}")
    if partial_list:
        log.info(f"  PARTIAL ({len(partial_list)}) — cognitive answer incomplete:")
        for s in partial_list:
            log.info(f"    - {s}")
    if missing:
        log.info(f"  MISSING_QUESTION ({missing}):")
        for m in missing_list[:10]:
            log.info(f"    - {m}")
        if len(missing_list) > 10:
            log.info(f"    ... +{len(missing_list) - 10} more")
    if without_answer:
        log.info(f"  MISSING_COGNITIVE_ANSWER ({without_answer}):")
        for m in without_answer_list[:10]:
            log.info(f"    - {m}")
        if len(without_answer_list) > 10:
            log.info(f"    ... +{len(without_answer_list) - 10} more")
    if uncertain_answers:
        log.info(f"  UNCERTAIN cognitive answers ({uncertain_answers}) — "
                 "low-confidence baselines, prioritize for verification:")
        for m in uncertain_list[:10]:
            log.info(f"    - {m}")
        if len(uncertain_list) > 10:
            log.info(f"    ... +{len(uncertain_list) - 10} more")

    return {
        "label": label,
        "covered": covered,
        "missing": missing,
        "with_answer": with_answer,
        "without_answer": without_answer,
        "uncertain_answers": uncertain_answers,
        "uncertain_list": uncertain_list,
        "by_severity": severity_counts,
        "by_kind": kind_counts,
        "by_coherence": coherence_counts,
        "diverges_list": diverges_list,
        "partial_list": partial_list,
        "missing_list": missing_list,
        "without_answer_list": without_answer_list,
        "questions_path": str(questions_path),
        # T6035: the self_test's VERDICT -- a scenario whose latest evidence diverges from its cognitive answer is red
        # and named. Missing questions and partials are coverage, reported above, not red. Every dome returns this
        # result through Results.ok; the framework reads the judgement, so the red reaches the exit for all of them.
        "judgement": {"schema": "dome.judgement.v1", "red": bool(diverges_list),
                      "failing": [{"id": s, "reason": "latest evidence diverges from the cognitive answer"}
                                  for s in diverges_list],
                      "failing_count": len(diverges_list), "checked": covered},
    }


def summary_message(result: Dict[str, Any]) -> str:
    """Compose a one-line summary suitable for Results.ok message."""
    if "error" in result:
        return result["error"]
    label = result.get("label", "self_test")
    cov = result.get("by_coherence", {})
    return (
        f"{label}.self_test: {result['covered']} questions, "
        f"{result['with_answer']} with cognitive answers "
        f"({result['uncertain_answers']} uncertain), "
        f"coherence matches={cov.get('matches', 0)}/"
        f"partial={cov.get('partial', 0)}/"
        f"diverges={cov.get('diverges', 0)}/"
        f"pending={cov.get('pending', 0)}"
    )
