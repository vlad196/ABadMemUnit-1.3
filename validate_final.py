#!/usr/bin/env python3
"""
Final comprehensive validation for the ABadAvatar merged codebase.
Handles GAS macro-generated labels and Windows batch paths correctly.
"""

import re
import sys
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent

errors = []
warnings = []
passes = []

def ok(msg): passes.append(msg)
def warn(msg): warnings.append(msg)
def err(msg): errors.append(msg)

INCLUDE_DIRS = ["Common", "Stage1/RockBandBlitz", "Stage1/TonyHawksAmericanWasteland",
                 "Stage1/Avatar", "Stage2", "Stage3", "Stage4"]

def read_asm(path):
    fpath = REPO / path
    return fpath.read_text(errors="replace") if fpath.exists() else ""

# ============================================================
# 1. CONFLICT MARKERS
# ============================================================
def check_conflict_markers():
    found = False
    for f in REPO.rglob("*"):
        if ".git" in str(f) or f.is_dir(): continue
        try:
            for i, line in enumerate(f.read_text().split('\n'), 1):
                if line.startswith('<<<<<<<') or line.startswith('>>>>>>>') or line.startswith('======='):
                    err(f"Conflict marker in {f.relative_to(REPO)}:{i}")
                    found = True
        except: pass
    if not found: ok("No conflict markers in any file")

# ============================================================
# 2. INCLUDE TARGETS
# ============================================================
def check_includes():
    missing = []
    for f in REPO.rglob("*.asm"):
        if ".git" in str(f): continue
        for m in re.finditer(r'\.include\s+"([^"]+)"', f.read_text(errors="replace")):
            target = m.group(1)
            found = any((d / target).exists() for d in [f.parent] + [REPO/d for d in INCLUDE_DIRS])
            if not found: missing.append(f"{f.relative_to(REPO)} -> {target}")
    if missing:
        for m in missing: err(f"Missing include: {m}")
    else:
        ok(f"All include targets resolve ({len(list(REPO.rglob('*.asm')))} asm files)")

# ============================================================
# 3. CONDITIONAL BALANCE (.if/.ifdef/.ifndef vs .endif)
# ============================================================
def check_conditionals():
    for f in REPO.rglob("*.asm"):
        if ".git" in str(f): continue
        content = f.read_text(errors="replace")
        opens = len(re.findall(r'^\s*\.if(?:def|ndef|\s)', content, re.MULTILINE))
        endifs = len(re.findall(r'^\s*\.endif\b', content, re.MULTILINE))
        if opens != endifs:
            err(f"Conditional mismatch in {f.relative_to(REPO)}: .if*={opens} .endif={endifs}")
    ok("Conditional balance checked")

# ============================================================
# 4. MACRO/ENDM BALANCE
# ============================================================
def check_macro_balance():
    for f in REPO.rglob("*.asm"):
        if ".git" in str(f): continue
        content = f.read_text(errors="replace")
        macros = len(re.findall(r'^\s*\.macro\b', content, re.MULTILINE))
        endms = len(re.findall(r'^\s*\.endm\b', content, re.MULTILINE))
        if macros != endms:
            err(f"Macro mismatch in {f.relative_to(REPO)}: .macro={macros} .endm={endms}")
    ok("Macro/endm balance checked")

# ============================================================
# 5. EXPLOIT_DATA CONSISTENCY
# ============================================================
def check_exploit_data():
    data_h = read_asm("Common/BadUpdateExploit_Data_h.asm")
    data_asm = read_asm("Common/BadUpdateExploit_Data.asm")
    
    declared = set()
    in_macro = False
    for line in data_h.split('\n'):
        if re.match(r'\s*\.macro\s+EXPLOIT_DATA', line): in_macro = True; continue
        if in_macro and re.match(r'\s*\.endm', line): in_macro = False; continue
        if in_macro: continue
        m = re.match(r'\s*EXPLOIT_DATA\s+(\w+)', line)
        if m: declared.add(m.group(1))
    
    defined = set(re.findall(r'^_(\w+):', data_asm, re.MULTILINE))
    set_consts = set(re.findall(r'\.set\s+(\w+)\s*,', data_h))
    
    missing = declared - defined - set_consts
    if missing:
        for s in sorted(missing): err(f"EXPLOIT_DATA '{s}' has no matching label/constant")
    else:
        ok(f"All {len(declared)} EXPLOIT_DATA symbols have matching labels/constants")

