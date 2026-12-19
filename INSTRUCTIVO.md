# Instructivo rápido (1 página)

## Antes del torneo
1. Copiá `GestorTorneo.exe` a una carpeta de la PC donde se va a usar (por
   ejemplo `C:\Torneo\`). No hace falta instalar nada más.
2. Abrí la app con doble clic. Si Windows SmartScreen muestra un aviso, elegí
   «Más información → Ejecutar de todas formas» (el ejecutable es de uso interno).
3. Prepará el archivo `.txt` de equipos: nombre del equipo y, debajo, un jugador
   por línea; una línea en blanco entre equipos. Ejemplo:
   ```
   Los Pibes
   Juan Pérez
   Mateo Díaz
   ...

   Las Águilas
   ...
   ```
4. Hacé una copia del JSON del torneo antes de empezar (si ya existe) o creá un
   torneo nuevo y usá **Exportar torneo** para guardar el archivo del
   administrador. La app guarda sola el trabajo en `torneo_trabajo.json`.

## Durante el torneo
1. **Equipos:** importá el `.txt` (revisá el resumen y confirmá) o agregá equipos
   y jugadores a mano. Podés renombrar, agregar o quitar.
2. **Grupos:** pulsá «Configurar grupos y sortear», elegí la cantidad de grupos y
   los equipos por grupo. Se puede volver a sortear mientras no haya partidos
   cargados o mover un equipo a mano.
3. **Partidos:** elegí el grupo, seleccioná el cruce que se jugó y cargá goles,
   goleadores (opcional, con cantidad), arquero de cada equipo y, si empataron,
   quién ganó por penales. Si te equivocaste, seleccioná el partido y usá
   «Editar resultado» o «Borrar resultado».
4. **Estadísticas:** mirá la tabla de posiciones de cada grupo, la tabla de
   goleadores y la de arqueros (se puede ordenar por GEC o por GEC/PJ). Todo se
   recalcula solo.
5. **Llave:**
   - Al terminar los grupos, pulsá «Finalizar fase de grupos».
   - Pulsá «Elegir y ordenar clasificados»: marcá los equipos (la cantidad debe
     ser 4, 8, 16…), usá «Sugerir orden» si querés y ajustá el orden arrastrando
     o con Subir/Bajar.
   - Pulsá «Generar llave». Antes de jugar el primer partido podés usar «Ajustar
     cruces» para cambiar los enfrentamientos de primera ronda.
   - En cada cruce usá «Cargar resultado». El ganador avanza solo a la ronda
     siguiente. Si hay empate, marcá el ganador por penales.
   - Al terminar la final se muestra el **CAMPEÓN** en la parte superior.

## Si algo sale mal
- **Se cerró la app o se cortó la luz:** abril de nuevo. En la pantalla inicial
  vas a ver «Continuar con el torneo recuperado». Pulsá ese botón y seguí donde
  estabas. Si el archivo principal se dañó, la app recupera la copia de respaldo
  (el estado anterior al último cambio).
- **Editaste un resultado viejo de la llave:** si eso cambia quién avanza y hay
  partidos posteriores ya jugados, la app te muestra cuáles se invalidarán y te
  pide confirmación. Si cancelás, no se cambia nada.
- **Querés empezar otro torneo:** primero exportá el actual. «Nuevo torneo» no se
  habilita en la pantalla inicial mientras haya cambios sin exportar.

## Al terminar
- Pulsá **Exportar torneo** y guardá el JSON del administrador (por ejemplo en un
  pendrive o en otra carpeta). La barra superior debe quedar en «Torneo
  exportado (sin cambios pendientes)».
- Exportá seguido durante el torneo: el archivo de trabajo es la recuperación
  ante caídas, pero el JSON exportado es tu copia definitiva.
