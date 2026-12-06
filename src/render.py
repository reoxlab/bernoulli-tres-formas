"""Render vertical con campos y coeficientes de las corridas de AeroJAX."""

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .modelo import CS2, CX, CY, FORMAS, NOMBRES, mascara
from .preflight import comprobar_carga

ANCHO, ALTO, FPS = 1080, 1920, 30
X, Y = slice(CX-120, CX+240), slice(CY-106, CY+107)
FONDO = "#131315"
VINO = "#80001E"
DORADO = "#CCA757"
FORMULA = "p + ½ρv² + ρgh = const."


def numero(valor, decimales=2):
    """Devuelve valor con coma decimal y el número de decimales indicado."""
    return f"{valor:.{decimales}f}".replace(".", ",")


def colocar(dibujo, xy, texto, fuente, color="white", ancla="lt"):
    """Dibuja texto en xy con fuente, color y ancla Pillow. Devuelve None."""
    dibujo.text(xy, texto, font=fuente, fill=color, anchor=ancla,
                stroke_width=1, stroke_fill=FONDO)


def lienzo_panel(campos, solido, indice, presion, u0, particulas):
    """Devuelve el panel RGB y actualiza partículas con los campos de red.

    campos tiene ejes variable, tiempo, x, y. indice selecciona la foto.
    solido marca el recorte del obstáculo y u0 normaliza el color.
    particulas contiene posiciones x, y locales en celdas.
    """
    rho, u, v = campos[:, indice, X, Y]
    rapidez = np.hypot(u, v)
    if presion:
        peso = np.clip(CS2 * (rho - 1) / (u0**2), -1, 1)
        extremo = np.where(peso[..., None] < 0, [51, 160, 204], [231, 106, 76])
        peso = np.abs(peso)
    else:
        peso = np.clip(rapidez / (1.8*u0), 0, 1)
        extremo = np.array([40, 150, 163])
    neutro = np.array([20, 24, 34])
    color = neutro + peso[..., None] * (extremo - neutro)
    color[solido] = [204, 167, 87]
    panel = Image.fromarray(color[:, ::-1].transpose(1, 0, 2).astype(np.uint8))
    panel = panel.resize((ANCHO, 640), Image.Resampling.BILINEAR)
    dibujo = ImageDraw.Draw(panel)
    ix, iy = particulas.astype(int).T
    dx, dy = 12*u[ix, iy], 12*v[ix, iy]
    for x, y, vx, vy in zip(particulas[:, 0], particulas[:, 1], dx, dy):
        dibujo.line((3*x, 639-3*y, 3*x-9*vx, 639-3*y+9*vy),
                   fill=(186, 218, 217), width=2)
    particulas[:, 0] = (particulas[:, 0] + dx) % u.shape[0]
    particulas[:, 1] = (particulas[:, 1] + dy) % u.shape[1]
    ix, iy = particulas.astype(int).T
    particulas[solido[ix, iy], 0] = 0
    return panel


