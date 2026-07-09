from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent.parent
SCAN_DIRS = [ROOT / "src", ROOT / "scripts"]
ALLOWED_PATH_PARTS = {
    "tests",
    "docs",
    "README",
    "no_simulation.py",
}
FORBIDDEN_PATTERNS = [
    "SIM-",
    "fake_result",
    "pretend_success",
    "mock_execution",
    "simulated execution",
    "simulation fallback",
]


def run_no_simulation_audit() -> Dict[str, Any]:
    """Scan runtime code for fake execution fallbacks.

    Demo seed data is allowed only when explicitly loaded. Runtime connector
    execution must fail closed when no real connector is configured.
    """
    findings: List[Dict[str, Any]] = []
    for directory in SCAN_DIRS:
        if not directory.exists():
            continue
        for path in directory.rglob("*.py"):
            rel = path.relative_to(ROOT).as_posix()
            if any(part in rel for part in ALLOWED_PATH_PARTS):
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for pattern in FORBIDDEN_PATTERNS:
                if pattern.lower() in text.lower():
                    lines = [i + 1 for i, line in enumerate(text.splitlines()) if pattern.lower() in line.lower()]
                    findings.append({"path": rel, "pattern": pattern, "lines": lines[:10]})
    return {
        "status": "pass" if not findings else "fail",
        "policy": "no_fake_runtime_execution",
        "summary": "Runtime execution must use real services or fail closed; demo seed data must be explicitly loaded.",
        "forbidden_patterns": FORBIDDEN_PATTERNS,
        "finding_count": len(findings),
        "findings": findings,
    }
