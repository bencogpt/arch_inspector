from pathlib import Path

from agent_architect.adr import ADRDocument
from agent_architect.evaluator import PracticeResult, Severity

_REGISTER_HEADER = (
    "# Violation Register\n\n"
    "| ADR | Practice | Domain | Severity | Status | Detected |\n"
    "|---|---|---|---|---|---|\n"
)


class FilesystemPublisher:
    """v0 publisher: writes ADRs to ./out/adrs/ and the register to ./out/register.md.

    Real Confluence publication is v0.2 per PLAN-MVP-001.
    """

    def __init__(self, root: str | Path = "out") -> None:
        self._root = Path(root)
        self._adrs_dir = self._root / "adrs"
        self._register = self._root / "register.md"
        self._adrs_dir.mkdir(parents=True, exist_ok=True)
        if not self._register.exists():
            self._register.write_text(_REGISTER_HEADER)

    def publish_adr(self, adr: ADRDocument) -> str:
        path = self._adrs_dir / f"{adr.identifier}.md"
        path.write_text(adr.markdown)
        return str(path)

    def append_violations(
        self, adr: ADRDocument, violations: tuple[PracticeResult, ...]
    ) -> None:
        if not violations:
            return
        with self._register.open("a") as f:
            for v in violations:
                status = "OPEN_BLOCKED" if v.severity == Severity.CRITICAL else "OPEN"
                sev = v.severity.value if v.severity else "?"
                f.write(
                    f"| {adr.identifier} | {v.practice_name} | {v.domain} | "
                    f"{sev} | {status} | {adr.generated_at} |\n"
                )
