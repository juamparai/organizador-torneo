# Requerimientos: app de escritorio para gestionar un torneo

Versión 1.0 · 18 de diciembre de 2026 · Uso interno

## 1. Contexto y objetivo

Organizar a mano un torneo de equipos (grupos, tablas, llave) es lento y propenso a errores. Se necesita una app de escritorio para Windows, distribuida como un único ejecutable, que gestione el torneo completo: carga de equipos, fase de grupos, tablas, llave final, estadísticas y corrección de cualquier dato.

Uso interno, un solo administrador, sin conexión a internet.

## 2. Alcance

**Dentro del alcance**

- Importar equipos y jugadores desde un archivo de texto.
- Armar grupos de tamaño libre y sortearlos.
- Cargar partidos de grupos (resultado, goleadores, arquero, penales si corresponde).
- Tablas de posiciones, de goleadores y de arqueros.
- Cierre de la fase de grupos, elección manual de clasificados y armado de la llave.
- Llave de eliminación directa balanceada, con avance automático de ganadores.
- Guardado automático ante caídas de la app.
- Edición de todos los datos.
- Exportar el torneo completo en un archivo JSON.
- Distribución como un único ejecutable para Windows.

**Fuera del alcance**

- Uso en red o multiusuario, versión web o móvil.
- Inicio de sesión, usuarios y roles.
- Generación automática del fixture de grupos: los partidos los elige el administrador.
- Exportar a PDF, Excel o imagen: la única exportación es el JSON.
- Más de un torneo abierto a la vez.

## 3. Usuario

Un único rol: **administrador**. La app no tiene usuarios ni contraseñas. Al abrirse, permite elegir de qué archivo importar el torneo, o crear uno nuevo.

## 4. Glosario

| Término | Significado |
| --- | --- |
| Fase de grupos | Etapa inicial: los equipos se enfrentan dentro de su grupo, todos contra todos, solo ida. |
| Llave | Cuadro de eliminación directa (4, 8, 16... equipos). |
| Seed | Posición en el orden de los clasificados; decide los cruces de primera ronda. |
| PJ | Partidos jugados. |
| GF / GC / DG | Goles a favor / en contra / diferencia de gol. |
| GEC | Goles en contra recibidos por un arquero. |
| Archivo del administrador | JSON que el administrador abre y exporta. |
| Archivo de trabajo | JSON interno que la app guarda automáticamente en cada cambio. |

## 5. Reglas de negocio

| ID | Regla |
| --- | --- |
| RN-01 | Cada grupo se juega todos contra todos, solo ida: un cruce entre dos equipos se juega una sola vez. |
| RN-02 | Los grupos pueden tener tamaños distintos; la app no exige que sean parejos. |
| RN-03 | Un partido ganado en juego da 3 puntos al ganador y 0 al perdedor. Si el resultado es parejo, se define por penales: el ganador suma 2 puntos y el perdedor 1. Solo se registra quién ganó los penales, no el resultado de la tanda. En la tabla no hay empates. |
| RN-04 | Los penales no modifican GF, GC ni DG. |
| RN-05 | Orden de la tabla: puntos, diferencia de gol, goles a favor, enfrentamiento directo. Es solo para mostrar: no decide quién clasifica. Si el empate persiste, los equipos aparecen igualados en orden alfabético. |
| RN-06 | Los clasificados a la llave se eligen a mano. Su cantidad debe ser potencia de 2 (4, 8, 16...). |
| RN-07 | En la llave no hay empates: si el resultado es parejo se marca el ganador por penales (sin resultado de la tanda). |
| RN-08 | Los goleadores registrados de un equipo suman menos o igual que los goles de ese equipo. La diferencia son goles en contra del rival, que no se asignan a nadie: queda el resultado, por ejemplo 3-1 con tres goles anotados y el gol en contra sin autor. |
| RN-09 | Un arquero por equipo y por partido, que debe ser jugador de ese equipo. |
| RN-10 | Los PJ de cada jugador son los PJ de su equipo. |
| RN-11 | Los PJ de un arquero son los partidos en que fue el arquero registrado de su equipo; sus GEC son los goles que recibió su equipo en esos partidos (incluidos los goles en contra sin autor). |
| RN-12 | Un equipo existe una sola vez por torneo; un partido pertenece a una sola fase. |
| RN-13 | Un torneo por archivo. |

## 6. Requerimientos funcionales

### 6.1 Inicio y archivos

- **RF-01** Al abrir la app se muestra una pantalla inicial: importar un torneo desde un archivo JSON o crear uno nuevo.
- **RF-02** Si existe un archivo de trabajo con cambios sin exportar (por ejemplo, tras una caída), la app ofrece continuar con él.
- **RF-03** Exportar: guardar el torneo completo en el archivo JSON del administrador.
- **RF-04** Nuevo torneo: queda bloqueado hasta que el torneo actual esté exportado; si tiene cambios sin exportar, se obliga a exportar primero.

