# Gestor de Torneo

Aplicación de escritorio para Windows (Tkinter + Python) que gestiona un torneo
completo: equipos y jugadores, fase de grupos, tablas y estadísticas, cierre de
grupos, llave de eliminación directa, edición total y persistencia automática.

- Uso interno, un solo administrador, sin conexión a internet.
- Un único archivo `.exe`, sin instalar Python (ver [Compilación](#compilación-en-windows)).
- Todos los mensajes de la interfaz están en español.

## Cómo ejecutar en desarrollo

Requiere Python 3.10 o superior con Tkinter (en Windows viene incluido).

```bash
python main.py
# o bien
python -m torneo
```

## Pruebas automáticas

La lógica y la persistencia se prueban sin abrir ventanas:

```bash
python -m unittest discover -s tests -v
```

## Compilación en Windows

El `.exe` debe compilarse en una máquina Windows. En PowerShell o CMD, desde la
carpeta del proyecto:

```bat
py -m pip install --upgrade pip
py -m pip install -r requirements-build.txt
py -m PyInstaller --noconfirm --clean torneo.spec
```

El ejecutable queda en `dist\GestorTorneo.exe` (un solo archivo, sin consola).
También se puede usar `build_windows.bat`, que hace lo mismo.

Si el antivirus bloquea el `.exe`, probar primero en la PC destino o compilar en
modo carpeta (`pyinstaller --onedir --windowed --name GestorTorneo main.py`).

## Archivos y recuperación

| Archivo | Quién lo maneja | Cuándo se escribe |
| --- | --- | --- |
| Archivo del administrador (JSON) | El administrador lo elige al importar y al exportar | Solo al exportar |
| Archivo de trabajo (JSON) | La app | Automáticamente después de cada cambio |

- El archivo de trabajo se guarda junto al ejecutable; si esa carpeta no permite
  escritura, se usa `%APPDATA%\TorneoCategorias`.
- Cada guardado escribe primero en un temporal y luego lo renombra (escritura
  atómica).
- Antes de reemplazar el archivo de trabajo se conserva el estado anterior en
  `torneo_trabajo.bak.json`.
- Si la app se cierra a la fuerza o hay un corte, al abrirla aparece la opción
  **Continuar con el torneo recuperado**. Si el archivo principal quedó dañado,
  se recupera automáticamente la copia de respaldo.
- **Nuevo torneo** exige que el torneo actual esté exportado; si hay cambios sin
  exportar, la app obliga a exportar primero.
- La barra superior indica siempre si hay **cambios sin exportar**.

## Formato del archivo `.txt` de equipos

- Primera línea de cada bloque: nombre del equipo.
- Líneas siguientes: un jugador por línea.
- Los equipos se separan con una línea en blanco.
- Antes de confirmar se muestra un resumen; si hay errores (equipo sin
  jugadores, nombres duplicados, líneas inválidas) se listan con su número de
  línea y no se importa nada.

Ejemplo en `recursos/ejemplo_equipos.txt` (8 equipos, 5 jugadores cada uno).

## Reglas implementadas

- Grupos de tamaño libre, sorteo aleatorio y movimiento manual de equipos.
- Todos contra todos, solo ida; no se puede repetir un cruce.
- Puntos: victoria en juego 3-0; empate definido por penales 2-1. Los penales no
  modifican GF, GC ni DG. Solo se registra quién ganó la tanda.
- Tabla: PJ, G, GP, PP, P, GF, GC, DG, Pts. Orden: Pts, DG, GF y enfrentamiento
  directo; si persiste el empate, orden alfabético. Siempre calculada desde los
  partidos.
- Goleadores: los goles registrados de un equipo no pueden superar sus goles.
- Un arquero por equipo y partido, obligatoriamente jugador de ese equipo.
- Goleadores y arqueros suman fase de grupos y llave. Los PJ de jugadores son los
  PJ de su equipo; los de un arquero son los partidos en que fue arquero, y sus
  GEC son los goles que recibió su equipo en esos partidos.
- Cierre de grupos con confirmación si quedan cruces pendientes. Clasificados
  elegidos a mano, cantidad potencia de 2 (4, 8, 16…), con orden de seed sugerido
  y ajustable arrastrando o con Subir/Bajar.
- Llave balanceada: cada mejor clasificado se enfrenta a uno de la mitad inferior
  y se evita, como esfuerzo razonable, cruzar equipos del mismo grupo. Los
  cruces de primera ronda se pueden ajustar antes de jugar el primer partido.
- Avance automático de ganadores. Si una edición cambia el ganador de un partido
  ya seguido por otro partido jugado, la app avisa qué partidos se invalidarán y
  pide confirmación antes de aplicar el cambio.
- Edición total de nombres, altas/bajas de jugadores y equipos sin partidos
  cargados, y edición/borrado de resultados, goleadores, arqueros y penales.
- El campeón se muestra al jugarse la final.

## Estructura del código

| Archivo | Contenido |
| --- | --- |
| `torneo/modelo.py` | Estructura del torneo, validación y consultas básicas |
| `torneo/logica.py` | Reglas de negocio puras (sin Tkinter): importación, grupos, tablas, llave, edición e impacto |
| `torneo/persistencia.py` | Archivo de trabajo atómico, respaldo, importar/exportar, estado de recuperación |
| `torneo/interfaz.py` | Aplicación Tkinter, pantalla inicial y ventana principal |
| `torneo/ui_pestanas_basicas.py` | Pestañas Equipos, Grupos y Partidos |
| `torneo/ui_pestanas_analisis.py` | Pestañas Estadísticas y Llave |
| `torneo/ui_dialogos.py` | Diálogos de importación, sorteo, equipos y carga de resultados |
| `torneo/ui_llave_dialogos.py` | Diálogos de clasificados y ajuste de cruces |
| `torneo/ui_comun.py` | Estilos y utilidades de widgets |
| `tests/test_logica.py` | Pruebas de reglas de negocio y criterios de aceptación |
| `tests/test_persistencia.py` | Pruebas de guardado, respaldo, recuperación y exportación |
| `torneo.spec`, `recursos/` | Empaquetado PyInstaller, ícono y versión para Windows |

## Criterios de aceptación cubiertos por las pruebas

- Importar un `.txt` de 8 equipos con 5 jugadores muestra 8 equipos y 40 jugadores.
- Con 10 equipos y grupos de 4, 3 y 3 el sorteo respeta esos tamaños.
- Un 3-1 suma 3 y 0 puntos y actualiza GF, GC y DG; un 2-2 obliga a marcar
  ganador por penales (2 y 1 puntos).
- Un equipo con 3 goles admite 3 goleadores y rechaza 4; los goles sin autor
  quedan como goles en contra del rival.
- Cerrar la app a la fuerza y reabrirla ofrece recuperar el torneo con todos los
  cambios guardados; si el archivo principal se corrompe, se usa el respaldo.
- Con 8 clasificados, ninguno de los 4 mejores se enfrenta a otro de los 4 mejores
  en primera ronda; se evitan cruces del mismo grupo cuando es posible.
- Cambiar el resultado de un partido recalcula las tablas; si afecta la llave ya
  jugada, avisa antes de aplicar e invalida solo lo dependiente.
- La tabla de arqueros se reordena por GEC y por GEC/PJ.
- «Nuevo torneo» no se habilita mientras haya cambios sin exportar.
