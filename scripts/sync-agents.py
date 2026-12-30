#!/usr/bin/env python3
"""Write the plugin's agents into the vault for Codex (.codex/agents/*.toml), which takes no agents from a plugin.

No model is named: an agent works with the model its owner uses, today's or any later one.

Run after editing an agent, from the vault:  python3 plugin/scripts/sync-agents.py
Check for drift only:                        … --check
"""
import json
import sys
from pathlib import Path

import brain  # scripts/brain.py, beside this file

ROOT = brain.ROOT
SRC = brain.ENGINE / "agents"
OUT = ROOT / ".codex" / "agents"


def parse(path):
    text = path.read_text(encoding="utf-8")
    _, head, body = text.split("---\n", 2)
    meta = dict(line.split(":", 1) for line in head.strip().splitlines())
    return {k.strip(): v.strip() for k, v in meta.items()}, body.strip()


def to_toml(meta, body):
    if "'''" in body:
        sys.exit("agent body must not contain ''' (TOML literal string delimiter)")
    lines = [
        # Codex role names use underscores; the shared file name uses hyphens.
        f"name = {json.dumps(meta['name'].replace('-', '_'))}",
        f"description = {json.dumps(meta['description'], ensure_ascii=False)}",
    ]
    lines.append(f"developer_instructions = '''\n{body}\n'''")
    return "# Generated from the plugin's agents/ by sync-agents.py; edit the source, not this file.\n" + "\n".join(lines) + "\n"


def main():
    check = "--check" in sys.argv
    stale = []
    for src in sorted(SRC.glob("*.md")):
        target = OUT / f"{src.stem}.toml"
        want = to_toml(*parse(src))
        if target.exists() and target.read_text(encoding="utf-8") == want:
            continue
        stale.append(target.relative_to(ROOT))
        if not check:
            OUT.mkdir(parents=True, exist_ok=True)
            target.write_text(want, encoding="utf-8")
    for p in stale:
        print(("stale: " if check else "wrote: ") + str(p))
    sys.exit(1 if check and stale else 0)


if __name__ == "__main__":
    main()
