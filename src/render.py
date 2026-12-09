"""Render vertical v1.1.0 (9:16, 45,0 s) del experimento Bernoulli en AeroJAX."""

import argparse
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pygments import lex
from pygments.lexers import PythonLexer
from pygments.styles import get_style_by_name
from scipy.interpolate import splev, splprep
from scipy.ndimage import distance_transform_edt

from .modelo import CONTROL, CS2, CX, CY, D, FORMAS, NOMBRES, mascara
from .preflight import comprobar_carga

ANCHO, ALTO, FPS, DURACION = 1080, 1920, 30, 45
TOTAL_CUADROS = FPS * DURACION

# Recorte 186×68 celdas centrado verticalmente; mantiene relación 1:1 en 1024×374 px.
DX_ATRAS, DX_ADELANTE, DY = 44, 142, 34
X = slice(CX - DX_ATRAS, CX + DX_ADELANTE)
Y = slice(CY - DY, CY + DY)
CELDAS_X = DX_ATRAS + DX_ADELANTE
CELDAS_Y = 2 * DY

PANEL_X0, PANEL_X1 = 28, 1052
PANEL_ANCHO = PANEL_X1 - PANEL_X0
PANEL_BARRA = 54
FLUIDO_ALTO = 374
PANEL_ALTO = PANEL_BARRA + FLUIDO_ALTO
PANEL_YS = (292, 732, 1172)

FONDO = "#131315"
PANEL_FONDO = "#1B1B22"
BORDE_SUAVE = "#3D3C47"
VINO = "#80001E"
DORADO = "#CCA757"
TEXTO = "#F4EFE6"
GRIS = "#B8B2BA"
BLANCO = "#FFFFFF"
CIAN = "#4ECDC4"
CORAL = "#E76A4C"
AZUL_P = "#33A0CC"

FORMULA = "p + ½ρv² + ρgh = const."

RAIZ_REPO = Path(__file__).resolve().parents[1]
RUTAS_LOGO = (
    RAIZ_REPO / "assets" / "logo-v2.png",
    Path("/home/rixuko/logo-v2.png"),
    Path("/home/rixuko/doble-rendija/assets/logo-v2.png"),
)
RUTAS_MONTSERRAT = (
    Path.home() / ".fonts" / "Montserrat-Variable.ttf",
    RAIZ_REPO / "assets" / "fonts" / "Montserrat-Variable.ttf",
)
FUENTES_DEJAVU = {
    ("sans", False): "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ("sans", True): "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ("mono", False): "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    ("mono", True): "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
}


def numero(valor, decimales=2):
    """Devuelve valor formateado con coma decimal española y decimales fijos."""
    return f"{valor:.{decimales}f}".replace(".", ",")


@lru_cache(maxsize=64)
def obtener_fuente(tamano, negrita=False, mono=False, ruta_fuente=None):
    """Carga y cachea una fuente TrueType (Montserrat o respaldo DejaVu)."""
    if not mono:
        candidatas = ([Path(ruta_fuente)] if ruta_fuente else []) + list(RUTAS_MONTSERRAT)
        for ruta in candidatas:
            if ruta and ruta.is_file():
                try:
                    fuente = ImageFont.truetype(str(ruta), tamano)
                    try:
                        fuente.set_variation_by_axes([700 if negrita else 500])
                    except OSError:
                        pass
                    return fuente
                except OSError:
                    pass
    ruta_dj = FUENTES_DEJAVU[("mono" if mono else "sans", bool(negrita))]
    if Path(ruta_dj).is_file():
        return ImageFont.truetype(ruta_dj, tamano)
    return ImageFont.load_default()


def colocar(dibujo, xy, texto, fuente, color=TEXTO, ancla="lt", contorno=True, grosor=1):
    """Dibuja texto en xy con fuente, color, ancla Pillow y contorno opcional."""
    kw = {"stroke_width": grosor, "stroke_fill": FONDO} if contorno else {}
    dibujo.text(xy, str(texto), font=fuente, fill=color, anchor=ancla, **kw)


@lru_cache(maxsize=4)
def logo_v2(tamano):
    """Carga el logo v2 dorado y recorta su fondo oscuro a transparencia RGBA."""
    ruta = next((p for p in RUTAS_LOGO if p.is_file()), None)
    if ruta is None:
        raise FileNotFoundError(f"No se encontró logo-v2.png en {RUTAS_LOGO}")
    imagen = Image.open(ruta).convert("RGB").crop((275, 260, 1355, 1340))
    imagen = imagen.resize((tamano, tamano), Image.Resampling.LANCZOS)
    pixeles = np.array(imagen, dtype=np.float32)
    alfa = np.clip((pixeles[:, :, 1] - 18.0) / 38.0, 0.0, 1.0)
    rgba = np.dstack((pixeles.astype(np.uint8), (alfa * 255).astype(np.uint8)))
    return Image.fromarray(rgba, mode="RGBA")


