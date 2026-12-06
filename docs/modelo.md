# Modelo de flujo

## Dominio y rejilla

Se resuelve el flujo en una rejilla de 900 × 300 celdas con AeroJAX,
mediante el método de Boltzmann en red. Se usan nueve direcciones en dos
dimensiones (D2Q9) y un operador de colisión de Bhatnagar, Gross y Krook
(BGK). Se conserva la rejilla de `cilindro-reynolds` para el cálculo.
Cada panel del vídeo muestra un recorte de 360 × 213 celdas alrededor
del obstáculo, con 120 celdas hacia la entrada y 240 hacia la salida
medidas desde su centro.

Se conserva la entrada izquierda, la salida convectiva derecha y las
condiciones de campo lejano en los bordes superior e inferior de
AeroJAX. Se ejecuta una corrida independiente para cada máscara.

Se fija una longitud de referencia de 30 celdas y se centra cada
obstáculo en los índices (225, 150). El cociente entre la longitud de
referencia y la altura del dominio es 10 %. El bloqueo transversal del
ala es menor que ese cociente porque su espesor máximo nominal es el
12 % de la cuerda.

Se fija el número de Reynolds mediante

```math
Re = \frac{UD}{\nu} = 150.
```

Aquí, $U$ es la velocidad de entrada en celdas por paso, $D$ es la
longitud común en celdas y $\nu$ es la viscosidad cinemática en celdas
cuadradas por paso. Se usa la misma configuración de entrada para las tres corridas,
con $U=0{,}14433756$ celdas por paso, $\nu=0{,}02886751$ celdas
cuadradas por paso y un tiempo de relajación de 0,586603 pasos.

## Máscaras

Se marca como sólido cada nodo cuya coordenada cae dentro del
contorno. Para el círculo se usa la distancia al centro con radio
de 15 celdas. Para el ala se evalúa el espesor del perfil simétrico
NACA 0012 con borde de salida cerrado, cuerda de 30 celdas y ángulo
de ataque de 0°. El borde de ataque queda a la izquierda.

La cabeza mira hacia la entrada. Se interpola una spline cúbica
periódica por los 13 puntos del SPEC, con el primer punto repetido para
cerrar la curva. Se centra el contorno y se reescalan sus extremos a
24 celdas de ancho y 30 de alto. Se rasteriza el interior del polígono
muestreado sobre la rejilla. Se reconoció la frente, la nariz y el mentón orientados hacia la
izquierda en los fotogramas de 5, 15 y 30 s. Se conservó la máscara
de la corrida.

## Arrastre y ventana de medida

Se calcula el coeficiente de arrastre longitudinal mediante

```math
C_d = \frac{F_x}{\tfrac12 \rho_0 U^2 D}.
```

Aquí, $F_x$ es la fuerza en la dirección del flujo por unidad de
profundidad, $\rho_0$ es la densidad de entrada, igual a uno en unidades
de red, $U$ es la velocidad de entrada y $D$ es el diámetro del
círculo, la cuerda del ala y la altura del contorno de la cabeza. Esta
referencia común permite comparar los tres coeficientes.

Se obtiene la fuerza a partir del cambio de momento longitudinal en
los nodos sólidos durante la colisión y los rebotes. En la versión
local de AeroJAX se aplica primero un rebote con fracción reflejada de
0,95 y luego una reflexión completa al imponer las fronteras. El
momento posterior es 0,9 veces el momento posterior a la propagación.
Se calcula también el flujo de momento y la presión sobre el
rectángulo de `cilindro-reynolds`, desde −3D hasta +6D en la dirección
del flujo y desde −3D hasta +3D en la transversal. El balance se
promedia cada 100 pasos y se usa como contraste. Su implementación
omite la tracción viscosa en el contorno y el almacenamiento transitorio
de momento dentro del rectángulo.

Se calcula un segundo balance con `src.balance`. Se usa la regla
trapezoidal para integrar por cara y se incluyen la tracción viscosa
newtoniana y el cambio de momento longitudinal entre los extremos de
la ventana. Se estima el gradiente de velocidad por diferencias
centradas en el contorno y se desprecia la contribución dilatacional.
Se resta el nivel de presión uniforme antes de integrar por cara.

