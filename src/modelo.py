"""Geometría, parámetros y diagnósticos del flujo en unidades de red."""

import numpy as np
from matplotlib.path import Path
from scipy.interpolate import splprep, splev
from scipy.ndimage import distance_transform_edt

NX, NY, D = 900, 300, 30
CX, CY = NX // 4, NY // 2
RE, CS2 = 150, 1 / 3
FORMAS = ("circulo", "ala", "cabeza")
NOMBRES = ("Círculo", "Ala NACA 0012", "Cabeza")
A = (CX - 3 * D, CY)
B = (CX - D // 4, CY + D)
CONTROL = [
    (-.25, .50), (-.30, .30), (-.35, .15), (-.50, 0), (-.38, -.15),
    (-.30, -.25), (-.35, -.35), (-.15, -.55), (-.05, -.65), (.20, -.65),
    (.50, -.30), (.50, .30), (.10, .65),
]


def mascara(forma, x=None, y=None):
    """Devuelve la máscara booleana del sólido con ejes (x, y).

    forma identifica el cuerpo. x e y son coordenadas opcionales en celdas
    relativas al centro; por defecto se usa toda la rejilla. La spline
    se escala por sus extremos, incluidos los sobrepasos entre controles.
    """
    if x is None and y is None:
        x, y = np.meshgrid(np.arange(NX) - CX, np.arange(NY) - CY, indexing="ij")
    x, y = np.broadcast_arrays(x / D, y / D)
    if forma == "circulo":
        return x*x + y*y <= .25
    if forma == "ala":
        s = np.clip(x + .5, 0, 1)
        espesor = .6 * (.2969*np.sqrt(s) - .1260*s - .3516*s**2
                        + .2843*s**3 - .1036*s**4)
        return (abs(x) <= .5) & (abs(y) <= np.maximum(espesor, 0))
    if forma != "cabeza":
        raise ValueError(forma)
    spline, _ = splprep(np.array(CONTROL + [CONTROL[0]]).T, s=0, per=True)
    vertices = np.array(splev(np.linspace(0, 1, 4097), spline)).T
    minimo, maximo = vertices.min(axis=0), vertices.max(axis=0)
    vertices = (vertices - (minimo + maximo)/2) / (maximo - minimo) * [.8, 1]
    return Path(vertices, closed=True).contains_points(
        np.column_stack((x.ravel(), y.ravel()))
    ).reshape(x.shape)


def relajacion(u):
    """Devuelve (nu, tau) para velocidad u en celdas/paso y Re común."""
    nu = u * D / RE
    return nu, .5 + nu / CS2


def bernoulli(rho, u, v):
    """Devuelve las medias temporales de presión, término cinético y suma en A y B.

    rho, u y v tienen ejes (fotograma, x, y) y unidades de red. Se informa
    la diferencia relativa a la suma en A y también a la presión dinámica
    en A para mostrar el efecto de la presión de referencia de la red.
    """
    puntos = []
    for x, y in (A, B):
        r = rho[:, x, y].astype(float)
        p = CS2 * r
        q = .5 * r * (u[:, x, y].astype(float)**2 + v[:, x, y].astype(float)**2)
        puntos.append(dict(p=p.mean(), q=q.mean(), suma=(p+q).mean()))
    delta = abs(puntos[1]["suma"] - puntos[0]["suma"])
    return dict(puntos=puntos, error=delta/abs(puntos[0]["suma"]),
                error_dinamico=delta/puntos[0]["q"])


def diagnostico_campos(rho, u, v, solido):
    """Devuelve extremos del campo medio próximo al cuerpo y distancia al sólido.

    Los campos de red tienen eje temporal primero. solido indica las
    celdas ocupadas. La región de prueba va desde 1 D aguas arriba hasta
    la sección central y se extiende 1,5 D en vertical.
    """
    x, y = np.ogrid[:NX, :NY]
    region = (~solido) & (x >= CX-D) & (x <= CX) & (abs(y-CY) <= 1.5*D)
    rapidez = np.hypot(u, v).mean(axis=0, dtype=np.float64)
    p = CS2 * rho.mean(axis=0, dtype=np.float64)
    alto = np.unravel_index(np.argmax(np.where(region, rapidez, -np.inf)), p.shape)
    bajo = np.unravel_index(np.argmin(np.where(region, p, np.inf)), p.shape)
    return dict(distancia=float(distance_transform_edt(~solido)[alto]),
                separacion=float(np.linalg.norm(np.subtract(alto, bajo))),
                rapidez=float(rapidez[alto]), p_en_vmax=float(p[alto]), p_min=float(p[bajo]))
