"""Local health observations and explicit, non-overwriting quarantine."""
from dataclasses import dataclass
from pathlib import Path
from tempfile import mkdtemp


@dataclass(frozen=True)
class Health:
    live: bool
    ready: bool
    restart_authorized: bool


class DoctorOrgan:
    def __init__(self, threshold: int = 3):
        if threshold < 2:
            raise ValueError("multiple failures required")
        self.threshold = threshold
        self.failures = 0

    def probe(self, live: bool, ready: bool, *, approved: bool = False) -> Health:
        self.failures = 0 if live else self.failures + 1
        return Health(live, live and ready, approved is True and self.failures >= self.threshold)

    @staticmethod
    def quarantine(source: Path, directory: Path, *, dry_run: bool = True) -> Path:
        """Preview the destination root or move into a fresh isolated subdirectory."""
        if dry_run is not False:
            return directory
        if source.is_symlink() or not source.is_file():
            raise ValueError("regular file required")
        directory.mkdir(parents=True, exist_ok=True)
        target = Path(mkdtemp(dir=directory)) / source.name
        return source.rename(target)
