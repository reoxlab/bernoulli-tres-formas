"""Verificación del render v1.1.0, esqueleto maestro, audio CC0 y MP4 final."""

import json
import subprocess
import wave
from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest

from conftest import DATA
from src.render import (
    ALTO,
    ANCHO,
    DURACION,
    FONDO,
    FPS,
    PANEL_ALTO,
    PANEL_BARRA,
    PANEL_X0,
    PANEL_X1,
    PANEL_YS,
    TOTAL_CUADROS,
    VINO,
    cargar_fuentes,
    fotograma,
    lineas_codigo,
    preparar_casos,
    soundtrack,
    tarjeta_final,
)

VIDEO = DATA.parent / "entrega" / "bernoulli-tres-formas-9x16-v110.mp4"


def _hex_a_rgb(color):
    """Convierte un color hexadecimal #RRGGBB en una tupla RGB entera."""
    color = color.lstrip("#")
    return tuple(int(color[i : i + 2], 16) for i in (0, 2, 4))


def _casos_si_disponibles():
    """Carga los casos de data/ o marca la prueba como omitida si faltan."""
    for forma in ("circulo", "ala", "cabeza"):
        if not (DATA / f"{forma}.json").exists() or not (DATA / f"{forma}.npy").exists():
            pytest.skip(f"Pendiente de datos: falta data/{forma}.*")
    return preparar_casos(DATA)


def test_render_constantes_y_codigo():
    """Comprueba dimensiones 9:16, duración exacta de 45 s y código real de src/corrida.py."""
    assert (ANCHO, ALTO, FPS, DURACION) == (1080, 1920, 30, 45)
    assert TOTAL_CUADROS == 1350

    filas = lineas_codigo()
    assert 1 <= len(filas) <= 6
    fuente_corrida = (DATA.parent / "src" / "corrida.py").read_text(encoding="utf-8")
    fuentes = cargar_fuentes()
    for fila in filas:
        texto = "".join(parte for parte, _ in fila)
        assert texto in fuente_corrida
        assert fuentes["mono"].getlength(texto) <= 940


def test_esqueleto_primer_fotograma():
    """Comprueba simulación en movimiento en t=0, logo v2 en cabecera y pastilla arriba."""
    casos = _casos_si_disponibles()
    fuentes = cargar_fuentes()
    f0 = np.asarray(fotograma(0.0, casos, fuentes), dtype=np.int16)
    f1 = np.asarray(fotograma(0.5, casos, fuentes), dtype=np.int16)

    fondo = np.array(_hex_a_rgb(FONDO), dtype=np.int16)
    # Emblema logo v2 presente desde t=0 y pastilla bajo cabecera (y=128..176).
    assert np.mean(np.abs(f0[36:114, 48:126] - fondo)) > 12.0
    assert np.any(f0[128:176, 48:396] != fondo)
    # Zona segura inferior (y >= 1620) libre de textos y pastillas.
    assert np.all(f0[1620:, :] == fondo)

    # Los tres paneles están activos y en movimiento desde el fotograma 0.
    for y0 in PANEL_YS:
        rec0 = f0[y0 + PANEL_BARRA : y0 + PANEL_ALTO, PANEL_X0:PANEL_X1]
        rec1 = f1[y0 + PANEL_BARRA : y0 + PANEL_ALTO, PANEL_X0:PANEL_X1]
        assert float(np.std(rec0)) > 5.0
        assert float(np.mean(np.abs(rec1 - rec0))) > 0.2


def test_esqueleto_tarjeta_final():
    """Comprueba que la tarjeta vino #80001E aparece únicamente en los últimos 3 s."""
    casos = _casos_si_disponibles()
    fuentes = cargar_fuentes()
    fondo = _hex_a_rgb(FONDO)
    vino = _hex_a_rgb(VINO)

    assert fotograma(41.9, casos, fuentes).getpixel((10, 10)) == fondo
    assert fotograma(42.0, casos, fuentes).getpixel((10, 10)) == vino
    assert fotograma(43.5, casos, fuentes).getpixel((10, 10)) == vino

    arr_final = np.asarray(tarjeta_final(), dtype=np.int16)
    es_vino = np.all(np.abs(arr_final - np.array(vino, dtype=np.int16)) <= 4, axis=2)
    assert float(np.mean(es_vino)) > 0.65


