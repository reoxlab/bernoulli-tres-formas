"""Ejecuta los tres experimentos AeroJAX y guarda campos y mediciones."""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from .modelo import CS2, CX, CY, D, FORMAS, NX, NY, RE, mascara, relajacion

REFERENCIA = Path("/home/rixuko/cilindro-reynolds")
TRANSITORIO = 16000
VENTANA = 24000
MUESTRA = 20
FOTO = 40


def construir(forma, dispositivo):
    """Devuelve el solver, la máscara sólida, U, nu y la función que mide Cd.

    forma identifica el obstáculo. dispositivo selecciona el backend tras
    importar AeroJAX. U y nu se expresan en unidades de red.
    """
    sys.path.insert(0, str(REFERENCIA / "sim"))
    from corrida import construir_solver_final
    import jax
    import jax.numpy as jnp
    from lbm.collision import equilibrium

    jax.config.update("jax_platform_name", dispositivo)
    solver = construir_solver_final(RE, NX, NY)
    solido = mascara(forma)
    solver.mask = jnp.asarray(~solido, dtype=solver.u.dtype)
    solver.u = solver.u * solver.mask
    solver.v = solver.v * solver.mask
    u = float(solver.U_lattice)
    nu, tau = relajacion(u)
    solver.lbm_params.use_les = False
    solver.lbm_params.use_mrt = False
    solver.set_tau(tau)
    cx, cy = solver.lattice.get_cx(), solver.lattice.get_cy()
    xx, yy = jnp.ogrid[:NX, :NY]
    solver.v += .01 * jnp.exp(-((xx-CX-D)**2+(yy-CY)**2)/(2*(D/2)**2)) * solver.mask
    solver.f = equilibrium(solver.rho, solver.u, solver.v, cx, cy,
                           solver.lattice.w, CS2)

    @jax.jit
    def medir(antes, despues):
        """Devuelve Cd por impulso del sólido en colisión BGK y rebote.

        antes y despues son poblaciones D2Q9 del mismo paso. En el sólido
        se anula la velocidad de equilibrio. AeroJAX aplica primero un
        rebote al 95 % y luego uno completo al imponer las fronteras.
        El momento tras la propagación queda multiplicado por 0,9.
        """
        ix, iy = np.nonzero(solido)
        pesos = cx[:, None]
        previo = jnp.sum(pesos * antes[:, ix, iy])
        posterior = jnp.sum(pesos * despues[:, ix, iy])
        impulso_bgk = solver.lbm_params.omega * previo
        impulso_rebote = posterior / 0.9 - posterior
        impulso = impulso_bgk + impulso_rebote
        return impulso / (.5 * u*u*D)

    return solver, solido, u, nu, medir


def correr(forma, destino, dispositivo):
    """Guarda una corrida independiente de la forma y devuelve sus métricas.

    destino es un directorio y dispositivo el backend de JAX. Cada archivo
    de campos usa memoria mapeada y ejes (variable, tiempo, x, y). Se
    publica el JSON al completar la corrida y validar la finitud.
    """
    from numpy.lib.format import open_memmap
    from .modelo import bernoulli, diagnostico_campos

    solver, solido, u0, nu, medir = construir(forma, dispositivo)
    from corrida import calcular_cd_cv, estimar_strouhal
    temporal = destino / f"{forma}.part.npy"
    campos = open_memmap(temporal, mode="w+", dtype=np.float32,
                         shape=(3, VENTANA//FOTO+1, NX, NY))
    registro, sonda, contraste = [], [], []
    inicio = TRANSITORIO
    for paso in range(1, inicio + VENTANA + 1):
        antes = solver.f
        solver.step()
        if paso >= inicio and (paso-inicio) % MUESTRA == 0:
            registro.append(float(medir(antes, solver.f)))
            sonda.append(float(solver.v[CX+3*D, CY]))
        if paso >= inicio and (paso-inicio) % FOTO == 0:
            datos = np.asarray([np.asarray(c) for c in (solver.rho, solver.u, solver.v)])
            if not np.isfinite(datos).all():
                raise FloatingPointError(f"{forma}, paso {paso}")
            campos[:, (paso-inicio)//FOTO] = datos
        if paso >= inicio and (paso-inicio) % 100 == 0:
            contraste.append(calcular_cd_cv(solver.u, solver.v, solver.rho, u0, D, CX, CY))
        if paso % 2000 == 0:
            print(f"{forma} · paso {paso}", flush=True)
    cd = np.asarray(registro)
    st, frecuencia, _ = estimar_strouhal(sonda, MUESTRA, u0, D)
    mitad = len(cd)//2
    rho, u, v = campos
    # Se usan todos los fotogramas en los puntos, y uno de cada diez en el mapa medio.
    puntos = bernoulli(rho, u, v)
    mapa = diagnostico_campos(rho[::10], u[::10], v[::10], solido)
    resultado = dict(Re=u0*D/nu, u=u0, nu=nu, tau=float(solver.lbm_params.tau),
                     ventana=[inicio, inicio+VENTANA], Cd=cd.mean(), desv=cd.std(),
                     rango=[cd.min(), cd.max()], Cd_cv=np.mean(contraste),
                     medias_mitades=[cd[:mitad].mean(), cd[mitad:].mean()],
                     St=st, periodos=frecuencia*VENTANA, sonda_std=float(np.std(sonda)),
                     bernoulli=puntos, campos=mapa, cd_vivo=cd[::FOTO//MUESTRA].tolist())
    campos.flush()
    del rho, u, v, campos
    temporal.replace(destino / f"{forma}.npy")
    (destino / f"{forma}.json").write_text(json.dumps(resultado, indent=2, allow_nan=False))
    return resultado


def main():
    """Lee argumentos de consola y ejecuta las formas si la carga lo permite.

    Devuelve None. La carga se verifica antes de cada corrida.
    """
    from .preflight import comprobar_carga

    parser = argparse.ArgumentParser()
    parser.add_argument("--formas", nargs="+", choices=FORMAS, default=FORMAS)
    parser.add_argument("--salida", type=Path, default=Path("data"))
    args = parser.parse_args()
    args.salida.mkdir(parents=True, exist_ok=True)
    for forma in args.formas:
        comprobar_carga()
        print(correr(forma, args.salida, "gpu")["Cd"], flush=True)


if __name__ == "__main__":
    main()
