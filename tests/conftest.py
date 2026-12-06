"""Rutas y lectura de métricas para las pruebas de fase 2."""

import json
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parents[1] / "data"


def leer_metricas(forma):
    """Devuelve el JSON de forma o marca la prueba pendiente si falta."""
    archivo = DATA / f"{forma}.json"
    if not archivo.exists():
        pytest.skip(f"Pendiente de corrida: falta data/{archivo.name}")
    return json.loads(archivo.read_text(encoding="utf-8"))
