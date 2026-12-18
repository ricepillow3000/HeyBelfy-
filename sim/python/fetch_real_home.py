"""Pull one real apartment out of Swiss Dwellings v3.0.0 without saving the 932 MB zip: HTTP range reads of the zip's index, then geometries.csv streamed and unpacked to its end, keeping only the apartment's rows.

Run: python fetch_real_home.py --site 85 --apartment 10aa8e7b9b451068221b26aae3fa0620 --out ../data/real_homes/site85.json
"""
import argparse
import codecs
import csv
import json
import pathlib
import struct
import urllib.request
import zlib

URL = "https://zenodo.org/records/7788422/files/swiss-dwellings-v3.0.0.zip?download=1"
CREDITS = "Floor plan: Swiss Dwellings v3.0.0 by Archilyse AG, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), https://zenodo.org/records/7788422"
CHUNK = 1 << 20
MAX_BYTES = 512 << 20
TIMEOUT = 60
KEEP = ("entity_type", "entity_subtype", "geometry", "height", "elevation", "building_id", "floor_id", "unit_usage")


def _stream(a, b):
    req = urllib.request.Request(URL, headers={"Range": f"bytes={a}-{b}", "User-Agent": "belfy-sim"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as f:
        if f.status != 206 or not f.headers.get("Content-Range", "").startswith(f"bytes {a}-"):
            raise OSError(f"asked for bytes {a}-{b} but the server answered {f.status} without a 206 range")
        left = b - a + 1
        while left > 0 and (part := f.read(min(CHUNK, left))):
            left -= len(part)
            yield part


def _get(a, b):
    return b"".join(_stream(a, b))


def _entry(name):
    head = urllib.request.Request(URL, method="HEAD", headers={"User-Agent": "belfy-sim"})
    with urllib.request.urlopen(head, timeout=TIMEOUT) as f:
        size = int(f.headers["Content-Length"])
    tail = _get(max(0, size - 65536), size - 1)
    end = tail.rfind(b"PK\x05\x06")
    cd_size, cd_off = struct.unpack("<II", tail[end + 12:end + 20])
    cd = _get(cd_off, cd_off + cd_size - 1)
    p = 0
    while cd[p:p + 4] == b"PK\x01\x02":
        packed = struct.unpack("<I", cd[p + 20:p + 24])[0]
        nl, el, cl = struct.unpack("<HHH", cd[p + 28:p + 34])
        off = struct.unpack("<I", cd[p + 42:p + 46])[0]
        if cd[p + 46:p + 46 + nl].decode().endswith(name):
            head = _get(off, off + 29)
            n, e = struct.unpack("<HH", head[26:30])
            return off + 30 + n + e, packed
        p += 46 + nl + el + cl
    raise LookupError(f"{name} is not in the zip")


def _lines(name):
    start, packed = _entry(name)
    inflate, decode, text = zlib.decompressobj(-15), codecs.getincrementaldecoder("utf-8")(), ""
    for part in _stream(start, start + min(packed, MAX_BYTES) - 1):
        text += decode.decode(inflate.decompress(part))
        *lines, text = text.split("\n")
        yield from (line + "\n" for line in lines)
    if not inflate.eof:
        raise LookupError(f"{name} did not reach its end within the {MAX_BYTES >> 20} MB cap or the download stopped early, so the apartment may be missing rows")
    text += decode.decode(b"", final=True)
    if text:
        yield text


def rows_for(site, apartment):
    csv.field_size_limit(1 << 30)
    out = [{k: row[k] for k in KEEP} for row in csv.DictReader(_lines("geometries.csv")) if row["site_id"] == str(site) and row["apartment_id"] == apartment]
    if not out:
        raise LookupError(f"site {site} apartment {apartment} is not in geometries.csv")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", type=int, required=True)
    ap.add_argument("--apartment", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    rows = rows_for(args.site, args.apartment)
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text(json.dumps({"CREDITS": CREDITS, "source": URL, "site_id": args.site, "apartment_id": args.apartment, "rows": rows}, indent=1) + "\n", encoding="utf-8", newline="\n")
    tmp.replace(out)
    print("wrote", out, len(rows), "rows")


if __name__ == "__main__":
    main()
