# SPEC — bernoulli-tres-formas v1.0.0

## 1. Objetivo

Versión Reox Lab del reel de @quantalgebra «A small simulation of the
Bernoulli equation» (Instagram DgVrKq3tYg7, 29 nov 2026, verificado por
navegador 2026-12-06 11:42 CST): flujo 2D por lattice-Boltzmann a
Re = 150 alrededor de tres formas, con el coeficiente de arrastre Cd
en vivo por forma. La versión Reox Lab verifica la jerarquía de Cd del
original Y AÑADE lo que el original no muestra: los campos de presión
y velocidad (la historia Bernoulli de verdad: donde sube v, baja p).

## 2. El original (datos verificados en pantalla)

- Una sola escena, tres franjas horizontales, flujo de izquierda a
  derecha, fondo negro, líneas de flujo blancas.
- Título «Bernoulli» y fórmula p + ½ρv² + ρgh = const.
- Rótulo «Real 2D lattice-Boltzmann flow, Re = 150».
- Franja superior: círculo azul — calle de vórtices de von Kármán —
  Cd ~1,86 (rango observado 1,80–1,89).
- Franja central: perfil aerodinámico / forma de gota verde azulado —
  flujo limpio laminar — Cd ~1,38 (rango 1,38–1,49).
- Franja inferior: cabeza humana de perfil marrón/dorada mirando a la
  izquierda — caos y turbulencia — Cd ~2,04 (rango 2,01–2,20).
- Jerarquía siempre: ala < círculo < cabeza.
- Sin narración; música «Comptine d’un autre été» de James Malikey
  (CON LICENCIA: NO usarla). Duración no verificable en el reproductor
  web (parece bucle). No muestra presión ni velocidad, solo Cd y Re.

## 3. Física y método

- Solver: AeroJAX (lattice-Boltzmann 2D, D2Q9, BGK) en Magi, venv
  en /home/rixuko/aerojax-venv (jax 0.10.2 + cuda, GPU GTX 1070).
  REFERENCIA OBLIGADA: reutilizar el patrón del repo
  /home/rixuko/cilindro-reynolds (solo lectura) para la configuración
  del solver, la selección de dispositivo GPU, la construcción de
  máscaras y la medida de Cd por intercambio de momento. OJO: el
  archivo solver/config.py de AeroJAX fuerza CPU al importar; en
  cilindro-reynolds ya se resolvió y la GPU dio 41,9–44,7 pasos/s.
  No reinventar lo que ya funciona.
- Re = 150 en los tres paneles, mismo U de entrada, misma longitud de
  referencia D (ver sección 4). Tres corridas independientes, una por
  forma.
- Dominio por panel: seguir el patrón de cilindro-reynolds (900x300,
  D = 30 celdas) adaptando la relación de aspecto al panel de vídeo
  (ver sección 6); bloqueo ≈ 10 por ciento (D / altura del dominio);
  documentar la rejilla exacta elegida en docs/modelo.md.
- Cd: fuerza por unidad de profundidad dividida por (½ρU²·D), con D
  la longitud de referencia COMÚN a las tres formas (diámetro del
  círculo = cuerda del perfil = altura de la cabeza). Documentar esta
  elección: es lo que hace comparable el ranking.
- Ventana de medida: correr hasta régimen estadísticamente
  estacionario y promediar el Cd en una ventana de al menos 10
  periodos de desprendimiento (o al menos 20.000 pasos si no hay
  desprendimiento claro, como en el perfil). Reportar media ±
  desviación estándar por forma.
- Campos: densidad (que da la presión p = cs²·ρ) y velocidad (u, v)
  en toda la rejilla, guardados con cadencia suficiente para el render.
- Comprobación de Bernoulli: muestrear p + ½ρv² en dos puntos de la
  región potencial (aguas arriba y junto al cuerpo, fuera de la estela)
  y verificar que la suma es constante dentro del 5 por ciento.

## 4. Las tres formas (máscaras)

- Círculo: diámetro D, centrado a ~1/4 del dominio desde la entrada.
- Perfil aerodinámico: NACA 0012 (fórmula cerrada estándar), cuerda
  = D, ángulo de ataque 0°, borde de ataque a la izquierda.
- Cabeza humana de perfil mirando a la izquierda: curva cerrada
  suave (spline periódica, por ejemplo scipy.interpolate.splprep) por
  los puntos de control normalizados (x: izquierda negativo, derecha
  positivo; y: arriba positivo, abajo negativo; altura total ≈ D,
  anchura ≈ 0,8·D):
  frente (-0,25, 0,50), ceja (-0,30, 0,30), puente nasal
  (-0,35, 0,15), punta de la nariz (-0,50, 0,00), labio superior
  (-0,38, -0,15), boca (-0,30, -0,25), labio inferior
  (-0,35, -0,35), barbilla (-0,15, -0,55), cuello (-0,05, -0,65),
  nuca baja (0,20, -0,65), parte trasera (0,50, -0,30),
  parte trasera alta (0,50, 0,30), coronilla (0,10, 0,65).
  Rasterizar la curva cerrada sobre la rejilla (por ejemplo
  matplotlib.path.Path.contains_points o PIL ImageDraw). La forma debe
  reconocerse como cabeza de perfil al ver el fotograma: verificarlo
  con un fotograma de prueba y ajustar los puntos si no se reconoce.
- Las tres máscaras, con la misma D, se colocan en la misma posición
  relativa dentro de su dominio.

## 5. Verificación (tests, no asumir nada)

- test_reynolds: Re = 150 exacto en los tres casos.
- test_jerarquia_cd: Cd medio del ala < Cd medio del círculo <
  Cd medio de la cabeza, con las diferencias mayores que la suma de
  las desviaciones estándar (si no, el test FALLA y hay que
  investigar, no relajar el test).
