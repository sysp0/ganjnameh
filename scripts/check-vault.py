#!/usr/bin/env python3
"""Health check for a second-brain vault. Read-only; exits 1 when something needs fixing.

Run after any edit that adds, moves, or renames a note:  python3 scripts/brain.py check

Checks:
  1. Every relative Markdown link in a .md file points at a file or folder that exists.
  2. Every skill folder has a SKILL.md whose `name:` matches the folder name, whose description says
     when to use it, and which AGENTS.md and system.md (hermes/README.md for Hermes' own) name.
  3. Codex agents (.codex/agents/*.toml) match the plugin's agents.
  4. Every fact line in a facts file carries a source and a date.
  5. Work notes do not link into Brain/personal/.
  6. Goals are complete, every `goals:` tag names a real goal, every topic folder has
     its `kind: topic` page, and the goal maps are up to date.
  7. No note still holds a template's [bracketed placeholder].
  8. The files Hermes loads as context hold none of the invisible characters its scanner blocks.
  9. No fact has outlived its time by more than a week without a review (`brain.py fact review`
     moves it to a waiting list), and the profile card is not older than the goals.
 10. Every topic says what holds today in a board «وضعیت امروز» that is not older than its newest note.
 11. Every task has its number, its source and its date, and the shared rules in AGENTS.md are this version's.
 12. Files and folders carry English names, and the map of titles and files is up to date.
 13. When the vault holds the plugin's own source, that is checked too (check_plugin.py).
"""
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

import board
import connect
import brain  # scripts/brain.py; this folder is on sys.path when the file is run directly

from brain import FENCE, INLINE_CODE, LINK, markdown_files  # shared with `brain.py move`, which rewrites these links

ROOT = brain.ROOT
# A fact line ends with (source، YYYY-MM-DD) or (source، YYYY-MM-DD تا YYYY-MM-DD); see the fact-keeper skill.
FACT_TAIL = re.compile(r"\(.+،\s*\d{4}-\d{2}-\d{2}(?:\s*تا\s*\d{4}-\d{2}-\d{2})?\)\s*$")
# Where each skill folder's skills must be named, so a new skill cannot go unlisted.
SKILL_GUIDES = {".agents/skills": ["AGENTS.md", "Brain/system/system.md"], "hermes/skills": ["hermes/README.md"]}
DESCRIPTION_LIMIT = 500  # Hermes shows this much of a description (skills.index_desc_limit, hermes/README.md)
FACT_FILES = ["Brain/me/facts.md", "Brain/personal/facts.md"]
# Hermes drops the whole of AGENTS.md when it holds one of these (INVISIBLE_CHARS in its
# approval/threat_patterns.py), and warns on SOUL.md. The Persian half-space, U+200C, is one of them.
HERMES_CONTEXT_FILES = ["AGENTS.md", "hermes/SOUL.md"]
HERMES_BLOCKED = set(
    "\u200b\u200c\u200d\u2060\u2062\u2063\u2064\ufeff"
    "\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"
) | set(map(chr, range(0xE0000, 0xE0080)))


def prose_lines(path):
    """Yield (line number, line) outside fenced code blocks, with inline code removed."""
    fenced = False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if FENCE.match(line):
            fenced = not fenced
            continue
        if not fenced:
            yield number, INLINE_CODE.sub("", line)


def check_links():
    problems = []
    for path in markdown_files():
        if brain.ENGINE in path.parents:
            continue  # the plugin looks after its own pages, and its empty vault links to a map that `init` makes
        rel = path.relative_to(ROOT)
        for number, line in prose_lines(path):
            for match in LINK.finditer(line):
                target = match.group(1) or match.group(2)
                if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
                    continue  # web link, mailto, or same-page anchor
                target_path = unquote(target.split("#", 1)[0])
                if not target_path or target_path.startswith("/"):
                    continue  # absolute paths point at code outside the vault
                resolved = (path.parent / target_path).resolve()
                if not resolved.exists():
                    problems.append(f"broken link  {rel}:{number}  ->  {target_path}")
                elif (
                    rel.parts[:2] == ("Brain", "work")
                    and ROOT / "Brain" / "personal" in [resolved, *resolved.parents]
                ):
                    problems.append(f"work note links into personal  {rel}:{number}  ->  {target_path}")
    return problems


