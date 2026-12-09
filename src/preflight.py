"""Condiciones de ejecución de cómputo y render."""

import os
import socket
import subprocess
import time


def comprobar_carga(requerir_magi=True, muestras=3):
    """Comprueba que la carga media de 1 minuto sea menor que 4.

    Parámetros:
        requerir_magi: si es True, exige ejecutar en el host Magi (corridas CFD).
        muestras: número de lecturas espaciadas 30 s (1 para verificación rápida).

    Devuelve:
        None si todas las lecturas cumplen el límite; termina el proceso con
        mensaje si falla el host o la carga supera el umbral.
    """
    if requerir_magi and socket.gethostname().split(".")[0].lower() != "magi":
        raise SystemExit("La corrida debe ejecutarse en Magi.")
    for muestra in range(muestras):
        if muestra:
            time.sleep(30)
        subprocess.run(["uptime"], check=True)
        if os.getloadavg()[0] >= 4:
            raise SystemExit("Carga de 1 min ≥ 4. Se aplaza la ejecución.")


if __name__ == "__main__":
    comprobar_carga()
