"""Append-only, hash-chained JSON Lines audit log (BR-08).

Copied from aeroproof-ai @ 5be389c (aeroproof/audit.py, the M6 hash chain);
see docs/decisions/0001-engine-reuse.md. Changes for GxProof:

- ``seq`` starts at 1 and every record must carry a hash. GxProof has no
  pre-chain records, so a line without ``hash`` is reported as tampering
  rather than as "unchained".
- ``append`` refuses to write to a log that does not verify (as in
  YantraProof AI's M2), so nobody can keep adding approvals on top of an
  edited record.

One event per line. Nothing is ever rewritten or deleted; the state of every
deviation draft is derived by replaying the log (``approvals.py``), so the
log is the record, not a copy of it.

This is tamper-*evident*, not tamper-*proof*: someone who can rewrite the
whole file can rebuild the chain. Anchoring the latest hash where the writer
cannot change it (a WORM store or a signed log) is the production step; it is
listed in the design note, not claimed here.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

GENESIS = "0" * 64


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def record_hash(record: dict) -> str:
    body = {k: v for k, v in record.items() if k != "hash"}
    canonical = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class VerifyResult:
    ok: bool
    records: int
    first_bad_line: int | None
    reason: str
    head: str  # hash of the last good record, or GENESIS


class AuditLog:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    # ---- read -------------------------------------------------------------
    def read(self) -> list[dict]:
        if not self.path.exists():
            return []
        with self.path.open(encoding="utf-8") as fh:
            return [json.loads(line) for line in fh if line.strip()]

    # ---- verify -----------------------------------------------------------
    def verify(self) -> VerifyResult:
        prev, n = GENESIS, 0
        if not self.path.exists():
            return VerifyResult(True, 0, None, "empty log", prev)
        with self.path.open(encoding="utf-8") as fh:
            for line_no, line in enumerate(fh, start=1):
                if not line.strip():
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    return VerifyResult(False, n, line_no, f"line {line_no} is not valid JSON", prev)
                n += 1
                if "hash" not in rec:
                    return VerifyResult(False, n - 1, line_no, f"line {line_no} has no hash (inserted by hand)", prev)
                if rec.get("seq") != n:
                    return VerifyResult(False, n - 1, line_no,
                                        f"line {line_no}: expected seq {n}, found {rec.get('seq')} "
                                        "(a line was removed, inserted or reordered)", prev)
                if rec.get("prev_hash") != prev:
                    return VerifyResult(False, n - 1, line_no,
                                        f"line {line_no}: prev_hash does not match the line before (chain broken)", prev)
                if record_hash(rec) != rec["hash"]:
                    return VerifyResult(False, n - 1, line_no,
                                        f"line {line_no}: content does not match its hash (record was edited)", prev)
                prev = rec["hash"]
        return VerifyResult(True, n, None, "chain intact", prev)

    # ---- write ------------------------------------------------------------
    def append(self, event: str, actor: str, **data: Any) -> dict:
        check = self.verify()
        if not check.ok:
            raise RuntimeError(
                f"Audit log {self.path} failed verification: {check.reason}. Refusing to write. "
                "Restore the log from its last verified copy; never repair it in place."
            )
        record = {"seq": check.records + 1, "ts": now_iso(), "event": event, "actor": actor, **data,
                  "prev_hash": check.head}
        record["hash"] = record_hash(record)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
        return record