### 6.2 Equipos y jugadores

- **RF-05** Importar equipos desde un `.txt`: nombre del equipo, luego un jugador por línea; los equipos se separan con una línea en blanco.
- **RF-06** Mostrar un resumen antes de confirmar, con errores claros (equipo sin jugadores, nombres duplicados, líneas inválidas).
- **RF-07** Agregar equipos y jugadores a mano.

### 6.3 Grupos

- **RF-08** Definir la cantidad de grupos y de equipos por grupo, libremente.
- **RF-09** Sortear los equipos entre los grupos; volver a sortear mientras no haya partidos cargados.
- **RF-10** Mover un equipo de grupo a mano.

### 6.4 Partidos de grupos

- **RF-11** El administrador elige qué cruce se jugó entre los pendientes del grupo.
- **RF-12** Se cargan los goles de cada equipo, los goleadores (con cantidad de goles) y el arquero de cada equipo.
- **RF-13** Si el resultado es parejo, se exige marcar el ganador por penales.
- **RF-14** Validaciones: RN-08 y RN-09; no se puede repetir un cruce.

### 6.5 Tablas y estadísticas

- **RF-15** Tabla por grupo: PJ, G, GP (ganó por penales), PP (perdió por penales), P, GF, GC, DG, Pts. Siempre calculada desde los partidos.
- **RF-16** Tabla de goleadores: jugador, equipo, goles, PJ.
- **RF-17** Tabla de arqueros: jugador, equipo, GEC, PJ, GEC/PJ; ordenable por GEC y por GEC/PJ.

### 6.6 Cierre de grupos

- **RF-18** Botón «Finalizar fase de grupos».
- **RF-19** Elegir a mano los clasificados; validar que su cantidad sea potencia de 2.
- **RF-20** Ordenar los clasificados (seed): la app sugiere un orden (posición en el grupo, luego Pts, DG, GF) y el administrador lo ajusta arrastrando.

### 6.7 Llave

- **RF-21** Generar la llave balanceada: cada uno de los n/2 mejores clasificados se enfrenta a uno de los n/2 restantes en primera ronda, de modo que los mejores no se cruzan entre sí. Cuando sea posible, se evita que se enfrenten equipos del mismo grupo (esfuerzo razonable, no regla dura).
- **RF-22** Mostrar la llave completa y permitir ajustar cruces antes de jugar el primer partido.
- **RF-23** Elegir qué partido se jugó y cargar resultado, goleadores y arqueros (y ganador por penales si hay empate).
- **RF-24** El ganador avanza automáticamente a la ronda siguiente.
- **RF-25** Al jugarse la final, mostrar el campeón.

### 6.8 Edición total

- **RF-26** Editar nombres de equipos y jugadores; agregar y quitar jugadores y equipos.
- **RF-27** Editar o borrar cualquier resultado, goleador, arquero o ganador por penales.
- **RF-28** Si una edición afecta resultados posteriores (por ejemplo, cambia el ganador de una ronda ya seguida por otra), la app avisa el impacto y pide confirmación; los resultados dependientes se invalidan.
- **RF-29** Todo dato derivado (tablas, estadísticas, llave) se recalcula solo.

### 6.9 Persistencia

- **RF-30** El archivo de trabajo se guarda automáticamente después de cada cambio, con escritura atómica (se escribe a un temporal y luego se reemplaza).
- **RF-31** Se conserva una copia de respaldo del estado anterior del archivo de trabajo.
- **RF-32** Tras una caída, la app recupera el torneo tal como quedó en el último cambio guardado.

## 7. Archivos y persistencia

Hay dos archivos con roles distintos:

| Archivo | Quién lo maneja | Cuándo se escribe |
| --- | --- | --- |
| Archivo del administrador (JSON) | El administrador: lo elige al importar y al exportar | Solo cuando el administrador exporta |
| Archivo de trabajo (JSON) | La app | Automáticamente, después de cada cambio |

Flujo: al importar un torneo, la app crea el archivo de trabajo a partir de él; todos los cambios se guardan en el de trabajo; al exportar, se escribe el archivo del administrador. «Nuevo torneo» exige que lo exportado esté al día con el de trabajo.

Ubicación propuesta del archivo de trabajo: junto al ejecutable, o en `%APPDATA%` si esa carpeta no permite escribir.

## 8. Requerimientos no funcionales

- **Portabilidad:** un único `.exe` para Windows 10/11, sin instalar Python.
- **Simplicidad:** arquitectura mínima; el código cabe en pocos archivos, con la lógica separada de la interfaz.
- **Confiabilidad:** un corte de energía o un cierre brusco no corrompen los datos.
- **Rendimiento:** respuesta inmediata (el volumen de datos es chico).
- **Usabilidad:** mensajes claros en español, pensada para quien no es técnico.
- **Mantenibilidad:** lógica probada con pruebas automáticas, sin necesidad de abrir ventanas.
- **Seguridad:** sin requisitos especiales (uso interno, datos no sensibles).

