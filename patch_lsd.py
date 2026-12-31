#!/usr/bin/env python3
"""Make a start script that also loads star.jar, from your own copy of the MMI's lsd.sh.

    python3 patch_lsd.py lsd.sh       -> build/lsd.sh

Only accepts the lsd.sh of the firmware that build/star.jar was made for. Your lsd.sh itself is not changed.
"""
import sys
from pathlib import Path

import build
from checksum import cksum

LINE = b"BOOTCLASSPATH=-Xbootclasspath\n"
# Without /lsd/star.on nothing changes. Until /lsd/star.ok is there every start is counted first, and after two
# starts Audi's own menus start again. If counting is not possible, Audi's menus start too.
SWITCH = b"""## STARKEY begin
STARJAR=
if [ -f /lsd/star.on -a -s /lsd/star.jar ]; then
  if [ -f /lsd/star.ok ]; then
    STARJAR=:/lsd/star.jar
  elif [ ! -f /lsd/star.try2 ]; then
    STARTRY=/lsd/star.try1
    if [ -f /lsd/star.try1 ]; then STARTRY=/lsd/star.try2; fi
    mount -uw /mnt/efs-system
    ( echo try > $STARTRY ) 2>/dev/null
    mount -ur /mnt/efs-system
    if [ -s $STARTRY ]; then STARJAR=:/lsd/star.jar; fi
  fi
fi
## STARKEY end
"""


def patch(original: bytes) -> bytes:
    if original.count(LINE) != 1 or b"\r" in original or b"STARKEY" in original:
        raise ValueError("not an lsd.sh that we know")
    return original.replace(LINE, SWITCH + LINE.replace(b"\n", b"$STARJAR\n"))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if not build.TRAIN.exists():
        sys.exit("first run build.py")
    data, train = Path(sys.argv[1]).read_bytes(), build.TRAIN.read_text().strip()
    if cksum(data) != build.TRAINS[train]["lsd.sh"]:
        sys.exit(f"this lsd.sh is not the original one of {train}. Changed by another project? Then do it by hand.")
    (build.OUT / "lsd.sh").write_bytes(patch(data))
    print(f"made {build.OUT / 'lsd.sh'} for {train}")