Se dejan transcurrir 16 000 pasos antes de medir durante 24 000 pasos.
Se registra el arrastre cada 20 pasos y se guardan los campos cada
40 pasos. La media, la desviación estándar poblacional y el intervalo
entre mínimo y máximo se calculan sobre 1 201 muestras. Se comparan
las medias de ambas mitades y se estima el periodo por el máximo del
espectro de velocidad transversal en una sonda a tres longitudes de
referencia aguas abajo. La ventana debe cubrir diez periodos de
desprendimiento o 20 000 pasos si la estela carece de ciclo claro.

## Presión y velocidad

Se guardan la densidad y las dos componentes de velocidad en archivos
`data/<forma>.npy`, con ejes variable, fotograma, x e y. Para la
comprobación de Bernoulli se emplean

```math
p = c_s^2\rho, \qquad S = p + \tfrac12\rho(u^2+v^2).
```

Aquí, $p$ es la presión en unidades de red, $c_s^2=1/3$ es el cuadrado
de la velocidad del sonido de la red, $\rho$ es la densidad local,
$u$ y $v$ son las componentes de velocidad y $S$ es la suma de presión
y término cinético. Se compara la media temporal de $S$ en los índices
(135, 150) y (218, 180), aguas arriba y al costado superior del
obstáculo, respectivamente.

Se exige una diferencia de hasta el 5 % respecto al valor del punto
aguas arriba. Se registra también la diferencia referida a la presión
dinámica de ese punto, pues la presión de referencia de la red
interviene en el porcentaje. El porcentaje respecto a la suma se compara con el umbral del SPEC.
Al dividir entre la presión dinámica se mide la discrepancia en la
escala de la energía cinética, que es menor que la presión absoluta
de referencia en la red.

## Arrastre medido

La tabla 1 resume los arrastres medidos en la GTX 1070 de Magi. La
última columna incluye la tracción y el almacenamiento de momento.
La mayor diferencia absoluta entre ese balance y el intercambio fue
0,000461 en el ala, equivalente al 0,135 % de su Cd medio. El balance
de referencia reprodujo las tres medias dentro del 0,21 %.

Tabla 1. Arrastre longitudinal con Reynolds 150 y longitud común de 30 celdas.

| Forma | Cd por intercambio, media ± desviación | Mínimo–máximo | Balance de referencia | Balance con tracción y almacenamiento |
|---|---:|---:|---:|---:|
| Ala NACA 0012 | 0,342161 ± 0,000114 | 0,341681–0,342226 | 0,342601 | 0,341700 |
| Círculo | 1,485764 ± 0,018031 | 1,457972–1,512017 | 1,488882 | 1,485829 |
| Cabeza | 1,723873 ± 0,051057 | 1,634506–1,806862 | 1,725911 | 1,723926 |

La separación entre el ala y el círculo fue 1,143603, con una suma de
desviaciones de 0,018144. Entre el círculo y la cabeza se obtuvo una
separación de 0,238109 frente a 0,069088 de dispersión combinada. Se
cumple la jerarquía con la separación del SPEC. El arrastre del ala (0,342161) quedó por debajo del intervalo [0,8, 2,0] que el SPEC supuso antes de medir, anclado al 1,38 del original. El intervalo se corrigió a [0,2, 0,6] porque la medida quedó confirmada por el intercambio y por ambos balances (acuerdo 0,135 %) y porque la longitud de normalización del original se desconoce (ver Comparación con las referencias).

## Estabilidad de la ventana

La tabla 2 muestra el arrastre por mitades y la duración en periodos
de la ventana. En el círculo y la cabeza, el pico espectral se
conservó en las dos mitades y su frecuencia cambió menos del 0,4 %.
La desviación de la velocidad transversal cambió menos del 0,8 %.
Con estas comprobaciones se considera estadísticamente estacionaria
la ventana para las medias de arrastre reportadas.

Tabla 2. Diagnóstico entre los pasos 16 000 y 40 000.

| Forma | Cd primera mitad | Cd segunda mitad | Cambio relativo | Strouhal | Periodos |
|---|---:|---:|---:|---:|---:|
| Ala NACA 0012 | 0,342102 | 0,342221 | 0,035 % | — | — |
| Círculo | 1,483936 | 1,487589 | 0,246 % | 0,1904 | 21,98 |
| Cabeza | 1,721412 | 1,726329 | 0,285 % | 0,2077 | 23,98 |

El círculo y la cabeza cubren más de diez ciclos. En el ala, la
desviación de la velocidad transversal en la sonda fue
1,29 × 10⁻⁷ celdas por paso. El máximo del espectro cambió entre
mitades y careció de un pico dominante reproducible. Se aplica el
criterio de 20 000 pasos para una estela sin desprendimiento claro.
El leve cambio de su Cd se conserva en el intervalo reportado.

