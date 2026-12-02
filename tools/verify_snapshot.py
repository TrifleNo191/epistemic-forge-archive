#!/usr/bin/env python3
"""Verify one snapshot of the Epistemic Forge archive.

Usage:
    python tools/verify_snapshot.py archives/EpistemicForge_Archive_2026-12-02 [--update-index]

Checks that every file listed in SHA256SUMS.txt exists with the listed SHA-256, that no
unlisted file sits in the folder, and that SHA256SUMS.txt.ots is a proof for this
SHA256SUMS.txt, reporting whether it is complete (anchored in a Bitcoin block) or pending.
A full check of the proof against the Bitcoin chain needs https://opentimestamps.org or
the OpenTimestamps client.

With --update-index, records the timestamp state in ARCHIVE.json and README.md. Files
inside the snapshot folder are never touched.

Standard library only. License: MIT.
"""
import argparse, hashlib, json, os, re, sys

OTS_MAGIC = b"\x00OpenTimestamps\x00\x00Proof\x00\xbf\x89\xe2\xe8\x84\xe8\x92\x94"
BITCOIN_TAG = bytes.fromhex("0588960d73d71901")
PENDING_TAG = bytes.fromhex("83dfe30d2ef90c8e")


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def check_ots(ots, target):
    b = open(ots, "rb").read()
    if not b.startswith(OTS_MAGIC):
        return "INVALID", "not an OpenTimestamps proof"
    if len(b) < 65 or b[31] != 0x01 or b[32] != 0x08:
        return "INVALID", "unexpected version or hash type"
    if b[33:65].hex() != sha_file(target):
        return "INVALID", "proof is for a different file"
    if BITCOIN_TAG in b:
        return "COMPLETE", "anchored in a Bitcoin block"
    if PENDING_TAG in b:
        return "PENDING", "not yet anchored; upgrade it at opentimestamps.org"
    return "INVALID", "no known attestation"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--update-index", action="store_true")
    a = ap.parse_args()
    folder = os.path.abspath(a.folder)
    repo = os.path.abspath(os.path.join(folder, "..", ".."))
    ok, n = True, 0

    sums = os.path.join(folder, "SHA256SUMS.txt")
    raw = open(sums, "rb").read()
    if b"\r" in raw:
        print("FAIL  SHA256SUMS.txt contains CR characters: it was re-saved with Windows line endings")
        ok = False
    listed = set()
    for line in raw.decode("utf-8").splitlines():
        m = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if not m:
            print(f"FAIL  malformed line {line!r}"); ok = False; continue
        h, rel = m.groups(); listed.add(rel); n += 1
        p = os.path.join(folder, *rel.split("/"))
        if not os.path.isfile(p):
            print(f"FAIL  missing  {rel}"); ok = False
        elif sha_file(p) != h:
            print(f"FAIL  changed  {rel}"); ok = False
    for dp, _, fns in os.walk(folder):
        for fn in fns:
            rel = os.path.relpath(os.path.join(dp, fn), folder).replace(os.sep, "/")
            if rel not in listed and not re.match(r"^SHA256SUMS\.txt(\..+)?$", rel):
                print(f"FAIL  unlisted {rel}"); ok = False
    print(f"{'ok  ' if ok else 'FAIL'}  checked {n} files against SHA256SUMS.txt")

    ots = sums + ".ots"
    if os.path.exists(ots):
        state, why = check_ots(ots, sums)
    else:
        state, why = "PENDING", "no SHA256SUMS.txt.ots yet"
    print(f"{'ok  ' if state == 'COMPLETE' else 'PEND' if state == 'PENDING' else 'FAIL'}  timestamp: {state}, {why}")
    ok &= state != "INVALID"
    complete = state == "COMPLETE"
    print("\nRESULT:", "all checks passed" if ok else "PROBLEMS FOUND", "|",
          "timestamp complete" if complete else "timestamp pending")

    if a.update_index and ok:
        idx_path = os.path.join(repo, "ARCHIVE.json")
        idx = json.load(open(idx_path, encoding="utf-8"))
        for sn in idx["snapshots"]:
            if sn["folder"].endswith(os.path.basename(folder)):
                sn["timestamp_complete"] = complete
        with open(idx_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(idx, ensure_ascii=False, indent=2) + "\n")
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from make_snapshot import update_readme_table
        update_readme_table(repo, idx)
        print("ARCHIVE.json and README.md updated.")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
