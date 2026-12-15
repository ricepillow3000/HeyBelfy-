"""Downloads the textures listed in sim/blender/textures.json into sim/godot/textures/<set>/ (not in git).

Run: python sim/blender/fetch_textures.py
A set with a zip takes only the listed jpg members. A file with no member is the download itself.
Every file is checked against its sha256 in textures.json before it is written.
"""
import hashlib
import io
import json
import os
import pathlib
import urllib.parse
import urllib.request
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent / "godot" / "textures"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save_verified(name, files, data, folder):
    found = {}
    for file, spec in files.items():
        content = zipfile.ZipFile(io.BytesIO(data)).read(spec["member"]) if "member" in spec else data
        if sha(content) != spec["sha256"]:
            raise SystemExit(f"{name}/{file}: sha256 does not match textures.json, wrote nothing for {name}")
        found[file] = content
    folder.mkdir(parents=True, exist_ok=True)
    for file, content in found.items():
        tmp = folder / f"{file}.tmp"
        tmp.write_bytes(content)
        os.replace(tmp, folder / file)


def download(url):
    if urllib.parse.urlparse(url).scheme != "https":
        raise SystemExit(f"{url}: only https downloads are allowed")
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "fetch-textures"}), timeout=120) as response:
        return response.read()


def main():
    for name, entry in json.loads((HERE / "textures.json").read_text(encoding="utf-8")).items():
        folder = OUT / name
        todo = {}
        for file, spec in entry["files"].items():
            if (folder / file).is_file() and sha((folder / file).read_bytes()) == spec["sha256"]:
                print(f"{name}/{file}: verified, already there")
            else:
                todo[file] = spec
        if todo:
            save_verified(name, todo, download(entry["url"]), folder)
            print(*(f"{name}/{file}: verified, downloaded" for file in todo), sep="\n")


if __name__ == "__main__":
    main()