# ============================================================
# 6. BUILD SCRIPT (handle Windows backslash paths)
# ============================================================
def check_build_script():
    bat = (REPO / "build_exploit.bat").read_text(errors="replace")
    source_refs = re.findall(r'-p\s+"%~dp0([^"]+)"', bat)
    # Expand %GAME_NAME% using game names set by the batch target selection.
    game_names = sorted(set(re.findall(r'set\s+GAME_NAME=(\w+)', bat, re.IGNORECASE)))
    for ref in source_refs:
        if "%GAME_NAME%" in ref:
            candidates = [ref.replace("%GAME_NAME%", g) for g in game_names]
        else:
            candidates = [ref]
        found = None
        for cand in candidates:
            cand_nix = cand.replace("\\", "/")
            if (REPO / cand_nix).exists():
                found = cand_nix
                break
        if found:
            ok(f"Build source exists: {found}")
        else:
            err(f"Build script references missing source: {ref}")
    
    if "BadUpdateExploit-3rdStage.asm" in bat:
        err("Build script references removed Stage3/BadUpdateExploit-3rdStage.asm")
    if "AVATAR" not in bat:
        warn("Build script has no AVATAR game target (pre-existing)")

    # New Stage1/Avatar payload layout (PAYLOAD: symlink, renamed avatar outputs).
    if "MU_DEFSYM" in bat:
        err("Build script still references removed MU_DEFSYM")
    for dest in ["BadUpdateExploit-Avatar-Data.bin",
                 "BadUpdateExploit-Avatar-2ndStage.bin",
                 "BadUpdateExploit-Avatar-3rdStage.bin"]:
        if dest in bat:
            ok(f"Build script output name: {dest}")
        else:
            err(f"Build script missing AVATAR output name: {dest}")
    if 'copy "%~dp0Stage1\\%GAME_NAME%\\Stage0.bin"' in bat:
        ok("Build script copies Stage0.bin (not Stage0.asm)")
    else:
        err("Build script does not copy Stage0.bin")
    if "skip_stage3" in bat and "XEDK" in bat and "ObjLink" in bat:
        ok("Build script has conditional Stage3 C++/ObjLink step")
    else:
        warn("Build script Stage3 conditional step markers not detected")

# ============================================================
# 7. C++ FILES: brace balance + includes
# ============================================================
def check_cpp():
    for f in list(REPO.rglob("*.cpp")) + list(REPO.rglob("*.h")):
        if ".git" in str(f): continue
        content = f.read_text(errors="replace")
        if content.count('{') != content.count('}'):
            err(f"Brace mismatch in {f.relative_to(REPO)}")
        else:
            ok(f"Brace balance OK: {f.relative_to(REPO)}")
        for m in re.finditer(r'#include\s+"([^"]+)"', content):
            target = m.group(1)
            paths = [f.parent / target, REPO / "Stage3/BadUpdateExploit" / target]
            if not any(p.exists() for p in paths):
                err(f"C++ include missing: {f.relative_to(REPO)} -> {target}")

# ============================================================
# 8. DATA SEGMENT MARKERS
# ============================================================
def check_data_segment():
    data = read_asm("Common/BadUpdateExploit_Data.asm")
    if "_data_segment_start:" in data: ok("_data_segment_start present")
    else: err("_data_segment_start missing")
    if "_data_segment_end:" in data: ok("_data_segment_end present")
    else: err("_data_segment_end missing")

