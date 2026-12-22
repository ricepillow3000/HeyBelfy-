"""Get the CC0 Poly Haven pieces the real house uses: each model's 1k glTF packed into one .glb, and the floor and wall textures.

Run: python fetch_cc0_assets.py --work DIR [--only NAME ...]   (DIR is an empty scratch folder for the raw downloads; --only fetches just those models)
"""
import argparse
import json
import os
import pathlib
import struct
import urllib.parse
import urllib.request

GODOT = pathlib.Path(__file__).resolve().parents[1] / "godot"
MODELS_OUT = GODOT / "models" / "cc0"
TEXTURES_OUT = GODOT / "assets"
API = "https://api.polyhaven.com/files/"
SCHEME = "https"
HOSTS = ("api.polyhaven.com", "dl.polyhaven.org")
MAX_BYTES = 64 << 20
MODELS = ("sofa_02", "GothicBed_01", "CoffeeTable_01", "desk_lamp_arm_01", "potted_plant_02", "Shelf_01", "side_table_01",
          "ArmChair_01", "painted_wooden_chair_01", "wooden_table_02", "small_wooden_table_01", "Television_01",
          "wooden_display_shelves_01", "book_encyclopedia_set_01",
          "hanging_picture_frame_02", "potted_plant_04")
TEXTURES = ("laminate_floor_02", "beige_wall_001")
MAPS = {"Diffuse": "diff", "nor_gl": "nor_gl"}
MIME = {".jpg": "image/jpeg", ".png": "image/png"}
CREDITS = "All files here are CC0 from Poly Haven (https://polyhaven.com/license), no credit needed. Pages: " + ", ".join(f"https://polyhaven.com/a/{m}" for m in MODELS + TEXTURES)


def _check(url):
    parts = urllib.parse.urlparse(url)
    if parts.scheme != SCHEME or parts.hostname not in HOSTS:
        raise ValueError(f"only {SCHEME} from {' or '.join(HOSTS)}, not {url}")


class _CheckEveryHop(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _check(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_OPENER = urllib.request.build_opener(_CheckEveryHop)


def _get(url):
    _check(url)
    with _OPENER.open(urllib.request.Request(url, headers={"User-Agent": "belfy-sim"}), timeout=60) as f:
        data = f.read(MAX_BYTES + 1)
        promised = f.headers.get("Content-Length")
    if len(data) > MAX_BYTES:
        raise ValueError(f"{url} sent more than {MAX_BYTES} bytes, the cap for one file")
    if promised is not None and len(data) != int(promised):
        raise OSError(f"{url} was cut off: got {len(data)} of {promised} bytes")
    return data


def _inside(folder, rel):
    """The path for rel inside folder, as long as it stays inside."""
    path = (folder / rel).resolve()
    if not path.is_relative_to(folder.resolve()):
        raise ValueError(f"{rel} leaves {folder}")
    return path


def _write(path, data):
    part = path.with_name(path.name + ".part")
    try:
        part.write_bytes(data)
    except BaseException:
        part.unlink(missing_ok=True)
        raise
    os.replace(part, path)


def _pad(data, fill=b"\0"):
    return data + fill * (-len(data) % 4)


def pack(gltf_path):
    """One glTF with its .bin and images, as the bytes of a single .glb."""
    gltf = json.loads(gltf_path.read_text(encoding="utf-8"))
    base = gltf_path.parent
    blob = bytearray()
    starts = []
    for buf in gltf["buffers"]:
        starts.append(len(blob))
        blob += _pad(_inside(base, buf.pop("uri")).read_bytes())
    for view in gltf["bufferViews"]:
        view["byteOffset"] = view.get("byteOffset", 0) + starts[view["buffer"]]
        view["buffer"] = 0
    for image in gltf.get("images", []):
        uri = image.pop("uri")
        image["bufferView"] = len(gltf["bufferViews"])
        image["mimeType"] = MIME[pathlib.Path(uri).suffix.lower()]
        data = _inside(base, uri).read_bytes()
        gltf["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)})
        blob += _pad(data)
    gltf["buffers"] = [{"byteLength": len(blob)}]
    head = _pad(json.dumps(gltf, separators=(",", ":")).encode(), b" ")
    body = bytes(blob)
    total = 12 + 8 + len(head) + 8 + len(body)
    return struct.pack("<III", 0x46546C67, 2, total) + struct.pack("<II", len(head), 0x4E4F534A) + head + struct.pack("<II", len(body), 0x004E4942) + body


def fetch_model(name, work):
    files = json.loads(_get(API + name))["gltf"]["1k"]["gltf"]
    folder = work / name
    gltf = folder / pathlib.Path(files["url"]).name
    for rel, info in {gltf.name: files, **files["include"]}.items():
        path = _inside(folder, rel)
        path.parent.mkdir(parents=True, exist_ok=True)
        _write(path, _get(info["url"]))
    out = MODELS_OUT / f"{name.lower()}.glb"
    out.parent.mkdir(parents=True, exist_ok=True)
    _write(out, pack(gltf))
    return out


def fetch_texture(name):
    files = json.loads(_get(API + name))
    outs = []
    for key, short in MAPS.items():
        out = TEXTURES_OUT / f"polyhaven_{name}" / f"{name}_{short}_1k.jpg"
        out.parent.mkdir(parents=True, exist_ok=True)
        _write(out, _get(files[key]["1k"]["jpg"]["url"]))
        outs.append(out)
    return outs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--only", nargs="*", default=[], help="just these names, so files already in git stay untouched")
    args = ap.parse_args()
    work = pathlib.Path(args.work)
    only = set(args.only)
    MODELS_OUT.mkdir(parents=True, exist_ok=True)
    made = ([fetch_model(m, work) for m in MODELS if not only or m in only]
            + [p for t in TEXTURES if not only or t in only for p in fetch_texture(t)])
    (MODELS_OUT / "LICENSE.txt").write_text(CREDITS + "\n", encoding="utf-8", newline="\n")
    for p in made:
        print(f"{p.stat().st_size / 1e6:6.2f} MB  {p.name}")
    print(f"{sum(p.stat().st_size for p in made) / 1e6:6.2f} MB total")


if __name__ == "__main__":
    main()
