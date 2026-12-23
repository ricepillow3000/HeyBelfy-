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
