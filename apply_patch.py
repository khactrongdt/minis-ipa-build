#!/usr/bin/env python3
"""v4: per-file 3way-first; ANY conflict markers left in a file -> restore from HEAD + skip; final sweep guarantees zero markers."""
import subprocess, re, sys, os
PATCH = os.environ.get("GITHUB_WORKSPACE", ".") + "/feature.patch"
APP = os.environ.get("GITHUB_WORKSPACE", ".") + "/app"
subprocess.run(["git", "fetch", "--unshallow"], cwd=APP, capture_output=True)
subprocess.run(["git", "fetch", "--tags", "--depth", "200"], cwd=APP, capture_output=True)
data = open(PATCH, "r", encoding="utf-8", errors="surrogateescape").read()
parts = re.split(r"(?m)^(?=diff --git )", data)
ok3, ok1, skip, restored = [], [], [], []
def restore(path):
    subprocess.run(["git", "checkout", "HEAD", "--", path], cwd=APP, capture_output=True)
def has_markers(path):
    fp = os.path.join(APP, path)
    if not os.path.isfile(fp): return False
    try:
        t = open(fp, "r", encoding="utf-8", errors="surrogateescape").read()
    except Exception:
        return False
    return "<<<<<<<" in t or ">>>>>>> " in t
for i, part in enumerate(parts):
    if not part.startswith("diff --git "):
        continue
    m = re.match(r"diff --git a/(\S+)", part)
    path = m.group(1) if m else f"frag{i}"
    frag = f"/tmp/frag_{i}.patch"
    open(frag, "w", encoding="utf-8", errors="surrogateescape").write(part)
    if "project.pbxproj" in path or path.endswith(".xcworkspacedata") or path.endswith(".xcstrings") or path.endswith(".json") or path.endswith(".plist"):
        r1 = subprocess.run(["git", "apply", "--whitespace=nowarn", frag], cwd=APP, capture_output=True, text=True)
        if r1.returncode == 0 and not has_markers(path): ok1.append(path)
        else: restore(path); restored.append(path); skip.append(path)
        continue
    r3 = subprocess.run(["git", "apply", "--3way", "--whitespace=nowarn", frag], cwd=APP, capture_output=True, text=True)
    if r3.returncode == 0 and not has_markers(path):
        ok3.append(path); continue
    restore(path)
    r1 = subprocess.run(["git", "apply", "--whitespace=nowarn", frag], cwd=APP, capture_output=True, text=True)
    if r1.returncode == 0 and not has_markers(path): ok1.append(path)
    else: restore(path); restored.append(path); skip.append(path)
print(f"APPLIED-3WAY={len(ok3)} APPLIED-PLAIN={len(ok1)} SKIPPED={len(skip)} RESTORED={len(restored)}")
if restored: print("RESTORED-FILES:", ",".join(restored[:20]))
# final sweep: khong file nao con markers
left = []
for root, _, files in os.walk(os.path.join(APP, "src")):
    for fn in files:
        if fn.endswith((".swift", ".m", ".h", ".mm", ".plist")):
            fp = os.path.join(root, fn)
            try:
                t = open(fp, "r", encoding="utf-8", errors="surrogateescape").read()
            except Exception:
                continue
            if "<<<<<<<" in t or ">>>>>>> " in t:
                rel = os.path.relpath(fp, APP).replace("\\\\", "/")
                left.append(rel)
if left:
    print("MARKERS-LEFT:", ",".join(left[:10])); sys.exit(1)
print("MARKERS: ZERO")
ios_ok = [p for p in ok3+ok1 if p.startswith("src/ios")]
compat = [p for p in ios_ok if "Compat" in p]
print("IOS-APPLIED:", len(ios_ok)); print("COMPAT-APPLIED:", len(compat))
# v16: nguong 20 file chi dung cho patch 31MB; patch nho hop le khong can exit
