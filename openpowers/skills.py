"""Install the thin openpowers step skills into an opencode project."""

import shutil

from openpowers.schema import TEMPLATES


def install(project):
    """Copy every openpowers skill into .opencode/skills, replacing older copies. Return their names."""
    target = project / ".opencode" / "skills"
    names = []
    for skill in sorted((TEMPLATES / "skills").iterdir()):
        shutil.rmtree(target / skill.name, ignore_errors=True)
        shutil.copytree(skill, target / skill.name)
        names.append(skill.name)
    return names
