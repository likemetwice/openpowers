"""Find installed skills, and install the thin openpowers step skills where opencode and Codex both load them."""

import shutil

from openpowers.schema import TEMPLATES

# Where the skills go, relative to the project (ADR-0024).
TARGET = ".agents/skills"
# Where versions before ADR-0024 put them; copies left there would show each skill twice in opencode.
OLD_TARGET = ".opencode/skills"


def skill_dirs(project, home):
    """Directories opencode and Codex load skills from: project first, then global."""
    dirs = [base / sub / "skills" for base in (project, home) for sub in (".opencode", ".claude", ".agents")]
    return dirs + [home / ".config" / "opencode" / "skills"]


def find_skill(name, project, home):
    """Return the SKILL.md of the named skill, or None."""
    for d in skill_dirs(project, home):
        skill = d / name / "SKILL.md"
        if skill.is_file():
            return skill
    return None


def install(project):
    """Copy every openpowers skill into .agents/skills, replacing older copies. Return their names."""
    target = project / TARGET
    names = []
    for skill in sorted((TEMPLATES / "skills").iterdir()):
        shutil.rmtree(target / skill.name, ignore_errors=True)
        shutil.copytree(skill, target / skill.name)
        names.append(skill.name)
    return names


def remove_old_copies(project):
    """Delete the openpowers-* skills an older init put in .opencode/skills. Return their names."""
    old = sorted(p for p in (project / OLD_TARGET).glob("openpowers-*") if p.is_dir())
    for skill in old:
        shutil.rmtree(skill)
    return [p.name for p in old]
