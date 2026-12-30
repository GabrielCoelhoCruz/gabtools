#!/usr/bin/env python3
"""Writes tools/pylook/library.blood: what Python's own modules and classes have, from typeshed's stubs.

pylook_library.py TYPESHED_STDLIB > tools/pylook/library.blood

A line is `M module:` or `C module.Class:` and its members. Behind a member stands what it is, if that can be told in one
name: `()T` a function that gives back a T, `=T` a value that is a T, `^T` a class, `~m` a module. `*` as a member says that
there may be others. Names of all systems and versions are in it, so that what only one of them has is no mistake."""
import ast, importlib, sys, warnings
from pathlib import Path
root = Path(sys.argv[1])
MODULES = """builtins os os.path sys re json pathlib subprocess time datetime collections itertools functools shutil tempfile argparse math
random string textwrap threading socket signal struct hashlib base64 io csv sqlite3 urllib urllib.request urllib.parse urllib.error http
http.server http.client html html.parser email unittest unittest.mock logging traceback contextlib dataclasses enum typing abc copy glob
fnmatch platform stat select selectors queue concurrent concurrent.futures multiprocessing asyncio importlib importlib.util ast
tokenize uuid secrets statistics decimal fractions operator pprint zipfile tarfile gzip zlib shlex getpass pty tty termios fcntl resource
socketserver plistlib tomllib configparser unicodedata codecs locale heapq bisect weakref gc types warnings errno hmac binascii
zoneinfo calendar difflib atexit pickle webbrowser""".split()
trees = {}
def path(m):
    p = root / m.replace(".", "/")
    return next((x for x in (p.with_suffix(".pyi") if "." not in m else root / (m.replace(".", "/") + ".pyi"), p / "__init__.pyi") if x.exists()), None)
def tree(m):
    if m not in trees: p = path(m); trees[m] = ast.parse(p.read_text()) if p else None
    return trees[m]
def flat(body):
    for n in body:
        if isinstance(n, ast.If): yield from flat(n.body); yield from flat(n.orelse)
        elif isinstance(n, ast.Try): yield from flat(n.body)
        else: yield n
names = {}
def absolute(m, n):
    if not n.level: return n.module or ""
    parts = m.split("."); parts = parts if path(m).name == "__init__.pyi" else parts[:-1]
    parts = parts[:len(parts) - n.level + 1]; return ".".join(parts + ([n.module] if n.module else []))
def scope(m):
    """Every name of a module: what it is there, or where it comes from."""
    if m in names: return names[m]
    out = names[m] = {}
    if not tree(m): return out
    for n in flat(tree(m).body):
        if isinstance(n, ast.ClassDef): out.setdefault(n.name, []).append(("class", n))
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)): out.setdefault(n.name, []).append(("def", n))
        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name): out.setdefault(n.target.id, []).append(("alias" if ast.unparse(n.annotation).endswith("TypeAlias") else "value", n))
        elif isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Name): out.setdefault(t.id, []).append(("same", n.value))
        elif isinstance(n, ast.Import):
            for a in n.names: out.setdefault(a.asname or a.name.split(".")[0], []).append(("module", a.name if a.asname else a.name.split(".")[0]))
        elif isinstance(n, ast.ImportFrom):
            for a in n.names:
                src = absolute(m, n)
                if a.name == "*": [out.setdefault(k, []).append(("from", (src, k))) for k in list(scope(src)) if not k.startswith("_") or k in ("_exit",)]
                else: out.setdefault(a.asname or a.name, []).append(("from", (src, a.name)))
    return out
def resolve(m, name, deep=0):
    """The class, function or module that a name of a module is: (sort, module, node)."""
    if deep > 9: return None
    got = scope(m).get(name) or (scope("builtins").get(name) and [("from", ("builtins", name))] if m != "builtins" else None)
    if not got: return ("module", f"{m}.{name}", None) if path(f"{m}.{name}") else None
    sort, x = got[0]
    if sort == "from": return resolve(*x, deep + 1) or (("module", ".".join(filter(None, x)), None) if path(".".join(filter(None, x))) else None)
    if sort == "module": return ("module", x, None)
    if sort == "same":
        if isinstance(x, ast.Name): return resolve(m, x.id, deep + 1)
        return None
    return (sort, m, [g[1] for g in got if g[0] == "def"] if sort == "def" else x)
