#!/usr/bin/env python3
# patch_debug.py — v18 debug-tools unlock: biên dịch Debug tools vào bản release
# Flip file-guard #if DEBUG trong src/ios/Debug/ + 3 điểm cắm trong MinisApp.swift
import sys, os, glob, re
root = sys.argv[1] if len(sys.argv) > 1 else "app"
changed, skipped = [], []
# 1) Thư mục Debug/ — flip CHỈ dòng guard đầu tiên của mỗi file swift
for f in glob.glob(os.path.join(root, "src", "ios", "Debug", "*.swift")):
    src = open(f, encoding="utf-8").read()
    new = re.sub(r'^#if DEBUG', '#if true', src, count=1, flags=re.M)
    if new != src:
        open(f, "w", encoding="utf-8").write(new)
        changed.append(os.path.basename(f))
    else:
        skipped.append(os.path.basename(f))
# 2) MinisApp.swift — 3 điểm cắm, khớp theo ngữ cảnh
app_path = os.path.join(root, "src", "ios", "MinisApp.swift")
app = open(app_path, encoding="utf-8").read()
spots = [
    ("    #if DEBUG\n    let debugServer = DebugServer()\n    #endif",
     "    #if true\n    let debugServer = DebugServer()\n    #endif"),
    ("        #if DEBUG\n        try? debugServer.start(port: DebugServer.configuredPort)\n        #endif",
     "        #if true\n        try? debugServer.start(port: DebugServer.configuredPort)\n        #endif"),
    ("                #if DEBUG\n                debugServer.restartIfDead(port: DebugServer.configuredPort)\n                #endif",
     "                #if true\n                debugServer.restartIfDead(port: DebugServer.configuredPort)\n                #endif"),
]
n_app = 0
for old, new in spots:
    if old in app:
        app = app.replace(old, new, 1)
        n_app += 1
open(app_path, "w", encoding="utf-8").write(app)
print(f"[patch_debug] Debug files flipped: {len(changed)} ({', '.join(changed[:6])}...)")
print(f"[patch_debug] MinisApp wiring spots: {n_app}/3")
if len(changed) == 0 and n_app == 0:
    print("[patch_debug] WARN: khong file nao bi sua — kiem tra duong dan src/ios")
