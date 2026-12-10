"""Step gates (ADR-0007): `--pre` decides whether a step may start, `--post` records evidence after it."""

import json
import re
import subprocess
import sys
from pathlib import Path

from openpowers import brainstorming, evidence, grill, history, ledger, plan, schema, skills, spec_review, superpowers, trace
from openpowers import tdd


def change_dir(project, change):
    return project / "openspec" / "changes" / change


def project_problems(project):
    """Problems that mean `openpowers init` has not been run (or was undone)."""
    config_file = project / "openspec" / "config.yaml"
    if not config_file.is_file():
        return [f"{config_file.relative_to(project)} not found; run `openpowers init`"]
    if not (project / "openspec" / "schemas" / schema.NAME / "schema.yaml").is_file():
        return [f"schema {schema.NAME} not found; run `openpowers init`"]
    return []


def change_schema(directory):
    """The schema a change was created with, from its .openspec.yaml."""
    meta = directory / ".openspec.yaml"
    match = meta.is_file() and re.search(r"^schema:\s*(\S+)", meta.read_text(), re.MULTILINE)
    return match.group(1) if match else None


def change_problems(project, change):
    """The change must exist and use the openpowers schema."""
    directory = change_dir(project, change)
    if not directory.is_dir():
        return [f"change {change!r} not found at {directory.relative_to(project)}"]
    used = change_schema(directory)
    if used != schema.NAME:
        return [f"change {change!r} uses schema {used!r}, not {schema.NAME!r}; start a new change"]
    return []


def evidence_problems(project, change, step):
    """The previous step's `--post` must have recorded a passing result."""
    record = evidence.path(project, change, step)
    if not record.is_file():
        return [f"no evidence for step {step}; run `openpowers {step} --change {change} --post`"]
    if not json.loads(record.read_text()).get("pass"):
        return [f"step {step} did not pass; fix it and run `openpowers {step} --change {change} --post`"]
    return []


def fresh_review_problems(project, change, verdict):
    """spec-review passed, nothing it reviewed has changed since, and spec-review.md gives `verdict`.

    The verdict is read from spec-review.md itself, never from the evidence record.
    """
    problems = evidence_problems(project, change, "spec-review")
    if problems:
        return problems
    record = json.loads(evidence.path(project, change, "spec-review").read_text())
    problems = [
        f"{name} changed after spec-review; run `openpowers spec-review --change {change} --pre` again"
        for name in evidence.changed_files(project, record)
    ]
    if problems:
        return problems
    found = spec_review.verdict((change_dir(project, change) / "spec-review.md").read_text())
    if found != verdict:
        return [f"spec-review verdict is {found}, this step needs {verdict}"]
    return []


def grill_problems(project, change):
    """Format check of grill.md, and the file it checked."""
    grill_file = change_dir(project, change) / "grill.md"
    if not grill_file.is_file():
        return [f"{grill_file.relative_to(project)} not found"], [grill_file]
    return [f"grill.md: {p}" for p in grill.check(grill_file.read_text())], [grill_file]


def finish(step, when, problems, record=None):
    """Print the gate result and return the exit code."""
    for problem in problems:
        print(f"error: {problem}", file=sys.stderr)
    line = f"{step} --{when} {'failed' if problems else 'passed'}"
    print(f"{line}; evidence {record}" if record else line)
    return 1 if problems else 0


def step_paths(project, change):
    """What a step commits: the change and its evidence (ADR-0027)."""
    return [change_dir(project, change), evidence.path(project, change, "x").parent]


def record_step(project, change, step, problems, files, paths=None, **extra):
    """Record the gate result and, when it passed, commit the step (ADR-0027). Return (problems, record)."""
    record = evidence.write(project, change, step, problems, files, **extra)
    if problems:
        return problems, record
    try:
        problem, lines = history.commit(project, change, step, paths or step_paths(project, change))
    except history.HistoryError as error:
        problem, lines = str(error), []
    for line in lines:
        print(line)
    if problem:
        problems = [problem]
        record = evidence.write(project, change, step, problems, files, **extra)
    return problems, record


