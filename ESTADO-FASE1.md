# Estado de la fase 1

Se verificó la importación de `src.modelo`, `src.corrida` y
`src.preflight` en Magi. Se verificaron la función `relajacion` y
las tres máscaras. En `src/corrida.py` se corrigió el cálculo de
intercambio de momento para tomar en cuenta los dos rebotes aplicados
por la versión local de AeroJAX. El contraste de ese cálculo con el
volumen de control queda pendiente de corrida.

Se agregaron las pruebas en `tests/`, la configuración `pytest.ini`,
`README.md` y `docs/modelo.md`. El árbol se dejó en la rama `dev`
sin commits.

## Resultado de pytest

Se aprobaron 7 pruebas y se omitieron 11, con cero fallos.

- Se aprobaron tres casos de Reynolds, tres de máscaras y uno de
  Bernoulli con campos sintéticos.
- Se omitieron cuatro pruebas de arrastre, incluida la jerarquía, por
  falta de los archivos JSON en `data/`.
- Se omitieron seis pruebas de Bernoulli y de extremos de presión y
  rapidez por falta de los campos de las tres corridas.
- Se omitió la prueba de vídeo por falta del MP4 final.

En la prueba de campos, se consideró próximo al sólido un máximo de
rapidez media a una distancia de hasta medio diámetro de referencia.
Se exigió que coincidiera con un mínimo de presión media del fluido.
En la prueba automática del MP4 se usó actividad espacial y temporal
por panel como criterio verificable con fotogramas decodificados.

## Pendiente para la fase 2

- Con carga de un minuto menor que 4 sostenida en Magi, ejecutar las
  tres corridas y validar el régimen y la duración de la ventana de
  medida. Contrastar el arrastre por intercambio de momento con el balance
  en el volumen de control.
- Volver a ejecutar todas las pruebas con los datos. Documentar las
  medias, desviaciones y rangos de arrastre, la comparación con el
  reel y con `cilindro-reynolds`, y la comprobación de Bernoulli.
- Preparar el render, verificar la silueta y revisar los fotogramas
  citados en el SPEC. Validar el MP4 y calcular su MD5.
- Preparar el texto de publicación, la nota de Obsidian y Graphify
  con los resultados medidos. Completar el cierre del SPEC.
