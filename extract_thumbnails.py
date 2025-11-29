#!/usr/bin/env python3
"""
Extract JPEG images from a raw disk/image dump by scanning for JPEG signatures.

Usage:
    python extract_jpegs_from_raw.py input.raw output_folder
"""

import sys
import os

JPEG_START = b"\xFF\xD8"   # JPEG SOI
JPEG_END   = b"\xFF\xD9"   # JPEG EOI

def extract_jpegs(raw_path: str, output_folder: str):
    if not os.path.exists(raw_path):
        print(f"Error: Input file '{raw_path}' not found.")
        return

    os.makedirs(output_folder, exist_ok=True)

    with open(raw_path, "rb") as f:
        data = f.read()

    found = 0
    pos = 0
    data_len = len(data)

    while True:
        # Find JPEG start
        start = data.find(JPEG_START, pos)
        if start == -1:
            break

        # Find JPEG end
        end = data.find(JPEG_END, start + 2)
        if end == -1:
            print("Warning: File ends after a start marker (corrupt JPEG?)")
            break

        # Include the final two bytes (FFD9)
        end += 2

        jpeg_bytes = data[start:end]
        found += 1

        out_path = os.path.join(output_folder, f"extracted_{found:03d}.jpg")
        with open(out_path, "wb") as out:
            out.write(jpeg_bytes)

        print(f"Extracted JPEG #{found} -> {out_path}")

        # Continue scanning after this JPEG
        pos = end

    print(f"\nDone. Extracted {found} JPEG(s).")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python extract_jpegs_from_raw.py <raw_file> <output_folder>")
        sys.exit(1)

    raw_file = sys.argv[1]
    output_folder = sys.argv[2]

    extract_jpegs(raw_file, output_folder)
