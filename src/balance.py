"""Contraste del arrastre con el balance integral de momento longitudinal."""

import argparse
import json
from pathlib import Path

import numpy as np

from .modelo import CS2, CX, CY, D, FORMAS


def balance(campos, u0, nu, pasos):
    """Devuelve los coeficientes de flujo, tracción, almacenamiento y total.

    campos contiene rho, u y v con ejes tiempo, x, y en unidades de red.
    u0 es la velocidad de entrada, nu la viscosidad cinemática y pasos
    la duración de la ventana. Se integra sobre las caras del rectángulo
    de control por trapecios en espacio y tiempo. Para la tracción
    newtoniana se usa la densidad local y se desprecia la dilatación.
    """
    rho, u, v = campos
    x0, x1 = CX-3*D, CX+6*D
    y0, y1 = CY-3*D, CY+3*D
    xs, ys = slice(x0, x1+1), slice(y0, y1+1)
    escala = .5*u0**2*D
    flujo = np.zeros(len(rho))
    traccion = np.zeros(len(rho))

    for x, normal in ((x0, -1), (x1, 1)):
        densidad = rho[:, x, ys].astype(float)
        presion = CS2*(densidad-1)
        flujo += normal*np.trapezoid(densidad*u[:, x, ys]**2 + presion, axis=1)
        du_dx = (u[:, x+1, ys]-u[:, x-1, ys])/2
        traccion += normal*np.trapezoid(2*densidad*nu*du_dx, axis=1)

    for y, normal in ((y0, -1), (y1, 1)):
        densidad = rho[:, xs, y].astype(float)
        flujo += normal*np.trapezoid(densidad*u[:, xs, y]*v[:, xs, y], axis=1)
        du_dy = (u[:, xs, y+1]-u[:, xs, y-1])/2
        dv_dx = (v[:, x0+1:x1+2, y]-v[:, x0-1:x1, y])/2
        traccion += normal*np.trapezoid(densidad*nu*(du_dy+dv_dx), axis=1)

    momentos = rho[[0, -1], xs, ys]*u[[0, -1], xs, ys]
    momento_inicial, momento_final = np.trapezoid(
        np.trapezoid(momentos, axis=2), axis=1)
    cd_flujo = -np.trapezoid(flujo)/((len(flujo)-1)*escala)
    cd_traccion = np.trapezoid(traccion)/((len(traccion)-1)*escala)
    cd_almacenamiento = -(momento_final-momento_inicial)/(pasos*escala)
    return dict(flujo=float(cd_flujo), traccion=float(cd_traccion),
                almacenamiento=float(cd_almacenamiento),
                Cd=float(cd_flujo+cd_traccion+cd_almacenamiento))


def main():
    """Lee las corridas guardadas y muestra un balance JSON por forma.

    --datos indica el directorio de métricas y campos. Se leen por
    mapeo de memoria. Devuelve None.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--datos", type=Path, default=Path("data"))
    parser.add_argument("--formas", nargs="+", choices=FORMAS, default=FORMAS)
    args = parser.parse_args()
    for forma in args.formas:
        ruta = args.datos / f"{forma}.json"
        datos = json.loads(ruta.read_text())
        campos = np.load(ruta.with_suffix(".npy"), mmap_mode="r", allow_pickle=False)
        inicio, fin = datos["ventana"]
        resultado = balance(campos, datos["u"], datos["nu"], fin-inicio)
        print(json.dumps(dict(forma=forma, Cd_intercambio=datos["Cd"], **resultado)))


if __name__ == "__main__":
    main()
