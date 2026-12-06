"""Verificación del MP4 final mediante FFprobe y fotogramas decodificados."""

import json
import subprocess
from fractions import Fraction

import numpy as np
import pytest

from conftest import DATA

VIDEO = DATA.parent / "video" / "bernoulli-tres-formas-9x16.mp4"


def test_video():
    """Comprueba duración, tamaño, cadencia y actividad de paneles. Devuelve None.

    Se comparan los instantes 15 y 30 s en el interior de cada tercio.
    El umbral espacial exige actividad en al menos el 1 % del recorte.
    """
    if not VIDEO.exists():
        pytest.skip("Pendiente de render: falta el MP4 final")
    metadatos = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=width,height,avg_frame_rate:format=duration", "-of", "json", str(VIDEO),
    ]))
    flujo, = metadatos["streams"]
    assert (flujo["width"], flujo["height"]) == (1080, 1920)
    assert Fraction(flujo["avg_frame_rate"]) == 30
    assert 44 <= float(metadatos["format"]["duration"]) <= 46

    cuadros = []
    for segundo in ("15", "30"):
        pixeles = subprocess.check_output([
            "ffmpeg", "-v", "error", "-ss", segundo, "-i", str(VIDEO),
            "-map", "0:v:0", "-frames:v", "1", "-pix_fmt", "rgb24",
            "-f", "rawvideo", "pipe:1",
        ])
        cuadros.append(np.frombuffer(pixeles, dtype=np.uint8).reshape(1920, 1080, 3))
    for panel in range(3):
        interior = np.s_[panel * 640 + 96:(panel + 1) * 640 - 96, 108:972]
        a, b = (cuadro[interior].astype(np.int16) for cuadro in cuadros)
        assert np.mean(a.max(axis=2) > 24) >= 0.01, panel
        assert np.mean(b.max(axis=2) > 24) >= 0.01, panel
        assert np.mean(np.max(np.abs(a - b), axis=2) > 12) >= 0.01, panel
