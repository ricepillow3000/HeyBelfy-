import builtins
import io
import os
import socket
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pytest


@pytest.fixture
def leaves_no_trace(monkeypatch):
    cv2 = pytest.importorskip("cv2")

    def refuse(*args, **kwargs):
        raise AssertionError("her eyes must never save anything or touch the network")

    @contextmanager
    def guard():
        with monkeypatch.context() as patch:
            for owner, name in (
                (socket.socket, "connect"),
                (builtins, "open"),
                (io, "open"),
                (os, "open"),
                (cv2, "imwrite"),
                (cv2, "imwritemulti"),
                (cv2, "FileStorage"),
                (cv2, "VideoWriter"),
                (np, "save"),
                (np, "savez"),
                (np, "savez_compressed"),
                (Path, "write_bytes"),
                (Path, "write_text"),
            ):
                patch.setattr(owner, name, refuse)
            yield

    return guard


@pytest.fixture
def fake_camera(monkeypatch):
    class FakeCamera:
        made, events, opened = [], [], True

        def __init__(self, index):
            self.released = False
            self.made.append(self)
            self.events.append("open")

        def isOpened(self):
            return self.opened

        def read(self):
            return True, np.zeros((2, 2, 3), np.uint8)

        def release(self):
            self.released = True
            self.events.append("close")

    monkeypatch.setattr(pytest.importorskip("cv2"), "VideoCapture", FakeCamera)
    return FakeCamera
