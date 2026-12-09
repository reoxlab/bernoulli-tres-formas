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

## Vídeo v1.1.0

El render sigue el esqueleto maestro (45,0 s exactos, 1080 × 1920,
30 fps, H.264 + AAC) reutilizando los campos de `data/` sin re-correr
el CFD. Incluye cabecera fija con logo v2 (`assets/logo-v2.png`),
pastilla «Simulado con AeroJAX» bajo la cabecera, gancho en movimiento
desde el fotograma 0, geometrías ampliadas (ala NACA 0012 legible a la
misma escala D = 30 celdas), fragmento real de `src/corrida.py`,
contraste de estelas, veredicto con cifras medidas y tarjeta final vino
`#80001E` en los últimos 3 s.

```bash
/home/rixuko/venvs/reoxlab-render/bin/python -m src.render
```

La pista de audio se sintetiza en el propio render mediante
`soundtrack()` (variante ambiente armónico suave en WAV mono 48 kHz,
licencia CC0 1.0, sin atribución externa).

Para ejecutar la suite completa de pruebas en SAL-9000:

```bash
/home/rixuko/venvs/reoxlab-render/bin/pytest -q -rs
```