def check_skills():
    """Each skill is well formed, says when to open it within what Hermes shows, and is named in its guides."""
    problems = []
    for folder, guides in SKILL_GUIDES.items():
        if not (ROOT / folder).is_dir():
            continue  # the skills come with the plugin; only a vault with skills of its own has these folders
        texts = {guide: (ROOT / guide).read_text(encoding="utf-8") for guide in guides if (ROOT / guide).exists()}
        for skill_dir in sorted(p for p in (ROOT / folder).iterdir() if p.is_dir()):
            skill = skill_dir / "SKILL.md"
            if not skill.exists():
                problems.append(f"skill without SKILL.md  {skill_dir.relative_to(ROOT)}")
                continue
            head = skill.read_text(encoding="utf-8").split("---\n", 2)
            meta = head[1] if len(head) > 2 else ""
            name = re.search(r"^name:\s*(.+)$", meta, re.M)
            if not name or name.group(1).strip() != skill_dir.name:
                problems.append(f"skill name does not match its folder  {skill.relative_to(ROOT)}")
            text = re.search(r"^description:\s*(.*)$", meta, re.M)
            if not text or not re.search(r"\bUse (when|for)\b", text.group(1)[:DESCRIPTION_LIMIT]):
                problems.append(f"skill description has no «Use when» in its first {DESCRIPTION_LIMIT} characters  "
                                f"{skill.relative_to(ROOT)}")
            if (connect.SKILLS / skill_dir.name).is_dir():
                continue  # the owner's own: every tool reads its description, and `skill list` names it
            problems += [f"skill {skill_dir.name} is not named in {guide}" for guide in guides
                         if guide in texts and f"`{skill_dir.name}`" not in texts[guide]]
    return problems


def check_agents():
    if not (ROOT / ".codex" / "agents").is_dir():
        return []
    result = subprocess.run(
        [sys.executable, str(brain.ENGINE / "scripts" / "sync-agents.py"), "--check"],
        capture_output=True, text=True,
    )
    return [f"codex agent out of date  {line.split(': ', 1)[-1]}  (run `brain.py sync`)"
            for line in result.stdout.splitlines() if line.startswith("stale: ")]


def check_facts():
    problems = []
    for name in FACT_FILES:
        path = ROOT / name
        if not path.exists():
            continue
        for number, line in prose_lines(path):
            if line.startswith("- ") and not FACT_TAIL.search(line):
                problems.append(f"fact without (source، date)  {name}:{number}")
    return problems


def check_names():
    """Files and folders carry English names; what lies in an assets/ folder keeps the name it came with."""
    odd = brain.not_english()
    problems = [f"name is not in English letters  {path.relative_to(ROOT)}  (`brain.py rename` lists them; `brain.py move` renames one)"
                for path in odd[:8]]
    return problems + ([f"… and {len(odd) - 8} more names that are not in English letters"] if len(odd) > 8 else [])


def check_goals():
    problems = []
    goals = brain.all_goals()
    for goal in goals.values():
        fields = goal["fields"]
        if fields.get(brain.STATUS) not in brain.STATUSES:
            problems.append(f"goal {goal['id']} needs «{brain.STATUS}» to be one of: {' | '.join(brain.STATUSES)}")
        for name in (brain.WHY, brain.SIGN, brain.RECORDED):
            if not fields.get(name):
                problems.append(f"goal {goal['id']} has no «{name}»")
        if fields.get(brain.STATUS) == brain.ACTIVE and fields.get(brain.PRIORITY) not in ("1", "2", "3"):
            problems.append(f"active goal {goal['id']} needs «{brain.PRIORITY}» 1, 2 or 3")
    for path in brain.notes():
        meta = brain.parse_frontmatter(path.read_text(encoding="utf-8"))
        for goal in brain.as_list(meta.get("goals")) + brain.as_list(meta.get("goals_support")):
            if goal not in goals:
                problems.append(f"unknown goal {goal}  {path.relative_to(ROOT)}")
            elif goal.startswith("P") != (brain.scope_of(path) == "personal"):
                problems.append(f"goal {goal} is on the wrong side (work takes G, personal takes P)  {path.relative_to(ROOT)}")
    for folder in brain.topic_folders():
        if not brain.topic_index(folder):
            problems.append(f"topic folder needs exactly one page with `kind: topic`  {folder.relative_to(ROOT)}")
    for scope, config in brain.SCOPES.items():
        target = config["dir"] / "goal-map.md"
        if brain.load_goals(scope) and (not target.exists()
                                        or target.read_text(encoding="utf-8") != brain.build_map(scope)):
            problems.append(f"goal map out of date  {target.relative_to(ROOT)}  (run scripts/brain.py map)")
    for scope, target in brain.FILE_MAPS.items():
        if target.parent.is_dir() and (not target.exists() or target.read_text(encoding="utf-8") != brain.build_file_map(scope)):
            problems.append(f"file map out of date  {target.relative_to(ROOT)}  (run scripts/brain.py map)")
    return problems


