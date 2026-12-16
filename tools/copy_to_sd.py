#!/usr/bin/env python3
r"""
copy_to_sd.py  -  puts the video files on the ROOT of your SD card (Windows)

    python copy_to_sd.py            -> shows your drives, asks which one is the card
    python copy_to_sd.py E:         -> card is drive E:
    python copy_to_sd.py E:\        -> same thing
    python copy_to_sd.py D:\\test    -> copies into a normal folder (for trying it out)

It copies every *.bin from the player folder (clip1.bin ... clip9.bin, frames.bin)
to the first level of the card, checks the file system (FAT32 / FAT16) and then
verifies that every file arrived with the right size.
"""

import ctypes
import glob
import os
import shutil
import string
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.abspath(os.path.join(HERE, ".."))          # D:\class\video_player

TYPES = {2: "removable (SD card / USB stick)", 3: "fixed disk", 4: "network",
         5: "CD/DVD", 6: "RAM disk"}


def list_drives():
    k = ctypes.windll.kernel32
    mask = k.GetLogicalDrives()
    out = []
    for i, letter in enumerate(string.ascii_uppercase):
        if mask & (1 << i):
            root = letter + ":\\"
            t = k.GetDriveTypeW(ctypes.c_wchar_p(root))
            out.append((root, TYPES.get(t, "other")))
    return out


def volume_info(root):
    """returns (label, filesystem) or None"""
    k = ctypes.windll.kernel32
    label = ctypes.create_unicode_buffer(64)
    fs = ctypes.create_unicode_buffer(16)
    ok = k.GetVolumeInformationW(ctypes.c_wchar_p(root), label, 64,
                                 None, None, None, fs, 16)
    return (label.value, fs.value) if ok else None


def human(n):
    return "%.1f kB" % (n / 1024.0) if n < 1024 * 1024 else "%.1f MB" % (n / 1048576.0)


def main():
    print("=" * 62)
    print(" copy clips to the ROOT of the SD card")
    print("=" * 62)
    print("source folder: %s" % SRC)

    files = sorted(glob.glob(os.path.join(SRC, "*.bin")))
    if not files:
        sys.exit("\nNo .bin files found in %s" % SRC)
    print("files to copy:")
    for f in files:
        print("   %-14s %s" % (os.path.basename(f), human(os.path.getsize(f))))

    # ---- which drive? ----
    if len(sys.argv) > 1:
        target = sys.argv[1].strip().strip('"')
        if len(target) == 1:                       # "E" -> "E:\"
            target += ":\\"
        elif len(target) == 2 and target[1] == ":":  # "E:" -> "E:\"
            target += "\\"
    else:
        print("\nyour drives:")
        for root, kind in list_drives():
            info = volume_info(root)
            extra = ""
            if info:
                extra = "  %-12s %s" % (info[1], info[0])
            print("   %-4s %-28s%s" % (root, kind, extra))
        target = input("\ntype the drive letter of the SD card (for example E) : ").strip()
        if not target:
            sys.exit("cancelled")
        target = target[0].upper() + ":\\"

    if not os.path.isdir(target):
        sys.exit("\n%s does not exist. Is the card inserted?" % target)

    # ---- file system check, only when the target is a real drive ----
    drive, _ = os.path.splitdrive(target)
    is_drive_root = (os.path.abspath(target).rstrip("\\") + "\\") == (drive + "\\")
    if is_drive_root:
        info = volume_info(target)
        if info is None:
            sys.exit("\ncannot read %s - is the card inserted and unlocked?" % target)
        label, fs = info
        print("\ntarget: %s   label '%s'   file system %s" % (target, label, fs))
        if fs.upper() not in ("FAT32", "FAT16", "FAT"):
            sys.exit("\n*** WRONG FILE SYSTEM: the card is %s ***\n"
                     "The Arduino can only read FAT32 (or FAT16).\n"
                     "Format it as FAT32 and run this script again.\n"
                     "(Windows -> right click the drive -> Format -> FAT32)" % fs)

    # ---- copy ----
    print("\ncopying ...")
    for f in files:
        name = os.path.basename(f)
        dest = os.path.join(target, name)
        shutil.copyfile(f, dest)
        if os.path.getsize(dest) != os.path.getsize(f):
            sys.exit("!! copy of %s failed (size mismatch)" % name)
        print("   OK  %s" % dest)

    # ---- verify: list what is now in the card root ----
    print("\nroot of the card now contains:")
    for name in sorted(os.listdir(target)):
        p = os.path.join(target, name)
        if os.path.isfile(p):
            print("   %-20s %10s" % (name, human(os.path.getsize(p))))
        else:
            print("   %-20s %10s" % (name + "\\", "<folder>"))

    print("\nDONE.  Remove the card safely:")
    print("   Explorer -> right click the card -> Eject,  then pull it out.")


if __name__ == "__main__":
    main()