def fotograma(t, casos, fuentes):
    """Devuelve la imagen RGB para t en segundos, con datos y fuentes cargados.

    casos reúne metadatos, campos, sólido y partículas de cada forma.
    """
    imagen = Image.new("RGB", (ANCHO, ALTO), FONDO)
    dibujo = ImageDraw.Draw(imagen)
    pequena, media, grande, titulo, formula, suma = fuentes
    centro = ANCHO // 2
    if t < 32:
        for i, (datos, campos, solido, particulas) in enumerate(casos):
            n = campos.shape[1]
            indice = round(np.clip((t-4)/28, 0, 1) * (n-1))
            presion = t < 20
            panel = lienzo_panel(campos, solido, indice, presion, datos["u"], particulas)
            imagen.paste(panel, (0, i*640))
            if t >= 4:
                y = i*640
                dibujo.rectangle((0, y, ANCHO, y+100), fill=FONDO)
                dibujo.line((0, y, ANCHO, y), fill=DORADO, width=3)
                colocar(dibujo, (42, y+20), NOMBRES[i], media)
                colocar(dibujo, (1038, y+20), f"Cd  {numero(datos['cd_vivo'][indice], 4)}",
                        media, DORADO, "rt")
                leyenda = "Presión · azul baja / coral alta" if presion else "Rapidez · turquesa alta"
                colocar(dibujo, (42, y+69), leyenda, pequena)
        if t < 4:
            dibujo.rectangle((0, 700, ANCHO, 1170), fill=FONDO)
            colocar(dibujo, (centro, 770), "Bernoulli", titulo, DORADO, "mt")
            colocar(dibujo, (centro, 930), FORMULA, formula, ancla="mt")
            colocar(dibujo, (centro, 1035), "Tres formas, un mismo flujo · Re = 150",
                    media, ancla="mt")
        colocar(dibujo, (centro, 1868), "Simulado con AeroJAX", pequena, ancla="mt")
    elif t < 40:
        dibujo.rectangle((0, 0, ANCHO, 22), fill=VINO)
        colocar(dibujo, (centro, 182), "Veredicto", titulo, DORADO, "mt")
        orden = sorted(range(len(casos)), key=lambda i: casos[i][0]["Cd"])
        nombres = ("círculo", "ala", "cabeza")
        jerarquia = " < ".join(nombres[i] for i in orden)
        colocar(dibujo, (centro, 334), f"Medias · {jerarquia}", grande, ancla="mt")
        medias = [casos[i][0]["Cd"] for i in orden]
        desv = [casos[i][0]["desv"] for i in orden]
        if np.any(np.diff(medias) <= np.add(desv[:-1], desv[1:])):
            colocar(dibujo, (centro, 421), "Separación por encima de la dispersión sin verificar",
                    pequena, ancla="mt")
        colocar(dibujo, (58, 500), "Forma", media, DORADO)
        colocar(dibujo, (1022, 500), "Cd medio ± desv.", media, DORADO, "rt")
        for renglon, i in enumerate((1, 0, 2)):
            y = 585 + renglon*106
            datos = casos[i][0]
            dibujo.line((58, y-22, 1022, y-22), fill="#41372B", width=2)
            colocar(dibujo, (58, y), NOMBRES[i], media)
            colocar(dibujo, (1022, y), f"{numero(datos['Cd'], 4)} ± {numero(datos['desv'], 4)}",
                    media, ancla="rt")
        colocar(dibujo, (centro, 1010), FORMULA, formula, DORADO, "mt")
        colocar(dibujo, (centro, 1114), "Suma p + ½ρv² en unidades de red",
                suma, ancla="mt")
        colocar(dibujo, (58, 1250), "A · aguas arriba", pequena, DORADO)
        colocar(dibujo, (1022, 1250), "B · junto al cuerpo", pequena, DORADO, "rt")
        for i, (datos, *_resto) in enumerate(casos):
            y = 1320 + i*94
            a, b = datos["bernoulli"]["puntos"]
            colocar(dibujo, (58, y), numero(a["suma"], 6), pequena)
            colocar(dibujo, (centro, y), NOMBRES[i], pequena, ancla="mt")
            colocar(dibujo, (1022, y), numero(b["suma"], 6), pequena, ancla="rt")
        error = 100*max(caso[0]["bernoulli"]["error"] for caso in casos)
        colocar(dibujo, (centro, 1650), f"Diferencia máxima · {numero(error, 3)} %",
                media, DORADO, "mt")
    else:
        dibujo.rectangle((0, 0, ANCHO, 22), fill=VINO)
        dibujo.rounded_rectangle((48, 450, 1032, 1440), radius=48,
                                 fill=VINO, outline=DORADO, width=3)
        # Símbolo v6 de Reox Lab, dos periodos con amplitud de 61 píxeles.
        onda = [(centro-150+i, 735+61*np.sin(4*np.pi*i/300)) for i in range(301)]
        dibujo.line(onda, fill=DORADO, width=7)
        colocar(dibujo, (centro, 1000), "Ciencia y tecnología sin humo",
                grande, ancla="mt")
        colocar(dibujo, (centro, 1140), "Suscríbete · @reoxlab", media, DORADO, "mt")
    return imagen


def main():
    """Lee rutas de la consola y genera el MP4 tras verificar la carga.

    Los datos se consultan en memoria mapeada. Se escribe primero el
    archivo parcial y se publica el destino solo tras el éxito de FFmpeg.
    Devuelve None.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--datos", type=Path, default=Path("data"))
    parser.add_argument("--salida", type=Path, default=Path("video/bernoulli-tres-formas-9x16.mp4"))
    parser.add_argument("--fuente", type=Path, default=Path.home()/".fonts/Montserrat-Variable.ttf")
    parser.add_argument("--musica", type=Path, required=True)
    args = parser.parse_args()
    comprobar_carga()
    fuentes = []
    for tamano, peso in ((26, 550), (40, 650), (57, 650), (108, 750)):
        fuente = ImageFont.truetype(str(args.fuente), tamano)
        fuente.set_variation_by_axes([peso])
        fuentes.append(fuente)
    fuentes.extend(ImageFont.truetype("DejaVuSans.ttf", tamano) for tamano in (57, 40))
    rng = np.random.default_rng(150)
    casos = []
    for forma in FORMAS:
        datos = json.loads((args.datos / f"{forma}.json").read_text())
        campos = np.load(args.datos / f"{forma}.npy", mmap_mode="r")
        solido = mascara(forma)[X, Y]
        particulas = rng.uniform([0, 0], solido.shape, (480, 2))
        casos.append((datos, campos, solido, particulas))
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    parcial = args.salida.with_suffix(".part.mp4")
    comando = [
        "ffmpeg", "-y", "-v", "error", "-filter_threads", "1", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s:v", f"{ANCHO}x{ALTO}", "-r", str(FPS), "-i", "pipe:0",
        "-stream_loop", "-1", "-i", str(args.musica), "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-threads", "2", "-preset", "fast", "-crf", "19",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
        "-af", "volume=0.5,afade=t=out:st=43:d=2", "-t", "45", "-movflags", "+faststart",
        "-metadata", "comment=Heroic Age · Kevin MacLeod · Incompetech · CC BY 3.0",
        str(parcial),
    ]
    with subprocess.Popen(comando, stdin=subprocess.PIPE) as proceso:
        for cuadro in range(45*FPS):
            proceso.stdin.write(fotograma(cuadro/FPS, casos, fuentes).tobytes())
        proceso.stdin.close()
        if proceso.wait():
            raise SystemExit("FFmpeg no completó el vídeo.")
    parcial.replace(args.salida)


if __name__ == "__main__":
    main()