@lru_cache(maxsize=2)
def capa_cabecera(ruta_fuente=None):
    """Construye la capa fija RGBA de cabecera con logo v2 y pastilla AeroJAX."""
    capa = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    dibujo = ImageDraw.Draw(capa)
    dibujo.rounded_rectangle(
        (48, 36, 126, 114), radius=18, fill=(96, 10, 32, 255), outline=DORADO, width=2
    )
    marca = logo_v2(64)
    capa.paste(marca, (55, 43), marca)
    f_marca = obtener_fuente(34, negrita=True, ruta_fuente=ruta_fuente)
    f_tema = obtener_fuente(23, negrita=True, mono=True)
    colocar(dibujo, (144, 54), "REOX LAB", f_marca, DORADO, contorno=False)
    colocar(dibujo, (356, 60), "/  BERNOULLI · Re = 150", f_tema, GRIS, contorno=False)
    # Pastilla obligatoria bajo la cabecera (y = 128–176), nunca en el pie.
    dibujo.rounded_rectangle(
        (48, 128, 396, 176), radius=24, fill=(32, 27, 34, 245), outline=DORADO, width=2
    )
    f_pill = obtener_fuente(21, negrita=False, ruta_fuente=ruta_fuente)
    colocar(dibujo, (222, 152), "Simulado con AeroJAX", f_pill, TEXTO, "mm", contorno=False)
    return capa


@lru_cache(maxsize=1)
def lineas_codigo():
    """Extrae 6 líneas reales consecutivas de medir() en src/corrida.py con Pygments."""
    ruta_solver = RAIZ_REPO / "src" / "corrida.py"
    lineas = ruta_solver.read_text(encoding="utf-8").splitlines()
    inicio = next(
        (i for i, linea in enumerate(lineas) if "previo = jnp.sum(" in linea),
        None,
    )
    if inicio is None:
        raise RuntimeError("No se encontró el bloque clave de medir() en src/corrida.py")
    fragmento = [linea.strip() for linea in lineas[inicio : inicio + 6]]
    codigo = "\n".join(fragmento)
    estilo = get_style_by_name("monokai")
    filas = [[]]
    for token, texto in lex(codigo, PythonLexer()):
        color = estilo.style_for_token(token)["color"]
        hex_color = f"#{color}" if color else TEXTO
        for idx, parte in enumerate(texto.split("\n")):
            if idx:
                filas.append([])
            if parte:
                filas[-1].append((parte, hex_color))
    return filas[:-1] if filas and not filas[-1] else filas


@lru_cache(maxsize=3)
def _capa_solido(forma):
    """Genera la silueta RGBA antialiasada de forma a escala exacta de píxel."""
    escala_x = PANEL_ANCHO / CELDAS_X
    escala_y = FLUIDO_ALTO / CELDAS_Y
    if forma in ("circulo", "ala"):
        px_x = (np.arange(PANEL_ANCHO) + 0.5) / escala_x - DX_ATRAS
        px_y = DY - (np.arange(FLUIDO_ALTO) + 0.5) / escala_y
        gx, gy = np.meshgrid(px_x, px_y, indexing="xy")
        acc = np.zeros((FLUIDO_ALTO, PANEL_ANCHO), dtype=np.float32)
        for ox in (-0.25, 0.25):
            for oy in (-0.25, 0.25):
                xx = (gx + ox / escala_x) / D
                yy = (gy + oy / escala_y) / D
                if forma == "circulo":
                    m = xx * xx + yy * yy <= 0.25
                else:
                    s = np.clip(xx + 0.5, 0.0, 1.0)
                    espesor = 0.6 * (
                        0.2969 * np.sqrt(s)
                        - 0.1260 * s
                        - 0.3516 * s**2
                        + 0.2843 * s**3
                        - 0.1036 * s**4
                    )
                    m = (np.abs(xx) <= 0.5) & (np.abs(yy) <= np.maximum(espesor, 0.0))
                acc += m.astype(np.float32)
        alfa = Image.fromarray(np.clip(acc * 255.0 / 4.0, 0, 255).astype(np.uint8))
    elif forma == "cabeza":
        spline, _ = splprep(np.array(CONTROL + [CONTROL[0]]).T, s=0, per=True)
        vertices = np.array(splev(np.linspace(0, 1, 4097), spline)).T
        minimo, maximo = vertices.min(axis=0), vertices.max(axis=0)
        vertices = (vertices - (minimo + maximo) / 2.0) / (maximo - minimo) * [0.8, 1.0]
        poligono = [
            ((vx * D + DX_ATRAS) * escala_x * 2.0, (DY - vy * D) * escala_y * 2.0)
            for vx, vy in vertices
        ]
        mascara_2x = Image.new("L", (PANEL_ANCHO * 2, FLUIDO_ALTO * 2), 0)
        ImageDraw.Draw(mascara_2x).polygon(poligono, fill=255)
        alfa = mascara_2x.resize((PANEL_ANCHO, FLUIDO_ALTO), Image.Resampling.LANCZOS)
    else:
        raise ValueError(f"Forma desconocida: {forma}")

    solido_rgba = Image.new("RGBA", (PANEL_ANCHO, FLUIDO_ALTO), (204, 167, 87, 0))
    solido_rgba.putalpha(alfa)
    return solido_rgba


