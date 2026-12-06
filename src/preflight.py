"""Condiciones de ejecución en Magi."""

import os
import socket
import subprocess
import time


def comprobar_carga():
    """Comprueba carga de 1 min menor de 4 durante un minuto en Magi.

    Devuelve None si las tres lecturas cumplen la condición y termina con
    un mensaje al detectar otro host o una lectura fuera del límite.
    """
    if socket.gethostname().split(".")[0].lower() != "magi":
        raise SystemExit("La corrida debe ejecutarse en Magi.")
    for muestra in range(3):
        if muestra:
            time.sleep(30)
        subprocess.run(["uptime"], check=True)
        if os.getloadavg()[0] >= 4:
            raise SystemExit("Carga de 1 min ≥ 4. Se aplaza la corrida.")


if __name__ == "__main__":
    comprobar_carga()