# Grill method -> the skill the agent interviews with, and how to get it when it is missing (ADR-0025).
METHOD_SKILLS = {
    "grilling": ("grilling", "install it: npx skills@latest add mattpocock/skills --skill grilling -a universal -g -y, or pick another method"),
    "brainstorming": (brainstorming.NAME, "run `openpowers init`"),
    "explore": ("openspec-explore", "run `openpowers init`"),
}


def method_problems(project, method):
    """The skill of the grill method is installed."""
    name, fix = METHOD_SKILLS[method]
    if skills.find_skill(name, project, Path.home()) is None:
        return [f"skill {name} for method {method} not found; {fix}"]
    return []


def grill_pre(project, change, method):
    """The project is initialized and the method's skill installed; create the change on the openpowers
    schema if it does not exist, and record the method grill.md must name."""
    problems = project_problems(project) or method_problems(project, method)
    if not problems:
        try:
            problems, lines = history.enter_branch(project, change)
        except history.HistoryError as error:
            problems, lines = [str(error)], []
        for line in lines:
            print(line)
    if not problems and change_dir(project, change).is_dir():
        problems = change_problems(project, change)
    elif not problems:
        created = subprocess.run(
            ["openspec", "new", "change", change, "--schema", schema.NAME],
            cwd=project, stdin=subprocess.DEVNULL, capture_output=True, text=True,
        )
        if created.returncode != 0:
            problems = [f"openspec new change failed: {(created.stderr or created.stdout).strip()}"]
        else:
            print(f"ok: created change {change}")
    if problems:
        return finish("grill", "pre", problems)
    record = evidence.write(project, change, "grill-pre", [], [], method=method)
    code = finish("grill", "pre", [], record)
    skill = METHOD_SKILLS[method][0]
    source = " and write the design doc to brainstorm.md" if method == "brainstorming" else ""
    print(f"next: interview the user with the {skill} skill{source}, then write openspec/changes/{change}/grill.md "
          f"(template: `openspec instructions grill --change {change} --json`)")
    return code


def method_record_problems(project, change, text):
    """grill.md names the method `--pre` recorded; with brainstorming, every entry quotes brainstorm.md."""
    record = evidence.path(project, change, "grill-pre")
    if not record.is_file():
        return [f"no evidence for grill --pre; run `openpowers grill --change {change} --pre --method <method>`"]
    expected = json.loads(record.read_text()).get("method")
    found = grill.method(text)
    if found is None:
        return []  # the format check already reports a bad `## Method`
    if found != expected:
        return [f"grill.md: `## Method` is {found}, but grill --pre was run with --method {expected}"]
    if found != "brainstorming":
        return []
    source = change_dir(project, change) / "brainstorm.md"
    if not source.is_file():
        return [f"{source.relative_to(project)} not found; the brainstorming method writes the design doc there"]
    return [f"grill.md: {p}" for p in grill.quote_problems(text, source.read_text())]


def grill_post(project, change):
    problems = change_problems(project, change)
    if problems:
        return finish("grill", "post", problems)
    problems, files = grill_problems(project, change)
    if files[0].is_file():
        problems += method_record_problems(project, change, files[0].read_text())
        files.append(change_dir(project, change) / "brainstorm.md")
    return finish("grill", "post", *record_step(project, change, "grill", problems, files))


def propose_pre(project, change):
    """grill passed, and grill.md still passes now (it may have been edited since)."""
    problems = project_problems(project) or change_problems(project, change)
    if not problems:
        problems = evidence_problems(project, change, "grill") or grill_problems(project, change)[0]
    code = finish("propose", "pre", problems)
    if code == 0:
        print(f"next: run openspec-propose for change {change}")
    return code


def openspec_json(project, *args):
    """Run an openspec command with --json; return (data, problem)."""
    result = subprocess.run(
        ["openspec", *args, "--json"], cwd=project, stdin=subprocess.DEVNULL, capture_output=True, text=True
    )
    try:
        return json.loads(result.stdout), None
    except ValueError:
        return None, f"`openspec {' '.join(args)}` failed: {(result.stderr or result.stdout).strip()}"


