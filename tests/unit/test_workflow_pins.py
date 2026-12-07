"""Release workflow pins must track the trusted fleet revisions.

Pins live only in the workflows, so a Dependabot bump needs no test edit.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROUTER_REF = "berntpopp/genefoundry-router/.github/workflows/"
PINNED = re.compile(r"@(?P<sha>[0-9a-f]{40})(?:\s+#\s*(?P<comment>.*\S))?\s*$")
USES = re.compile(r"^\s*(?:-\s*)?uses:\s*(?P<ref>[^\s@#]+)")


def test_all_router_reusable_workflows_use_one_immutable_trusted_builder() -> None:
    """Every router reference is a full commit SHA, and all share one SHA and comment."""
    pins: set[tuple[str, str | None]] = set()
    builders: set[str] = set()
    for path in sorted((ROOT / ".github").rglob("*.y*ml")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if ROUTER_REF not in line:
                continue
            match = PINNED.search(line)
            assert match, f"{path.name}:{number} must pin the router to a full 40-hex SHA"
            pins.add((match["sha"], match["comment"]))
            builders.add(line.split(ROUTER_REF, 1)[1].split("@", 1)[0])

    assert {"_container-ci.yml", "_container-release.yml"} <= builders
    assert len(pins) == 1, f"router references disagree: {sorted(pins, key=str)}"


def test_workflows_pin_the_trusted_actions() -> None:
    """Every remote action is SHA-pinned with a version comment, one SHA per action repo."""
    used: dict[str, set[str]] = {}
    shas: dict[str, set[str]] = {}
    for path in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            uses = USES.match(line)
            if not uses or uses["ref"].startswith("./"):
                continue
            match = PINNED.search(line)
            assert match and match["comment"], (
                f"{path.name}:{number} must pin {uses['ref']} to a 40-hex SHA with a version comment"
            )
            used.setdefault(path.name, set()).add(uses["ref"])
            shas.setdefault("/".join(uses["ref"].split("/")[:2]), set()).add(match["sha"])

    assert "astral-sh/setup-uv" in used["ci.yml"]
    assert {"github/codeql-action/init", "github/codeql-action/analyze"} <= used["security.yml"]
    drift = {repo: sorted(pinned) for repo, pinned in shas.items() if len(pinned) > 1}
    assert not drift, f"actions pinned to different SHAs: {drift}"