used = set()
def kind(m, a, me=None):
    """The class of an annotation if it is one, else None. None beside it doesn't count."""
    if a is None: return None
    if isinstance(a, ast.Constant): return kind(m, ast.parse(a.value).body[0].value, me) if isinstance(a.value, str) else None
    if isinstance(a, ast.BinOp):
        sides = [s for s in (a.left, a.right) if not (isinstance(s, ast.Constant) and s.value is None or isinstance(s, ast.Name) and s.id == "MaybeNone")]
        ks = {kind(m, s, me) for s in sides}; return ks.pop() if len(ks) == 1 else None
    if isinstance(a, ast.Subscript):
        base = ast.unparse(a.value)
        if base in ("Annotated", "Final", "ClassVar"): return kind(m, a.slice, me)
        return kind(m, a.value, me)
    if isinstance(a, ast.Name):
        if a.id == "Self": return me
        if a.id == "LiteralString": return "builtins.str"
        if a.id in ("Any", "object", "AnyStr", "type", "Iterator", "Iterable", "Callable", "Generator"): return None
        r = resolve(m, a.id)
    elif isinstance(a, ast.Attribute): 
        b = resolve(m, a.value.id) if isinstance(a.value, ast.Name) else None
        r = resolve(b[1], a.attr) if b and b[0] == "module" else None
    else: return None
    if not r or r[0] != "class": return None
    k = f"{r[1]}.{r[2].name}"
    if any(ast.unparse(b).split("[")[0] in ("Protocol", "TypedDict") for b in r[2].bases) or r[2].name.startswith("_") or r[1] in ("typing", "_typeshed", "typing_extensions") and r[2].name not in ("IO", "TextIO", "BinaryIO"): return None
    used.add(k); return k
def about(m, got, me=None, name=""):
    """What stands behind the name of a member."""
    # What `open` gives depends on its mode, so it is taken for a file that can do all.
    if name in ("open", "fdopen") and m in ("builtins", "io", "os", "pathlib"): used.add("typing.IO"); return "()typing.IO"
    fs = [x for s, x in got if s == "def"]
    if fs:
        deco = {ast.unparse(d) for f in fs for d in f.decorator_list}
        ks = {kind(m, f.returns, me) for f in fs}
        if any(isinstance(f, ast.AsyncFunctionDef) for f in fs) or len(ks) != 1 or None in ks: return ""
        return ("=" if any(d.endswith("property") for d in deco) else "()") + ks.pop()
    s, x = got[0]
    if s == "class": used.add(f"{m}.{x.name}"); return f"^{m}.{x.name}"
    if s == "value": k = kind(m, x.annotation, me); return "=" + k if k else ""
    if s == "module": return "~" + x if x in MODULES else ""
    if s in ("from", "same"):
        r = resolve(*x) if s == "from" else resolve(m, x.id) if isinstance(x, ast.Name) else None
        if not r: return ""
        if r[0] == "module": return "~" + r[1] if r[1] in MODULES else ""
        if r[0] == "class": return about(r[1], [("class", r[2])])
        if r[0] == "def": return about(r[1], [("def", f) for f in r[2]])
        if r[0] == "value": return about(r[1], [("value", r[2])])
    return ""
def members(m, node, deep=0):
    """What a class has, its bases included."""
    out, me = {}, f"{m}.{node.name}"
    for b in reversed(node.bases):
        b = b.value if isinstance(b, ast.Subscript) else b
        name = ast.unparse(b)
        if name in ("Generic", "Protocol", "object") or deep > 9: continue
        r = resolve(m, b.id) if isinstance(b, ast.Name) else None
        if r is None and isinstance(b, ast.Attribute) and isinstance(b.value, ast.Name) and (q := resolve(m, b.value.id)): r = resolve(q[1], b.attr)
        if r and r[0] == "class": out |= {k: (v[0], v[1]) for k, v in members(r[1], r[2], deep + 1).items()}
        else: out["*"] = (m, [])
    own = {}
    for n in flat(node.body):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)): own.setdefault(n.name, []).append(("def", n))
        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name): own.setdefault(n.target.id, []).append(("value", n))
        elif isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Name): own.setdefault(t.id, []).append(("same", n.value) if not isinstance(n.value, ast.Name) or n.value.id not in own else own[n.value.id][0])
        elif isinstance(n, ast.ClassDef): own.setdefault(n.name, []).append(("nested", n))
    if "__getattr__" in own and node.name not in ("Path", "PurePath"): own["*"] = []
    return out | {k: (m, v) for k, v in own.items()}
