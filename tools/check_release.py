#!/usr/bin/env python3
"""Offline repository-layout / privacy sanity check; not the official HACS validator."""
from pathlib import Path
import argparse
import ast
import json
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = "localthings_energy"
COMPONENT = ROOT / "custom_components" / DOMAIN
EXCLUDED_DIRS = {".git", "__pycache__", ".venv", ".pytest_cache"}
FORBIDDEN_SUFFIXES = {".db", ".sqlite", ".sqlite3", ".csv", ".pem", ".key", ".crt", ".cer",
                      ".p12", ".pfx", ".log", ".jsonl", ".zip"}
PATTERNS = {
    "private LAN address": r"(?<![\d.])(?:192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2[0-9]|3[01])\.\d{1,3}\.\d{1,3})(?![\d.])",
    "UUID literal": r"\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b",
    "MAC literal": r"(?<![0-9a-f:])(?:[0-9a-f]{2}:){5}[0-9a-f]{2}(?![0-9a-f:])",
    "private credential block": r"-----BEGIN (?:[A-Z ]*PRIVATE KEY|CERTIFICATE)-----",
    "GitHub token literal": r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b",
    "JWT-like literal": r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b",
    "long hexadecimal literal": r"(?<![0-9a-f])[0-9a-f]{32,64}(?![0-9a-f])",
}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--publication", action="store_true", help="Require gates for initial public alpha; never publishes")
parser.add_argument("--announcement", action="store_true", help="Also require validated public HACS install before wider promotion")
args = parser.parse_args()
errors = []
def require(condition, label):
    if not condition:
        errors.append(label)

require([x.name for x in (ROOT / "custom_components").iterdir() if x.is_dir()] == [DOMAIN],
        "Expected exactly one integration directory")
for rel in ("README.md", "hacs.json", "SECURITY.md", "CONTRIBUTING.md",
            "LICENSE", "docs/release-notes-2027.1.0-alpha.1.md",
            ".github/workflows/tests.yml", ".github/workflows/validate.yml",
            ".github/ISSUE_TEMPLATE/bug_report.yml", ".github/ISSUE_TEMPLATE/compatibility.yml"):
    require((ROOT / rel).is_file(), f"Missing {rel}")
manifest = json.loads((COMPONENT / "manifest.json").read_text())
hacs = json.loads((ROOT / "hacs.json").read_text())
require(list(manifest) == ["domain", "name"] + sorted(set(manifest) - {"domain", "name"}),
        "Manifest keys must be domain, name, then alphabetical (hassfest)")
require(manifest.get("domain") == DOMAIN and manifest.get("config_flow") is True, "Domain/config-flow mismatch")
require(manifest.get("name") == hacs.get("name") == "LocalThings Energy", "Name mismatch")
for key in ("documentation", "issue_tracker", "codeowners", "version"):
    require(bool(manifest.get(key)), f"Manifest missing {key}")
require(manifest.get("issue_tracker") == manifest.get("documentation", "") + "/issues", "Issue URL mismatch")
require(bool(re.fullmatch(r"\d{4}\.(?:[1-9]|1[0-2])\.\d+-alpha\.[1-9]\d*", manifest.get("version", ""))), "Expected alpha version")
require(hacs.get("homeassistant") == "2026.12.4", "Distribution floor changed; verify evidence first")

def leaf_keys(v, root=""):
    if isinstance(v, dict):
        return {leaf for k, item in v.items() for leaf in leaf_keys(item, f"{root}/{k}")}
    return {root}
raw = json.loads((COMPONENT / "strings.json").read_text())
for lang in ("de", "en"):
    trans = json.loads((COMPONENT / "translations" / f"{lang}.json").read_text())
    require(leaf_keys(trans) == leaf_keys(raw), f"Translation keys differ: {lang}")
