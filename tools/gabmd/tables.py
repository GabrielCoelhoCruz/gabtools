#!/usr/bin/env python3
"""Writes tables.blood from Python's own copies of the HTML entities and the Unicode database: tables.py > tables.blood"""
import html.entities, sys, unicodedata

def escaped(s): return "".join(c if " " <= c < "\x7f" and c not in '"\\$' else "\\u{%x}" % ord(c) for c in s)

print("/// Tables made by tables.py, from the HTML entities and Unicode %s." % unicodedata.unidata_version)
print("namespace gabmd\n")
names = sorted((n[:-1], v) for n, v in html.entities.html5.items() if n.endswith(";"))
print("/// Every named character as `name=value`, in the order of their bytes, with a byte 1 around each.")
print("pub const ENTITIES: str = \"\\u{1}%s\\u{1}\"\n" % "\\u{1}".join("%s=%s" % (n, escaped(v)) for n, v in names))
folds = [(c, chr(c).casefold()) for c in range(0x80, 0x110000) if len(chr(c).casefold()) > 1]
print("/// Letters that fold to more than one: their numbers, in order, and what they become.")
print("pub const LONG_FOLDS: [(u32, str); %d] = [%s]\n" % (len(folds), ", ".join('(0x%x, "%s")' % (c, escaped(f)) for c, f in folds)))
marks = [c for c in range(0x80, 0x110000) if unicodedata.category(chr(c))[0] in "PS"]
ranges = []
for c in marks:
    if ranges and ranges[-1][1] == c - 1: ranges[-1][1] = c
    else: ranges.append([c, c])
print("/// Punctuation and symbols beyond ASCII: first and last of each run, in order.")
print("pub const MARKS: [u32; %d] = [" % (2 * len(ranges)))
for i in range(0, len(ranges), 8): print("    " + ", ".join("0x%x, 0x%x" % tuple(r) for r in ranges[i:i + 8]) + ",")
print("]")
