# SPEC — bernoulli-tres-formas v1.1.0 (RE-RENDER, esqueleto maestro)

## Contexto

Re-render de `bernoulli-tres-formas` (flujo 2D lattice-Boltzmann a
Re = 150 alrededor de tres formas: círculo, ala NACA 0012 y cabeza de
perfil; coeficiente de arrastre Cd en vivo por forma) v1.0.0 a v1.1.0.
La v1.0.0 NO cumple el esqueleto maestro (guía de marca §2.3).
Triaje de la v1.0.0 (fotogramas leídos en la VM,
`~/workspace/reoxlab/bernoulli-tres-formas-v010-9x16.mp4`, 45,0 s,
1080×1920, 30 fps, h264 + AAC, md5
cb3db9e4202a1f7ad242a3d0cca529b4):

- **Portada estática en banda central al inicio**: título
  «Bernoulli» + fórmula p + ½ρv² + ρgh = const. + «Tres formas,
  un mismo flujo · Re = 150» en una banda negra central (~0–4 s)
  mientras la simulación corre arriba y abajo. Quitarla: el
  fenómeno debe estar en movimiento desde el fotograma 0 y la
  pregunta va encima, en grande.
- **Sin cabecera REOX LAB ni logo v2 en ningún fotograma leído**
  (t=0, t=22, t=39, t=43,5): falta el gráfico del logo v2 circuito
  dorado junto a «REOX LAB» desde el fotograma 0.
- **Pastilla «Simulado con AeroJAX» en el pie** (y ≈ 1900, bajo
  la UI de las apps, en t=0 y t=22): ahora en pastilla bajo la
  cabecera (y ≈ 130–200).
- **Ala NACA 0012 diminuta en su panel** (t=22: una línea fina de
  ~10 px de alto): regla de Francisco 2026-12-06 — en casos con
  geometrías como alas, los modelos van un poco más grandes en
  pantalla. Agrandar el ala (y las tres formas en proporción) en
  sus paneles, sin cambiar D ni los números.
- **Sin fragmento de código a mitad del vídeo**: el núcleo técnico
  20–24 s debe llevar 1–6 líneas reales del código (p. ej. el
  cálculo de Cd por intercambio de momento o el paso de colisión
  BGK del solver AeroJAX).
- **Tarjeta final NO es el diseño único vino a pantalla completa**:
  tarjeta vino redondeada sobre fondo carbón con mucho aire vacío
  arriba y abajo, onda v6 (no logo v2), «Suscríbete · @reoxlab»
  sin ¡!. Ahora el diseño único vino 42–45 s a pantalla completa.
- **Música «Heroic Age» de Kevin MacLeod, CC BY 3.0**: el re-render
  pasa a música propia CC0 sintetizada (variante ambiente
  armónico suave, fluidos) y el pie se corrige.
- **Duración 45,0 s**: ya correcta, se conserva exacta.

Los números medidos NO cambian. El texto de publicación se
conserva salvo la corrección obligada de la música (Heroic Age →
música propia CC0) y la retirada de la nota «borrador para revisión
de Francisco». No hay leyenda de crédito al autor original en el
texto ni en los fotogramas leídos: nada que quitar ahí. El hashtag
#cfd SÍ corresponde aquí (vídeo de fluidos) y se conserva.
**Agendado mié 13 ene 2027 19:00 CST en las 5 redes.**

Repo: `/home/rixuko/bernoulli-tres-formas` (rama `dev`, remoto
`origin` Gitea `fpena/bernoulli-tres-formas`). Entorno Skynet: venv
`/home/rixuko/venvs/reoxlab-render`. Logo v2:
`/home/rixuko/logo-v2.png` (también en `doble-rendija/assets/`).

## Entrega

- Vídeo: `entrega/bernoulli-tres-formas-9x16-v110.mp4`, **45,0 s
  exactos**, 1080×1920, 30 fps, h264, **con pista de audio real**
  (música propia CC0, sin voz genérica, sin narración).
- Español en pantalla, **una cifra por plano**, coma decimal.
- Sin leyenda de crédito al autor original en el vídeo.
- Toda función nueva o tocada lleva comentario/docstring en español.
- Tests en verde (pytest del proyecto, re-ejecutados en Skynet).
- Commit en `dev` + push a `origin/dev`. Informe con HEAD, tests,
  md5 del vídeo y números medidos.

## Esqueleto maestro (45 s, guía §2.3)

Capas fijas: logo v2 (gráfico, no solo texto) en cabecera desde el
fotograma 0 junto a `REOX LAB`; pastilla «Simulado con AeroJAX»
bajo la cabecera (y ≈ 130–200, NUNCA en el pie); simulación a
cuadro completo 9:16, tres paneles grandes sin aire vacío, formas
un poco más grandes que en la v1.0.0 (ala NACA 0012 legible);
música propia CC0; zonas seguras libres.

1. **0–3 s — Gancho:** los tres paneles YA en movimiento desde
   el fotograma 0 (flujo con líneas de corriente y campos p/v
   alrededor de las tres formas), con la pregunta en grande
   encima (1 línea): «¿Qué forma frena más el aire?». Cero
   código. Nada de portada estática.
