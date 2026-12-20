"""Build a deterministic, standalone skill archive without local project data."""
import argparse
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/workflow-coach"
FILES = ("SKILL.md", "agents/openai.yaml", "references/coaching.md",
         "references/project.md", "references/kickoff.md", "scripts/coach.py",
         "scripts/manage.py", "install.cmd", "uninstall.cmd")
DEFAULT = ROOT / "dist/workflow-coach-0.1.0-alpha.7.zip"


def build(dest):
    entries = {}
    for rel in FILES:
        src = SKILL / rel
        if src.resolve() != src.absolute() or not src.is_file():
            raise ValueError(f"Missing or redirected package file: {rel}")
        entries["workflow-coach/" + rel] = src.read_bytes()
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        with ZipFile(dest) as old:
            if old.namelist() == list(entries) and all(old.read(k) == v for k, v in entries.items()):
                return
        raise FileExistsError("Package changed. Choose a new file using --out.")
    with ZipFile(dest, "x") as archive:
        for key, data in entries.items():
            entry = ZipInfo(key)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED)
    with ZipFile(dest) as archive:
        if archive.testzip() or any(archive.read(k) != v for k, v in entries.items()):
            raise ValueError("Archive verification failed")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT)
    options = parser.parse_args()
    build(options.out)
    print(options.out)
