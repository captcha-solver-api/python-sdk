"""Release preparation preserves reviewed notes and clears Unreleased."""

import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / ".github/scripts/generate_changelog.py"
PREVIOUS = "## [1.0.0] - 2000-01-01\n\n### Added\n\n- Previous release.\n"


@pytest.fixture
def generator(monkeypatch, tmp_path):
    spec = importlib.util.spec_from_file_location("generate_changelog", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        sys,
        "argv",
        ["generate_changelog.py", "--tag", "v2.0.0", "--repository", "owner/sdk"],
    )
    calls = []

    def git(*args):
        calls.append(args)
        if args == ("tag", "--sort=-version:refname"):
            return "v2.0.0\nv1.0.0"
        assert args == ("log", "v1.0.0..v2.0.0", "--format=%s")
        return "feat: generated feature\nfix: generated fix"

    monkeypatch.setattr(module, "git", git)
    return module, calls


@pytest.mark.parametrize("notes", [None, "", "### Added\n\n- Reviewed feature.\n"])
def test_publish_moves_unreleased_or_generates_notes(generator, notes):
    module, calls = generator
    initial = "# Changelog\n\nAll notable changes are documented here.\n\n"
    if notes is not None:
        initial += "## [Unreleased]\n\n" + notes + "\n"
    initial += PREVIOUS
    Path("CHANGELOG.md").write_text(initial, encoding="utf-8")

    module.main()

    changelog = Path("CHANGELOG.md").read_text(encoding="utf-8")
    release = Path("release-notes.md").read_text(encoding="utf-8")
    assert release.startswith("## [2.0.0] - ")
    assert release in changelog
    assert changelog.endswith(PREVIOUS)
    assert changelog.count("## [2.0.0]") == 1
    assert "[Full diff](https://github.com/owner/sdk/compare/v1.0.0...v2.0.0)" in release
    assert len(calls) == 2
    if notes:
        assert notes.strip() in release
        assert "generated feature" not in release
        assert changelog.count("Reviewed feature.") == 1
    else:
        assert "- generated feature" in release
        assert "- generated fix" in release
    if notes is not None:
        assert "## [Unreleased]\n\n## [2.0.0]" in changelog


def test_repeated_release_preserves_notes_date_and_changelog(generator):
    module, _ = generator
    released = "## [2.0.0] - 2001-02-03\n\n### Added\n\n- Reviewed feature.\n"
    initial = (
        "# Changelog\n\nAll notable changes are documented here.\n\n"
        "## [Unreleased]\n\n### Added\n\n- A future change.\n\n" + released + "\n" + PREVIOUS
    )
    Path("CHANGELOG.md").write_text(initial, encoding="utf-8")

    module.main()

    assert Path("CHANGELOG.md").read_text(encoding="utf-8") == initial
    assert Path("release-notes.md").read_text(encoding="utf-8") == released
