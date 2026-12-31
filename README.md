# StarDrive

**Turns the `*` key on the steering wheel into an Audi Drive Select button, on MMI 3G+.**

Each press moves one step: individual, comfort, dynamic, and round again. The name shows briefly in the cluster. One second after the last press
the car gets a single request, so you can skip a mode without driving through it. All other keys keep working as before.

| Firmware | Status |
|---|---|
| `HN+R_EU_AU_P0612` | The key works in one car: Audi S6 C7 (2013), MMI 3G+ 9411. There it is part of a larger jar; the jar from this project itself has only been tested on a computer. |
| `HN+R_EU_AU_K0942_4` | Tested on a computer only. **Never tried in a car.** |

Other firmware is refused, until someone [adds it](CONTRIBUTING.md).

> **Warning.** This changes the start script of the MMI's menus. A mistake can leave you without a working MMI. There is no installer here on purpose:
> only go on if you have a full, checked backup, can get into your MMI without its menus, and understand every step. At your own risk.
> Not connected to or approved by Audi. This project contains none of Audi's software: you use the files from your own car.

## Make it
You need Python 3, a JDK 8 (newer ones cannot make classes this old), and `lsd.jxe` and the original `lsd.sh` from your own MMI (`/lsd`).

```sh
export JAVA8_HOME=/path/to/jdk8
python3 build.py /path/to/lsd.jxe       # build/star.jar
python3 patch_lsd.py /path/to/lsd.sh    # build/lsd.sh
python3 -m unittest discover tests      # about 90 seconds
```

Both programs only accept files with a known checksum. An `lsd.sh` that another project already changed is refused.
The tests run Audi's own key and Drive Select code from your `lsd.jxe` with a simulated car behind it.

## What has to be on the MMI
The place is `/mnt/efs-system/lsd`, which the MMI also shows as `/lsd`. It is read-only until you remount it.

1. Check unit, firmware, free space and the checksum of the `lsd.sh` that is there. Keep that file, also outside the car.
2. Copy `star.jar` and check it with `cksum`.
3. Copy our `lsd.sh` next to the old one under another name, check it, make it executable, and only then rename it to `lsd.sh`.
4. Last, make the switch: a file `star.on` with something in it. Make the storage read-only again and restart the MMI.
5. Works, menus and all other keys too? Then make `star.ok`. **Without it Audi's own menus come back after two starts.**

To remove it: put the original `lsd.sh` back first, then delete `star.on`, `star.ok`, `star.try1`, `star.try2` and `star.jar`.
The two starts help against a bad jar. They do not help against a damaged `lsd.sh`.

## How it works
There is no coding and no CAN message of our own. The menu software already has a model behind the Drive Select menu, and we make the same call as a
choice in that menu. Audi's code then asks the car, or refuses.

- Keys that work on every screen pass through one small class, `VirtualButtonMultiModelImpl`. Our version sits in front of Audi's on the
  `-Xbootclasspath` line and passes on every key, except key code 50 (`KEY_JOKER1`, the `*` key). `lsd.jxe` is not changed.
- If the MMI says that the mode may not change now, nothing happens. No answer from the car within 3 seconds gives "Not changed".
- Want other modes, or another order? Change `ITEM`, `AVAILABLE` and `NAME` in [the class](src/de/audi/tghu/fwhmi/VirtualButtonMultiModelImpl.java).
- The `*` key can no longer be used for what you had set it to in the MMI.

## Help
Tried it? Please [tell us](../../issues/new/choose), also if it did not work. MIT licence.
