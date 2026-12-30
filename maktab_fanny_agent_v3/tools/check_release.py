"""Check deliverables for local state and common credential formats."""

import io
from pathlib import Path
import re
import sys
import zipfile

STATE = {
    ".env",
    ".access_token",
    "agent_assignments.json",
    ".erth_sessions.json",
    "uploads",
    "output",
    "__pycache__",
    ".erth-ai",
    ".erth-bridge",
    "node_modules",
    ".venv",
    ".git",
}
SECRET = re.compile(
    rb"(?:sk-[\w-]{25,}|gh[pousr]_[\w]{30,}|github_pat_[\w]{40,}|AIza[\w-]{35}|erth_[\w-]{43}|-----BEGIN (?:RSA |EC )?PRIVATE KEY-----)"
)


def check(stream):
    count = 0
    with zipfile.ZipFile(stream) as z:
        assert z.testzip() is None
        for item in z.infolist():
            p = Path(item.filename)
            if item.is_dir():
                continue
            assert not (
                STATE.intersection(p.parts)
                or p.suffix in {".db", ".sqlite", ".pyc", ".keystore", ".jks"}
            ), p
            raw = z.read(item)
            assert not SECRET.search(raw), p
            if p.name == ".env.example":
                assert not re.search(rb"^[A-Za-z_0-9]+=[^\r\n]+", raw, re.M), p
            if p.suffix == ".zip":
                count += check(io.BytesIO(raw))
            count += 1
    return count


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        print(
            Path(arg).name,
            check(arg),
            "files, zero credential or runtime-state matches",
        )