2. **3–10 s — Referencia:** se señalan las tres formas y la
   condición común: mismo flujo, Re = 150; una cifra por plano.
3. **10–20 s — Cambio:** la simulación en vivo con Cd
   instantáneo por forma; se alternan los mapas de presión y
   rapidez para seguir el flujo alrededor de cada contorno
   (donde sube v, baja p).
4. **20–24 s — Núcleo técnico:** sobre la simulación, fragmento
   FIJO de 1–6 líneas clave del código real, letra grande, sin
   recortar. Usar líneas reales del solver (p. ej. el cálculo de
   Cd por intercambio de momento o el paso de colisión BGK).
   El archivo completo queda en el repo y enlazado en la
   descripción.
5. **24–36 s — Contraste:** los tres paneles con la misma escala;
   se señala dónde divergen: el ala deja estela limpia, el
   círculo desprende vórtices de von Kármán, la cabeza genera
   caos y turbulencia.
6. **36–42 s — Veredicto:** se responde la pregunta inicial con
   los números medidos: Cd medio ala 0,3422 < círculo 1,4858 <
   cabeza 1,7239; la suma p + ½ρv² varió menos de 0,067 % entre
   los dos puntos en las tres corridas (Bernoulli se cumple).
   Una cifra principal por plano, con su contexto (instantáneo
   durante la simulación, media en el veredicto).
7. **42–45 s — Tarjeta final (3 s, diseño único):** fondo vino
   `#80001E` a pantalla completa, «¡Suscríbete!» en dorado,
   lema «Ciencia y tecnología sin humo» en blanco, `@reoxlab`
   en dorado. Solo al final.

## Números (NO cambian; medidos en la corrida)

- Re = 150 en los tres casos.
- Cd medio: ala NACA 0012 = **0,3422** (± 0,0001), círculo =
  **1,4858** (± 0,0180), cabeza de perfil = **1,7239** (± 0,0511).
  Jerarquía: ala < círculo < cabeza.
- Comprobación de Bernoulli (suma p + ½ρv² en unidades de red,
  punto A aguas arriba vs punto B junto al cuerpo):
  círculo 0,344861 vs 0,344633; ala 0,344122 vs 0,344093;
  cabeza 0,345208 vs 0,345013. Diferencia máxima **0,066 %**
  (menos de 0,067 %).
- Longitudes de referencia iguales: diámetro del círculo =
  cuerda del ala = altura de la cabeza.
- Herramienta: **AeroJAX (lattice Boltzmann 2D, D2Q9, BGK)**,
  NO OpenFOAM — el crédito en pantalla debe decir AeroJAX.

## Qué quitar respecto a v1.0.0

- La banda central estática con el título al inicio.
- La ausencia de cabecera/logo v2 (ahora logo v2 circuito dorado
  desde el fotograma 0).
- «Simulado con AeroJAX» en el pie (ahora en la pastilla bajo la
  cabecera).
- El ala NACA 0012 diminuta (formas un poco más grandes).
- La ausencia de fragmento de código (el núcleo técnico lleva
  1–6 líneas reales).
- La tarjeta final en tarjeta sobre carbón (ahora el diseño vino
  único a pantalla completa, 3 s, con «¡Suscríbete!»).
- La música Heroic Age (ahora música propia CC0 sintetizada,
  variante ambiente armónico suave).

## Render

Reutilizar el solver y el render de la v1.0.0 adaptando duraciones
y escenas al esqueleto de arriba (la simulación y los números no
cambian; NO re-correr AeroJAX salvo que el render lo exija: los
campos y Cd ya están medidos y verificados). Música: replicar
`soundtrack()` de `pong-ia/render.py` (variante ambiente armónico
suave, CC0 1.0, sintetizada en el propio render). Añadir/actualizar
tests: duración 45,0 s; 1080×1920; 30 fps; pista de audio
presente; primer fotograma con simulación en movimiento (tres
paneles, no portada estática); tarjeta final solo en los últimos
3 s; logo v2 presente en cabecera.

## Verificación antes de entregar

- `ffprobe`: 1080×1920, 30 fps, 45,0 s, pista de audio presente.
- Fotogramas leídos: t≈0 (gancho en movimiento), t≈22 (núcleo
  técnico), t≈39 (veredicto), t≈43,5 (tarjeta).
- `md5sum` del vídeo anotado en el informe.
- `git log --oneline -3` y `git status` limpio tras el push;
  HEAD = origin/dev.
- Crons (SOLO tras verificar, los actualiza el coordinador):
  IG/Threads `publish-bernoulli-ig-threads` a v1.1.0 (con el
  caption corregido: música propia CC0, sin la nota de borrador).
  FB/YT ya programados en plataforma conservan la v1.0.0: NO
  tocarlos. **Aviso al coordinador: el cron
  `schedule-bernoulli-fb-yt-dec16` dispara mié 16 dic 19:00 y
  programará la v1.0.0; si el re-render termina antes,
  actualizarlo a v1.1.0 antes de que dispare.**
