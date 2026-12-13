"""Build an internal source ZIP from an explicit Git commit; never publish."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
import zipfile

PRIVATE = {"released-private", "private-resources", "resource-imports", "backups", "data", "node_modules", ".git", "__pycache__"}
BLOCKED = {".zip", ".pdf", ".mp3", ".wav", ".ogg", ".m4a", ".flac", ".aac", ".7z", ".rar", ".dump", ".sqlite", ".sqlite3", ".db", ".tar", ".gz", ".bz2", ".xz", ".pem", ".key", ".crt", ".pfx", ".p12", ".gguf", ".onnx", ".safetensors", ".docx", ".xlsx", ".png", ".jpg", ".jpeg", ".sql"}
PREFIX = "ppddand-simu/"

def git(*args):
    return subprocess.check_output(["git", *args])

def digest(data):
    return hashlib.sha256(data).hexdigest()

def validate_path(name):
    parts = name.split("/")
    p = PurePosixPath(name.lower())
    if not name or "\\" in name or ":" in name or any(x in {"", ".", ".."} for x in parts):
        raise ValueError("Unsafe path: " + repr(name))
    # Reject Windows device aliases and names that normalize on extraction.
    for part in parts:
        stem = part.split(".", 1)[0].rstrip(" ").upper()
        if (part.endswith((" ", ".")) or any(ord(c) < 32 or ord(c) == 127 or c in '<>"|?*' for c in part)
                or stem in {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
                or re.fullmatch(r"(COM|LPT)[1-9¹²³]", stem)):
            raise ValueError("Nonportable path: " + repr(name))
    if PRIVATE.intersection(p.parts) or p.suffix in BLOCKED:
        raise ValueError("Restricted path: " + name)
    if any(x.startswith(".env") and x != ".env.example" for x in p.parts):
        raise ValueError("Environment secret path: " + name)

def build(commit, output):
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("An exact lowercase 40-character commit SHA is required")
    if git("rev-parse", "--verify", commit + "^{commit}").decode().strip() != commit:
        raise ValueError("Commit mismatch")
    expected = {}
    seen = set()
    for entry in git("ls-tree", "-r", "-z", commit).split(b"\0"):
        if not entry:
            continue
        meta, raw_path = entry.split(b"\t", 1)
        mode, kind, oid = meta.decode().split()
        path = raw_path.decode("utf-8")
        validate_path(path)
        if path.casefold() in seen or kind != "blob" or mode not in {"100644", "100755"}:
            raise ValueError("Unsupported or colliding path: " + path)
        seen.add(path.casefold())
        expected[path] = oid
    if not {"LICENSE", "THIRD_PARTY_NOTICES.md", "README.md", "compose.yml", ".env.example"}.issubset(expected):
        raise ValueError("Required source files missing")
    output = output.resolve()
    root = Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve()
    if output == root or root in output.parents:
        raise ValueError("Use a new output directory outside the repository")
    if output.exists():
        raise FileExistsError("Output directory already exists")
    output.mkdir(parents=False, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=output) as temp:
        archive = Path(temp) / "source.zip"
        archive2 = Path(temp) / "repeat.zip"
        for target in (archive, archive2):
            git("archive", "--format=zip", "--prefix=" + PREFIX, "--output=" + str(target), commit)
        if digest(archive.read_bytes()) != digest(archive2.read_bytes()):
            raise ValueError("Repeated archive hashes differ")
        files = []
        actual = set()
        with zipfile.ZipFile(archive) as z:
            for info in z.infolist():
                if not info.filename.startswith(PREFIX):
                    raise ValueError("Unexpected archive prefix")
                path = info.filename[len(PREFIX):]
                if info.is_dir():
                    if path:
                        validate_path(path.rstrip("/"))
                    continue
                validate_path(path)
                if path in actual or path not in expected:
                    raise ValueError("Unexpected archive member: " + path)
                actual.add(path)
                data = z.read(info)
                if data != git("cat-file", "blob", expected[path]):
                    raise ValueError("Archive content differs from Git: " + path)
                files.append({"path": path, "size": len(data), "sha256": digest(data)})
        if actual != set(expected):
            raise ValueError("Archive does not match tracked source tree")
        name = "ppddand-simu-" + commit[:12] + "-source.zip"
        sha = digest(archive.read_bytes())
        manifest = {"status": "internal_unapproved", "commit": commit, "git": git("--version").decode().strip(), "archive": name, "sha256": sha, "files": sorted(files, key=lambda x: x["path"]), "limitations": "Path and byte integrity checks only; content, rights, history and acceptance review still required."}
        (output / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
        (output / "SHA256SUMS").write_text(sha + "  " + name + "\n", encoding="ascii")
        archive.replace(output / name)
    print("Internal archive prepared:", output / name)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    build(args.commit, args.output)
