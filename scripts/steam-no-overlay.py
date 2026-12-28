#!/usr/bin/env python3
"""Turn Steam's in-game overlay off in a localconfig.vdf. Run with Steam stopped.

Sets OverlayAppEnable 0 for app 730 and EnableGameOverlay 0 for the whole client: with only the
first, Steam still started gameoverlayui64.exe for CS2, and a friend's message then opened a blank
chat window over the game.

The first original is kept next to the file as <name>.cs2mac-backup; every write is atomic.
"""
import os
import re
import shutil
import sys
import tempfile

path = sys.argv[1]
text = open(path, encoding="utf-8").read()
backup = path + ".cs2mac-backup"


def replace_atomically(dst, write):
    """Write through a private temp file in dst's directory, keep the mode, rename over dst."""
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(dst)), prefix=".cs2mac-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            write(f)
        shutil.copymode(path, tmp)
        os.replace(tmp, dst)
    except BaseException:
        os.unlink(tmp)
        raise


def save(new):
    if not os.path.exists(backup):
        replace_atomically(backup, lambda f: f.write(text))
    replace_atomically(path, lambda f: f.write(new))


def disable_everywhere(text):
    entry = '\t\t"EnableGameOverlay"\t\t"0"\n'
    system = re.search(r'\n\t"system"\n\t\{\n((?:\t\t[^\n]*\n)*)\t\}\n', text)
    if not system:
        root = re.match(r'"[^"\n]*"\n\{\n', text)
        if not root:
            sys.exit(f"no root section in {path}")
        return text[:root.end()] + f'\t"system"\n\t{{\n{entry}\t}}\n' + text[root.end():]
    setting = re.compile(r'^\t\t"EnableGameOverlay"\t\t"[^"\n]*"\n', re.M)
    body = setting.sub("", system.group(1))
    return text[:system.start(1)] + entry + body + text[system.end(1):]


def disable_for_cs2(text):
    m = re.search(r'\n(\t+)"apps"\n\t+\{\n', text)
    if not m:
        sys.exit(f"no apps section in {path}")
    indent = m.group(1) + "\t"
    start = m.end() - 1  # keep the newline so the first app in the section matches too
    app = re.compile(r'\n' + indent + r'"730"\n' + indent + r'\{\n((?:' + indent + r'\t[^\n]*\n)*?)' + indent + r'\}\n')
    entry = indent + '\t"OverlayAppEnable"\t\t"0"\n'
    setting = re.compile(r'^' + indent + r'\t"OverlayAppEnable"\t\t"[^"]*"\n', re.M)

    found = app.search(text, start)
    if not found:
        return text[:start + 1] + f'{indent}"730"\n{indent}{{\n{entry}{indent}}}\n' + text[start + 1:]
    body = found.group(1)
    if entry in body:
        return text
    body = setting.sub(entry, body, count=1) if setting.search(body) else entry + body
    return text[:found.start(1)] + body + text[found.end(1):]


new = disable_for_cs2(text)
if '\n\t\t"EnableGameOverlay"\t\t"0"\n' not in new:
    new = disable_everywhere(new)
if new == text:
    print("overlay already disabled")
    sys.exit(0)
save(new)
print("overlay disabled")