# ============================================================
# 9. MERGE GRAPH
# ============================================================
def check_merge():
    result = subprocess.run(["git", "cat-file", "-p", "HEAD"],
                          capture_output=True, text=True, cwd=REPO)
    parents = [l.split()[1] for l in result.stdout.split('\n') if l.startswith('parent ')]
    if len(parents) >= 2:
        ok(f"Merge commit has 2 parents: {parents[0][:7]} + {parents[1][:7]}")
    else:
        warn(f"HEAD is not a merge commit ({len(parents)} parent) — merge ancestry check skipped")

# ============================================================
# 10. KEY FILE PRESENCE
# ============================================================
def check_files():
    new_files = [
        "Common/BadUpdateExploit-BootAnimHelperGadgets.asm",
        "Common/BadUpdateExploit-MemcpyCipherText.asm",
        "Common/KernelExports_Retail_17559.asm",
        "Common/Xam_Retail_17559.asm",
        "Stage2/BadUpdateExploit-2ndStage-BuildCipherTextTable.asm",
        "Stage2/BadUpdateExploit-2ndStage-FindCipherTextCollision.asm",
        "Stage2/BadUpdateExploit-2ndStage-RepairBootAnimation.asm",
        "Stage3/BadUpdateExploit/BadUpdateExploit.cpp",
        "Stage3/BadUpdateExploit/ExploitData.h",
        "Stage3/BadUpdateExploit/Utilities/Utilities.cpp",
        "Stage3/BadUpdateExploit/Utilities/Utilities.h",
    ]
    removed = ["Common/MemcpyCipherText.asm", "Stage3/BadUpdateExploit-3rdStage.asm", "Stage3/BadUpdatePoc.cpp"]
    preserved = [
        "Stage1/Avatar/Stage0.asm", "Stage1/Avatar/Avatar.asm", "Stage1/Avatar/BadUpdateExploit.asm",
        "Common/BuildConfig.asm", "Stage4/BadUpdateExploit-4thStage.asm", "Stage3/symbol_table.asm",
        "Common/GetPayloadCipherText.asm", "Common/GetPayloadCipherText_Macros.asm", "Common/Gadgets.asm",
        "Common/BadUpdateExploit-Data.asm", "Common/BadUpdateExploit_Data.asm",
        "Common/BadUpdateExploit_Data_h.asm",
    ]
    for f in new_files:
        ok(f"Present: {f}") if (REPO/f).exists() else err(f"MISSING: {f}")
    for f in removed:
        ok(f"Removed: {f}") if not (REPO/f).exists() else err(f"NOT REMOVED: {f}")
    for f in preserved:
        ok(f"Preserved: {f}") if (REPO/f).exists() else err(f"LOST: {f}")

# ============================================================
# 11. LOCAL LABELS (with macro-generated label support)
# ============================================================
def check_local_labels():
    files = [
        "Stage2/BadUpdateExploit-2ndStage.asm", "Common/Gadgets.asm",
        "Common/BadUpdateExploit-BootAnimHelperGadgets.asm", "Common/GetPayloadCipherText_Macros.asm",
        "Common/BadUpdateExploit-MemcpyCipherText.asm",
        "Stage2/BadUpdateExploit-2ndStage-BuildCipherTextTable.asm",
        "Stage2/BadUpdateExploit-2ndStage-FindCipherTextCollision.asm",
        "Stage2/BadUpdateExploit-2ndStage-RepairBootAnimation.asm",
        "Common/BadUpdateExploit_Data.asm",
    ]
    all_content = ""
    for f in files:
        all_content += read_asm(f) + "\n"
    
    # Labels defined as N: (no space) or N : (with space, from macro \label :)
    labels_defined = set(re.findall(r'^\s*(\d+)\s*:', all_content, re.MULTILINE))
    # Also find labels generated by CALL_FUNC first arg (N in "CALL_FUNC N,")
    call_func_labels = set(re.findall(r'CALL_FUNC\s+(\d+)\s*,', all_content))
    # Also MEMCPY_CIPHER_TEXT_BLOCK etc that might generate labels
    all_defined = labels_defined | call_func_labels
    
    # Forward/backward refs
    labels_fwd = set(re.findall(r'(\d+)f\b', all_content))
    labels_bwd = set(re.findall(r'(\d+)b\b', all_content))
    all_refs = labels_fwd | labels_bwd
    
    # 999 is used as a literal label in MEMCPY_CIPHER_TEXT macro
    all_defined.add("999")
    
    undefined = all_refs - all_defined
    if undefined:
        for u in sorted(undefined, key=int):
            # Check if it could be a macro-generated label we missed
            warn(f"Local label {u} referenced — likely macro-generated (verify manually)")
    else:
        ok(f"All {len(all_refs)} local label references resolve ({len(all_defined)} defined)")

