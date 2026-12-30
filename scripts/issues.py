"""The task list as issues of a private GitHub or GitLab project, for an owner who wants to see their tasks there.

`[tasks] where = "github:me/tasks"` or `"gitlab:group/project"` in brain.toml; `brain.py task where --to …` writes it.
The commands and the sentences stay the same. `gh` or `glab` does the talking, signed in as the owner; this file holds
no key. An issue holds one task: its sentence, its dates and the path of the note it came from, never the note itself.
Only issues with the label `brain` are tasks, so a project that has other issues keeps them. Issue 4 is called I4, so
that a T4 in an older note never means it.
"""
import json
import re
import shutil
import subprocess
from urllib.parse import quote, unquote

LABEL, IDEA_LABEL = "brain", "idea"
TOOLS = {"github": "gh", "gitlab": "glab"}
META = re.compile(r"^مغز: (.+)$", re.M)  # the one line of an issue that this file writes and reads
DUE = re.compile(r"تا (\d{4}-\d{2}-\d{2})")
PAGE = 100


class Unreachable(Exception):
    """The project gave no answer; the text says why, for the owner."""


class IssueTasks:
    def __init__(self, host, project):
        self.host, self.project, self.place = host, project, f"{host}:{project}"
        self.github = host == "github"
        self.root = f"repos/{project}" if self.github else f"projects/{quote(project, safe='')}"
        self.known_private = False

    def call(self, path="", method="GET", fields=()):
        tool = TOOLS[self.host]
        if not shutil.which(tool):
            raise Unreachable(f"`{tool}` is not installed here")
        command = [tool, "api", self.root + path, "--method", method]
        for key, value in fields:
            command += ["-f", f"{key}={value}"]
        try:
            run = subprocess.run(command, capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired:
            raise Unreachable("no answer within a minute") from None
        if run.returncode:
            raise Unreachable((run.stderr.strip() or run.stdout.strip() or "no answer").splitlines()[0][:200])
        return json.loads(run.stdout) if run.stdout.strip() else {}

    def ready(self):
        """Raises unless the project can be reached and only its members can read it."""
        about = self.call()
        if about.get("visibility", "private" if about.get("private") else "public") != "private":  # an internal one is open to a whole company
            raise Unreachable("it is not a private project, so other people could read the tasks. Choose or make a private one")
        self.known_private = True

    def rows(self, idea, opened):
        """[(number, section, task)] of the open issues; `idea` and `opened` are the names of the two sections."""
        found, page = [], 1
        while True:
            batch = self.call(f"/issues?state={'open' if self.github else 'opened'}&labels={LABEL}&per_page={PAGE}&page={page}")
            for issue in batch:
                if "pull_request" in issue:
                    continue
                labels = [label["name"] if isinstance(label, dict) else label for label in issue["labels"]]
                line = META.search(issue.get("body") or issue.get("description") or "")
                number = issue["number"] if self.github else issue["iid"]
                found.append((number, idea if IDEA_LABEL in labels else opened, {
                    "id": f"I{number}", "text": issue["title"], "meta": line.group(1).strip() if line else self.host,
                    "date": issue["created_at"][:10], "url": issue.get("html_url") or issue.get("web_url")}))
            if len(batch) < PAGE:
                return found
            page += 1

    def source(self, note, title):
        return f"از {title} ({note})"

    def adopt(self, meta):
        """The meta of a task that comes from the file: a link works only inside the vault, so its path is written out."""
        return re.sub(r"\[([^\]]+)\]\(([^()]+)\)", lambda found: f"{found[1]} (Brain/work/{unquote(found[2])})", meta)

    def body(self, meta):
        due = DUE.search(meta)
        fields = [("body" if self.github else "description", f"مغز: {meta}")]
        return fields if self.github else [*fields, ("due_date", due.group(1) if due else "")]

    def add(self, text, meta, idea=False):
        if not self.known_private:
            self.ready()
        labels = [LABEL, IDEA_LABEL] if idea else [LABEL]
        named = [("labels[]", label) for label in labels] if self.github else [("labels", ",".join(labels))]
        made = self.call("/issues", "POST", [("title", text), *self.body(meta), *named])
        return f"I{made['number'] if self.github else made['iid']}", made.get("html_url") or made.get("web_url")

    def close(self, number, says, dropped=False):
        if self.github:
            self.call(f"/issues/{number}/comments", "POST", [("body", says)])
            self.call(f"/issues/{number}", "PATCH", [("state", "closed"), ("state_reason", "not_planned" if dropped else "completed")])
        else:
            self.call(f"/issues/{number}/notes", "POST", [("body", says)])
            self.call(f"/issues/{number}", "PUT", [("state_event", "close")])

    def start(self, number):
        if self.github:
            self.call(f"/issues/{number}/labels/{IDEA_LABEL}", "DELETE")
        else:
            self.call(f"/issues/{number}", "PUT", [("remove_labels", IDEA_LABEL)])

    def later(self, number, meta):
        self.call(f"/issues/{number}", "PATCH" if self.github else "PUT", self.body(meta))