def spec_problems(project, change):
    """Every artifact done, `openspec validate` clean, traceability intact. Return (problems, files)."""
    directory = change_dir(project, change)
    problems = []

    status, error = openspec_json(project, "status", "--change", change)
    if error:
        problems.append(error)
    else:
        problems += [
            f"artifact {a['id']} is {a['status']}, not done" for a in status["artifacts"] if a["status"] != "done"
        ]

    report, error = openspec_json(project, "validate", change)
    if error:
        problems.append(error)
    else:
        for item in report["items"]:
            problems += [f"openspec validate: {i['message']}" for i in item["issues"] if i["level"] == "ERROR"]

    problems += trace.check(directory).problems
    files = [directory / name for name in ("grill.md", "proposal.md", "design.md")]
    files += sorted((directory / "specs").glob("**/spec.md"))
    return problems, files


def propose_post(project, change):
    problems = change_problems(project, change)
    if problems:
        return finish("propose", "post", problems)
    problems, files = spec_problems(project, change)
    return finish("propose", "post", *record_step(project, change, "propose", problems, files))


def review_inputs(project, change):
    """The files a spec review reads and must leave unchanged."""
    directory = change_dir(project, change)
    specs = sorted((directory / "specs").glob("**/spec.md"))
    return [directory / "grill.md", directory / "proposal.md", directory / "design.md", *specs]


def snapshot_review(project, change):
    """Start a review: remove the last report, so only a new one can pass, and hash what it reads."""
    (change_dir(project, change) / "spec-review.md").unlink(missing_ok=True)
    return evidence.write(project, change, "spec-review-pre", [], review_inputs(project, change))


def snapshot_problems(project, change):
    """The files the review read are the ones `--pre` hashed: same names, same content."""
    snapshot = evidence.path(project, change, "spec-review-pre")
    if not snapshot.is_file():
        return [f"no review started; run `openpowers spec-review --change {change} --pre` first"]
    record = json.loads(snapshot.read_text())
    now = [str(f.relative_to(project)) for f in review_inputs(project, change) if f.is_file()]
    changed = evidence.changed_files(project, record) + [n for n in now if n not in record["files"]]
    return [
        f"{name} changed since `openpowers spec-review --pre`; a review must not edit the change, "
        f"so undo the edit or run --pre again"
        for name in changed
    ]


def spec_review_prompt(project, change):
    """The reviewer's task: the rubric and report format, the files to read, the traceability table, the builder check."""
    directory = change_dir(project, change)
    files = review_inputs(project, change)
    listing = "\n".join(f"- {f}" for f in files)
    table = "\n".join(
        f"| {label} | {', '.join(ids)} |" for label, ids in trace.check(directory).links.items()
    )
    builder_check = superpowers.builder_check_prompt(
        project, Path.home(), "software engineer", f"these files of the openspec change `{change}`:\n{listing}"
    )
    return f"""# Spec review: {change}

{(schema.TEMPLATES / "prompts" / "spec-review.md").read_text()}
## Files

{listing}

## Traceability

A script already checked that every Requirement cites decisions and every decision is cited.
Check that each Requirement implements the decisions it cites, exactly.

| Requirement | Traces |
|---|---|
{table}

## Builder check

{builder_check}
Every place you would have to guess is a question in spec-review.md.

## Output

Write {directory / "spec-review.md"}. Do not edit any other file.
"""


def spec_review_pre(project, change):
    """propose passed and the change still passes its checks; write the review prompt and start the review."""
    problems = project_problems(project) or change_problems(project, change)
    if not problems:
        problems = evidence_problems(project, change, "propose") or spec_problems(project, change)[0]
    prompt = None
    if not problems:
        try:
            prompt = project / ".openpowers" / "prompts" / change / "spec-review.md"
            text = spec_review_prompt(project, change)
            prompt.parent.mkdir(parents=True, exist_ok=True)
            prompt.write_text(text)
            snapshot_review(project, change)
        except superpowers.SuperpowersError as error:
            problems = [str(error)]
    code = finish("spec-review", "pre", problems)
    if code == 0:
        print(f"next: write spec-review.md by following {prompt}")
    return code