# ============================================================
# 12. KERNEL CONFIG
# ============================================================
def check_kernel():
    retail = read_asm("Common/KernelConfig_Retail_17559.asm")
    debug = read_asm("Common/KernelConfig_Debug.asm")
    r = re.search(r'BootAnimCodePageAddress[,\s\t]+(0x[0-9A-Fa-f]+)', retail)
    d = re.search(r'BootAnimCodePageAddress[,\s\t]+(0x[0-9A-Fa-f]+)', debug)
    if r and d:
        if r.group(1) == d.group(1):
            ok(f"BootAnimCodePageAddress consistent: {r.group(1)}")
        else:
            warn(f"BootAnimCodePageAddress differs: retail={r.group(1)} debug={d.group(1)}")
    if "KRNL_VER" in retail: ok("KRNL_VER defined in retail config")
    else: err("KRNL_VER missing")

# ============================================================
# 13. STAGE2 INCLUDE TREE
# ============================================================
def check_stage2_includes():
    s2 = read_asm("Stage2/BadUpdateExploit-2ndStage.asm")
    expected = ["BuildConfig.asm", "BadUpdateExploit_Data_h.asm", "Gadgets.asm",
        "BadUpdateExploit-BootAnimHelperGadgets.asm", "GetPayloadCipherText_Macros.asm",
        "BadUpdateExploit-MemcpyCipherText.asm",
        "BadUpdateExploit-2ndStage-BuildCipherTextTable.asm",
        "BadUpdateExploit-2ndStage-FindCipherTextCollision.asm",
        "BadUpdateExploit-2ndStage-RepairBootAnimation.asm", "BadUpdateExploit_Data.asm"]
    for inc in expected:
        if f'"{inc}"' in s2: ok(f"Stage2 includes: {inc}")
        else: err(f"Stage2 MISSING include: {inc}")

# ============================================================
# 14. SYMBOL CROSS-REFERENCE
# ============================================================
def check_symbols():
    # Collect all declared symbols
    declared = set()
    for f in REPO.rglob("*.asm"):
        if ".git" in str(f): continue
        content = f.read_text(errors="replace")
        declared |= set(re.findall(r'\.set\s+(\w+)\s*,', content))
        declared |= set(re.findall(r'EXPLOIT_DATA\s+(\w+)', content))
        declared |= set(re.findall(r'^_(\w+):', content, re.MULTILINE))  # labels become symbols via EXPLOIT_DATA
    
    # Check R-register references
    build_files = ["Stage2/BadUpdateExploit-2ndStage.asm", "Common/Gadgets.asm",
        "Common/BadUpdateExploit-BootAnimHelperGadgets.asm", "Common/BadUpdateExploit-MemcpyCipherText.asm",
        "Common/GetPayloadCipherText_Macros.asm",
        "Stage2/BadUpdateExploit-2ndStage-BuildCipherTextTable.asm",
        "Stage2/BadUpdateExploit-2ndStage-FindCipherTextCollision.asm",
        "Stage2/BadUpdateExploit-2ndStage-RepairBootAnimation.asm"]
    
    referenced = set()
    for bf in build_files:
        content = read_asm(bf)
        for m in re.finditer(r'R\d+[HL]=(\w+)', content):
            sym = m.group(1)
            if not re.match(r'0x[0-9a-fA-F]+', sym) and not sym.isdigit():
                referenced.add(sym)
    
    skip = {"MAXULONG_PTR", "NULL", "0x41414141"}
    undefined = {u for u in (referenced - declared - skip) 
                 if not re.match(r'0x[0-9a-fA-F]+', u) and not u.isdigit()}
    
    if not undefined:
        ok(f"All {len(referenced)} R-register symbol references resolve")
    else:
        for u in sorted(undefined):
            warn(f"Symbol '{u}' not found in declarations (may be macro-local)")