def test_musica_cc0_sintetizada(tmp_path):
    """Verifica que soundtrack() genera WAV mono de 48 kHz válido con fundidos."""
    ruta = tmp_path / "musica.wav"
    soundtrack(ruta, duracion_s=4.0)
    assert ruta.is_file()
    with wave.open(str(ruta), "rb") as pista:
        assert pista.getnchannels() == 1
        assert pista.getsampwidth() == 2
        assert pista.getframerate() == 48000
        assert pista.getnframes() == 4 * 48000
        muestras = np.frombuffer(pista.readframes(pista.getnframes()), dtype="<i2") / 32767.0
    assert float(np.max(np.abs(muestras))) <= 0.65
    assert float(np.sqrt(np.mean(muestras**2))) > 0.01
    assert abs(float(muestras[0])) < 1e-3
    assert abs(float(muestras[-1])) < 1e-3


def test_video():
    """Comprueba duración 45,0 s, 1080×1920, 30 fps, audio AAC, movimiento en t=0 y tarjeta final."""
    if not VIDEO.exists():
        pytest.skip("Pendiente de render: falta el MP4 final v1.1.0")
    metadatos = json.loads(
        subprocess.check_output(
            [
                "ffprobe", "-v", "error", "-show_streams", "-show_format",
                "-of", "json", str(VIDEO),
            ]
        )
    )
    flujo_v = next(s for s in metadatos["streams"] if s["codec_type"] == "video")
    flujo_a = next((s for s in metadatos["streams"] if s["codec_type"] == "audio"), None)
    assert flujo_v["codec_name"] == "h264"
    assert (flujo_v["width"], flujo_v["height"]) == (1080, 1920)
    assert Fraction(flujo_v["avg_frame_rate"]) == 30
    assert int(flujo_v["nb_frames"]) == 1350
    assert float(metadatos["format"]["duration"]) == pytest.approx(45.0, abs=0.08)
    assert flujo_a is not None
    assert int(flujo_a["channels"]) >= 1

    def _decodificar(segundo):
        pixeles = subprocess.check_output(
            [
                "ffmpeg", "-v", "error", "-ss", str(segundo), "-i", str(VIDEO),
                "-map", "0:v:0", "-frames:v", "1", "-pix_fmt", "rgb24",
                "-f", "rawvideo", "pipe:1",
            ]
        )
        return np.frombuffer(pixeles, dtype=np.uint8).reshape(1920, 1080, 3).astype(np.int16)

    c0, c05, c15, c30, c43 = (_decodificar(s) for s in (0, 0.5, 15, 30, 43.5))
    vino = np.array(_hex_a_rgb(VINO), dtype=np.int16)

    # Movimiento en t=0 y actividad entre 15 y 30 s en los tres paneles.
    for y0 in PANEL_YS:
        rec = np.s_[y0 + PANEL_BARRA : y0 + PANEL_ALTO, PANEL_X0:PANEL_X1]
        assert np.mean(np.max(np.abs(c0[rec] - c05[rec]), axis=2) > 8) >= 0.005
        assert np.mean(c15[rec].max(axis=2) > 24) >= 0.01
        assert np.mean(c30[rec].max(axis=2) > 24) >= 0.01
        assert np.mean(np.max(np.abs(c15[rec] - c30[rec]), axis=2) > 12) >= 0.01

    # Tarjeta final vino únicamente al final.
    assert float(np.mean(np.all(np.abs(c0 - vino) <= 10, axis=2))) < 0.05
    assert float(np.mean(np.all(np.abs(c43 - vino) <= 10, axis=2))) > 0.65