def spec_review_post(project, change):
    """The review left the change as `--pre` found it and spec-review.md has the right format; record it."""
    problems = change_problems(project, change)
    if problems:
        return finish("spec-review", "post", problems)
    directory = change_dir(project, change)
    report = directory / "spec-review.md"
    problems = snapshot_problems(project, change) + grill_problems(project, change)[0]
    if not report.is_file():
        problems.append(f"{report.relative_to(project)} not found")
    elif not problems:
        grill_ids = grill.ids((directory / "grill.md").read_text())
        problems = [f"spec-review.md: {p}" for p in spec_review.check(report.read_text(), grill_ids)]
    verdict = spec_review.verdict(report.read_text()) if report.is_file() and not problems else None
    files = [directory / name for name in ("grill.md", "proposal.md", "design.md")]
    files += sorted((directory / "specs").glob("**/spec.md")) + [report]
    grill_ids = grill.ids((directory / "grill.md").read_text()) if not problems else None
    problems, record = record_step(
        project, change, "spec-review", problems, files, verdict=verdict, grill_ids=grill_ids
    )
    code = finish("spec-review", "post", problems, record)
    if code == 0:
        step = "plan" if verdict == "PASS" else "update-change"
        print(f"verdict: {verdict}\nnext: openpowers {step} --change {change} --pre")
    return code


def update_change_pre(project, change):
    """The latest spec-review asked for changes, and it still describes the current files."""
    problems = project_problems(project) or change_problems(project, change)
    if not problems:
        problems = fresh_review_problems(project, change, "CHANGES_REQUIRED")
    code = finish("update-change", "pre", problems)
    if code == 0:
        report = change_dir(project, change) / "spec-review.md"
        print(f"next: run openspec-update-change for change {change} to apply {report}; "
              "the user's answers to its questions become new decisions in grill.md")
    return code


def answer_problems(project, change):
    """grill.md entries added since spec-review each end with the review item they answer, `(F<n>)` or
    `(Q<n>)`; entries the review saw are all still there."""
    record = json.loads(evidence.path(project, change, "spec-review").read_text())
    before = record.get("grill_ids") or []
    directory = change_dir(project, change)
    now = grill.entries((directory / "grill.md").read_text())
    items = spec_review.item_ids((directory / "spec-review.md").read_text())
    problems = [f"grill.md: {i} was removed; never remove or renumber entries" for i in before if i not in now]
    for i, text in now.items():
        if i in before:
            continue
        answer = re.search(r"\(([FQ]\d+)\)$", text)
        if not answer:
            problems.append(f"grill.md: new entry {i} must end with the review item it answers, like (F1) or (Q1)")
        elif answer.group(1) not in items:
            problems.append(f"grill.md: {i} answers {answer.group(1)}, which is not in spec-review.md")
    return problems


def update_change_post(project, change):
    """The updated change is complete, valid and fully traced again; new decisions answer the review."""
    problems = change_problems(project, change) or evidence_problems(project, change, "spec-review")
    if problems:
        return finish("update-change", "post", problems)
    problems, files = spec_problems(project, change)
    if not any(p.startswith("grill.md:") for p in problems):
        problems += answer_problems(project, change)
    code = finish("update-change", "post", *record_step(project, change, "update-change", problems, files))
    if code == 0:
        print(f"next: openpowers spec-review --change {change} --pre")
    return code


def plan_pre(project, change):
    """The latest spec-review passed and still describes the current change, which still passes its checks."""
    problems = project_problems(project) or change_problems(project, change)
    if not problems:
        problems = fresh_review_problems(project, change, "PASS") or spec_problems(project, change)[0]
    code = finish("plan", "pre", problems)
    if code == 0:
        directory = change_dir(project, change)
        print(f"next: run superpowers writing-plans for the spec in {directory} "
              f"and save the plan to {directory / 'plan.md'}")
    return code


def plan_post(project, change):
    """plan.md exists, points at this change and every Requirement reaches a task; specs untouched."""
    problems = change_problems(project, change)
    if problems:
        return finish("plan", "post", problems)
    directory = change_dir(project, change)
    plan_file = directory / "plan.md"
    problems = fresh_review_problems(project, change, "PASS")
    if not plan_file.is_file():
        problems.append(f"{plan_file.relative_to(project)} not found")
    else:
        names = trace.requirement_names(directory)
        relative = str(directory.relative_to(project))
        problems += [f"plan.md: {p}" for p in plan.check(plan_file.read_text(), relative, names)]
    files = [plan_file, *sorted((directory / "specs").glob("**/spec.md"))]
    code = finish("plan", "post", *record_step(project, change, "plan", problems, files))
    if code == 0:
        print(f"next: openpowers apply --change {change} --pre")
    return code


