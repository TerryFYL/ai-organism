"""Single-session alignment, sealed execution and independent review."""
import hashlib
import json
from dataclasses import dataclass
from secrets import token_urlsafe
from threading import Lock

from organism.core.contracts import Adapter, Authorize, Decision, Observation, Outcome
from organism.core.spine import OrganismSpine


@dataclass(frozen=True)
class TaskEnvelope:
    nonce: str
    item: Observation
    producer_family: str
    digest: str

    @staticmethod
    def fingerprint(nonce: str, item: Observation, producer: str) -> str:
        fields = [nonce, item.payload, item.classification.value, item.synthetic, producer]
        return hashlib.sha256(json.dumps(fields).encode()).hexdigest()


@dataclass(frozen=True)
class BlindSubmission:
    artifact: str
    revision: int
    review_id: str


@dataclass
class _Session:
    state: str = "ready"
    revision: int = 0
    submission: BlindSubmission | None = None


def _family(name: str) -> str:
    if not name.strip():
        raise ValueError("missing family")
    return name.strip().casefold()


class OrganismRouter:
    """Only confirmed envelopes can execute. Give reviewers just the submission."""

    def __init__(self, spine: OrganismSpine):
        self.spine = spine
        self._pending: dict[str, tuple[Observation, str]] = {}
        self._sessions: dict[str, _Session] = {}
        self._lock = Lock()

    def align_open(self, item: Observation, producer_family: str) -> str:
        self.spine.guard(item.synthetic)
        token = token_urlsafe()
        with self._lock:
            self._pending[token] = item, _family(producer_family)
        return token

    def align_confirm(self, token: str) -> TaskEnvelope:
        with self._lock:
            item, producer = self._pending.pop(token)
            nonce = token_urlsafe()
            digest = TaskEnvelope.fingerprint(nonce, item, producer)
            self._sessions[digest] = _Session()
            return TaskEnvelope(nonce, item, producer, digest)

    def _session(self, task: TaskEnvelope) -> _Session:
        digest = task.fingerprint(task.nonce, task.item, task.producer_family)
        if digest != task.digest or digest not in self._sessions:
            raise ValueError("unrecognized envelope")
        return self._sessions[digest]

    def execute(self, task: TaskEnvelope, adapter: Adapter, decision: Decision,
                authorize: Authorize) -> Outcome:
        """Claim a committed prediction once, then invoke the selected adapter."""
        with self._lock:
            session = self._session(task)
            if session.state not in ("ready", "rework") or (
                    _family(adapter.family) != task.producer_family):
                raise ValueError("invalid producer or state")
            if decision.synthetic != task.item.synthetic or decision.channel != adapter.channel:
                raise ValueError("payload mode mismatch")
            initial = session.state
        if authorize(task.item, decision.channel, external=adapter.external).allowed is not True:
            raise PermissionError("route denied")
        with self._lock:
            if session.state != initial:
                raise ValueError("session changed during authorization")
            with self.spine._transaction() as db:
                row = db.execute("SELECT * FROM decisions WHERE decision_id=?",
                                 (decision.decision_id,)).fetchone()
                if not row or Decision(*row) != decision or db.execute(
                    "SELECT 1 FROM outcomes WHERE decision_id=?", (decision.decision_id,)
                ).fetchone():
                    raise ValueError("fresh prediction required")
                db.execute("INSERT INTO executions VALUES(?,?)",
                           (decision.decision_id, task.digest))
            session.state = "running"
        try:
            result = adapter.execute(task.item, decision)
            if result.decision_id != decision.decision_id:
                raise ValueError("mismatched outcome")
            self.spine.reconcile(result)
        except BaseException:
            with self._lock:
                session.state = "failed"
            raise
        with self._lock:
            session.state = "produced" if result.success else "failed"
        return result

    def submit(self, task: TaskEnvelope, artifact: str) -> BlindSubmission:
        with self._lock:
            session = self._session(task)
            if session.state != "produced" or not artifact.strip():
                raise ValueError("no production awaiting submission")
            session.state = "review"
            session.submission = BlindSubmission(artifact, session.revision, token_urlsafe())
            return session.submission

    def review(self, task: TaskEnvelope, submission: BlindSubmission,
               reviewer_family: str, verdict: str) -> str:
        with self._lock:
            session = self._session(task)
            if _family(reviewer_family) == task.producer_family:
                raise ValueError("independent family required")
            if session.state != "review" or submission != session.submission:
                raise ValueError("stale submission")
            markers = [line.strip() for line in verdict.splitlines() if "[VERDICT" in line]
            if markers == ["[VERDICT: PASS]"]:
                session.state = "passed"
            elif markers == ["[VERDICT: FAIL]"]:
                session.state = "failed" if session.revision else "rework"
                session.revision += 1
            else:
                raise ValueError("one standalone verdict required")
            return session.state