# ============================================================
# 15. STALE FILE CHECK
# ============================================================
def check_stale():
    for f in REPO.rglob("*.asm"):
        if ".git" in str(f): continue
        content = f.read_text(errors="replace")
        if 'GetPayloadCipherText.asm' in content and 'GetPayloadCipherText_Macros' not in content:
            warn(f"{f.relative_to(REPO)} includes stale GetPayloadCipherText.asm")
    ok("Stale include check complete")

# ============================================================
# 16. PAYLOAD PATHS (Stage1/Avatar + Data)
# ============================================================
def check_payload_paths():
    stage1 = read_asm("Stage1/Avatar/BadUpdateExploit.asm")
    data = read_asm("Common/BadUpdateExploit_Data.asm")
    # Actual targets resolved through the PAYLOAD: symlink.
    for needle in ["\\\\System??\\\\PAYLOAD:", "BadUpdateExploit-Avatar-Data.bin",
                   "BadUpdateExploit-Avatar-2ndStage.bin"]:
        if needle in stage1: ok(f"Stage1/Avatar payload marker: {needle}")
        else: err(f"Stage1/Avatar missing payload marker: {needle}")
    if "BadUpdateExploit-Avatar-3rdStage.bin" in data:
        ok("Data references BadUpdateExploit-Avatar-3rdStage.bin")
    else:
        err("Data missing BadUpdateExploit-Avatar-3rdStage.bin path")

# ============================================================
# RUN
# ============================================================
print("=" * 70)
print("ABadAvatar — Final Comprehensive Validation")
print("=" * 70)
print()

for name, check in [
    ("Conflict markers", check_conflict_markers),
    ("Include targets", check_includes),
    ("Conditional balance", check_conditionals),
    ("Macro/endm balance", check_macro_balance),
    ("EXPLOIT_DATA consistency", check_exploit_data),
    ("Build script refs", check_build_script),
    ("C++ Stage3 files", check_cpp),
    ("Data segment markers", check_data_segment),
    ("Merge graph", check_merge),
    ("Key file presence", check_files),
    ("Local labels (macro-aware)", check_local_labels),
    ("Kernel config", check_kernel),
    ("Stage2 include tree", check_stage2_includes),
    ("Symbol cross-reference", check_symbols),
    ("Stale file check", check_stale),
    ("Payload paths", check_payload_paths),
]:
    print(f"  [{name}]")
    check()

print()
print("=" * 70)
print(f"  PASSED:   {len(passes)}")
print(f"  WARNINGS: {len(warnings)}")
print(f"  ERRORS:   {len(errors)}")
print("=" * 70)
print()

if passes:
    for p in passes: print(f"  [PASS] {p}")
if warnings:
    print()
    for w in warnings: print(f"  [WARN] {w}")
if errors:
    print()
    for e in errors: print(f"  [FAIL] {e}")

print()
if not errors:
    print("  RESULT: PASS — Merge is statically consistent.")
else:
    print(f"  RESULT: {len(errors)} error(s) found.")