def branch_problems(project):
    """Implementation happens on a feature branch of the current checkout (ADR-0018)."""
    result = subprocess.run(
        ["git", "branch", "--show-current"], cwd=project, stdin=subprocess.DEVNULL, capture_output=True, text=True
    )
    if result.returncode != 0:
        return ["not a git repository; apply needs one"]
    branch = result.stdout.strip()
    if not branch:
        return ["HEAD is detached; check out a feature branch"]
    if branch in ("main", "master"):
        return [f"on branch {branch}; create a feature branch first, like `git switch -c <change>`"]
    return []


def fresh_plan_problems(project, change):
    """plan passed, plan.md and the specs are unchanged since, and plan.md still passes its check."""
    problems = evidence_problems(project, change, "plan")
    if problems:
        return problems
    record = json.loads(evidence.path(project, change, "plan").read_text())
    problems = [
        f"{name} changed after plan; run `openpowers plan --change {change} --pre` again"
        for name in evidence.changed_files(project, record)
    ]
    if problems:
        return problems
    directory = change_dir(project, change)
    relative = str(directory.relative_to(project))
    names = trace.requirement_names(directory)
    return [f"plan.md: {p}" for p in plan.check((directory / "plan.md").read_text(), relative, names)]


def apply_pre(project, change):
    """A fresh plan of a still-passing review, and a feature branch to build it on."""
    problems = project_problems(project) or change_problems(project, change)
    if not problems:
        problems = fresh_review_problems(project, change, "PASS") or fresh_plan_problems(project, change)
    if not problems:
        problems = branch_problems(project)
    code = finish("apply", "pre", problems)
    if code == 0:
        directory = change_dir(project, change)
        print(f"next: run superpowers subagent-driven-development on {directory / 'plan.md'} in this checkout; "
              f"copy progress.md to {directory / 'apply-ledger.md'} and task reports to "
              f"{directory / tdd.DIRECTORY} before running apply --post")
    return code


TEST_TIMEOUT = 30 * 60
OUTPUT_TAIL = 20


