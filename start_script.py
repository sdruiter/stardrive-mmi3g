"""The change in the MMI's start script lsd.sh, for one or more jars of our projects next to each other.

The same file is meant for every project in PROJECTS, so that each knows exactly what the others add and can keep or remove it.
Each project has its own jar, switch and count of starts: if one jar is bad, only that one is left out after two starts.
"""
import re

LINE = b"BOOTCLASSPATH=-Xbootclasspath"
# name of the block -> (name of the files in /lsd, start of the names in the script). Fixed order: the result is
# the same whichever project came first. Never change a line: that would make installed scripts unknown.
PROJECTS = {"STARKEY": ("star", "STAR"), "SONDERLACK": ("paint", "PAINT")}
# Without /lsd/NAME.on nothing changes. Until /lsd/NAME.ok is there every start is counted first, and after two
# starts the jar is left out. If counting is not possible, it is left out too.
BLOCK = """## {block} begin
{var}JAR=
if [ -f /lsd/{file}.on -a -s /lsd/{file}.jar ]; then
  if [ -f /lsd/{file}.ok ]; then
    {var}JAR=:/lsd/{file}.jar
  elif [ ! -f /lsd/{file}.try2 ]; then
    {var}TRY=/lsd/{file}.try1
    if [ -f /lsd/{file}.try1 ]; then {var}TRY=/lsd/{file}.try2; fi
    mount -uw /mnt/efs-system
    ( echo try > ${var}TRY ) 2>/dev/null
    mount -ur /mnt/efs-system
    if [ -s ${var}TRY ]; then {var}JAR=:/lsd/{file}.jar; fi
  fi
fi
## {block} end
"""


def block(name: str) -> bytes:
    file, var = PROJECTS[name]
    return BLOCK.format(block=name, file=file, var=var).encode()


def variable(name: str) -> bytes:
    return b"$" + PROJECTS[name][1].encode() + b"JAR"


def make(original: bytes, names) -> bytes:
    """Audi's script with the blocks of these projects."""
    if original.count(LINE + b"\n") != 1 or b"\r" in original or re.search(rb"^## [A-Z0-9]+ begin", original, re.M):
        raise ValueError("not an lsd.sh that we know")
    names = [name for name in PROJECTS if name in names]
    return original.replace(LINE + b"\n", b"".join(map(block, names)) + LINE + b"".join(map(variable, names)) + b"\n")


def split(script: bytes) -> tuple:
    """(Audi's script, names of our projects in it). Raises ValueError when making it again does not give exactly this script."""
    names = [name for name in PROJECTS if block(name) in script]
    original = script
    for name in names:
        original = original.replace(block(name), b"")
    original = original.replace(LINE + b"".join(map(variable, names)) + b"\n", LINE + b"\n")
    if make(original, names) != script:
        raise ValueError("changed in a way that we do not know")
    return original, names
