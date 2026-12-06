"""Contrastes del arrastre con los resultados guardados por AeroJAX."""

import math

from conftest import leer_metricas


def test_jerarquia_cd():
    """Comprueba el orden y la separación estricta de medias. Devuelve None."""
    ala, circulo, cabeza = (leer_metricas(f) for f in ("ala", "circulo", "cabeza"))
    for inferior, superior in ((ala, circulo), (circulo, cabeza)):
        for caso in (inferior, superior):
            assert math.isfinite(caso["Cd"])
            assert math.isfinite(caso["desv"]) and caso["desv"] >= 0
        assert superior["Cd"] - inferior["Cd"] > inferior["desv"] + superior["desv"]


def test_cd_circulo():
    """Comprueba el intervalo cerrado del círculo. Devuelve None."""
    assert 1.0 <= leer_metricas("circulo")["Cd"] <= 2.2


def test_cd_ala():
    """Comprueba el intervalo cerrado del ala. Devuelve None."""
    assert 0.8 <= leer_metricas("ala")["Cd"] <= 2.0


def test_cd_cabeza():
    """Comprueba el intervalo cerrado de la cabeza. Devuelve None."""
    assert 1.5 <= leer_metricas("cabeza")["Cd"] <= 2.8
