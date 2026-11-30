from pathlib import Path
import re
import subprocess

root = Path.cwd()
subprocess.run(["git", "fetch", "origin", "main"], check=True)
base = subprocess.check_output(["git", "merge-base", "HEAD", "origin/main"], text=True).strip()
changed = subprocess.check_output(
    ["git", "diff", "--name-only", base, "HEAD", "--", "*.py"], text=True
).splitlines()
changed = [p for p in changed if not p.startswith(".github/")]

utils = "luffy/deepscaler/utils.py"
protocol = "luffy/verl/verl/protocol.py"
assert set(changed) == {utils, protocol}, changed

expected = {
    utils: [
        (45, "Add logging for API calls and errors"),
        (46, "Support batch processing for multiple prompts"),
        (47, "Add timeout configuration for API calls"),
        (107, "Implement Vertex AI initialization and authentication"),
        (108, "Configure safety settings for content generation"),
        (109, "Set up GenerativeModel with proper system instructions"),
        (110, "Implement retry logic with exponential backoff"),
        (111, "Add comprehensive error handling for API access issues"),
        (112, "Handle rate limiting and quota management"),
        (113, "Implement response validation and text extraction"),
        (114, "Add support for different generation configurations"),
    ],
    protocol: [
        (114, "Optimize memory usage during tensor reshaping"),
        (115, "Add support for different tensor types and shapes"),
        (136, "Optimize tensor view operations for performance"),
        (137, "Add error handling for invalid batch dimensions"),
        (169, "(zhangchi.usc1992) add consistency check"),
        (265, "we can actually lift this restriction if needed"),
        (351, "(zhangchi.usc1992) whether to copy"),
    ],
}

todo_re = re.compile(r"^\s*#\s*TODO\b")
found = {}
for path in changed:
    entries = []
    for line_number, line in enumerate((root / path).read_text().splitlines(), 1):
        match = todo_re.match(line)
        if not match:
            continue
        text = line[match.end():].strip()
        if text.startswith(":"):
            text = text[1:].strip()
        entries.append((line_number, text))
    found[path] = entries
    print(path, entries)

assert found == expected, {p: (found[p], expected[p]) for p in changed if found[p] != expected[p]}

readme = root / "README.md"
lines = readme.read_text().splitlines()
title = "### 📝 Complete TODO List"
title_index = lines.index(title)
end_index = next(i for i in range(title_index + 1, len(lines)) if lines[i].startswith("## "))
item_re = re.compile(r"^- \[ \] \*\*(.+?):(\d+)\*\* - (.*)$")
items = []
for i in range(title_index + 1, end_index):
    match = item_re.match(lines[i])
    if match:
        items.append({
            "path": match.group(1),
            "line": int(match.group(2)),
            "raw": lines[i],
        })

first = next(i for i in range(title_index + 1, end_index) if item_re.match(lines[i]))
last = max(i for i in range(title_index + 1, end_index) if item_re.match(lines[i]))
kept = [item for item in items if item["path"] not in changed]
for path in changed:
    for line_number, text in found[path]:
        kept.append({
            "path": path,
            "line": line_number,
            "raw": f"- [ ] **{path}:{line_number}** - {text}",
        })
kept.sort(key=lambda item: (item["path"], item["line"]))
new_items = [item["raw"] for item in kept]
lines[first:last + 1] = new_items
readme.write_text("\n".join(lines) + "\n")

# Remove the temporary automation in the same commit as the README update.
Path(__file__).unlink()
(root / ".github/workflows/update-readme-todos.yml").unlink()
subprocess.run(["git", "config", "user.name", "GitHub Actions"], check=True)
subprocess.run(["git", "config", "user.email", "actions@github.com"], check=True)
subprocess.run(["git", "add", "-A"], check=True)
subprocess.run(["git", "commit", "-m", "docs: update TODO list for dev changes"], check=True)
subprocess.run(["git", "push", "origin", "HEAD:dev"], check=True)