def bases(m, node):
    for b in node.bases:
        b = b.value if isinstance(b, ast.Subscript) else b
        r = resolve(m, b.id) if isinstance(b, ast.Name) else None
        if r and r[0] == "class": yield r
def shown(items, me=None):
    out = []
    for k in sorted(items):
        if k.startswith("_") and k != "__enter__": continue
        m, got = items[k]
        # What the stubs use for themselves isn't there when a program runs.
        if got and got[0][0] == "from" and got[0][1][0] in ("typing", "_typeshed", "typing_extensions", "collections.abc", "types") and not me and m not in ("typing", "types"): continue
        out.append(k + (about(m, got, me, k) if got and got[0][0] != "nested" else ""))
    return " ".join(out)
lines, done, classes, below, extra = [], set(), {}, {}, {}
for m in MODULES:
    if not path(m): continue
    its = {k: (m, v) for k, v in scope(m).items()}
    # A module of a package is there once somebody has imported it.
    p = path(m)
    if p.name == "__init__.pyi":
        for q in p.parent.iterdir():
            if q.stem != "__init__" and q.stem not in its: its[q.stem] = (m, [("module", f"{m}.{q.stem}")])
    # Modules that a module imports for itself are in it too.
    try:
        with warnings.catch_warnings(): warnings.simplefilter("ignore"); [its.setdefault(k, (m, [])) for k in dir(importlib.import_module(m))]
    except ImportError: pass
    if "__getattr__" in its: its["*"] = (m, [])
    lines.append(f"M {m}: {shown(its)} ")
while used - done:
    for k in sorted(used - done):
        done.add(k); m, _, c = k.rpartition(".")
        r = resolve(m, c)
        if r and r[0] == "class": classes[k] = members(r[1], r[2]); below[k] = [f"{x[1]}.{x[2].name}" for x in bases(r[1], r[2])]
# After `isinstance` a value has more than its class says, so a class also has what those built on it have.
for k in classes:
    todo = list(below[k]); had = set()
    while todo:
        b = todo.pop()
        if b in had or b.split(".")[-1] in ("object", "str", "bytes", "int", "float", "list", "dict", "set", "tuple", "frozenset"): continue
        had.add(b)
        if b in classes:
            for n in classes[k]: extra.setdefault(b, {}).setdefault(n, (None, []))
            todo += below[b]
for c in ("TextIOWrapper", "BufferedRandom", "FileIO"):
    for n in members("io" if resolve("io", c)[1] == "io" else resolve("io", c)[1], resolve("io", c)[2]): extra.setdefault("typing.IO", {}).setdefault(n, (None, [])); extra.setdefault("typing.TextIO", {}).setdefault(n, (None, []))
# These take any member that a program gives them.
for k in ("types.SimpleNamespace", "types.ModuleType", "types.FunctionType", "types.MethodType", "argparse.Namespace", "threading.local", "functools.partial", "object", "type"):
    if k in classes or "builtins." + k in classes: classes[k if k in classes else "builtins." + k]["*"] = (None, [])
for k in ("typing.IO", "typing.TextIO", "typing.BinaryIO"): extra.get(k, {}).pop("*", None)
lines += [f"C {k}: {shown(extra.get(k, {}) | classes[k], k)} " for k in sorted(classes)]
text = "\n".join(lines).replace("builtins.", "")
print("/// What Python's own modules and classes have. Written by bench/pylook_library.py from typeshed's stubs, see THIRD-PARTY.md.\nnamespace pylook\n\npub const LIBRARY_TYPES: str = \"\"\"")
print(text); print('"""')
