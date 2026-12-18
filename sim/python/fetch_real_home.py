"""Pull one real apartment out of Swiss Dwellings v3.0.0 without downloading the 932 MB zip: HTTP range reads of the zip's index and the start of geometries.csv, unpacked as a stream until the apartment's rows are past.

Run: python fetch_real_home.py --site 85 --apartment 10aa8e7b9b451068221b26aae3fa0620 --out ../data/real_homes/site85.json
"""
import argparse
import csv
import io
import json
import pathlib
import struct
import urllib.request
import zlib

URL = "https://zenodo.org/records/7788422/files/swiss-dwellings-v3.0.0.zip?download=1"
CREDITS = "Floor plan: Swiss Dwellings v3.0.0 by Archilyse AG, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), https://zenodo.org/records/7788422"
CHUNK = 1 << 20
MAX_BYTES = 64 << 20
KEEP = ("entity_type", "entity_subtype", "geometry", "height", "elevation", "building_id", "floor_id", "unit_usage")


def _get(a, b):
    req = urllib.request.Request(URL, headers={"Range": f"bytes={a}-{b}", "User-Agent": "belfy-sim"})
    with urllib.request.urlopen(req) as f:
        return f.read()


def _entry_start(name):
    size = int(urllib.request.urlopen(urllib.request.Request(URL, method="HEAD", headers={"User-Agent": "belfy-sim"})).headers["Content-Length"])
    tail = _get(size - 65536, size - 1)
    end = tail.rfind(b"PK\x05\x06")
    cd_size, cd_off = struct.unpack("<II", tail[end + 12:end + 20])
    cd = _get(cd_off, cd_off + cd_size - 1)
    p = 0
    while cd[p:p + 4] == b"PK\x01\x02":
        nl, el, cl = struct.unpack("<HHH", cd[p + 28:p + 34])
        off = struct.unpack("<I", cd[p + 42:p + 46])[0]
        if cd[p + 46:p + 46 + nl].decode().endswith(name):
            head = _get(off, off + 29)
            n, e = struct.unpack("<HH", head[26:30])
            return off + 30 + n + e
        p += 46 + nl + el + cl
    raise LookupError(f"{name} is not in the zip")


def rows_for(site, apartment):
    start, inflate, text, seen, done = _entry_start("geometries.csv"), zlib.decompressobj(-15), "", False, False
    header = None
    out = []
    for at in range(start, start + MAX_BYTES, CHUNK):
        text += inflate.decompress(_get(at, at + CHUNK - 1)).decode("utf-8", "ignore")
        lines = text.split("\n")
        text = lines.pop()
        if header is None:
            header = next(csv.reader([lines.pop(0)]))
        for row in csv.DictReader(io.StringIO("\n".join(lines)), fieldnames=header):
            mine = row["site_id"] == str(site) and row["apartment_id"] == apartment
            done = done or (seen and not mine and row["site_id"] != str(site))
            seen = seen or mine
            if mine:
                out.append({k: row[k] for k in KEEP})
        if done:
            return out
    raise LookupError(f"site {site} apartment {apartment} not finished in the first {MAX_BYTES >> 20} MB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", type=int, required=True)
    ap.add_argument("--apartment", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    rows = rows_for(args.site, args.apartment)
    pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(args.out).write_text(json.dumps({"CREDITS": CREDITS, "source": URL, "site_id": args.site, "apartment_id": args.apartment, "rows": rows}, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("wrote", args.out, len(rows), "rows")


if __name__ == "__main__":
    main()
