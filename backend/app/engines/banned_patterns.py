import json
import re
from pathlib import Path


class BannedPatternScanner:
    def __init__(self):
        self.patterns: list[tuple[str, str]] = []
        self._load_defaults()

    def _load_defaults(self):
        path = Path(__file__).parent.parent.parent / "resources" / "banned_patterns.json"
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            self.patterns = [(p[0], p[1]) for p in raw]

    def add_custom(self, patterns: list[tuple[str, str]]):
        self.patterns.extend(patterns)

    def scan(self, text: str) -> list[dict]:
        findings = []
        lines = text.split("\n")
        for i, line in enumerate(lines, start=1):
            for pattern, reason in self.patterns:
                if re.search(pattern, line):
                    findings.append({
                        "line": i,
                        "text": line.strip()[:80],
                        "pattern": pattern,
                        "reason": reason,
                    })
        return findings


scanner = BannedPatternScanner()
