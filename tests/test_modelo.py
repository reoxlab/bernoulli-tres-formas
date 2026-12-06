"""Verificación de geometría, Reynolds y diagnósticos de campos."""

import numpy as np
import pytest
from scipy.ndimage import distance_transform_edt, label

from src import corrida, modelo, preflight

from conftest import DATA, leer_metricas


@pytest.mark.parametrize("forma", modelo.FORMAS)
def test_reynolds(forma):
    """Comprueba Re exacto para la forma y sus métricas si existen. Devuelve None."""
    assert callable(preflight.comprobar_carga)
    for velocidad in (0.125, 0.25):
        nu, tau = corrida.relajacion(velocidad)
        assert velocidad * modelo.D / nu == modelo.RE == 150
        assert tau == 0.5 + nu / modelo.CS2
    if (DATA / f"{forma}.json").exists():
        assert leer_metricas(forma)["Re"] == 150


@pytest.mark.parametrize("forma", modelo.FORMAS)
def test_mascaras(forma):
    """Comprueba la geometría rasterizada de forma en celdas. Devuelve None."""
    m = modelo.mascara(forma)
    assert m.shape == (modelo.NX, modelo.NY)
    assert m.dtype == np.bool_
    assert label(m)[1] == 1
    assert m[modelo.CX, modelo.CY]
    assert not m[modelo.A] and not m[modelo.B]
    x, y = np.nonzero(m)
    ancho, altura = np.ptp(x), np.ptp(y)
    if forma == "circulo":
        assert ancho == altura == modelo.D
        assert np.array_equal(m[:, 1:], m[:, :0:-1])
    elif forma == "ala":
        assert ancho == modelo.D
        assert abs(altura - 0.12 * modelo.D) <= 2
        assert x[np.argmax(y)] < modelo.CX
        assert np.array_equal(m[:, 1:], m[:, :0:-1])
    else:
        assert abs(ancho - 0.8 * modelo.D) <= 2
        assert abs(altura - modelo.D) <= 2
        assert not np.array_equal(m[1:, :], m[:0:-1, :])


def test_bernoulli_sintetico():
    """Comprueba los términos y el umbral con dos campos conocidos. Devuelve None."""
    rho = np.ones((2, modelo.NX, modelo.NY))
    u = np.full_like(rho, 0.1)
    v = np.zeros_like(rho)
    bx, by = modelo.B
    v[:, bx, by] = 0.2
    suma = modelo.CS2 + 0.5 * 0.1**2
    rho[:, bx, by] = suma / (modelo.CS2 + 0.5 * (0.1**2 + 0.2**2))

    resultado = modelo.bernoulli(rho, u, v)
    a, b = resultado["puntos"]
    assert a == pytest.approx(dict(p=modelo.CS2, q=0.005, suma=suma))
    assert b["p"] < a["p"]
    assert b["q"] > a["q"]
    assert b["suma"] == pytest.approx(suma)
    assert resultado["error"] == pytest.approx(0)
    rho[:, bx, by] *= 1.06
    assert modelo.bernoulli(rho, u, v)["error"] == pytest.approx(0.06)


@pytest.mark.parametrize("forma", modelo.FORMAS)
def test_bernoulli(forma):
    """Exige un error de hasta 5 % en los campos de forma. Devuelve None."""
    rho, u, v = leer_campos(forma)
    resultado = modelo.bernoulli(rho, u, v)
    assert resultado["error"] <= 0.05, resultado


def leer_campos(forma):
    """Devuelve rho, u y v de forma mediante un mapa de memoria.

    Se valida el formato (variable, fotograma, x, y). Solo se omite la
    prueba si el archivo de la corrida todavía no existe.
    """
    archivo = DATA / f"{forma}.npy"
    if not archivo.exists():
        pytest.skip(f"Pendiente de corrida: falta data/{archivo.name}")
    campos = np.load(archivo, mmap_mode="r", allow_pickle=False)
    assert campos.ndim == 4
    assert campos.shape[0] == 3 and campos.shape[1] > 0
    assert campos.shape[2:] == (modelo.NX, modelo.NY)
    return campos


@pytest.mark.parametrize("forma", modelo.FORMAS)
def test_campos(forma):
    """Verifica finitud y extremos del campo medio de forma. Devuelve None.

    Se revisa un fotograma a la vez. Los extremos se buscan en el fluido.
    En un flujo viscoso los extremos globales no coinciden en la misma
    celda (capa límite y estela): se exige que el máximo de rapidez
    quede a menos de medio D del sólido, el mínimo de presión a menos
    de 3 celdas, y ambos separados menos de un D entre sí. Bernoulli se
    verifica entre dos puntos fuera de la estela (test_bernoulli).
    """
    rho, u, v = leer_campos(forma)
    solido = modelo.mascara(forma)
    p_media = np.zeros(solido.shape)
    rapidez_media = np.zeros(solido.shape)
    for densidad, ux, uy in zip(rho, u, v):
        p = modelo.CS2 * densidad
        rapidez = np.hypot(ux, uy)
        assert np.isfinite(p).all()
        assert np.isfinite(rapidez).all()
        p_media += p
        rapidez_media += rapidez
    p_media /= len(rho)
    rapidez_media /= len(rho)

    assert np.ptp(p_media[~solido]) > 0
    assert np.ptp(rapidez_media[~solido]) > 0
    rapido = np.where(~solido, rapidez_media, -np.inf)
    presion = np.where(~solido, p_media, np.inf)
    distancia = distance_transform_edt(~solido)
    celda_rapida = np.unravel_index(np.argmax(rapido), rapido.shape)
    celda_presion = np.unravel_index(np.argmin(presion), presion.shape)
    assert distancia[celda_rapida] <= modelo.D / 2
    assert distancia[celda_presion] <= 3
    separacion = float(np.hypot(celda_rapida[0] - celda_presion[0],
                                celda_rapida[1] - celda_presion[1]))
    assert separacion < modelo.D