for name, size in (("icon.png", 256), ("icon@2x.png", 512)):
    p = COMPONENT / "brand" / name
    b = p.read_bytes()
    require(b[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", b[16:24]) == (size, size),
            f"Invalid brand image dimensions: {name}")

# Only explicitly reviewed/generated README graphics are permitted. Check dimensions
# and reject embedded metadata (including text and EXIF) in all approved PNGs.
doc_images = {
    ROOT / "docs" / "media" / f"{kind}-{lang}.png": size
    for kind, size in (("setup", (1320, 530)), ("evidence", (1320, 890)),
                     ("dashboard-demo", (1320, 760)))
    for lang in ("de", "en")
}
approved_images = {
    COMPONENT / "brand" / "icon.png": (256, 256),
    COMPONENT / "brand" / "icon@2x.png": (512, 512),
    COMPONENT / "brand" / "logo.png": (868, 256),
    COMPONENT / "brand" / "logo@2x.png": (1736, 512),
    COMPONENT / "brand" / "dark_logo.png": (868, 256),
    COMPONENT / "brand" / "dark_logo@2x.png": (1736, 512),
    ROOT / "docs" / "media" / "brand-header.png": (1320, 360),
    **doc_images,
}
for path, size in approved_images.items():
    require(path.is_file(), f"Missing image: {path.relative_to(ROOT)}")
    if not path.is_file():
        continue
    data = path.read_bytes()
    require(len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n"
            and struct.unpack(">II", data[16:24]) == size,
            f"Wrong image format/size: {path.relative_to(ROOT)}")
    offset = 8
    types = []
    while offset + 12 <= len(data):
        length, chunk = struct.unpack(">I4s", data[offset:offset+8])
        types.append(chunk)
        offset += length + 12
        if chunk == b"IEND":
            break
    require(offset == len(data) and bool(types) and types[-1] == b"IEND"
            and not set(types) & {b"tEXt", b"iTXt", b"zTXt", b"eXIf"},
            f"Invalid or metadata-bearing PNG: {path.relative_to(ROOT)}")
for rel, prefix, lang in (("README.md", "docs/media/", "en"),
                          ("docs/README-de.md", "media/", "de")):
    readme = (ROOT / rel).read_text()
    require(f"]({prefix}brand-header.png)" in readme,
            f"README wordmark not embedded: {rel}")
    for kind in ("setup", "evidence", "dashboard-demo"):
        require(f"]({prefix}{kind}-{lang}.png)" in readme,
                f"README graphic not embedded: {rel}, {kind}")

    require(f"]({prefix}setup-walkthrough-{lang}.gif)" in readme,
            f"README walkthrough not embedded: {rel}")

approved_gifs = {ROOT / "docs" / "media" / f"setup-walkthrough-{lang}.gif"
                 for lang in ("de", "en")}
# Parse the GIF block layout rather than accepting arbitrary binary uploads.
# Allow only the animation loop and graphic-control extensions.
def valid_walkthrough(data):
    if len(data) < 14 or data[:6] != b"GIF89a" or struct.unpack("<HH", data[6:10]) != (1320, 590):
        return False
    def skip_table(pos, packed):
        return pos + (3 * (2 ** ((packed & 7) + 1)) if packed & 128 else 0)
    def skip_blocks(pos):
        while pos < len(data):
            size = data[pos]
            pos += 1
            if size == 0:
                return pos
            pos += size
        raise ValueError("GIF block not terminated")
    pos = skip_table(13, data[10]); frames = 0
    try:
        while pos < len(data):
            marker = data[pos]; pos += 1
            if marker == 0x3B:  # trailer
                return pos == len(data) and frames == 4
            if marker == 0x21:  # extension
                label = data[pos]; pos += 1
                if label == 0xFF:
                    if data[pos:pos+12] != b"\x0bNETSCAPE2.0":
                        return False
                elif label != 0xF9:
                    return False
                pos = skip_blocks(pos)
            elif marker == 0x2C:  # image descriptor
                pos = skip_table(pos + 9, data[pos + 8])
                pos = skip_blocks(pos + 1)  # LZW minimum code size
                frames += 1
            else:
                return False
    except (IndexError, ValueError):
        return False
    return False
for path in approved_gifs:
    require(path.is_file() and valid_walkthrough(path.read_bytes()),
            f"Missing, invalid or metadata-bearing animated guide: {path.relative_to(ROOT)}")

license_file = ROOT / "LICENSE"
if license_file.is_file():
    license_text = license_file.read_text()
    require(license_text.startswith("MIT License\n\nCopyright (c) 2027 MrNoooooooob\n")
            and "THE SOFTWARE IS PROVIDED" in license_text
            and "DRAFT" not in license_text, "Unexpected MIT license content")
require(not (ROOT / "LICENSE-MIT-PROPOSED.txt").exists(), "License draft still present")

checked = 0
for p in ROOT.rglob("*"):
    rel = p.relative_to(ROOT)
    if any(d in EXCLUDED_DIRS for d in rel.parts):
        continue
    if p.is_symlink():
        errors.append(f"Unexpected symlink: {rel}")
        continue
    if not p.is_file():
        continue
    checked += 1
    require(p.suffix.lower() not in FORBIDDEN_SUFFIXES, f"Private artifact type: {rel}")
    require(not any(part.lower() in {".storage", "private", "backup", "backups", "reference-data", "config"}
                    for part in rel.parts) and not p.name.startswith(".env")
            and p.name.lower() not in {"secrets.yaml", "configuration.yaml", ".ds_store"},
            f"Private artifact path: {rel}")
    if p.suffix.lower() == ".gif":
        require(p in approved_gifs, f"Unexpected animation: {rel}")
        continue
    if p.suffix.lower() == ".png":
        require(p in approved_images, f"Unexpected image: {rel}")
        continue
    try:
        s = p.read_text(encoding="utf-8")
    except UnicodeError:
        errors.append(f"Unexpected binary file: {rel}")
        continue
    if p.suffix == ".py":
        ast.parse(s, filename=str(rel))
    if p.suffix == ".json":
        json.loads(s)
    if p == Path(__file__).resolve():
        # Its patterns describe private data; do not scan the pattern definitions as data.
        continue
    for name, pattern in PATTERNS.items():
        if re.search(pattern, s, re.I):
            errors.append(f"Potential {name}: {rel} (inspect locally; matched value not printed)")
if args.publication or args.announcement:
    checklist = (ROOT / "docs" / "release-checklist.md").read_text()
    gates = ("PRIVATE_REVIEW", "PUBLIC_APPROVAL", "PRIVATE_CI", "FRESH_SETUP", "PROVENANCE")
    require("- [x] Explicit owner approval of this candidate for experimental publication" in checklist, "New candidate release approval remains open")
    if args.announcement:
        gates += ("PUBLIC_HACS",)
    for gate in gates:
        require(f"- [x] **{gate}:**" in checklist, f"Publication gate open: {gate}")
if errors:
    for error in errors:
        print("FAIL:", error)
    sys.exit(1)
print(f"PASS: {checked} files inspected; metadata, translations, layout, syntax and basic privacy patterns")
print("Limited offline check only; not a secret-scanning guarantee or official HACS validation.")
if not args.publication and not args.announcement:
    print("Offline package validation does not authorize publication. Check mandatory release gates separately.")