def _indices_vecino_fluido(solido):
    """Precalcula para celdas sólidas el índice fluido más cercano (evita halo al escalar)."""
    _, indices = distance_transform_edt(solido, return_indices=True)
    return indices[0], indices[1]


def _dibujar_cota_vertical(dibujo, x, y0, y1, texto, fuente):
    """Dibuja una cota vertical con remates y etiqueta centrada."""
    dibujo.line((x, y0, x, y1), fill=DORADO, width=3)
    dibujo.line((x - 10, y0, x + 10, y0), fill=DORADO, width=3)
    dibujo.line((x - 10, y1, x + 10, y1), fill=DORADO, width=3)
    colocar(dibujo, (x + 14, (y0 + y1) // 2), texto, fuente, DORADO, "lm", grosor=4)


def _dibujar_cota_horizontal(dibujo, x0, x1, y, texto, fuente):
    """Dibuja una cota horizontal con remates y etiqueta centrada debajo."""
    dibujo.line((x0, y, x1, y), fill=DORADO, width=3)
    dibujo.line((x0, y - 10, x0, y + 10), fill=DORADO, width=3)
    dibujo.line((x1, y - 10, x1, y + 10), fill=DORADO, width=3)
    colocar(dibujo, ((x0 + x1) // 2, y + 12), texto, fuente, DORADO, "mt", grosor=4)


def lienzo_panel(caso, indice, presion, particulas, avanzar=True):
    """Devuelve la imagen RGB (PANEL_ANCHO × FLUIDO_ALTO) del campo y líneas de corriente."""
    campos = caso["campos"]
    solido = caso["solido"]
    ix_f, iy_f = caso["vecinos_fluido"]
    u0 = caso["datos"]["u"]

    rho, u, v = campos[:, indice, X, Y]
    if presion:
        peso = np.clip(CS2 * (rho - 1.0) / (u0**2), -1.0, 1.0)
        extremo = np.where(peso[..., None] < 0, [51, 160, 204], [231, 106, 76])
        peso = np.abs(peso)
    else:
        rapidez = np.hypot(u, v)
        peso = np.clip(rapidez / (1.8 * u0), 0.0, 1.0)
        extremo = np.array([40, 150, 163])
    neutro = np.array([20, 24, 34])
    color = neutro + peso[..., None] * (extremo - neutro)
    # Rellena el sólido con el vecino fluido más cercano para suavizado limpio.
    color[solido] = color[ix_f[solido], iy_f[solido]]

    img_fluido = Image.fromarray(color[:, ::-1].transpose(1, 0, 2).astype(np.uint8))
    img_fluido = img_fluido.resize((PANEL_ANCHO, FLUIDO_ALTO), Image.Resampling.BICUBIC)
    dibujo = ImageDraw.Draw(img_fluido)

    escala_x = PANEL_ANCHO / CELDAS_X
    escala_y = FLUIDO_ALTO / CELDAS_Y
    ix, iy = particulas.astype(int).T
    ix = np.clip(ix, 0, CELDAS_X - 1)
    iy = np.clip(iy, 0, CELDAS_Y - 1)
    dx, dy = 10.0 * u[ix, iy], 10.0 * v[ix, iy]
    for px, py, vx, vy in zip(particulas[:, 0], particulas[:, 1], dx, dy):
        sx = px * escala_x
        sy = (CELDAS_Y - 1 - py) * escala_y
        dibujo.line(
            (sx, sy, sx - 1.8 * escala_x * vx, sy + 1.8 * escala_y * vy),
            fill=(196, 224, 224),
            width=2,
        )
    if avanzar:
        particulas[:, 0] = (particulas[:, 0] + dx) % CELDAS_X
        particulas[:, 1] = (particulas[:, 1] + dy) % CELDAS_Y
        ix, iy = particulas.astype(int).T
        ix = np.clip(ix, 0, CELDAS_X - 1)
        iy = np.clip(iy, 0, CELDAS_Y - 1)
        particulas[solido[ix, iy], 0] = 0.0

    compuesta = Image.alpha_composite(img_fluido.convert("RGBA"), caso["capa_solido"])
    return compuesta.convert("RGB")


def _dibujar_paneles_simulacion(
    imagen, dibujo, t, casos, fuentes, indice, presion, mostrar_cd=True, resaltar=None
):
    """Dibuja los tres paneles de simulación en su ubicación estándar 9:16."""
    f_peq, f_med, _ = fuentes["peq"], fuentes["med"], fuentes["tit"]
    escala_x = PANEL_ANCHO / CELDAS_X
    escala_y = FLUIDO_ALTO / CELDAS_Y

    for i, caso in enumerate(casos):
        y0 = PANEL_YS[i]
        activo = (resaltar == i)
        borde = DORADO if activo else BORDE_SUAVE
        grosor = 4 if activo else 2
        dibujo.rounded_rectangle(
            (PANEL_X0 - 2, y0 - 2, PANEL_X1 + 2, y0 + PANEL_ALTO + 2),
            radius=18,
            fill=PANEL_FONDO,
            outline=borde,
            width=grosor,
        )
        # Franja superior del panel con nombre de forma y cifra principal/estado.
        dibujo.rectangle(
            (PANEL_X0, y0, PANEL_X1, y0 + PANEL_BARRA),
            fill="#241B23" if activo else PANEL_FONDO,
        )
        dibujo.line((PANEL_X0, y0 + PANEL_BARRA, PANEL_X1, y0 + PANEL_BARRA), fill=borde, width=2)
        colocar(dibujo, (PANEL_X0 + 22, y0 + 27), NOMBRES[i], f_med, DORADO if activo else TEXTO, "lm", contorno=False)

        if mostrar_cd:
            cd_val = caso["datos"]["cd_vivo"][indice]
            colocar(
                dibujo,
                (PANEL_X1 - 22, y0 + 27),
                f"Cd  {numero(cd_val, 4)}",
                f_med,
                DORADO,
                "rm",
                contorno=False,
            )
        else:
            etiqueta = "Flujo Re = 150" if t >= 3.0 else "Presión · Re = 150"
            colocar(dibujo, (PANEL_X1 - 22, y0 + 27), etiqueta, f_peq, GRIS, "rm", contorno=False)

        fluido_rgb = lienzo_panel(caso, indice, presion, caso["particulas"])
        imagen.paste(fluido_rgb, (PANEL_X0, y0 + PANEL_BARRA))

        # Anotaciones específicas dentro de la escena de referencia (3–10 s).
        fy0 = y0 + PANEL_BARRA
        cx_px = PANEL_X0 + DX_ATRAS * escala_x
        cy_px = fy0 + DY * escala_y
        if 3.0 <= t < 6.5:
            # Flechas de flujo entrante común a la izquierda.
            for dy_f in (-95, 0, 95):
                ay = int(cy_px + dy_f)
                dibujo.line((PANEL_X0 + 24, ay, PANEL_X0 + 108, ay), fill=CIAN, width=3)
                dibujo.polygon(
                    ((PANEL_X0 + 118, ay), (PANEL_X0 + 100, ay - 7), (PANEL_X0 + 100, ay + 7)),
                    fill=CIAN,
                )
        elif 6.5 <= t < 10.0:
            # Cotas de longitud común D = 30 celdas en las tres geometrías.
            radio_px = (D / 2.0) * escala_x
            if i == 1:
                _dibujar_cota_horizontal(
                    dibujo,
                    int(cx_px - radio_px),
                    int(cx_px + radio_px),
                    int(cy_px + 34),
                    "cuerda D = 30",
                    f_peq,
                )
            else:
                etiqueta_d = "diámetro D = 30" if i == 0 else "altura D = 30"
                _dibujar_cota_vertical(
                    dibujo,
                    int(cx_px + radio_px + 26),
                    int(cy_px - (D / 2.0) * escala_y),
                    int(cy_px + (D / 2.0) * escala_y),
                    etiqueta_d,
                    f_peq,
                )


def _dibujar_encabezado_escena(dibujo, titulo, subtitulo, fuentes, color_sub=DORADO):
    """Dibuja título y subtítulo de escena en la banda y = 192..282."""
    colocar(dibujo, (52, 200), titulo, fuentes["tit_escena"], TEXTO, "lt", contorno=False)
    if subtitulo:
        colocar(dibujo, (52, 252), subtitulo, fuentes["sub"], color_sub, "lt", contorno=False)


def _escena_gancho(imagen, dibujo, t, casos, fuentes, indice):
    """Escena 1 (0–3 s): simulación activa desde t=0 y pregunta en 1 línea encima."""
    colocar(
        dibujo,
        (ANCHO // 2, 232),
        "¿Qué forma frena más el aire?",
        fuentes["gancho"],
        BLANCO,
        "mm",
        contorno=False,
    )
    _dibujar_paneles_simulacion(imagen, dibujo, t, casos, fuentes, indice, presion=True, mostrar_cd=False)


def _escena_referencia(imagen, dibujo, t, casos, fuentes, indice):
    """Escena 2 (3–10 s): presentación de las tres formas, Re = 150 y longitud D."""
    if t < 6.5:
        _dibujar_encabezado_escena(
            dibujo,
            "Tres formas, un mismo flujo",
            "Condición común: Re = 150",
            fuentes,
        )
    else:
        _dibujar_encabezado_escena(
            dibujo,
            "Misma longitud de referencia",
            "D = 30 celdas (diámetro = cuerda = altura)",
            fuentes,
        )
    _dibujar_paneles_simulacion(imagen, dibujo, t, casos, fuentes, indice, presion=True, mostrar_cd=False)


def _escena_cambio(imagen, dibujo, t, casos, fuentes, indice):
    """Escena 3 (10–20 s): alterna presión y rapidez con Cd instantáneo por forma."""
    presion = t < 15.0
    if presion:
        _dibujar_encabezado_escena(
            dibujo,
            "Presión y arrastre en vivo",
            "Mapa de presión · azul baja / coral alta",
            fuentes,
            color_sub=CIAN,
        )
    else:
        _dibujar_encabezado_escena(
            dibujo,
            "Donde sube v, baja p",
            "Mapa de rapidez · turquesa = mayor velocidad",
            fuentes,
            color_sub=DORADO,
        )
    _dibujar_paneles_simulacion(imagen, dibujo, t, casos, fuentes, indice, presion=presion, mostrar_cd=True)


def _escena_nucleo(imagen, dibujo, t, casos, fuentes, indice):
    """Escena 4 (20–24 s): 6 líneas reales de src/corrida.py fijas sobre el flujo."""
    _dibujar_encabezado_escena(
        dibujo,
        "Cálculo de Cd en AeroJAX",
        "Intercambio de momento · código real sin editar",
        fuentes,
    )
    _dibujar_paneles_simulacion(imagen, dibujo, t, casos, fuentes, indice, presion=False, mostrar_cd=True)

    # Tarjeta fija centrada sobre la simulación sin recortar ninguna línea.
    x0, y0, x1, y1 = 36, 650, 1044, 1230
    superposicion = Image.new("RGBA", imagen.size, (0, 0, 0, 0))
    d_sup = ImageDraw.Draw(superposicion)
    d_sup.rounded_rectangle(
        (x0, y0, x1, y1),
        radius=26,
        fill=(18, 18, 24, 240),
        outline=(204, 167, 87, 248),
        width=3,
    )
    d_sup.rounded_rectangle((x0, y0, x1, y0 + 70), radius=26, fill=(56, 22, 32, 246))
    d_sup.rectangle((x0, y0 + 38, x1, y0 + 70), fill=(56, 22, 32, 246))
    compuesta = Image.alpha_composite(imagen.convert("RGBA"), superposicion).convert("RGB")
    imagen.paste(compuesta)

    f_mono = fuentes["mono"]
    colocar(dibujo, (x0 + 34, y0 + 35), "src/corrida.py  ·  medir(antes, despues)", f_mono, DORADO, "lm", contorno=False)
    for fila_idx, tokens in enumerate(lineas_codigo()):
        y = y0 + 106 + fila_idx * 64
        x = x0 + 34
        for parte, color in tokens:
            colocar(dibujo, (x, y), parte, f_mono, color, "la", contorno=False)
            x += f_mono.getlength(parte)
    dibujo.line((x0 + 34, y1 - 84, x1 - 34, y1 - 84), fill="#4E3F45", width=2)
    colocar(
        dibujo,
        (ANCHO // 2, y1 - 42),
        "Archivo completo en el repo y enlazado en la descripción",
        fuentes["peq"],
        GRIS,
        "mm",
        contorno=False,
    )


def _escena_contraste(imagen, dibujo, t, casos, fuentes, indice):
    """Escena 5 (24–36 s): misma escala y divergencia de estelas entre formas."""
    if t < 28.0:
        resaltar = 1  # Ala NACA 0012
        sub = "Ala NACA 0012 · estela limpia y pegada (Cd = 0,3422)"
        insignia = "Estela laminar limpia"
    elif t < 32.0:
        resaltar = 0  # Círculo
        sub = "Círculo · vórtices alternados de von Kármán (Cd = 1,4858)"
        insignia = "Vórtices de von Kármán"
    else:
        resaltar = 2  # Cabeza
        sub = "Cabeza · estela ancha, caos y turbulencia (Cd = 1,7239)"
        insignia = "Caos y turbulencia"

    _dibujar_encabezado_escena(dibujo, "Misma escala · dónde divergen", sub, fuentes)
    _dibujar_paneles_simulacion(
        imagen, dibujo, t, casos, fuentes, indice, presion=False, mostrar_cd=True, resaltar=resaltar
    )

    # Señalizador en la estela del panel activo.
    y_pan = PANEL_YS[resaltar] + PANEL_BARRA
    bx0, by0, bx1, by1 = 620, y_pan + 28, 1020, y_pan + 82
    dibujo.rounded_rectangle((bx0, by0, bx1, by1), radius=14, fill="#141418", outline=DORADO, width=2)
    colocar(dibujo, ((bx0 + bx1) // 2, (by0 + by1) // 2), insignia, fuentes["peq"], DORADO, "mm", contorno=False)


def _escena_veredicto(dibujo, casos, fuentes):
    """Escena 6 (36–42 s): respuesta a la pregunta inicial y números medidos."""
    centro = ANCHO // 2
    colocar(dibujo, (52, 200), "La cabeza frena más el aire", fuentes["tit"], DORADO, "lt", contorno=False)
    colocar(
        dibujo,
        (52, 272),
        "Veredicto · Re = 150 · longitud común D = 30 celdas",
        fuentes["sub"],
        GRIS,
        "lt",
        contorno=False,
    )

    # Tarjeta 1: Cd medio y jerarquía medida (ala < círculo < cabeza).
    dibujo.rounded_rectangle((44, 328, 1036, 892), radius=26, fill=PANEL_FONDO, outline=DORADO, width=3)
    colocar(dibujo, (80, 356), "Cd medio ± desviación", fuentes["med"], DORADO, "lt", contorno=False)
    colocar(dibujo, (1000, 362), "ala < círculo < cabeza", fuentes["peq"], GRIS, "rt", contorno=False)

    orden = (1, 0, 2)  # Ala (0,3422) < Círculo (1,4858) < Cabeza (1,7239)
    colores_barra = {1: CIAN, 0: DORADO, 2: CORAL}
    cd_max = max(caso["datos"]["Cd"] for caso in casos)
    for fila, i in enumerate(orden):
        y = 432 + fila * 142
        datos = casos[i]["datos"]
        colocar(dibujo, (80, y), NOMBRES[i], fuentes["med"], TEXTO, "lt", contorno=False)
        colocar(
            dibujo,
            (1000, y),
            f"{numero(datos['Cd'], 4)} ± {numero(datos['desv'], 4)}",
            fuentes["med"],
            BLANCO,
            "rt",
            contorno=False,
        )
        # Barra proporcional al Cd medio.
        bx0, by0, bx1, by1 = 80, y + 54, 1000, y + 88
        dibujo.rounded_rectangle((bx0, by0, bx1, by1), radius=12, fill="#2A2A34")
        ancho_barra = max(24, int((bx1 - bx0) * (datos["Cd"] / cd_max)))
        dibujo.rounded_rectangle((bx0, by0, bx0 + ancho_barra, by1), radius=12, fill=colores_barra[i])

    # Tarjeta 2: comprobación de Bernoulli (variación < 0,067 %).
    dibujo.rounded_rectangle((44, 924, 1036, 1564), radius=26, fill=PANEL_FONDO, outline=BORDE_SUAVE, width=2)
    colocar(dibujo, (80, 954), "Bernoulli se cumple", fuentes["med"], DORADO, "lt", contorno=False)
    colocar(dibujo, (1000, 960), FORMULA, fuentes["dj_peq"], TEXTO, "rt", contorno=False)
    colocar(
        dibujo,
        (80, 1012),
        "Suma p + ½ρv² en unidades de red (punto A vs punto B)",
        fuentes["dj_peq"],
        GRIS,
        "lt",
        contorno=False,
    )
    colocar(dibujo, (80, 1082), "Forma", fuentes["peq"], DORADO, "lt", contorno=False)
    colocar(dibujo, (590, 1082), "A · aguas arriba", fuentes["peq"], DORADO, "rt", contorno=False)
    colocar(dibujo, (1000, 1082), "B · junto al cuerpo", fuentes["peq"], DORADO, "rt", contorno=False)

    for fila, i in enumerate((0, 1, 2)):
        y = 1138 + fila * 92
        datos = casos[i]["datos"]
        a, b = datos["bernoulli"]["puntos"]
        dibujo.line((80, y - 14, 1000, y - 14), fill="#332E38", width=2)
        colocar(dibujo, (80, y + 6), NOMBRES[i], fuentes["peq"], TEXTO, "lt", contorno=False)
        colocar(dibujo, (590, y + 6), numero(a["suma"], 6), fuentes["peq"], BLANCO, "rt", contorno=False)
        colocar(dibujo, (1000, y + 6), numero(b["suma"], 6), fuentes["peq"], BLANCO, "rt", contorno=False)

    error = 100.0 * max(caso["datos"]["bernoulli"]["error"] for caso in casos)
    dibujo.rounded_rectangle((80, 1446, 1000, 1528), radius=18, fill="#281620", outline=DORADO, width=2)
    colocar(
        dibujo,
        (centro, 1487),
        f"Variación máxima: {numero(error, 3)} %  (< 0,067 %)",
        fuentes["med"],
        DORADO,
        "mm",
        contorno=False,
    )


@lru_cache(maxsize=2)
def tarjeta_final(ruta_fuente=None):
    """Dibuja la tarjeta final única (42–45 s) en fondo vino #80001E."""
    imagen = Image.new("RGB", (ANCHO, ALTO), VINO)
    dibujo = ImageDraw.Draw(imagen)
    dibujo.rounded_rectangle((52, 260, ANCHO - 52, 1540), radius=46, fill=VINO, outline=DORADO, width=4)
    marca = logo_v2(220)
    imagen.paste(marca, ((ANCHO - marca.width) // 2, 355), marca)

    f_sus = obtener_fuente(68, negrita=True, ruta_fuente=ruta_fuente)
    f_lema1 = obtener_fuente(62, negrita=True, ruta_fuente=ruta_fuente)
    f_lema2 = obtener_fuente(68, negrita=True, ruta_fuente=ruta_fuente)
    f_user = obtener_fuente(52, negrita=True, ruta_fuente=ruta_fuente)
    colocar(dibujo, (ANCHO // 2, 675), "¡Suscríbete!", f_sus, DORADO, "mt", contorno=False)
    colocar(dibujo, (ANCHO // 2, 855), "Ciencia y tecnología", f_lema1, BLANCO, "mt", contorno=False)
    colocar(dibujo, (ANCHO // 2, 952), "sin humo", f_lema2, BLANCO, "mt", contorno=False)
    colocar(dibujo, (ANCHO // 2, 1175), "@reoxlab", f_user, DORADO, "mt", contorno=False)
    return imagen


def fotograma(t, casos, fuentes, ruta_fuente=None):
    """Devuelve la imagen RGB (1080×1920) para el instante t en segundos."""
    if t >= 42.0:
        return tarjeta_final(ruta_fuente).copy()

    imagen = Image.new("RGB", (ANCHO, ALTO), FONDO)
    cab = capa_cabecera(ruta_fuente)
    imagen.paste(cab, (0, 0), cab)
    dibujo = ImageDraw.Draw(imagen)

    n = casos[0]["campos"].shape[1]
    indice = round(np.clip(t / 36.0, 0.0, 1.0) * (n - 1))

    if t < 3.0:
        _escena_gancho(imagen, dibujo, t, casos, fuentes, indice)
    elif t < 10.0:
        _escena_referencia(imagen, dibujo, t, casos, fuentes, indice)
    elif t < 20.0:
        _escena_cambio(imagen, dibujo, t, casos, fuentes, indice)
    elif t < 24.0:
        _escena_nucleo(imagen, dibujo, t, casos, fuentes, indice)
    elif t < 36.0:
        _escena_contraste(imagen, dibujo, t, casos, fuentes, indice)
    else:
        _escena_veredicto(dibujo, casos, fuentes)
    return imagen


def cargar_fuentes(ruta_fuente=None):
    """Construye y devuelve el diccionario de fuentes tipográficas del render."""
    return {
        "peq": obtener_fuente(25, negrita=False, ruta_fuente=ruta_fuente),
        "dj_peq": ImageFont.truetype(FUENTES_DEJAVU[("sans", False)], 25),
        "sub": obtener_fuente(27, negrita=True, ruta_fuente=ruta_fuente),
        "med": obtener_fuente(34, negrita=True, ruta_fuente=ruta_fuente),
        "tit_escena": obtener_fuente(44, negrita=True, ruta_fuente=ruta_fuente),
        "gancho": obtener_fuente(55, negrita=True, ruta_fuente=ruta_fuente),
        "tit": obtener_fuente(58, negrita=True, ruta_fuente=ruta_fuente),
        "mono": obtener_fuente(28, negrita=True, mono=True),
    }


def preparar_casos(datos_dir=Path("data")):
    """Carga metadatos, campos en memoria mapeada y capas sólidas de las tres formas."""
    rng = np.random.default_rng(150)
    casos = []
    for forma in FORMAS:
        datos = json.loads((Path(datos_dir) / f"{forma}.json").read_text(encoding="utf-8"))
        campos = np.load(Path(datos_dir) / f"{forma}.npy", mmap_mode="r", allow_pickle=False)
        solido = mascara(forma)[X, Y]
        particulas = rng.uniform([0.0, 0.0], [CELDAS_X, CELDAS_Y], (420, 2))
        casos.append(
            {
                "forma": forma,
                "datos": datos,
                "campos": campos,
                "solido": solido,
                "vecinos_fluido": _indices_vecino_fluido(solido),
                "capa_solido": _capa_solido(forma),
                "particulas": particulas,
            }
        )
    return casos


def soundtrack(ruta_wav, duracion_s=DURACION):
    """Sintetiza 45,0 s de música ambiental armónica suave (CC0 1.0) en WAV mono a 48 kHz."""
    frecuencia = 48000
    n_muestras = int(round(frecuencia * duracion_s))
    senal = np.zeros(n_muestras, dtype=np.float64)
    # Variante ambiente armónico suave (fluidos), progresión en Re menor / Fa mayor.
    melodia = (50, 57, 62, 65, 48, 55, 60, 64, 46, 53, 58, 62, 45, 52, 57, 60)
    t_nota = np.arange(int(frecuencia * 2.4), dtype=np.float64) / frecuencia
    for i in range(84):
        freq = 440.0 * 2.0 ** ((melodia[i % len(melodia)] - 69.0) / 12.0)
        env = (
            np.minimum(t_nota * 18.0, 1.0)
            * np.exp(-2.2 * t_nota)
            * np.clip((2.4 - t_nota) * 6.0, 0.0, 1.0)
        )
        nota = env * (
            np.sin(2.0 * np.pi * freq * t_nota)
            + 0.24 * np.sin(4.0 * np.pi * freq * t_nota)
            + 0.08 * np.sin(6.0 * np.pi * freq * t_nota)
        )
        inicio = int(frecuencia * 0.54 * i)
        if inicio >= n_muestras:
            break
        fin = min(n_muestras, inicio + len(nota))
        senal[inicio:fin] += 0.14 * nota[: fin - inicio]

    # Colchón armónico continuo muy tenue para dar fluidez entre notas.
    t_total = np.arange(n_muestras, dtype=np.float64) / frecuencia
    respiracion = 0.85 + 0.15 * np.sin(2.0 * np.pi * 0.12 * t_total)
    for freq_base, amp in ((146.83, 0.045), (220.0, 0.030), (293.66, 0.020)):
        senal += amp * respiracion * np.sin(2.0 * np.pi * freq_base * t_total)

    # Fundido suave de entrada (1,5 s) y salida (2,5 s) en curva coseno.
    n_in = min(n_muestras, int(1.5 * frecuencia))
    n_out = min(n_muestras, int(2.5 * frecuencia))
    senal[:n_in] *= 0.5 * (1.0 - np.cos(np.pi * np.linspace(0.0, 1.0, n_in)))
    senal[-n_out:] *= 0.5 * (1.0 - np.cos(np.pi * np.linspace(1.0, 0.0, n_out)))

    pico = float(np.max(np.abs(senal)))
    if pico > 0.0:
        senal = senal * (0.55 / pico)

    pcm16 = np.clip(np.round(senal * 32767.0), -32768, 32767).astype("<i2")
    Path(ruta_wav).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(ruta_wav), "wb") as pista:
        pista.setparams((1, 2, frecuencia, 0, "NONE", "not compressed"))
        pista.writeframes(pcm16.tobytes())
    return Path(ruta_wav)


def renderizar(datos_dir=Path("data"), salida=Path("entrega/bernoulli-tres-formas-9x16-v110.mp4"),
               ruta_fuente=None, ruta_musica=None):
    """Renderiza los 1350 fotogramas y los ensambla con música propia CC0 mediante FFmpeg."""
    salida = Path(salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    parcial = salida.with_suffix(".part.mp4")

    fuentes = cargar_fuentes(ruta_fuente)
    casos = preparar_casos(datos_dir)

    with tempfile.TemporaryDirectory() as tmpdir:
        audio = Path(ruta_musica) if ruta_musica else soundtrack(Path(tmpdir) / "musica-cc0.wav")
        comando = [
            "ffmpeg", "-y", "-v", "error", "-filter_threads", "1",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s:v", f"{ANCHO}x{ALTO}", "-r", str(FPS),
            "-i", "pipe:0", "-i", str(audio),
            "-map", "0:v", "-map", "1:a",
            "-c:v", "libx264", "-threads", "4", "-preset", "fast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
            "-t", str(DURACION), "-movflags", "+faststart",
            "-metadata", "comment=Musica propia CC0 1.0 · Reox Lab",
            str(parcial),
        ]
        with subprocess.Popen(comando, stdin=subprocess.PIPE) as proceso:
            for cuadro in range(TOTAL_CUADROS):
                img = fotograma(cuadro / FPS, casos, fuentes, ruta_fuente=ruta_fuente)
                proceso.stdin.write(img.tobytes())
            proceso.stdin.close()
            if proceso.wait():
                raise SystemExit("FFmpeg no completó el vídeo.")
    parcial.replace(salida)
    return salida


def main():
    """Lee argumentos de consola, valida carga y genera el MP4 de entrega v1.1.0."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--datos", type=Path, default=Path("data"))
    parser.add_argument(
        "--salida",
        type=Path,
        default=Path("entrega/bernoulli-tres-formas-9x16-v110.mp4"),
    )
    parser.add_argument(
        "--fuente",
        type=Path,
        default=Path.home() / ".fonts/Montserrat-Variable.ttf",
    )
    parser.add_argument("--musica", type=Path, default=None)
    args = parser.parse_args()
    comprobar_carga(requerir_magi=False, muestras=1)
    renderizar(
        datos_dir=args.datos,
        salida=args.salida,
        ruta_fuente=args.fuente,
        ruta_musica=args.musica,
    )


if __name__ == "__main__":
    main()
