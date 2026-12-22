import http.server
import json
import struct
import threading

import fetch_cc0_assets as F
import pytest


def tiny_gltf(folder, buffer_uri="model.bin", image_uri="tex.jpg"):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "model.bin").write_bytes(b"\1\2\3\4")
    (folder / "tex.jpg").write_bytes(b"\xff\xd8pix")
    gltf = {
        "asset": {"version": "2.0"},
        "buffers": [{"uri": buffer_uri, "byteLength": 4}],
        "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": 4}],
        "images": [{"uri": image_uri}],
    }
    path = folder / "model.gltf"
    path.write_text(json.dumps(gltf), encoding="utf-8")
    return path


def test_pack_makes_a_glb(tmp_path):
    data = F.pack(tiny_gltf(tmp_path / "ok"))
    magic, version, total = struct.unpack("<III", data[:12])
    assert (magic, version, total) == (0x46546C67, 2, len(data))


@pytest.mark.parametrize("uri", ["../escape.bin", "sub/../../escape.bin"])
def test_pack_refuses_a_buffer_outside_its_folder(tmp_path, uri):
    (tmp_path / "escape.bin").write_bytes(b"secret")
    with pytest.raises(ValueError):
        F.pack(tiny_gltf(tmp_path / "bad", buffer_uri=uri))


def test_pack_refuses_an_image_outside_its_folder(tmp_path):
    (tmp_path / "escape.jpg").write_bytes(b"secret")
    with pytest.raises(ValueError):
        F.pack(tiny_gltf(tmp_path / "bad", image_uri="../escape.jpg"))


@pytest.mark.parametrize("url", [
    "https://evil.example.com/sofa.gltf",
    "http://dl.polyhaven.org/sofa.gltf",
    "https://dl.polyhaven.org.evil.example.com/sofa.gltf",
    "file:///etc/passwd",
])
def test_get_refuses_urls_that_are_not_poly_haven_over_https(url):
    with pytest.raises(ValueError):
        F._get(url)


def test_get_allows_poly_haven_and_waits_at_most_a_minute(monkeypatch):
    seen = {}

    class Fake:
        headers = {}

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self, n):
            return b"ok"

    def fake_open(req, timeout=None):
        seen["url"] = req.full_url
        seen["timeout"] = timeout
        return Fake()

    monkeypatch.setattr(F._OPENER, "open", fake_open)
    assert F._get("https://dl.polyhaven.org/file/sofa.gltf") == b"ok"
    assert seen["timeout"] == 60


def _serve(handler):
    server = http.server.HTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class _Quiet(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass


def test_get_checks_every_redirect_hop(monkeypatch):
    class Other(_Quiet):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Length", "6")
            self.end_headers()
            self.wfile.write(b"secret")

    other = _serve(Other)

    class Hop(_Quiet):
        def do_GET(self):
            self.send_response(302)
            self.send_header("Location", f"http://localhost:{other.server_port}/x")
            self.end_headers()

    hop = _serve(Hop)
    monkeypatch.setattr(F, "SCHEME", "http")
    monkeypatch.setattr(F, "HOSTS", ("127.0.0.1",))
    with pytest.raises(ValueError, match="localhost"):
        F._get(f"http://127.0.0.1:{hop.server_port}/")


def test_get_stops_a_download_past_the_size_cap(monkeypatch):
    class Big(_Quiet):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Length", "100")
            self.end_headers()
            self.wfile.write(b"x" * 100)

    big = _serve(Big)
    monkeypatch.setattr(F, "SCHEME", "http")
    monkeypatch.setattr(F, "HOSTS", ("127.0.0.1",))
    monkeypatch.setattr(F, "MAX_BYTES", 16)
    with pytest.raises(ValueError, match="more than"):
        F._get(f"http://127.0.0.1:{big.server_port}/")
    monkeypatch.setattr(F, "MAX_BYTES", 100)
    assert F._get(f"http://127.0.0.1:{big.server_port}/") == b"x" * 100


def test_get_refuses_a_download_cut_off_part_way(monkeypatch):
    class Cut(_Quiet):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Length", "100")
            self.end_headers()
            self.wfile.write(b"x" * 40)
            self.close_connection = True

    cut = _serve(Cut)
    monkeypatch.setattr(F, "SCHEME", "http")
    monkeypatch.setattr(F, "HOSTS", ("127.0.0.1",))
    with pytest.raises(OSError, match="40 of 100"):
        F._get(f"http://127.0.0.1:{cut.server_port}/")


def test_fetch_model_refuses_an_include_path_outside_its_folder(tmp_path, monkeypatch):
    files = {
        "gltf": {"1k": {"gltf": {
            "url": "https://dl.polyhaven.org/file/model.gltf",
            "include": {"../../escape.bin": {"url": "https://dl.polyhaven.org/file/escape.bin"}},
        }}}
    }
    monkeypatch.setattr(F, "MODELS_OUT", tmp_path / "out")
    monkeypatch.setattr(F, "_get", lambda url: json.dumps(files).encode() if "api." in url else tiny_gltf(tmp_path / "src").read_bytes())
    with pytest.raises(ValueError):
        F.fetch_model("thing", tmp_path / "work")
    assert not list(tmp_path.rglob("escape.bin"))


def test_fetch_model_writes_a_glb(tmp_path, monkeypatch):
    source = tiny_gltf(tmp_path / "source")
    files = {
        "gltf": {"1k": {"gltf": {
            "url": "https://dl.polyhaven.org/file/model.gltf",
            "include": {
                "model.bin": {"url": "https://dl.polyhaven.org/file/model.bin"},
                "textures/tex.jpg": {"url": "https://dl.polyhaven.org/file/tex.jpg"},
            },
        }}}
    }
    source.write_text(source.read_text(encoding="utf-8").replace("tex.jpg", "textures/tex.jpg"), encoding="utf-8")
    body = {
        "model.gltf": source.read_bytes(),
        "model.bin": b"\1\2\3\4",
        "tex.jpg": b"\xff\xd8pix",
    }
    monkeypatch.setattr(F, "MODELS_OUT", tmp_path / "out")
    monkeypatch.setattr(F, "_get", lambda url: json.dumps(files).encode() if "api." in url else body[url.rsplit("/", 1)[1]])
    out = F.fetch_model("Thing_01", tmp_path / "work")
    assert out == tmp_path / "out" / "thing_01.glb"
    assert struct.unpack("<I", out.read_bytes()[:4])[0] == 0x46546C67


def test_write_keeps_the_old_file_when_the_new_one_fails(tmp_path):
    path = tmp_path / "model.glb"
    path.write_bytes(b"old")
    with pytest.raises(TypeError):
        F._write(path, "not bytes")
    assert path.read_bytes() == b"old"
    assert [p.name for p in tmp_path.iterdir()] == ["model.glb"]


def test_every_model_name_is_in_the_license_file():
    names = F.MODELS + F.TEXTURES
    text = (F.MODELS_OUT / "LICENSE.txt").read_text(encoding="utf-8")
    assert [n for n in names if f"https://polyhaven.com/a/{n}" not in text] == []


def test_the_committed_cc0_folder_stays_small():
    total = sum(p.stat().st_size for p in F.MODELS_OUT.glob("*.glb")) + (F.MODELS_OUT / "LICENSE.txt").stat().st_size
    assert total < 25e6


def test_every_listed_model_has_a_file_on_disk():
    assert [n for n in F.MODELS if not (F.MODELS_OUT / f"{n.lower()}.glb").exists()] == []
