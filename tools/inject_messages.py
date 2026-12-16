#!/usr/bin/env python3
"""
inject_messages.py  -  copies the pictures from tools/messages.txt into
video_player.ino (replaces the MSG_xxx[1024] arrays).  Run make_messages.py first.

    python make_messages.py && python inject_messages.py
"""

import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
INO = os.path.join(HERE, "..", "video_player.ino")

txt = open(os.path.join(HERE, "messages.txt")).read()
blocks = dict(re.findall(r"const uint8_t MSG_(\w+)\[1024\] PROGMEM = \{\n(.*?)\n\};", txt, re.S))
if not blocks:
    raise SystemExit("messages.txt is empty - run make_messages.py first")

src = open(INO).read()
for name, body in blocks.items():
    pat = re.compile(r"(const uint8_t MSG_%s\[1024\] PROGMEM = \{)(.*?)(\};)" % name, re.S)
    if not pat.search(src):
        raise SystemExit("array MSG_%s not found in the sketch" % name)
    src = pat.sub(lambda m: m.group(1) + "\n" + body + "\n" + m.group(3), src, count=1)

open(INO, "w").write(src)
print("injected:", ", ".join(sorted(blocks)))