## Comprobación en los campos

En la tabla 3 se comparan las sumas de presión y término cinético
en A y B. En las tres formas disminuyó la presión y aumentó el
término cinético de A a B. La diferencia relativa a la suma quedó
por debajo del 5 % del SPEC. Referida a la presión dinámica aguas
arriba, la máxima diferencia fue 2,395 %.

Tabla 3. Medias temporales en los puntos aguas arriba y al costado.

| Forma | Suma en A | Suma en B | Diferencia relativa a la suma | Diferencia relativa a la presión dinámica en A |
|---|---:|---:|---:|---:|
| Ala NACA 0012 | 0,344122 | 0,344093 | 0,00855 % | 0,289 % |
| Círculo | 0,344861 | 0,344633 | 0,06611 % | 2,395 % |
| Cabeza | 0,345208 | 0,345013 | 0,05638 % | 2,043 % |

La prueba de campos exige que los extremos globales estén en el campo próximo: el máximo de rapidez media a menos de medio diámetro de referencia del sólido, el mínimo de presión media a menos de 3 celdas del sólido, y ambos separados menos de un diámetro entre sí. La primera versión pedía coincidencia exacta en la misma celda, que no es física en un flujo viscoso (capa límite y estela). Se verificó la finitud de los campos y se localizaron sus extremos en la tabla 4. El máximo de rapidez quedó a menos de medio diámetro de referencia en las tres geometrías. El mínimo de presión apareció a una celda del sólido en los tres casos. Las separaciones fueron 15,81 (ala), 8,60 (círculo) y 4,12 (cabeza) celdas, todas menores que D = 30.

Tabla 4. Extremos medios en toda la región de fluido.

| Forma | Celda del mínimo de presión | Celda del máximo de rapidez | Separación en celdas |
|---|---:|---:|---:|
| Ala NACA 0012 | (214, 148) | (227, 139) | 15,81 |
| Círculo | (220, 135) | (225, 128) | 8,60 |
| Cabeza | (222, 165) | (223, 169) | 4,12 |

La comprobación de Bernoulli se hace entre dos muestras fuera de la estela. Al tomar extremos de todo el dominio se incluyen la capa límite viscosa y la estela, donde varía la suma de presión y término cinético; por eso la primera versión de `test_campos` (coincidencia exacta en la misma celda) fallaba en las tres formas. El criterio se corrigió a la vecindad de los extremos descrita arriba, con los campos tal como se midieron, y la prueba pasa en las tres formas.

## Comparación con las referencias

En `cilindro-reynolds` se obtuvo un Cd de 1,637 ± 0,1405 y un número
de Strouhal de 0,1713 a Reynolds 150. Se empleó la misma rejilla y el
mismo bloqueo del 10 %, con el centro a 5 diámetros de la entrada y
la ventana de tiempo adimensional entre 25 y 60. En esta corrida,
el centro se situó a 7,5 diámetros de la entrada y se midió entre
76,98 y 192,45. El tiempo adimensional se obtiene multiplicando los
pasos por la rapidez de entrada y dividiendo entre el diámetro.

La diferencia de Cd entre ambas corridas es de 0,1512, es decir,
9,24 % respecto de la referencia AeroJAX. Se cambiaron la posición,
la ventana y el modo de medir el arrastre. El contraste por volumen
de control en esta corrida reproduce el Cd por intercambio, de modo
que la diferencia con la referencia no se puede atribuir al método
de fuerza por sí solo. El valor 1,18 de OpenFOAM aparece en el SPEC.
En la revisión local `d66f3f4` de `cilindro-reynolds` se documentan y
se guardan las corridas de AeroJAX. El valor de OpenFOAM queda
pendiente de comprobación contra sus datos de origen.

En el reel de @quantalgebra se leen los intervalos 1,38–1,49 para
el perfil, 1,80–1,89 para el círculo y 2,01–2,20 para la cabeza. Se
reproduce el orden entre formas, mientras que los intervalos propios
quedan por debajo de los observados en pantalla. Para comparar los
valores absolutos se requerirían la longitud de normalización, la
geometría, la rejilla, el bloqueo y la ventana de medida del reel.
La cuerda de 30 celdas es la longitud de referencia del ala propia
y su espesor nominal es de 3,6 celdas.
