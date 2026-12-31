#!/usr/bin/env python3
"""Make a start script that also loads star.jar, from your own copy of the MMI's lsd.sh.

    python3 patch_lsd.py lsd.sh             -> build/lsd.sh
    python3 patch_lsd.py --remove lsd.sh    -> build/lsd.sh without the * key; what a sister project added stays

Give the lsd.sh that is on the MMI now: Audi's own, or one that already has our jars (start_script.py lists the projects).
Only for the firmware that build/star.jar was made for. Your lsd.sh itself is not changed.
"""
import argparse
import sys
from pathlib import Path

import build
import start_script
from checksum import cksum

NAME = "STARKEY"


def patch(script: bytes, remove: bool = False) -> tuple:
    """(the new script, Audi's script, the projects in the new script)"""
    original, names = start_script.split(script)
    names = [n for n in start_script.PROJECTS if n != NAME and n in names or n == NAME and not remove]
    return start_script.make(original, names), original, names


if __name__ == "__main__":
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("--remove", action="store_true", help="take the * key out again")
    ask.add_argument("script", type=Path, metavar="lsd.sh")
    given = ask.parse_args()
    if not build.TRAIN.exists():
        sys.exit("first run build.py")
    train = build.TRAIN.read_text().strip()
    try:
        made, original, names = patch(given.script.read_bytes(), given.remove)
    except ValueError as error:
        sys.exit(f"this lsd.sh is {error}. Changed by another project? Then do it by hand.")
    if cksum(original) != build.TRAINS[train]["lsd.sh"]:
        sys.exit(f"this lsd.sh does not come from {train}.")
    (build.OUT / "lsd.sh").write_bytes(made)
    print(f"made {build.OUT / 'lsd.sh'} for {train}, with: {', '.join(names) or 'nothing of ours, as Audi made it'} ({cksum(made)})")
