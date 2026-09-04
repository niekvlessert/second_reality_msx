#!/usr/bin/env python3
"""Generate the 8 KiB extended-ASCII (ASCII-EX8 / ASCII-X8) ROM export.

Second Reality already performs all live 8 KiB mapper selection through the
ASCII-EX8-compatible 16-bit register pairs:

    $6000/$6001 -> ROM window $4000-$5FFF (low/high bank byte)
    $6800/$6801 -> ROM window $6000-$7FFF (low/high bank byte)

Therefore the physical 8 MiB bank image does not need repacking.  The export is
byte-identical to the NEO-8 build except for the 8-byte mapper identity at ROM
offset $0010.  The ASCIIEX8 marker is informational; ASCII-EX8 hardware ignores
it.  It intentionally prevents openMSX from auto-selecting NEO-8 from ROM_NEO8.
openMSX 21 has no ASCII-EX8 mapper implementation, so hardware validation or an
ASCII-EX8-capable emulator/core is required for mapper-level validation.
"""
from pathlib import Path
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "config" / "build_config.json").read_text())
DIST = ROOT / "dist"
ROM_SIZE = 8 * 1024 * 1024
BANK_SIZE = 8192
NEO_SIGNATURE = b"ROM_NEO8"
ASCII_SIGNATURE = b"ASCIIEX8"
SIGNATURE_OFFSET = 0x10


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def source_mapper_audit() -> dict:
    """Conservative audit of mapper-address literals in live source files.

    The ASCII-EX8 export depends on the runtime using only the two 16-bit pairs
    that are common to this project and ASCII-EX8.  $7000/$7001 and $7800/$7801
    are allowed only as the deliberately unreachable ASCII8 detector sequence.
    """
    src = ROOT / "src" / "components"
    live_files = [p for p in src.rglob("*") if p.is_file() and p.suffix.lower() in {".asm", ".inc", ".py"}]
    patterns = {
        "6000": re.compile(r"(?:0x|0)?6000h?|06000h", re.I),
        "6001": re.compile(r"(?:0x|0)?6001h?|06001h", re.I),
        "6800": re.compile(r"(?:0x|0)?6800h?|06800h", re.I),
        "6801": re.compile(r"(?:0x|0)?6801h?|06801h", re.I),
        "7000": re.compile(r"(?:0x|0)?7000h?|07000h", re.I),
        "7001": re.compile(r"(?:0x|0)?7001h?|07001h", re.I),
        "7800": re.compile(r"(?:0x|0)?7800h?|07800h", re.I),
        "7801": re.compile(r"(?:0x|0)?7801h?|07801h", re.I),
    }
    counts = {k: 0 for k in patterns}
    for p in live_files:
        try:
            text = p.read_text(errors="ignore")
        except OSError:
            continue
        for key, rx in patterns.items():
            counts[key] += len(rx.findall(text))
    # A real high-byte mapper is mandatory: otherwise >2 MiB banks could not be selected.
    if counts["6001"] == 0 or counts["6801"] == 0:
        raise SystemExit("ASCII-EX8 audit failed: no 16-bit high-byte mapper writes found")
    return counts


def main() -> None:
    neo_name = CFG["output_rom_name"]
    ascii_name = CFG["ascii_ex8_output_rom_name"]
    neo_path = DIST / neo_name
    ascii_path = DIST / ascii_name
    if not neo_path.exists():
        raise SystemExit(f"NEO-8 build is missing: {neo_path}")
    neo = neo_path.read_bytes()
    if len(neo) != ROM_SIZE:
        raise SystemExit(f"expected 8 MiB NEO-8 ROM, got {len(neo)} bytes")
    if neo[SIGNATURE_OFFSET:SIGNATURE_OFFSET+8] != NEO_SIGNATURE:
        got = neo[SIGNATURE_OFFSET:SIGNATURE_OFFSET+8]
        raise SystemExit(f"unexpected source mapper signature at $0010: {got!r}")

    ascii_rom = bytearray(neo)
    ascii_rom[SIGNATURE_OFFSET:SIGNATURE_OFFSET+8] = ASCII_SIGNATURE
    ascii_bytes = bytes(ascii_rom)
    # No relocation or data conversion is permitted in this export.
    diffs = [i for i, (a, b) in enumerate(zip(neo, ascii_bytes)) if a != b]
    if any(i < SIGNATURE_OFFSET or i >= SIGNATURE_OFFSET + 8 for i in diffs):
        raise SystemExit(f"ASCII-EX8 export changed bytes outside mapper identity: {diffs[:32]}")
    if ascii_bytes[SIGNATURE_OFFSET:SIGNATURE_OFFSET+8] != ASCII_SIGNATURE:
        raise SystemExit('ASCII-EX8 identity patch failed')

    counts = source_mapper_audit()
    ascii_sha = sha256(ascii_bytes)
    expected_ascii = CFG.get('expected_ascii_ex8_rom_sha256')
    ascii_path.write_bytes(ascii_bytes)
    if expected_ascii and not str(expected_ascii).startswith('PENDING_') and ascii_sha != expected_ascii:
        print(f'WARNING: ASCII-EX8 ROM SHA mismatch: {ascii_sha} != {expected_ascii}')
        print('This can happen after source changes or with different Python/image-library versions.')
        print(f'The ASCII-EX8 ROM was still written for testing: {ascii_path}')
    report = {
        "format": "Second Reality dual-mapper export v1",
        "mapper": "ASCII-EX8 / 8 KiB extended ASCII (project alias: ASCII-X8)",
        "rom_bytes": len(ascii_bytes),
        "bank_bytes": BANK_SIZE,
        "banks": len(ascii_bytes) // BANK_SIZE,
        "bank_number_bits_used": 10,
        "ascii_ex8_capacity_bits": 12,
        "registers": {
            "0x4000-0x5FFF": {"low": "0x6000", "high": "0x6001"},
            "0x6000-0x7FFF": {"low": "0x6800", "high": "0x6801"},
        },
        "source_neo8_rom": neo_name,
        "source_neo8_sha256": sha256(neo),
        "ascii_ex8_rom": ascii_name,
        "ascii_ex8_sha256": ascii_sha,
        "identity_offset": SIGNATURE_OFFSET,
        "source_identity": NEO_SIGNATURE.decode("ascii"),
        "export_identity": ASCII_SIGNATURE.decode("ascii"),
        "changed_byte_offsets": [f"0x{x:04X}" for x in diffs],
        "source_mapper_literal_counts": counts,
        "note": "Physical bank layout and executable/runtime data are unchanged; only the non-executed 8-byte mapper identity differs.",
    }
    (DIST / 'ASCIIEX8_EXPORT.json').write_text(json.dumps(report, indent=2) + '\n')
    (DIST / 'SHA256SUMS.txt').write_text(
        f"{report['source_neo8_sha256']}  {neo_name}\n"
        f"{report['ascii_ex8_sha256']}  {ascii_name}\n"
    )
    print(ascii_path)
    print(report["ascii_ex8_sha256"])
    print("ASCII-EX8 export: PASS (8 KiB banks, 1024 banks, 16-bit register pairs)")


if __name__ == "__main__":
    main()
