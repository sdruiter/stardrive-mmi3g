# Contributing

Most useful: reports from a car, and other firmware versions.

## Never add
- Audi's software, in any form: `lsd.jxe`, `lsd.sh`, jars, classes, firmware or anything unpacked from it. `.gitignore` helps, but check yourself.
- Your VIN, number plate, logs with serial numbers, or keys.

## Another firmware version
1. `python3 tools/j9_to_class.py lsd.jxe classes.jar`. Look at `classes.jar` with `javap` from JDK 8.
2. Find the model numbers behind the Drive Select menu. `CharismaProcessor` is a good start: the numbers are used there.
   | Name | Meaning |
   |---|---|
   | `MODE` | the current choice: 2 efficiency, 3 comfort, 4 auto, 5 dynamic, 6 race, 7 individual |
   | `ALLOWED` | 0 = the mode may change now |
   | `COMFORT`, `DYNAMIC`, `INDIVIDUAL`, `AUTO`, `EFFICIENCY` | 0 = the car has this mode and it may be chosen |
3. Check that Audi's `VirtualButtonMultiModelImpl` does the same as in the known versions. Ours replaces it.
4. Add the version to `trains.json`, with the answers of `cksum` for both original files.
5. All tests must pass. Say in `tested` whether it ran in a car. "On a computer only" is fine, as long as it says so.

## Changes to the code
- The MMI's Java is old: `-source 1.3 -target 1.2`. No generics and no newer library classes.
- Never let an error out of the key code: it would stop the menus. Touch models only on the thread of the menus (`EventQueue.invokeLater`).
- Shell code runs in an old ksh with few tools: no `sed`, `awk`, `head` or arrays.
- `start_script.py` is the same file in every sister project. Never change a line of an existing block: scripts that are already in a car would become unknown.
- Add a test for what you change.
