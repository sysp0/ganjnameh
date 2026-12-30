#!/usr/bin/env python3
"""Health check for the plugin's own source. Read-only; exits 1 when something needs fixing.

  1. Every skill sits in a bucket, names itself after its folder and says when to use it.
  2. The manifest ships exactly the skills of the buckets that are ready; `in-progress` stays out.
  3. The three manifests and the changelog carry one version; both READMEs and the README of each group link every skill that ships.
  4. The rules a vault gets name every skill that ships and hold no half-space (Hermes drops a file that has one).
  5. No model: no card picks one and no text is written for one. A brain has to outlive the model that runs it.
  6. Nothing personal: no path of one machine, and no word the vault lists under [private] in brain.toml.
"""
import json
import re
import sys

import brain

ENGINE = brain.ENGINE
MODEL = re.compile(r"^\s*[\"']?(?:codex-)?(?:model|reasoning-effort|model_reasoning_effort)[\"']?\s*[:=]\s*[\"']?\w"
                   r"|\b(?:sonnet|opus|haiku|fable|gemini|llama|qwen|deepseek|mistral|grok|kimi|glm|gpt-\d)\b", re.I | re.M)
READY = ("setup", "keep", "learn", "share")
DESCRIPTION_LIMIT = 500  # Hermes shows this much of a description when skills.index_desc_limit allows it
HALF_SPACE = "\u200c"
TEXT = {".md", ".py", ".json", ".toml", ".yaml", ".yml", ""}
IGNORED = {"__pycache__", ".git"}


def skills():
    return sorted(path.parent for path in (ENGINE / "skills").glob("*/*/SKILL.md"))


def main():
    problems = []
    for folder in skills():
        head = (folder / "SKILL.md").read_text(encoding="utf-8").split("---\n", 2)
        meta = head[1] if len(head) > 2 else ""
        name = re.search(r"^name:\s*(.+)$", meta, re.M)
        if not name or name.group(1).strip() != folder.name:
            problems.append(f"skill name does not match its folder  {folder.relative_to(ENGINE)}")
        about = re.search(r"^description:\s*(.*)$", meta, re.M)
        if not about or not re.search(r"\bUse (when|for)\b", about.group(1)[:DESCRIPTION_LIMIT]):
            problems.append(f"skill description has no «Use when» in its first {DESCRIPTION_LIMIT} characters  {folder.relative_to(ENGINE)}")

    ready = [folder for folder in skills() if folder.parent.name in READY]
    manifest = json.loads((ENGINE / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    want = {f"./{folder.relative_to(ENGINE).as_posix()}" for folder in ready}
    listed = set(manifest.get("skills", []))
    problems += [f"skill missing from .claude-plugin/plugin.json: {name}" for name in sorted(want - listed)]
    problems += [f"plugin.json lists a skill that is not ready or not there: {name}" for name in sorted(listed - want)]

    market = json.loads((ENGINE / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    hermes = json.loads((ENGINE / "plugin.json").read_text(encoding="utf-8"))
    versions = {manifest["version"], hermes["version"], *(plugin.get("version") for plugin in market["plugins"])}
    if len(versions) != 1:
        problems.append(f"the manifests carry different versions: {', '.join(map(str, versions))}")

    if f"## {manifest['version']}" not in (ENGINE / "CHANGELOG.md").read_text(encoding="utf-8"):
        problems.append(f"CHANGELOG.md has no section for {manifest['version']}")

    readmes = {name: (ENGINE / name).read_text(encoding="utf-8") for name in ("README.md", "README.fa.md")}
    rules = brain.rules_block()
    for folder in ready:
        group = folder.parent / "README.md"
        if not group.exists() or f"({folder.name}/SKILL.md)" not in group.read_text(encoding="utf-8"):
            problems.append(f"skills/{folder.parent.name}/README.md does not link the skill {folder.name}")
        problems += [f"{name} does not link the skill {folder.name}" for name, text in readmes.items() if f"/{folder.name}/SKILL.md" not in text]
        if f"`{folder.name}`" not in rules:
            problems.append(f"template/AGENTS.md does not name the skill `{folder.name}` between its brain:rules lines")
    if HALF_SPACE in (ENGINE / "template" / "AGENTS.md").read_text(encoding="utf-8"):
        problems.append("template/AGENTS.md holds a half-space (U+200C); Hermes would not load the file")

    for path in [*(ENGINE / "agents").glob("*.md"), *(ENGINE / "skills").rglob("*.md"), *(ENGINE / "template").rglob("*"), *(ENGINE / "templates").glob("*")]:
        found = MODEL.search(path.read_text(encoding="utf-8")) if path.is_file() and path.suffix in TEXT and "__pycache__" not in path.parts else None
        if found:
            problems.append(f"tied to one model: «{found.group(0).strip()}»  {path.relative_to(ENGINE)}")

    private = [word for word in brain.setting("private", "words", []) if word]
    for path in sorted(ENGINE.rglob("*")):
        if not path.is_file() or path.suffix not in TEXT or IGNORED & set(path.parts):
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            found = [word for word in private if brain.fold(word) in brain.fold(line)] + re.findall(r"/opt/\w+|/home/\w+", line)
            if found:
                problems.append(f"personal: «{found[0]}»  {path.relative_to(ENGINE)}:{number}")

    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)" if problems else "plugin ok")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