def check_placeholders():
    """A note made by `brain.py new` still holding a template's [bracketed placeholder] is unfinished."""
    placeholders = set()
    for template in sorted(brain.TEMPLATES.glob("TEMPLATE-*.md")):
        body = brain.split_frontmatter(template.read_text(encoding="utf-8"))[1]  # tags in frontmatter are not placeholders
        placeholders.update(re.findall(r"\[[^\]\[]{6,}\](?!\()", body))
    problems = []
    for path in markdown_files():
        if "Brain" not in path.relative_to(ROOT).parts:
            continue
        for number, line in prose_lines(path):
            if any(p in line for p in placeholders):
                problems.append(f"unfilled placeholder  {path.relative_to(ROOT)}:{number}")
    return problems


def check_fact_dates():
    """A fact holds for the time its heading or its own line names; a week past that, the weekly review has not run."""
    problems = []
    for scope in brain.SCOPES:
        path = brain.facts_file(scope)
        late = brain.past_its_time(path.read_text(encoding="utf-8"), slack=7) if path.exists() else []
        if late:
            problems.append(f"{len(late)} fact(s) outlived their time more than a week ago and no review moved them  "
                            f"{path.relative_to(ROOT)}  (run scripts/brain.py fact review{' --scope personal' * (scope == 'personal')})")
    card, goals = (ROOT / "Brain" / "me" / name for name in ("profile.md", "goals.md"))
    updated = lambda path: brain.parse_frontmatter(path.read_text(encoding="utf-8")).get("updated", "")
    if card.exists() and goals.exists() and updated(card) < updated(goals):
        problems.append("the profile card is older than the goals: bring «هدف‌های من» in Brain/me/profile.md in line with "
                        "Brain/me/goals.md, then set its `updated` date")
    return problems


def check_hermes_context():
    """Name each line of a Hermes context file that holds a character Hermes blocks the file for."""
    problems = []
    for name in filter(lambda name: (ROOT / name).exists(), HERMES_CONTEXT_FILES):
        lines = (ROOT / name).read_text(encoding="utf-8-sig").splitlines()  # Hermes also ignores a leading BOM
        for number, line in enumerate(lines, 1):
            for char in sorted(HERMES_BLOCKED.intersection(line)):
                problems.append(f"invisible character U+{ord(char):04X}: Hermes will not load this file "
                                f"(reword the phrase so it needs no half-space)  {name}:{number}")
    return problems


def check_boards():
    """The page of each topic says what holds today, and says it after its newest note was read."""
    problems = []
    for page in filter(None, map(brain.topic_index, brain.topic_folders())):
        topic, found, name = page.parent.name, board.board(page), page.relative_to(ROOT)
        if found is None:
            problems.append(f"topic without «{board.NOW}»  {name}  (`brain.py now set --topic {topic} --text … --from …`)")
            continue
        late = board.behind(page)
        if late:
            problems.append(f"«{board.NOW}» has not taken in {', '.join(str(path.relative_to(ROOT)) for path in late[-3:])}  {name}  (read it, then "
                            f"`brain.py now set --topic {topic} …` or `brain.py now keep --topic {topic}`)")
        problems += [f"board line without (source، date)  {name}:{number + 1}" for number, _, fact in found[1] if not fact]
        if len(found[1]) > board.NOW_LIMIT:
            problems.append(f"the board holds more than {board.NOW_LIMIT} lines  {name}")
    return problems


def check_tasks():
    problems = []
    for scope in brain.SCOPES:
        path = board.task_file(scope)
        for number, line in prose_lines(path) if path.exists() else []:
            if line.startswith("- ") and not board.TASK.match(path.read_text(encoding="utf-8").splitlines()[number - 1]):
                problems.append(f"task line not in the shape `brain.py task add` writes  {path.relative_to(ROOT)}:{number}")
    return problems


def check_experts():
    return [f"the tools do not see this version yet  {name}  (run `brain.py sync`)" for name in dict.fromkeys(connect.out_of_step())]


def check_rules():
    agents = ROOT / "AGENTS.md"
    found = brain.RULES.search(agents.read_text(encoding="utf-8")) if agents.exists() else None
    if not found:
        return ["AGENTS.md has no brain:rules block, so the shared rules are missing (see `brain.py sync`)"]
    return [] if found.group(0) == brain.rules_block() else ["the shared rules in AGENTS.md are not this version's  (run `brain.py sync`)"]


def check_plugin():
    if ROOT not in brain.ENGINE.parents:
        return []
    result = subprocess.run([sys.executable, str(brain.ENGINE / "scripts" / "check_plugin.py")], capture_output=True, text=True)
    return [line for line in (result.stdout + result.stderr).splitlines() if line.strip()] if result.returncode else []


def main():
    problems = (check_links() + check_names() + check_skills() + check_agents() + check_facts()
                + check_goals() + check_placeholders() + check_hermes_context() + check_fact_dates()
                + check_boards() + check_tasks() + check_experts() + check_rules() + check_plugin())
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)" if problems else "vault ok")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