def run_tests(project, command):
    """Run the plan's test command from the project root. Return (exit code, last lines of output)."""
    try:
        result = subprocess.run(
            command, shell=True, cwd=project, stdin=subprocess.DEVNULL,
            capture_output=True, text=True, timeout=TEST_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return None, f"timed out after {TEST_TIMEOUT} seconds"
    tail = "\n".join((result.stdout + result.stderr).strip().splitlines()[-OUTPUT_TAIL:])
    return result.returncode, tail


def apply_post(project, change):
    """Every task has ledger and test-first evidence, and the plan's tests pass."""
    problems = change_problems(project, change)
    if problems:
        return finish("apply", "post", problems)
    directory = change_dir(project, change)
    ledger_file = directory / "apply-ledger.md"
    problems = fresh_plan_problems(project, change)
    tests = {"command": None, "exit": None}
    files = [directory / "plan.md", ledger_file]
    if not problems:
        plan_text = (directory / "plan.md").read_text()
        task_ids = plan.tasks(plan_text)
        reports = directory / tdd.DIRECTORY
        if not ledger_file.is_file():
            problems.append(f"{ledger_file.relative_to(project)} not found; copy the SDD progress.md there")
        else:
            problems += [f"apply-ledger.md: {p}" for p in ledger.check(ledger_file.read_text(), task_ids, project)]
        problems += tdd.check(reports, task_ids)
        files.extend(reports / tdd.report_name(task) for task in task_ids)
        tests["command"] = plan.test_command(plan_text)
        tests["exit"], output = run_tests(project, tests["command"])
        if tests["exit"] != 0:
            problems.append(f"test command `{tests['command']}` failed ({tests['exit']}):\n{output}")
    code = finish("apply", "post", *record_step(project, change, "apply", problems, files, tests=tests))
    if code == 0:
        print(f"next: openpowers archive --change {change} --pre")
    return code


def fresh_apply_problems(project, change):
    """Apply passed and its evidence files are unchanged (tests are not rerun)."""
    problems = evidence_problems(project, change, "apply")
    if problems:
        return problems
    record = json.loads(evidence.path(project, change, "apply").read_text())
    return [
        f"{name} changed after apply; run `openpowers apply --change {change} --post` again"
        for name in evidence.changed_files(project, record)
    ]


def archive_pre(project, change):
    """A fresh apply of a fresh plan of a still-passing review."""
    problems = project_problems(project) or change_problems(project, change)
    if not problems:
        problems = (
            fresh_review_problems(project, change, "PASS")
            or fresh_plan_problems(project, change)
            or fresh_apply_problems(project, change)
        )
    code = finish("archive", "pre", problems)
    if code == 0:
        print(f"next: run openspec-archive-change for {change}")
    return code


# Files openpowers adds to a change; they must be archived with it (ADR-0008).
ARCHIVED_FILES = ("grill.md", "spec-review.md", "plan.md", "apply-ledger.md")


def archived_dir(project, change):
    """The newest `openspec/changes/archive/<date>-<change>` folder, or None."""
    found = sorted(
        d for d in (project / "openspec" / "changes" / "archive").glob(f"*-{change}")
        if re.fullmatch(rf"\d{{4}}-\d{{2}}-\d{{2}}-{re.escape(change)}", d.name)
    )
    return found[-1] if found else None


def archive_post(project, change):
    """The change moved to the archive with every openpowers file; Traces stripped from the main specs."""
    problems = project_problems(project)
    if not problems and change_dir(project, change).is_dir():
        problems = [f"change {change!r} is not archived yet; run openspec-archive-change"]
    archived = None if problems else archived_dir(project, change)
    if not problems and archived is None:
        problems = [f"no archived change {change!r} under openspec/changes/archive"]
    if not problems and change_schema(archived) != schema.NAME:
        problems = [f"archived change {change!r} does not use schema {schema.NAME!r}"]
    if not problems:
        problems = evidence_problems(project, change, "apply")
    stripped = {}
    if not problems:
        problems = [f"{archived.relative_to(project) / name} not found" for name in ARCHIVED_FILES
                    if not (archived / name).is_file()]
        record = json.loads(evidence.path(project, change, "apply").read_text())
        report_directory = (change_dir(project, change) / tdd.DIRECTORY).relative_to(project)
        archived_reports = {
            str(archived.relative_to(project) / tdd.DIRECTORY / Path(name).name): digest
            for name, digest in record["files"].items()
            if Path(name).parent == report_directory
        }
        problems += [f"{name} missing or changed since apply"
                     for name in evidence.changed_files(project, {"files": archived_reports})]
    if not problems:
        stripped = trace.strip_main_specs(project)
        problems += [f"{name} still has `Traces:` lines" for name in trace.strip_main_specs(project)]
    files = sorted((project / "openspec" / "specs").glob("**/spec.md"))
    archived_as = str(archived.relative_to(project)) if archived else None
    paths = step_paths(project, change) + [project / "openspec" / "specs"] + ([archived] if archived else [])
    problems, record = record_step(
        project, change, "archive", problems, files, paths, archived=archived_as, stripped=stripped
    )
    code = finish("archive", "post", problems, record)
    if code == 0:
        for name, count in stripped.items():
            print(f"ok: removed {count} `Traces:` lines from {name}")
        print("next: review the main specs and open the pull request")
    return code


GATES = {
    ("grill", "pre"): grill_pre,
    ("grill", "post"): grill_post,
    ("propose", "pre"): propose_pre,
    ("propose", "post"): propose_post,
    ("spec-review", "pre"): spec_review_pre,
    ("spec-review", "post"): spec_review_post,
    ("update-change", "pre"): update_change_pre,
    ("update-change", "post"): update_change_post,
    ("plan", "pre"): plan_pre,
    ("plan", "post"): plan_post,
    ("apply", "pre"): apply_pre,
    ("apply", "post"): apply_post,
    ("archive", "pre"): archive_pre,
    ("archive", "post"): archive_post,
}
