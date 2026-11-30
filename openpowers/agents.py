"""Install openpowers into an opencode project: roles as agents (ADR-0004) and the thin step skills."""

import json
import shutil

from openpowers.schema import TEMPLATES

# Role -> what opencode needs besides the prompt. Fields the user may tune, like `model`, are left alone.
ROLES = {
    "spec-reviewer": {
        "description": "Reviews an openspec change against grill.md and writes spec-review.md",
        "mode": "subagent",
        "permission": {
            "edit": {"*": "deny", "**/spec-review.md": "allow"},
            "bash": "deny",
            "task": "deny",
        },
    },
}


class AgentsError(Exception):
    """The opencode config could not be updated safely."""


def config_path(project):
    """The project's opencode config: opencode.json at the root if present, else .opencode/opencode.json."""
    root = project / "opencode.json"
    return root if root.is_file() else project / ".opencode" / "opencode.json"


def install(project):
    """Write each role's prompt and merge its agent entry into the opencode config. Return the config path."""
    config = config_path(project)
    if not config.is_file() and config.with_suffix(".jsonc").is_file():
        raise AgentsError(f"{config.with_suffix('.jsonc')} is JSONC, which openpowers cannot edit; use opencode.json")
    try:
        data = json.loads(config.read_text()) if config.is_file() else {}
    except ValueError as error:
        raise AgentsError(f"{config} is not valid JSON: {error}") from None

    prompts = project / ".opencode" / "prompts"
    prompts.mkdir(parents=True, exist_ok=True)
    agents = data.setdefault("agent", {})
    for role, fields in ROLES.items():
        prompt = prompts / f"{role}.md"
        prompt.write_text((TEMPLATES / "prompts" / f"{role}.md").read_text())
        reference = "./" + str(prompt.relative_to(config.parent))
        agents.setdefault(role, {}).update(fields, prompt=f"{{file:{reference}}}")

    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(json.dumps(data, indent=2) + "\n")
    return config


def install_skills(project):
    """Copy every openpowers skill into .opencode/skills, replacing older copies. Return their names."""
    target = project / ".opencode" / "skills"
    names = []
    for skill in sorted((TEMPLATES / "skills").iterdir()):
        shutil.rmtree(target / skill.name, ignore_errors=True)
        shutil.copytree(skill, target / skill.name)
        names.append(skill.name)
    return names