## 9. Restricciones técnicas

- Python con interfaz de escritorio (propuesta: Tkinter) empaquetado con PyInstaller (`--onefile --windowed`).
- Sin servidor ni base de datos externa: solo archivos JSON.
- El `.exe` se compila en una máquina Windows.

## 10. Modelo de datos (alto nivel)

Todo el torneo es un único objeto serializable a JSON:

- **equipos:** id, nombre, jugadores (id, nombre).
- **grupos:** nombre y lista de equipos.
- **partidos:** id, fase (grupos o llave), ronda, local, visitante, jugado, goles de cada equipo, goleadores (jugador y cantidad), arquero de cada equipo, ganador por penales (si hubo empate).
- **clasificados:** equipos en orden de seed.
- **llave:** rondas y cruces.
- **estado:** fase actual del torneo.

Las tablas, los goleadores y los arqueros **no se guardan**: se calculan siempre desde los partidos. Los jugadores y equipos se referencian por id, para poder renombrarlos sin romper los partidos cargados.

## 11. Flujo principal

1. Abrir la app: importar un torneo o crear uno nuevo.
2. Importar el `.txt` de equipos, revisar y confirmar.
3. Definir grupos y sortear.
4. Cargar los partidos de grupos (repetir); consultar tablas y estadísticas.
5. Finalizar la fase de grupos, elegir y ordenar los clasificados.
6. Generar la llave, cargar los partidos; los ganadores avanzan solos.
7. Se juega la final y se muestra el campeón.
8. Exportar el torneo. En cualquier momento se puede editar cualquier dato.

## 12. Criterios de aceptación (ejemplos)

- Importar un `.txt` de 8 equipos con 5 jugadores cada uno muestra 8 equipos y 40 jugadores.
- Con 10 equipos y grupos de 4, 3 y 3, el sorteo respeta esos tamaños.
- Cargar un 3-1 suma 3 puntos al ganador, 0 al perdedor, y actualiza GF, GC y DG de ambos al instante.
- Cargar un 2-2 obliga a marcar el ganador por penales; este suma 2 puntos y el otro equipo 1.
- Un 3-1 con tres goleadores del ganador y ninguno del perdedor se acepta; cargar cuatro goleadores para tres goles se rechaza.
- Cerrar la app a la fuerza y reabrirla ofrece recuperar el torneo con todos los cambios guardados.
- Con 8 clasificados, ninguno de los 4 mejores se enfrenta a otro de los 4 mejores en primera ronda.
- Cambiar el resultado de un partido ya jugado recalcula las tablas; si afecta a la llave ya cargada, avisa antes de aplicar.
- «Nuevo torneo» no se habilita mientras haya cambios sin exportar.
- La tabla de arqueros se reordena por GEC y por GEC/PJ.

## 13. Supuestos a revisar

- Las estadísticas de goleadores y arqueros suman partidos de grupos y de llave.
- Los cruces generados para la llave se pueden ajustar a mano antes del primer partido.
- Si tras el desempate de la tabla dos equipos siguen igualados, se muestran igualados en orden alfabético.
- El torneo no tiene un máximo fijo de equipos; el rendimiento no es un problema con el volumen esperado.

## 14. Plan de 0 a producción

| Fase | Contenido | Entregable |
| --- | --- | --- |
| 0. Definición | Aprobar este documento | Requerimientos cerrados |
| 1. Modelo y lógica | Datos, importación, grupos, tablas, estadísticas, llave y validaciones, con pruebas automáticas | Núcleo sin interfaz |
| 2. Persistencia | Archivo de trabajo, guardado atómico, respaldo, importar y exportar | Estado recuperable |
| 3. Interfaz | Pantalla inicial y pestañas: equipos, grupos, partidos, estadísticas, llave | App usable |
| 4. Edición total | Editor con recálculo y avisos de impacto | Requisito de editar todo |
| 5. Empaquetado | `.exe` con PyInstaller, ícono y versión | Ejecutable único |
| 6. Prueba piloto | Torneo ficticio completo, con errores y cierres forzados a propósito | Fallas corregidas |
| 7. Producción | Entrega del `.exe`, instructivo de una página y copia del JSON antes del torneo real | Torneo real |
| 8. Soporte | Disponibilidad durante el torneo | Cierre y aprendizajes |

## 15. Riesgos

| Riesgo | Mitigación |
| --- | --- |
| Corrupción del archivo | Escritura atómica y respaldo del archivo de trabajo |
| Edición que rompe resultados posteriores de la llave | Avisar el impacto, pedir confirmación e invalidar solo lo dependiente |
| El antivirus bloquea el `.exe` | Probarlo en la PC destino antes del torneo; alternativa `--onedir` |
| Error de carga por apuro durante el torneo | Validaciones claras y edición total siempre disponible |
| Pérdida del archivo del administrador | Exportar con frecuencia; la app avisa si hay cambios sin exportar |
