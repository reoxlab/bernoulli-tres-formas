# Bernoulli · tres formas

Se estudia el flujo bidimensional a Reynolds 150 alrededor de un círculo,
un ala NACA 0012 y una cabeza de perfil. Se comparan los coeficientes de
arrastre con una longitud de referencia común y se verifica la relación
entre presión y velocidad en dos puntos fuera de la estela.

Se obtuvo un Cd medio de 0,3422 ± 0,0001 para el ala, 1,4858 ± 0,0180
para el círculo y 1,7239 ± 0,0511 para la cabeza. Se cumple la jerarquía
del SPEC. La diferencia máxima entre los dos puntos de Bernoulli fue
0,06611 % respecto a la suma de presión y término cinético aguas arriba.

**Simulado con AeroJAX**

## Pruebas

Desde la raíz del repositorio en Magi se ejecuta:

```bash
MPLCONFIGDIR=/tmp/bernoulli-mpl /home/rixuko/aerojax-venv/bin/pytest -q -rs
```

Las pruebas de arrastre y de campos de corrida se omiten si faltan sus
archivos en `data/`. La prueba del vídeo se omite hasta que esté
disponible `video/bernoulli-tres-formas-9x16.mp4` y usa FFprobe y FFmpeg
para inspeccionarlo. Con los datos de fase 2, el arrastre del ala queda
por debajo de su intervalo de prueba y las tres pruebas de campos
detectan extremos de presión y rapidez en celdas distintas. El balance
de momento y las coordenadas de los extremos se documentan en
[docs/modelo.md](docs/modelo.md).

## Corridas de fase 2

Se comprueba primero la carga con `python3 src/preflight.py`.
En Magi se usa el entorno de AeroJAX y el código de referencia local de
`/home/rixuko/cilindro-reynolds`. El programa verifica antes de cada
corrida que la carga de un minuto se mantenga por debajo de 4 durante un
minuto.

```bash
MPLCONFIGDIR=/tmp/bernoulli-mpl /home/rixuko/aerojax-venv/bin/python -m src.corrida
```

Se guardan las métricas en `data/<forma>.json` y los campos en
`data/<forma>.npy`. Para seleccionar una forma se usa `--formas`
seguido de `circulo`, `ala` o `cabeza`. La rejilla y los criterios
de medida se documentan en [docs/modelo.md](docs/modelo.md).

Se contrasta el arrastre con el balance integral mediante
`/home/rixuko/aerojax-venv/bin/python -m src.balance`.

## Vídeo

El render comprueba la carga antes de iniciar FFmpeg. Se selecciona
la pista mediante su ruta local y se dibuja la onda del símbolo v6.

```bash
MPLCONFIGDIR=/tmp/bernoulli-mpl /home/rixuko/aerojax-venv/bin/python -m src.render \
  --musica /home/rixuko/cilindro-reynolds/assets/heroic-age.mp3
```

Música «Heroic Age», de Kevin MacLeod (Incompetech), usada bajo la
atribución CC BY 3.0 de la copia de `cilindro-reynolds`. Se aplicó
un ajuste de volumen y un fundido de salida. La ficha actual de la
pista y la versión de la licencia quedan pendientes de revisión de
Francisco. [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)

El MP4 dura 45,000 s y se verificó a 1080 × 1920 y 30 fotogramas/s.
En los fotogramas de 5 y 15 s se observan los mapas de presión y el
Cd en vivo en los tres paneles. A 30 s se observa la rapidez. El
veredicto aparece a 38 s y la tarjeta de suscripción a 44 s.

MD5 de `video/bernoulli-tres-formas-9x16.mp4`
`cb3db9e4202a1f7ad242a3d0cca529b4`.

Resultado de pytest con las tres corridas y el MP4 disponibles.
Se aprobaron 14 pruebas y fallaron 4, sin omisiones.
