# A COPY of Kartaan-ERP/tools/prove_cache.py (private repo), loaded by the prover copy beside it for the GitHub proving run (PV1). Changed only with the ERP file; PROVER-SHA256.txt holds the hash of every line below this one.
"""Saved proving results, so a fix round re-proves only what changed (his D1019, PLAN-FASTER-CHECKS option A).

THE RULE THAT KEEPS THE ANSWER THE SAME AS A FULL RUN: a saved result is reused only when EVERYTHING the
run could have read is byte-for-byte the same. For one source file that is: the file, the checks files named
for it, every file those import by a plain relative `require`/`import`, this tool, and the runtimes. If any
file in that set does something this tool cannot follow -- reads a file from disk, runs a program, builds a
path or a module name at run time, imports something from outside the tree -- the set is the WHOLE TREE, so
a result is reused only when nothing at all changed. **Unknown means re-run, never reuse.**

Never saved: a run that hit the time limit (the clock depends on how busy the machine was).
The cache lives in .git/ (never committed, never copied to CI). No .git folder: no cache, full run.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

# Anything here means the file's result can depend on something this tool does not read.
OPAQUE = re.compile(
    r"readFileSync|readFile\b|readdir|existsSync|statSync|child_process|spawn|execSync|execFile|"
    r"fetch\(|process\.cwd|process\.env|__dirname|__filename|\bopen\(|read_text|read_bytes|subprocess|"
    r"os\.walk|os\.environ|glob\(|iterdir|listdir|__file__|importlib|\beval\(|new Function|"
    r"require\(\s*[^'\"\s]|import\(\s*[^'\"\s]|__import__")
JS_IMPORT = re.compile(r"""(?:require\(\s*|import\s+(?:[^'"]*?\s+from\s+)?|import\(\s*|export\s+[^'"]*?\s+from\s+)['"]([^'"]+)['"]""")
PY_IMPORT = re.compile(r"^[ \t]*(?:from[ \t]+([\w.]+)[ \t]+import|import[ \t]+([\w., \t]+))", re.M)
JS_PLAIN_BARE = {"assert", "assert/strict", "path", "util", "events", "test", "os"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tree_files(root, listing):
    return sorted(set(listing))


def _read(root, rel):
    try:
        return (Path(root) / rel).read_bytes()
    except OSError:
        return None


def _resolve_js(root, base, spec):
    if spec.startswith("node:") or spec in JS_PLAIN_BARE:
        return []
    if not spec.startswith("."):
        return None  # something from outside the tree: cannot be followed
    target = (Path(base).parent / spec).as_posix()
    parts = []
    for piece in target.split("/"):
        if piece == "..":
            if parts:
                parts.pop()
        elif piece not in ("", "."):
            parts.append(piece)
    plain = "/".join(parts)
    for cand in (plain, plain + ".js", plain + ".mjs", plain + ".json", plain + "/index.js"):
        if (Path(root) / cand).is_file():
            return [cand]
    return None


def _resolve_py(root, base, module):
    here = Path(base).parent.as_posix()
    top = module.lstrip(".").replace(".", "/")
    found = []
    for folder in (here, ".", "tools"):
        for cand in ("%s/%s.py" % (folder, top), "%s/%s/__init__.py" % (folder, top)):
            cand = cand[2:] if cand.startswith("./") else cand
            if (Path(root) / cand).is_file():
                found.append(cand)
    return found  # none found = standard library as far as this tool can tell


def closure(root, starts):
    """(files followed, opaque?) for these starting files."""
    seen, todo, opaque = set(), list(starts), False
    while todo:
        rel = todo.pop()
        if rel in seen:
            continue
        seen.add(rel)
        data = _read(root, rel)
        if data is None:
            opaque = True
            continue
        text = data.decode("utf-8", "replace")
        if OPAQUE.search(text):
            opaque = True
        if rel.endswith(".py"):
            for a, b in PY_IMPORT.findall(text):
                for name in ([a] if a else [x.strip().split(" ")[0] for x in b.split(",")]):
                    if name:
                        todo += _resolve_py(root, rel, name)
        elif rel.endswith((".js", ".mjs", ".cjs")):
            for spec in JS_IMPORT.findall(text):
                got = _resolve_js(root, rel, spec)
                if got is None:
                    opaque = True
                else:
                    todo += got
        else:
            opaque = True
    return sorted(seen), opaque


def runtimes():
    try:
        node = subprocess.run(["node", "--version"], capture_output=True, text=True, timeout=20).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        node = "no-node"
    return "py%s node%s" % (sys.version.split()[0], node)


class Cache:
    def __init__(self, root, listing, tool_files):
        self.root = Path(root)
        self.listing = tree_files(root, listing)
        git = self.root / ".git"
        self.path = git / "prove_cache.json" if git.is_dir() else None
        self.base = sha((runtimes() + "".join(sha(_read(root, t) or b"") for t in tool_files)).encode())
        self._whole = None
        self.data = {}
        if self.path and self.path.is_file():
            try:
                self.data = json.loads(self.path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                self.data = {}

    def whole_tree(self):
        if self._whole is None:
            self._whole = sha("".join("%s:%s;" % (f, sha(_read(self.root, f) or b"")) for f in self.listing).encode())
        return self._whole

    def fingerprint(self, rel, checks):
        files, opaque = closure(self.root, [rel] + list(checks))
        if opaque:
            return "tree:" + sha((self.base + self.whole_tree()).encode())
        return "set:" + sha((self.base + "".join("%s:%s;" % (f, sha(_read(self.root, f) or b"")) for f in files)).encode())

    @staticmethod
    def _key(ident):
        return json.dumps(ident, sort_keys=True)

    def lookup(self, rel, fp, ident):
        entry = self.data.get(rel)
        if not self.path or not entry or entry.get("fingerprint") != fp:
            return None
        return entry["results"].get(self._key(ident))

    def store(self, rel, fp, results):
        """results: [(ident, verdict, timed_out)] for ALL of this file's jobs in this run."""
        if not self.path:
            return
        entry = self.data.get(rel)
        if not entry or entry.get("fingerprint") != fp:
            entry = {"fingerprint": fp, "results": {}}
        for ident, verdict, timed_out in results:
            if not timed_out:
                entry["results"][self._key(ident)] = verdict
        self.data[rel] = entry

    def save(self):
        if self.path:
            self.path.write_text(json.dumps(self.data), encoding="utf-8")
