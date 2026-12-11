"""Mark the files of a part you send to print as a numbered version, so the exact files you printed can always
be found again, however the design changes later.

    ./venv/bin/python scripts/printed.py <part>                          # list its versions
    ./venv/bin/python scripts/printed.py <part> "PETG Basic, base + plug" # mark what is committed now: <part>/v1, v2...
    ./venv/bin/python scripts/printed.py <part> "note" --at <commit>      # mark an earlier commit instead

A version is a git tag, <part>/v<N>, on the commit that holds the files that went to the slicer. Mark it when
you print, and say in the note what was printed (material, which pieces). `upstream.py backup` copies tags to
your private repo; the starter never gets them (its pre-push check refuses your commits). The files of v1 back,
into the working folder: git checkout <part>/v1 -- parts/<part>
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(*args: str, check: bool = True) -> str:
    out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if check and out.returncode != 0:
        sys.exit(f"git {' '.join(args)} failed:\n{out.stderr.strip()}")
    return out.stdout.strip()


def versions(part: str) -> list[tuple[int, str]]:
    """(N, "<tag> <date> <note>") for each <part>/vN tag, oldest first."""
    rows = git("tag", "-l", f"{part}/v*", "--format=%(refname:short)\t%(creatordate:short)\t%(contents:subject)")
    out = []
    for row in rows.splitlines():
        tag, day, note = (row.split("\t") + ["", ""])[:3]
        m = re.fullmatch(rf"{re.escape(part)}/v(\d+)", tag)
        if m:
            out.append((int(m.group(1)), f"{tag}  {day}  {note}"))
    return sorted(out)


def main() -> int:
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    part, rest = args[0], args[1:]
    at = "HEAD"
    if "--at" in rest:
        i = rest.index("--at")
        if i + 1 >= len(rest):
            sys.exit("--at needs a commit")
        at = rest[i + 1]
        rest = rest[:i] + rest[i + 2:]
    folder = f"parts/{part}"
    if not (ROOT / folder).is_dir():
        sys.exit(f"no part '{part}' (no {folder}/)")
    done = versions(part)
    if not rest:
        print("\n".join(row for _, row in done) if done else f"{part}: no printed versions yet")
        return 0
    note = " ".join(rest).strip()
    sha = git("rev-parse", "--verify", "--quiet", f"{at}^{{commit}}", check=False)
    if not sha:
        sys.exit(f"'{at}' is not a commit")
    if not git("ls-tree", sha, "--", folder):
        sys.exit(f"{folder} is not in commit {sha[:7]}: commit the part first")
    if at == "HEAD" and git("status", "--porcelain", "--", folder):
        sys.exit(f"{folder} has changes that are not committed: commit them first, so the version holds "
                 "the files you printed")
    tag = f"{part}/v{done[-1][0] + 1 if done else 1}"
    git("tag", "-a", tag, "-m", note, sha)
    print(f"marked {git('log', '-1', '--format=%h %s', sha)[:90]}\n  as {tag}: {note}")
    print("back it up: ./venv/bin/python scripts/upstream.py backup")
    return 0


if __name__ == "__main__":
    sys.exit(main())