- test_cd_circulo: Cd medio del círculo dentro de [1,0, 2,2] (el
  original dice ~1,86; nuestras referencias propias son AeroJAX 1,64
  y OpenFOAM 1,18 de media en cilindro-reynolds — si el valor medido
  difiere del original, EXPLICARLO en docs/modelo.md con honestidad:
  bloqueo, ventana de promediado, resolución; no esconderlo).
- test_cd_ala y test_cd_cabeza: Cd medio dentro de [0,8, 2,0] y
  [1,5, 2,8] respectivamente (rangos amplios: el valor exacto se mide).
- test_bernoulli: p + ½ρv² constante dentro del 5 por ciento entre
  los dos puntos de prueba de la región potencial.
- test_campos: los campos p y módulo de v son finitos en todo el
  dominio y varían como se espera (máximo de módulo de v junto al
  cuerpo, mínima p donde el módulo de v es máximo).
- test_video: el vídeo final existe, dura 44–46 s, es 1080x1920 a
  30 fps y los tres paneles contienen simulación (no negro vacío).
- Todos los tests en el directorio tests, ejecutables con pytest.
  TODA función con docstring en español (qué hace, parámetros, qué
  devuelve, lo no obvio), sin excepciones.

## 6. Vídeo (9:16, 1080x1920, ~45 s, 30 fps)

- Tres paneles apilados que LLENAN el cuadro (regla de Francisco
  2026-12-05: sin tercios vacíos). Cada panel: simulación en vivo
  (partículas/líneas de flujo como el original) con el Cd en vivo de
  su forma, el nombre de la forma y un indicador del campo de presión
  (colormap divergente) o de velocidad visible en el panel. La
  fórmula p + ½ρv² + ρgh = const aparece en el título y en el
  veredicto.
- Estructura: 0–4 s título «Bernoulli» + fórmula + «Tres formas, un
  mismo flujo — Re = 150»; 4–8 s aparecen las tres formas con su
  nombre; 8–32 s simulación en vivo con Cd en vivo y campos p/v;
  32–40 s veredicto: tabla con Cd medio ± desv. por forma, jerarquía
  confirmada y comprobación de Bernoulli (los dos puntos y su suma);
  40–45 s tarjeta de suscripción SOLO al final (lema «Ciencia y
  tecnología sin humo», @reoxlab).
- Marca Reox Lab: Vino #80001E, Dorado #CCA757, Carbón #131315,
  Montserrat, símbolo v6. Todo en español y sistema métrico.
  «Simulado con AeroJAX» visible en pantalla.
- Sin voz genérica: solo texto en pantalla. Música de fondo libre de
  derechos documentada (NO la del original). Se sugiere «Heroic Age»
  de Kevin MacLeod (Incompetech, CC BY 3.0) como en otros vídeos del
  canal, con su atribución; la discrepancia CC BY 3.0 vs 4.0 de la
  ficha actual está pendiente de revisión de Francisco (no cambiarla
  por tu cuenta).
- Render EN MAGI, solo con carga a 1 min < 4 sostenida (comprobar con
  uptime antes de cada corrida pesada). Magi está ocupada con el
  render del agujero negro y la Escudería v7 Paso 0: SPEC + código +
  tests ahora; corridas/render cuando la carga lo permita.

## 7. Entregables y cierre

1. Este SPEC (commiteado).
2. Código en src (o la estructura que ya usa cilindro-reynolds),
   tests en tests, todos en verde, re-corridos al final.
3. docs/modelo.md: dominio, rejilla, bloqueo, ventana de medida,
   Cd medidos con rangos, comparación honesta con el original y con
   cilindro-reynolds, y la comprobación de Bernoulli.
4. README.md: qué es, cómo se corre, números principales, crédito
   «Simulado con AeroJAX».
5. Vídeo video/bernoulli-tres-formas-9x16.mp4 (1080x1920, ~45 s),
   fotogramas leídos por ti mismo (t≈5/15/30/38/44 s) verificando
   paneles, Cd en vivo, veredicto y tarjeta final.
6. Texto de publicación en español en texto-publicacion.md
   (título «Bernoulli: tres formas, tres arrastres» o mejor).
7. Nota en el baúl de Obsidian en Magi:
   /home/reox/reoxlab/ReoxLab/Notas/Proyectos/bernoulli-tres-formas/Veredicto.md
   (propietario reox:reox, modo 664, ACL user:rixuko:rw-).
8. Graphify local en Magi (graphify-out/ en .gitignore; la llave
   Gemini está vacía, así que sin etiquetar).
9. Un solo commit (o los mínimos necesarios) con todo, push a
   origin/dev, HEAD = origin/dev verificado con git ls-remote,
   árbol limpio.
10. Copia del vídeo a la carpeta reoxlab de la VM (la hace el
    coordinador con scp; tú deja el vídeo en el repo y reporta su
    md5) + md5.
11. Ítem 18 de COLA.md marcado TERMINADO (el coordinador lo hace;
    tú reporta los datos para la entrada).
12. Reporte final con HEAD, tests, Cd medidos por forma (media ±
    desv., rangos), Re, comprobación de Bernoulli, md5 y caveats.

## 8. Reglas duras

- Trabajo como rixuko en Magi, solo repo fpena/bernoulli-tres-formas
  rama dev. Modelos: NO Argon; solo Neon, Carbon y Hydrogen; Opus 5.5
  reservado. Codex Plus (gabbellence) y agy permitidos.
- TODA función comentada en español, sin excepciones.
- Si aparece un aviso NUEVO de control de riesgo de ejecución,
  DETENTE y reporta el estado exacto: no sigas por tu cuenta.
