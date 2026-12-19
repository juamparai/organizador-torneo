"""Lógica de negocio del torneo, independiente de la interfaz.

Todas las funciones que modifican el torneo trabajan sobre una copia y solo
reemplazan el contenido original si la operación es válida. Así una edición
rechazada (o pendiente de confirmación por impacto) nunca deja datos a medias.
"""

from __future__ import annotations

import copy
import random
import unicodedata

from .modelo import (
    ErrorTorneo,
    ImpactoPendiente,
    clave_nombre,
    copia_torneo,
    equipo_por_id,
    es_potencia_de_dos,
    grupo_de_equipo,
    limpiar_nombre,
    nombre_equipo,
    nombre_jugador,
    nombre_valido,
    nuevo_id_equipo,
    nuevo_id_jugador,
    nuevo_id_partido,
    partido_por_id,
    reemplazar_torneo,
)


# ---------------------------------------------------------------------------
# Equipos y jugadores
# ---------------------------------------------------------------------------

def _texto_legible(contenido: bytes) -> str:
    for codificacion in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return contenido.decode(codificacion)
        except UnicodeDecodeError:
            continue
    return contenido.decode("utf-8", errors="replace")


def leer_archivo_equipos(ruta) -> str:
    with open(ruta, "rb") as archivo:
        return _texto_legible(archivo.read())


def parsear_archivo_equipos(texto: str) -> dict:
    """Interpreta el .txt de equipos.

    Formato: nombre del equipo y luego un jugador por línea; los equipos se
    separan con una línea en blanco. Devuelve equipos válidos, totales y una
    lista de errores claros con número de línea.
    """
    if texto.startswith("\ufeff"):
        texto = texto[1:]
    lineas = texto.splitlines()
    bloques: list[list[tuple[int, str]]] = []
    actual: list[tuple[int, str]] = []
    for numero, linea in enumerate(lineas, start=1):
        limpia = linea.strip()
        if not limpia:
            if actual:
                bloques.append(actual)
                actual = []
        else:
            actual.append((numero, linea))
    if actual:
        bloques.append(actual)

    errores: list[str] = []
    equipos: list[dict] = []
    vistos_equipos: dict[str, int] = {}

    if not bloques:
        return {
            "equipos": [],
            "errores": ["El archivo está vacío o no contiene ningún equipo."],
            "total_equipos": 0,
            "total_jugadores": 0,
        }

    for bloque in bloques:
        num_equipo, linea_equipo = bloque[0]
        nombre_eq = limpiar_nombre(linea_equipo)
        errores_bloque: list[str] = []

        if not nombre_valido(nombre_eq):
            errores_bloque.append(
                f"Línea {num_equipo}: nombre de equipo inválido ({linea_equipo.strip()!r})."
            )
        clave_eq = clave_nombre(nombre_eq)
        if clave_eq in vistos_equipos:
            errores_bloque.append(
                f"Línea {num_equipo}: equipo duplicado '{nombre_eq}' "
                f"(ya aparece en la línea {vistos_equipos[clave_eq]})."
            )
        else:
            vistos_equipos[clave_eq] = num_equipo

        if len(bloque) == 1:
            errores_bloque.append(
                f"Línea {num_equipo}: el equipo '{nombre_eq or '(sin nombre)'}' no tiene jugadores."
            )

        jugadores: list[str] = []
        vistos_jugadores: dict[str, int] = {}
        for numero, linea in bloque[1:]:
            nombre_j = limpiar_nombre(linea)
            if not nombre_valido(nombre_j):
                errores_bloque.append(
                    f"Línea {numero}: nombre de jugador inválido ({linea.strip()!r}) "
                    f"en el equipo '{nombre_eq}'."
                )
                continue
            clave_j = clave_nombre(nombre_j)
            if clave_j in vistos_jugadores:
                errores_bloque.append(
                    f"Línea {numero}: jugador duplicado '{nombre_j}' en el equipo "
                    f"'{nombre_eq}' (ya aparece en la línea {vistos_jugadores[clave_j]})."
                )
                continue
            vistos_jugadores[clave_j] = numero
            jugadores.append(nombre_j)

        if errores_bloque:
            errores.extend(errores_bloque)
        else:
            equipos.append({"nombre": nombre_eq, "jugadores": jugadores, "linea": num_equipo})

    total_jugadores = sum(len(e["jugadores"]) for e in equipos)
    return {
        "equipos": equipos,
        "errores": errores,
        "total_equipos": len(equipos),
        "total_jugadores": total_jugadores,
    }


def _validar_nuevo_equipo(nombres_equipos: set[str], nombre: str, jugadores: list[str]) -> tuple[str, list[str]]:
    nombre_limpio = limpiar_nombre(nombre) if isinstance(nombre, str) else ""
    if not nombre_valido(nombre_limpio):
        raise ErrorTorneo("El nombre del equipo no es válido.")
    if clave_nombre(nombre_limpio) in nombres_equipos:
        raise ErrorTorneo(f"Ya existe un equipo llamado '{nombre_limpio}'.")
    if not isinstance(jugadores, list) or not jugadores:
        raise ErrorTorneo(f"El equipo '{nombre_limpio}' debe tener al menos un jugador.")
    limpios: list[str] = []
    vistos: set[str] = set()
    for jug in jugadores:
        nombre_j = limpiar_nombre(jug) if isinstance(jug, str) else ""
        if not nombre_valido(nombre_j):
            raise ErrorTorneo(f"Nombre de jugador inválido en el equipo '{nombre_limpio}': {jug!r}.")
        clave = clave_nombre(nombre_j)
        if clave in vistos:
            raise ErrorTorneo(f"El jugador '{nombre_j}' está repetido en el equipo '{nombre_limpio}'.")
        vistos.add(clave)
        limpios.append(nombre_j)
    return nombre_limpio, limpios


def _agregar_equipo_a(torneo: dict, nombre: str, jugadores: list[str]) -> dict:
    existentes = {clave_nombre(e["nombre"]) for e in torneo["equipos"]}
    nombre_limpio, jugadores_limpios = _validar_nuevo_equipo(existentes, nombre, jugadores)
    equipo = {"id": nuevo_id_equipo(torneo), "nombre": nombre_limpio, "jugadores": []}
    torneo["equipos"].append(equipo)
    for nombre_j in jugadores_limpios:
        equipo["jugadores"].append({"id": nuevo_id_jugador(torneo), "nombre": nombre_j})
    return equipo


def importar_equipos_parseados(torneo: dict, equipos: list[dict]) -> list[dict]:
    """Agrega de forma atómica los equipos ya parseados y validados."""
    if not equipos:
        raise ErrorTorneo("No hay equipos para importar.")
    nuevo = copia_torneo(torneo)
    agregados: list[dict] = []
    for item in equipos:
        nombre = item.get("nombre") if isinstance(item, dict) else None
        jugadores = item.get("jugadores") if isinstance(item, dict) else None
        agregados.append(_agregar_equipo_a(nuevo, nombre, jugadores))
    reemplazar_torneo(torneo, nuevo)
    return agregados


def agregar_equipo(torneo: dict, nombre: str, jugadores: list[str]) -> dict:
    nuevo = copia_torneo(torneo)
    equipo = _agregar_equipo_a(nuevo, nombre, jugadores)
    reemplazar_torneo(torneo, nuevo)
    return copy.deepcopy(equipo)


def renombrar_equipo(torneo: dict, eid: str, nuevo_nombre: str) -> None:
    nuevo = copia_torneo(torneo)
    equipo = equipo_por_id(nuevo, eid)
    if equipo is None:
        raise ErrorTorneo("El equipo no existe.")
    nombre_limpio = limpiar_nombre(nuevo_nombre) if isinstance(nuevo_nombre, str) else ""
    if not nombre_valido(nombre_limpio):
        raise ErrorTorneo("El nombre del equipo no es válido.")
    for otro in nuevo["equipos"]:
        if otro["id"] != eid and clave_nombre(otro["nombre"]) == clave_nombre(nombre_limpio):
            raise ErrorTorneo(f"Ya existe un equipo llamado '{otro['nombre']}'.")
    equipo["nombre"] = nombre_limpio
    reemplazar_torneo(torneo, nuevo)


def eliminar_equipo(torneo: dict, eid: str) -> None:
    equipo = equipo_por_id(torneo, eid)
    if equipo is None:
        raise ErrorTorneo("El equipo no existe.")
    if any(p.get("fase") == "grupos" and eid in (p.get("local"), p.get("visitante")) for p in torneo["partidos"]):
        raise ErrorTorneo(
            "El equipo tiene partidos de grupos cargados. Borra o edita primero esos resultados."
        )
    if eid in torneo.get("clasificados", []):
        raise ErrorTorneo(
            "El equipo está entre los clasificados. Cambia los clasificados antes de eliminarlo."
        )
    if any(p.get("fase") == "llave" and eid in (p.get("local"), p.get("visitante")) for p in torneo["partidos"]):
        raise ErrorTorneo(
            "El equipo está en la llave. Genera de nuevo la llave o elimina sus cruces antes de eliminarlo."
        )
    nuevo = copia_torneo(torneo)
    nuevo["equipos"] = [e for e in nuevo["equipos"] if e["id"] != eid]
    for grupo in nuevo["grupos"]:
        grupo["equipos"] = [x for x in grupo["equipos"] if x != eid]
    reemplazar_torneo(torneo, nuevo)


def agregar_jugador(torneo: dict, eid: str, nombre: str) -> dict:
    nuevo = copia_torneo(torneo)
    equipo = equipo_por_id(nuevo, eid)
    if equipo is None:
        raise ErrorTorneo("El equipo no existe.")
    nombre_limpio = limpiar_nombre(nombre) if isinstance(nombre, str) else ""
    if not nombre_valido(nombre_limpio):
        raise ErrorTorneo("El nombre del jugador no es válido.")
    for jug in equipo["jugadores"]:
        if clave_nombre(jug["nombre"]) == clave_nombre(nombre_limpio):
            raise ErrorTorneo(f"El jugador '{jug['nombre']}' ya existe en el equipo '{equipo['nombre']}'.")
    jugador = {"id": nuevo_id_jugador(nuevo), "nombre": nombre_limpio}
    equipo["jugadores"].append(jugador)
    reemplazar_torneo(torneo, nuevo)
    return copy.deepcopy(jugador)


def renombrar_jugador(torneo: dict, jid: str, nuevo_nombre: str) -> None:
    nuevo = copia_torneo(torneo)
    equipo = jugador = None
    for eq in nuevo["equipos"]:
        for jug in eq["jugadores"]:
            if jug["id"] == jid:
                equipo, jugador = eq, jug
                break
        if jugador:
            break
    if jugador is None:
        raise ErrorTorneo("El jugador no existe.")
    nombre_limpio = limpiar_nombre(nuevo_nombre) if isinstance(nuevo_nombre, str) else ""
    if not nombre_valido(nombre_limpio):
        raise ErrorTorneo("El nombre del jugador no es válido.")
    for otro in equipo["jugadores"]:
        if otro["id"] != jid and clave_nombre(otro["nombre"]) == clave_nombre(nombre_limpio):
            raise ErrorTorneo(f"El jugador '{otro['nombre']}' ya existe en el equipo '{equipo['nombre']}'.")
    jugador["nombre"] = nombre_limpio
    reemplazar_torneo(torneo, nuevo)


def quitar_jugador(torneo: dict, jid: str) -> None:
    nuevo = copia_torneo(torneo)
    equipo = jugador = None
    for eq in nuevo["equipos"]:
        for jug in list(eq["jugadores"]):
            if jug["id"] == jid:
                equipo, jugador = eq, jug
                break
        if jugador:
            break
    if jugador is None:
        raise ErrorTorneo("El jugador no existe.")
    for p in nuevo["partidos"]:
        if p.get("arquero_local") == jid or p.get("arquero_visitante") == jid:
            raise ErrorTorneo(
                f"El jugador '{jugador['nombre']}' figura como arquero en un partido cargado. "
                "Edita ese partido antes de quitarlo."
            )
        for lista in (p.get("goleadores_local", []), p.get("goleadores_visitante", [])):
            if any(g.get("jugador") == jid for g in lista):
                raise ErrorTorneo(
                    f"El jugador '{jugador['nombre']}' tiene goles registrados en un partido cargado. "
                    "Edita ese partido antes de quitarlo."
                )
    equipo["jugadores"] = [j for j in equipo["jugadores"] if j["id"] != jid]
    reemplazar_torneo(torneo, nuevo)


# ---------------------------------------------------------------------------
# Grupos
# ---------------------------------------------------------------------------

def letra_grupo(indice: int) -> str:
    letras = ""
    n = indice + 1
    while n > 0:
        n, resto = divmod(n - 1, 26)
        letras = chr(ord("A") + resto) + letras
    return f"Grupo {letras}"


def _grupo_por_nombre(torneo: dict, nombre: str) -> dict | None:
    for grupo in torneo.get("grupos", []):
        if grupo.get("nombre") == nombre:
            return grupo
    return None


def _hay_partidos_jugados(torneo: dict) -> bool:
    return any(p.get("jugado") for p in torneo.get("partidos", []))


def sortear_grupos(torneo: dict, tamanos: list[int], rng: random.Random | None = None) -> list[dict]:
    """Crea/rehace los grupos con los tamaños indicados y sortea los equipos."""
    if not torneo.get("equipos"):
        raise ErrorTorneo("Primero debes cargar los equipos.")
    if _hay_partidos_jugados(torneo):
        raise ErrorTorneo("No se puede volver a sortear mientras haya partidos cargados.")
    if not isinstance(tamanos, list) or not tamanos:
        raise ErrorTorneo("Debes indicar la cantidad de grupos y sus tamaños.")
    total_equipos = len(torneo["equipos"])
    for tam in tamanos:
        if not isinstance(tam, int) or isinstance(tam, bool) or tam < 2:
            raise ErrorTorneo("Cada grupo debe tener al menos 2 equipos.")
    if sum(tamanos) != total_equipos:
        raise ErrorTorneo(
            f"La suma de los equipos por grupo ({sum(tamanos)}) debe ser igual a la cantidad "
            f"de equipos cargados ({total_equipos})."
        )
    if rng is None:
        rng = random.Random()
    ids = [e["id"] for e in torneo["equipos"]]
    rng.shuffle(ids)
    nuevo = copia_torneo(torneo)
    grupos: list[dict] = []
    pos = 0
    for indice, tam in enumerate(tamanos):
        grupos.append({"nombre": letra_grupo(indice), "equipos": ids[pos:pos + tam]})
        pos += tam
    nuevo["grupos"] = grupos
    nuevo["partidos"] = []
    nuevo["clasificados"] = []
    nuevo["llave"] = {"rondas": []}
    nuevo["estado"] = {"fase": "grupos", "grupos_finalizados": False}
    reemplazar_torneo(torneo, nuevo)
    return copy.deepcopy(grupos)


def mover_equipo_grupo(torneo: dict, eid: str, grupo_destino: str) -> None:
    if equipo_por_id(torneo, eid) is None:
        raise ErrorTorneo("El equipo no existe.")
    destino = _grupo_por_nombre(torneo, grupo_destino)
    if destino is None:
        raise ErrorTorneo("El grupo de destino no existe.")
    origen = _grupo_por_nombre(torneo, grupo_de_equipo(torneo, eid) or "")
    if origen is None:
        raise ErrorTorneo("El equipo no pertenece a ningún grupo.")
    if origen["nombre"] == grupo_destino:
        raise ErrorTorneo("El equipo ya está en ese grupo.")
    if any(
        p.get("fase") == "grupos" and p.get("jugado") and eid in (p.get("local"), p.get("visitante"))
        for p in torneo.get("partidos", [])
    ):
        raise ErrorTorneo(
            "El equipo ya tiene partidos de grupos cargados. Borra o edita esos resultados antes de moverlo."
        )
    if eid in torneo.get("clasificados", []) or any(
        p.get("fase") == "llave" and eid in (p.get("local"), p.get("visitante"))
        for p in torneo.get("partidos", [])
    ):
        raise ErrorTorneo("El equipo está en la llave. No se puede mover de grupo en esta etapa.")
    nuevo = copia_torneo(torneo)
    for grupo in nuevo["grupos"]:
        grupo["equipos"] = [x for x in grupo["equipos"] if x != eid]
    _grupo_por_nombre(nuevo, grupo_destino)["equipos"].append(eid)
    reemplazar_torneo(torneo, nuevo)


def cruces_pendientes_grupo(torneo: dict, grupo_nombre: str) -> list[tuple[str, str]]:
    grupo = _grupo_por_nombre(torneo, grupo_nombre)
    if grupo is None:
        return []
    existentes = set()
    for p in torneo.get("partidos", []):
        if p.get("fase") == "grupos" and p.get("grupo") == grupo_nombre:
            existentes.add(frozenset((p.get("local"), p.get("visitante"))))
    pendientes: list[tuple[str, str]] = []
    equipos = grupo["equipos"]
    for i in range(len(equipos)):
        for j in range(i + 1, len(equipos)):
            a, b = equipos[i], equipos[j]
            if frozenset((a, b)) not in existentes:
                pendientes.append((a, b))
    return pendientes


# ---------------------------------------------------------------------------
# Validación de resultados y partidos
# ---------------------------------------------------------------------------

def _es_entero(valor) -> bool:
    return isinstance(valor, int) and not isinstance(valor, bool)


def _validar_goleadores(torneo: dict, eid: str, goles: int, lista, lado: str) -> list[dict]:
    if lista is None:
        lista = []
    if not isinstance(lista, list):
        raise ErrorTorneo(f"Los goleadores del equipo {lado} no tienen un formato válido.")
    equipo = equipo_por_id(torneo, eid)
    if equipo is None:
        raise ErrorTorneo("El equipo del partido no existe.")
    jugadores_validos = {j["id"] for j in equipo["jugadores"]}
    resultado: list[dict] = []
    vistos: set[str] = set()
    suma = 0
    for item in lista:
        if not isinstance(item, dict):
            raise ErrorTorneo(f"Hay un goleador con formato inválido en el equipo {lado}.")
        jid = item.get("jugador")
        cant = item.get("cantidad")
        if jid not in jugadores_validos:
            raise ErrorTorneo(
                f"El goleador seleccionado no pertenece al equipo {equipo['nombre']} ({lado})."
            )
        if not _es_entero(cant) or cant < 1:
            raise ErrorTorneo(
                f"La cantidad de goles de {nombre_jugador(torneo, jid)} debe ser un entero mayor que cero."
            )
        if jid in vistos:
            raise ErrorTorneo(
                f"El jugador {nombre_jugador(torneo, jid)} aparece repetido en los goleadores; "
                "reúne sus goles en una sola fila."
            )
        vistos.add(jid)
        suma += cant
        resultado.append({"jugador": jid, "cantidad": cant})
    if suma > goles:
        raise ErrorTorneo(
            f"El equipo {equipo['nombre']} tiene {suma} goles asignados a jugadores, "
            f"pero solo anotó {goles}. Los goleadores no pueden superar los goles del equipo."
        )
    return resultado


def _validar_resultado(
    torneo: dict,
    local: str | None,
    visitante: str | None,
    goles_local,
    goles_visitante,
    goleadores_local,
    goleadores_visitante,
    arquero_local,
    arquero_visitante,
    penales,
    *,
    fase: str = "grupos",
) -> dict:
    if local is None or visitante is None:
        raise ErrorTorneo("El cruce todav?a no tiene ambos equipos definidos.")
    eq_local = equipo_por_id(torneo, local)
    eq_visitante = equipo_por_id(torneo, visitante)
    if eq_local is None or eq_visitante is None:
        raise ErrorTorneo("Los equipos del partido no existen.")
    if local == visitante:
        raise ErrorTorneo("Un equipo no puede enfrentarse a s? mismo.")
    if not _es_entero(goles_local) or goles_local < 0:
        raise ErrorTorneo("Los goles del equipo local deben ser un entero mayor o igual a cero.")
    if not _es_entero(goles_visitante) or goles_visitante < 0:
        raise ErrorTorneo("Los goles del equipo visitante deben ser un entero mayor o igual a cero.")
    goles_local = int(goles_local)
    goles_visitante = int(goles_visitante)

    goleadores_local_n = _validar_goleadores(torneo, local, goles_local, goleadores_local, "local")
    goleadores_visitante_n = _validar_goleadores(
        torneo, visitante, goles_visitante, goleadores_visitante, "visitante"
    )

    jugadores_local = {j["id"] for j in eq_local["jugadores"]}
    jugadores_visitante = {j["id"] for j in eq_visitante["jugadores"]}
    if not arquero_local or arquero_local not in jugadores_local:
        raise ErrorTorneo(f"Debes elegir un arquero del equipo {eq_local['nombre']} (local).")
    if not arquero_visitante or arquero_visitante not in jugadores_visitante:
        raise ErrorTorneo(f"Debes elegir un arquero del equipo {eq_visitante['nombre']} (visitante).")

    if goles_local == goles_visitante:
        if fase == "grupos":
            if penales in (None, "", "sin_penales"):
                penales = None
            elif penales not in (local, visitante):
                raise ErrorTorneo(
                    "El resultado es parejo: elige un ganador por penales o marca empate sin penales."
                )
        else:
            if penales not in (local, visitante):
                raise ErrorTorneo(
                    "El resultado es parejo: debes marcar qui?n gan? por penales."
                )
    else:
        if penales not in (None, ""):
            raise ErrorTorneo(
                "Solo se registra ganador por penales cuando el resultado es parejo."
            )
        penales = None

    return {
        "goles_local": goles_local,
        "goles_visitante": goles_visitante,
        "goleadores_local": goleadores_local_n,
        "goleadores_visitante": goleadores_visitante_n,
        "arquero_local": arquero_local,
        "arquero_visitante": arquero_visitante,
        "penales": penales,
    }


def registrar_resultado_grupo(
    torneo: dict,
    grupo_nombre: str,
    local: str,
    visitante: str,
    goles_local: int,
    goles_visitante: int,
    goleadores_local: list[dict],
    goleadores_visitante: list[dict],
    arquero_local: str,
    arquero_visitante: str,
    penales: str | None = None,
) -> dict:
    grupo = _grupo_por_nombre(torneo, grupo_nombre)
    if grupo is None:
        raise ErrorTorneo("El grupo no existe.")
    if local not in grupo["equipos"] or visitante not in grupo["equipos"]:
        raise ErrorTorneo("Ambos equipos deben pertenecer al mismo grupo.")
    if local == visitante:
        raise ErrorTorneo("Un equipo no puede enfrentarse a sí mismo.")
    for p in torneo.get("partidos", []):
        if p.get("fase") == "grupos" and p.get("grupo") == grupo_nombre:
            if frozenset((p.get("local"), p.get("visitante"))) == frozenset((local, visitante)):
                raise ErrorTorneo(
                    "Ese cruce ya fue jugado en este grupo. Cada pareja se enfrenta una sola vez (solo ida)."
                )
    datos = _validar_resultado(
        torneo,
        local,
        visitante,
        goles_local,
        goles_visitante,
        goleadores_local,
        goleadores_visitante,
        arquero_local,
        arquero_visitante,
        penales,
    )
    nuevo = copia_torneo(torneo)
    partido = {
        "id": nuevo_id_partido(nuevo),
        "fase": "grupos",
        "ronda": grupo_nombre,
        "grupo": grupo_nombre,
        "local": local,
        "visitante": visitante,
        "jugado": True,
        **datos,
    }
    nuevo["partidos"].append(partido)
    if nuevo["estado"].get("fase") == "equipos":
        nuevo["estado"]["fase"] = "grupos"
    reemplazar_torneo(torneo, nuevo)
    return copy.deepcopy(partido)


def _ganador_partido(partido: dict | None) -> str | None:
    if not partido or not partido.get("jugado"):
        return None
    gl = partido.get("goles_local")
    gv = partido.get("goles_visitante")
    if not isinstance(gl, int) or not isinstance(gv, int):
        return None
    if gl > gv:
        return partido.get("local")
    if gv > gl:
        return partido.get("visitante")
    pen = partido.get("penales")
    if pen in (partido.get("local"), partido.get("visitante")):
        return pen
    return None


def _resetear_resultado(partido: dict) -> None:
    partido["jugado"] = False
    partido["goles_local"] = 0
    partido["goles_visitante"] = 0
    partido["goleadores_local"] = []
    partido["goleadores_visitante"] = []
    partido["arquero_local"] = None
    partido["arquero_visitante"] = None
    partido["penales"] = None


def _propagar_llave(torneo: dict, desde_ronda: int = 0) -> list[str]:
    """Actualiza los equipos de las rondas siguientes según los ganadores.

    Si un partido ya jugado cambia de participantes, se invalida (se borra su
    resultado) y se devuelve su id en la lista de invalidados.
    """
    invalidados: list[str] = []
    rondas = torneo.get("llave", {}).get("rondas", [])
    for r in range(desde_ronda + 1, len(rondas)):
        previos = rondas[r - 1]["partidos"]
        actuales = rondas[r]["partidos"]
        for j, pid in enumerate(actuales):
            partido = partido_por_id(torneo, pid)
            if partido is None:
                continue
            w1 = _ganador_partido(partido_por_id(torneo, previos[2 * j])) if 2 * j < len(previos) else None
            w2 = _ganador_partido(partido_por_id(torneo, previos[2 * j + 1])) if 2 * j + 1 < len(previos) else None
            if partido.get("local") != w1 or partido.get("visitante") != w2:
                if partido.get("jugado"):
                    invalidados.append(pid)
                    _resetear_resultado(partido)
                partido["local"] = w1
                partido["visitante"] = w2
    return invalidados


def _actualizar_fase(torneo: dict) -> None:
    rondas = torneo.get("llave", {}).get("rondas", [])
    if rondas:
        final = partido_por_id(torneo, rondas[-1]["partidos"][0])
        if final and final.get("jugado") and _ganador_partido(final):
            torneo["estado"]["fase"] = "finalizado"
            return
        torneo["estado"]["fase"] = "llave"
        return
    if torneo.get("grupos"):
        torneo["estado"]["fase"] = "grupos"
    else:
        torneo["estado"]["fase"] = "equipos"


def editar_resultado_partido(
    torneo: dict,
    pid: str,
    goles_local: int,
    goles_visitante: int,
    goleadores_local: list[dict],
    goleadores_visitante: list[dict],
    arquero_local: str,
    arquero_visitante: str,
    penales: str | None = None,
    forzar: bool = False,
) -> dict:
    """Carga o edita el resultado de un partido existente (grupos o llave)."""
    partido = partido_por_id(torneo, pid)
    if partido is None:
        raise ErrorTorneo("El partido no existe.")
    if partido.get("fase") not in ("grupos", "llave"):
        raise ErrorTorneo("El partido pertenece a una fase inválida.")
    local, visitante = partido.get("local"), partido.get("visitante")
    datos = _validar_resultado(
        torneo,
        local,
        visitante,
        goles_local,
        goles_visitante,
        goleadores_local,
        goleadores_visitante,
        arquero_local,
        arquero_visitante,
        penales,
        fase=partido.get("fase", "grupos"),
    )
    nuevo = copia_torneo(torneo)
    destino = partido_por_id(nuevo, pid)
    if destino is None:
        raise ErrorTorneo("El partido no existe.")
    destino.update(datos)
    destino["jugado"] = True

    if destino.get("fase") == "llave":
        invalidados = _propagar_llave(nuevo, destino.get("ronda", 0))
        if invalidados and not forzar:
            raise ImpactoPendiente(invalidados)
        _actualizar_fase(nuevo)
    reemplazar_torneo(torneo, nuevo)
    return copy.deepcopy(destino)


def borrar_resultado_partido(torneo: dict, pid: str, forzar: bool = False) -> list[str]:
    """Borra un resultado. En grupos elimina el partido; en llave lo reinicia.

    Devuelve la lista de partidos dependientes que se invalidaron.
    """
    partido = partido_por_id(torneo, pid)
    if partido is None:
        raise ErrorTorneo("El partido no existe.")
    if partido.get("fase") == "grupos":
        nuevo = copia_torneo(torneo)
        nuevo["partidos"] = [p for p in nuevo["partidos"] if p.get("id") != pid]
        reemplazar_torneo(torneo, nuevo)
        return []
    if partido.get("fase") != "llave":
        raise ErrorTorneo("El partido pertenece a una fase inválida.")
    if not partido.get("jugado"):
        raise ErrorTorneo("El partido no tiene un resultado cargado.")
    nuevo = copia_torneo(torneo)
    destino = partido_por_id(nuevo, pid)
    _resetear_resultado(destino)
    invalidados = _propagar_llave(nuevo, destino.get("ronda", 0))
    if invalidados and not forzar:
        raise ImpactoPendiente(invalidados)
    _actualizar_fase(nuevo)
    reemplazar_torneo(torneo, nuevo)
    return invalidados


# ---------------------------------------------------------------------------
# Tablas y estadísticas
# ---------------------------------------------------------------------------

def _fila_vacia(eid: str, nombre: str) -> dict:
    return {
        "equipo": eid,
        "nombre": nombre,
        "pj": 0,
        "g": 0,
        "gp": 0,
        "pp": 0,
        "p": 0,
        "gf": 0,
        "gc": 0,
        "dg": 0,
        "pts": 0,
    }


def _acumular_partido(fila_local: dict, fila_visitante: dict, partido: dict) -> None:
    gl, gv = partido["goles_local"], partido["goles_visitante"]
    fila_local["pj"] += 1
    fila_visitante["pj"] += 1
    fila_local["gf"] += gl
    fila_local["gc"] += gv
    fila_visitante["gf"] += gv
    fila_visitante["gc"] += gl
    if gl > gv:
        fila_local["g"] += 1
        fila_local["pts"] += 3
        fila_visitante["p"] += 1
    elif gv > gl:
        fila_visitante["g"] += 1
        fila_visitante["pts"] += 3
        fila_local["p"] += 1
    else:
        pen = partido.get("penales")
        if pen == partido.get("local"):
            fila_local["gp"] += 1
            fila_local["pts"] += 2
            fila_visitante["pp"] += 1
            fila_visitante["pts"] += 1
        elif pen == partido.get("visitante"):
            fila_visitante["gp"] += 1
            fila_visitante["pts"] += 2
            fila_local["pp"] += 1
            fila_local["pts"] += 1
        else:
            fila_local["pts"] += 1
            fila_visitante["pts"] += 1
    fila_local["dg"] = fila_local["gf"] - fila_local["gc"]
    fila_visitante["dg"] = fila_visitante["gf"] - fila_visitante["gc"]


def tabla_grupo(torneo: dict, grupo_nombre: str) -> list[dict]:
    """Tabla de posiciones de un grupo, calculada siempre desde los partidos.

    Orden: puntos, diferencia de gol, goles a favor y enfrentamiento directo.
    Si el empate persiste, orden alfabético. Solo es para mostrar.
    """
    grupo = _grupo_por_nombre(torneo, grupo_nombre)
    if grupo is None:
        return []
    filas = {
        eid: _fila_vacia(eid, equipo_por_id(torneo, eid)["nombre"])
        for eid in grupo["equipos"]
        if equipo_por_id(torneo, eid) is not None
    }
    partidos_grupo = [
        p for p in torneo.get("partidos", [])
        if p.get("fase") == "grupos" and p.get("grupo") == grupo_nombre and p.get("jugado")
        and p.get("local") in filas and p.get("visitante") in filas
    ]
    for p in partidos_grupo:
        _acumular_partido(filas[p["local"]], filas[p["visitante"]], p)

    filas_lista = list(filas.values())
    filas_lista.sort(
        key=lambda f: (-f["pts"], -f["dg"], -f["gf"], clave_nombre(f["nombre"]))
    )
    resultado: list[dict] = []
    i = 0
    while i < len(filas_lista):
        j = i + 1
        while (
            j < len(filas_lista)
            and (filas_lista[j]["pts"], filas_lista[j]["dg"], filas_lista[j]["gf"])
            == (filas_lista[i]["pts"], filas_lista[i]["dg"], filas_lista[i]["gf"])
        ):
            j += 1
        bloque = filas_lista[i:j]
        if len(bloque) > 1:
            ids = {f["equipo"] for f in bloque}
            mini = {eid: _fila_vacia(eid, filas[eid]["nombre"]) for eid in ids}
            for p in partidos_grupo:
                if p["local"] in ids and p["visitante"] in ids:
                    _acumular_partido(mini[p["local"]], mini[p["visitante"]], p)
            bloque = sorted(
                bloque,
                key=lambda f: (
                    -mini[f["equipo"]]["pts"],
                    -mini[f["equipo"]]["dg"],
                    -mini[f["equipo"]]["gf"],
                    clave_nombre(f["nombre"]),
                ),
            )
        resultado.extend(bloque)
        i = j
    for pos, fila in enumerate(resultado, start=1):
        fila["posicion"] = pos
    return resultado


def todas_las_tablas(torneo: dict) -> dict[str, list[dict]]:
    return {g["nombre"]: tabla_grupo(torneo, g["nombre"]) for g in torneo.get("grupos", [])}


def _partidos_jugados(torneo: dict) -> list[dict]:
    return [p for p in torneo.get("partidos", []) if p.get("jugado")]


def tabla_goleadores(torneo: dict) -> list[dict]:
    pj_equipo: dict[str, int] = {}
    goles_jugador: dict[str, int] = {}
    for p in _partidos_jugados(torneo):
        for eid in (p.get("local"), p.get("visitante")):
            if eid:
                pj_equipo[eid] = pj_equipo.get(eid, 0) + 1
        for lista in (p.get("goleadores_local", []), p.get("goleadores_visitante", [])):
            for g in lista:
                jid = g.get("jugador")
                if jid:
                    goles_jugador[jid] = goles_jugador.get(jid, 0) + g.get("cantidad", 0)
    filas: list[dict] = []
    for equipo in torneo.get("equipos", []):
        for jug in equipo.get("jugadores", []):
            goles = goles_jugador.get(jug["id"], 0)
            if goles > 0:
                filas.append({
                    "jugador": jug["id"],
                    "nombre": jug["nombre"],
                    "equipo": equipo["id"],
                    "equipo_nombre": equipo["nombre"],
                    "goles": goles,
                    "pj": pj_equipo.get(equipo["id"], 0),
                })
    filas.sort(key=lambda f: (-f["goles"], clave_nombre(f["nombre"]), clave_nombre(f["equipo_nombre"]), f["jugador"]))
    return filas


def tabla_arqueros(torneo: dict, orden: str = "gec") -> list[dict]:
    """Tabla de arqueros. orden: 'gec' o 'promedio' (GEC/PJ), ambos ascendentes."""
    if orden not in ("gec", "promedio"):
        raise ErrorTorneo("El orden de la tabla de arqueros no es válido.")
    datos: dict[str, dict] = {}
    for p in _partidos_jugados(torneo):
        for lado, goles_recibidos in (("local", p.get("goles_visitante", 0)), ("visitante", p.get("goles_local", 0))):
            jid = p.get(f"arquero_{lado}")
            if not jid:
                continue
            eq_id = p.get(lado)
            if jid not in datos:
                equipo = equipo_por_id(torneo, eq_id)
                datos[jid] = {
                    "jugador": jid,
                    "nombre": nombre_jugador(torneo, jid),
                    "equipo": eq_id,
                    "equipo_nombre": equipo["nombre"] if equipo else "?",
                    "gec": 0,
                    "pj": 0,
                }
            datos[jid]["gec"] += goles_recibidos
            datos[jid]["pj"] += 1
    filas = list(datos.values())
    for fila in filas:
        fila["promedio"] = fila["gec"] / fila["pj"] if fila["pj"] else 0.0
    if orden == "gec":
        filas.sort(key=lambda f: (f["gec"], f["promedio"], clave_nombre(f["nombre"]), clave_nombre(f["equipo_nombre"]), f["jugador"]))
    else:
        filas.sort(key=lambda f: (f["promedio"], f["gec"], clave_nombre(f["nombre"]), clave_nombre(f["equipo_nombre"]), f["jugador"]))
    return filas


# ---------------------------------------------------------------------------
# Cierre de grupos, clasificados y llave
# ---------------------------------------------------------------------------

def finalizar_fase_grupos(torneo: dict) -> None:
    if not torneo.get("grupos"):
        raise ErrorTorneo("Primero debes configurar los grupos.")
    if len(torneo.get("equipos", [])) < 4:
        raise ErrorTorneo("Se necesitan al menos 4 equipos para armar una llave.")
    nuevo = copia_torneo(torneo)
    nuevo["estado"]["grupos_finalizados"] = True
    if not nuevo["llave"].get("rondas"):
        nuevo["estado"]["fase"] = "grupos"
    reemplazar_torneo(torneo, nuevo)


def sugerir_orden_clasificados(torneo: dict, ids: list[str]) -> list[str]:
    """Sugiere el orden de seed: posición en el grupo, luego Pts, DG, GF."""
    seleccionados = set(ids)
    info: dict[str, tuple] = {}
    for grupo in torneo.get("grupos", []):
        for fila in tabla_grupo(torneo, grupo["nombre"]):
            info[fila["equipo"]] = (
                fila["posicion"],
                -fila["pts"],
                -fila["dg"],
                -fila["gf"],
                clave_nombre(fila["nombre"]),
            )
    ordenados = []
    for eid in seleccionados:
        equipo = equipo_por_id(torneo, eid)
        if equipo is None:
            continue
        clave = info.get(eid, (999, 0, 0, 0, clave_nombre(equipo["nombre"])))
        ordenados.append((clave, eid))
    ordenados.sort(key=lambda x: (x[0], x[1]))
    return [eid for _, eid in ordenados]


def establecer_clasificados(torneo: dict, ids: list[str]) -> list[str]:
    if not torneo.get("estado", {}).get("grupos_finalizados"):
        raise ErrorTorneo("Primero debes finalizar la fase de grupos.")
    if not isinstance(ids, list):
        raise ErrorTorneo("La lista de clasificados no es válida.")
    if len(set(ids)) != len(ids):
        raise ErrorTorneo("Hay equipos repetidos entre los clasificados.")
    for eid in ids:
        if equipo_por_id(torneo, eid) is None:
            raise ErrorTorneo("Uno de los clasificados no existe.")
    if not es_potencia_de_dos(len(ids)):
        raise ErrorTorneo(
            f"La cantidad de clasificados debe ser una potencia de 2 (4, 8, 16...). "
            f"Has elegido {len(ids)}."
        )
    if any(p.get("fase") == "llave" and p.get("jugado") for p in torneo.get("partidos", [])):
        raise ErrorTorneo("Ya hay partidos de llave jugados; no se pueden cambiar los clasificados.")
    nuevo = copia_torneo(torneo)
    if any(p.get("fase") == "llave" for p in nuevo.get("partidos", [])):
        nuevo["partidos"] = [p for p in nuevo["partidos"] if p.get("fase") != "llave"]
        nuevo["llave"] = {"rondas": []}
        if not nuevo["estado"].get("grupos_finalizados"):
            nuevo["estado"]["fase"] = "grupos"
        else:
            nuevo["estado"]["fase"] = "grupos"
    nuevo["clasificados"] = list(ids)
    reemplazar_torneo(torneo, nuevo)
    return list(ids)


def nombre_ronda_para(num_partidos: int) -> str:
    nombres = {
        1: "Final",
        2: "Semifinales",
        4: "Cuartos de final",
        8: "Octavos de final",
        16: "Dieciseisavos de final",
        32: "Treintaidosavos de final",
    }
    return nombres.get(num_partidos, f"Ronda de {num_partidos * 2} equipos")


def orden_siembra(n: int) -> list[int]:
    """Orden de seeds (1..n) en las posiciones de la primera ronda.

    Los pares consecutivos son los cruces; el primero de cada par pertenece a
    la mitad superior de seeds y el segundo a la mitad inferior. Los mejores
    seeds quedan separados en el cuadro.
    """
    if n < 2 or (n & (n - 1)) != 0:
        raise ErrorTorneo("La llave requiere una cantidad potencia de 2 de equipos.")
    orden = [1, 2]
    tam = 2
    while tam < n:
        tam *= 2
        nuevo: list[int] = []
        for s in orden:
            nuevo.extend([s, tam + 1 - s])
        orden = nuevo
    return orden


def _asignar_rivales_sin_conflictos(top: list[str], bottom: list[str], grupo_de: dict[str, str | None]) -> list[str]:
    """Asigna rivales de la mitad inferior a los de la mitad superior evitando
    (como esfuerzo razonable) enfrentar equipos del mismo grupo."""
    m = len(top)
    if m == 0:
        return []
    estandar = list(bottom)

    def conflictos(asignacion: list[str]) -> int:
        return sum(
            1 for i, rival in enumerate(asignacion)
            if grupo_de.get(top[i]) is not None and grupo_de.get(top[i]) == grupo_de.get(rival)
        )

    mejor = list(estandar)
    mejor_costo = conflictos(mejor)

    if m <= 8:
        usado = [False] * m
        actual = [""] * m
        nodos = 0
        tope = 150000

        def buscar(i: int, costo: int) -> bool:
            nonlocal mejor, mejor_costo, nodos
            if costo >= mejor_costo:
                return False
            if i == m:
                mejor = list(actual)
                mejor_costo = costo
                return costo == 0
            nodos += 1
            if nodos > tope:
                return False
            candidatos = sorted(
                range(m),
                key=lambda k: 0 if (grupo_de.get(top[i]) is None or grupo_de.get(top[i]) != grupo_de.get(bottom[k])) else 1,
            )
            for k in candidatos:
                if usado[k]:
                    continue
                extra = 1 if (grupo_de.get(top[i]) is not None and grupo_de.get(top[i]) == grupo_de.get(bottom[k])) else 0
                if costo + extra >= mejor_costo:
                    continue
                usado[k] = True
                actual[i] = bottom[k]
                if buscar(i + 1, costo + extra):
                    return True
                usado[k] = False
            return False

        buscar(0, 0)
        return mejor

    rng = random.Random(20261218 + m)
    for intento in range(250):
        if intento == 0:
            asignacion = list(estandar)
        else:
            asignacion = list(bottom)
            rng.shuffle(asignacion)
        costo = conflictos(asignacion)
        mejoro = True
        while mejoro and costo > 0:
            mejoro = False
            for i in range(m):
                for j in range(i + 1, m):
                    if grupo_de.get(top[i]) == grupo_de.get(asignacion[j]) or grupo_de.get(top[j]) == grupo_de.get(asignacion[i]):
                        asignacion[i], asignacion[j] = asignacion[j], asignacion[i]
                        nuevo_costo = conflictos(asignacion)
                        if nuevo_costo < costo:
                            costo = nuevo_costo
                            mejoro = True
                        else:
                            asignacion[i], asignacion[j] = asignacion[j], asignacion[i]
        if costo < mejor_costo:
            mejor_costo = costo
            mejor = list(asignacion)
        if mejor_costo == 0:
            break
    return mejor


def _partido_llave_vacio(pid: str, ronda: int, local: str | None, visitante: str | None) -> dict:
    return {
        "id": pid,
        "fase": "llave",
        "ronda": ronda,
        "local": local,
        "visitante": visitante,
        "jugado": False,
        "goles_local": 0,
        "goles_visitante": 0,
        "goleadores_local": [],
        "goleadores_visitante": [],
        "arquero_local": None,
        "arquero_visitante": None,
        "penales": None,
    }


def generar_llave(torneo: dict) -> dict:
    if not torneo.get("estado", {}).get("grupos_finalizados"):
        raise ErrorTorneo("Primero debes finalizar la fase de grupos.")
    ids = torneo.get("clasificados", [])
    if not es_potencia_de_dos(len(ids)):
        raise ErrorTorneo("Elegí una cantidad de clasificados potencia de 2 (4, 8, 16...).")
    for eid in ids:
        if equipo_por_id(torneo, eid) is None:
            raise ErrorTorneo("Uno de los clasificados no existe.")
    if len(set(ids)) != len(ids):
        raise ErrorTorneo("Hay equipos repetidos entre los clasificados.")
    if any(p.get("fase") == "llave" and p.get("jugado") for p in torneo.get("partidos", [])):
        raise ErrorTorneo(
            "Ya hay partidos de llave jugados. Borra primero esos resultados para generar otra llave."
        )

    nuevo = copia_torneo(torneo)
    nuevo["partidos"] = [p for p in nuevo["partidos"] if p.get("fase") != "llave"]
    n = len(ids)
    orden = orden_siembra(n)
    top_teams = [ids[s - 1] for s in orden[0::2]]
    bottom_teams = [ids[s - 1] for s in orden[1::2]]
    grupo_de = {eid: grupo_de_equipo(nuevo, eid) for eid in ids}
    rivales = _asignar_rivales_sin_conflictos(top_teams, bottom_teams, grupo_de)
    cruces = list(zip(top_teams, rivales))

    rondas: list[dict] = []
    num_partidos = n // 2
    ronda_idx = 0
    while num_partidos >= 1:
        ids_ronda: list[str] = []
        if ronda_idx == 0:
            for local, visitante in cruces:
                pid = nuevo_id_partido(nuevo)
                nuevo["partidos"].append(_partido_llave_vacio(pid, ronda_idx, local, visitante))
                ids_ronda.append(pid)
        else:
            for _ in range(num_partidos):
                pid = nuevo_id_partido(nuevo)
                nuevo["partidos"].append(_partido_llave_vacio(pid, ronda_idx, None, None))
                ids_ronda.append(pid)
        rondas.append({"nombre": nombre_ronda_para(num_partidos), "partidos": ids_ronda})
        num_partidos //= 2
        ronda_idx += 1

    nuevo["llave"] = {"rondas": rondas}
    nuevo["estado"]["fase"] = "llave"
    nuevo["estado"]["grupos_finalizados"] = True
    _propagar_llave(nuevo, 0)
    reemplazar_torneo(torneo, nuevo)
    return copy.deepcopy(nuevo["llave"])


def ajustar_cruces_primera_ronda(torneo: dict, cruces: list[tuple[str, str]]) -> None:
    rondas = torneo.get("llave", {}).get("rondas", [])
    if not rondas:
        raise ErrorTorneo("Todavía no hay una llave generada.")
    if any(p.get("fase") == "llave" and p.get("jugado") for p in torneo.get("partidos", [])):
        raise ErrorTorneo("Solo se pueden ajustar los cruces antes de jugar el primer partido de la llave.")
    partidos_ronda = rondas[0]["partidos"]
    if not isinstance(cruces, list) or len(cruces) != len(partidos_ronda):
        raise ErrorTorneo("La cantidad de cruces no coincide con la primera ronda de la llave.")
    clasificados = set(torneo.get("clasificados", []))
    usados: list[str] = []
    normalizados: list[tuple[str, str]] = []
    for cruce in cruces:
        if not isinstance(cruce, (list, tuple)) or len(cruce) != 2:
            raise ErrorTorneo("Cada cruce debe tener un equipo local y uno visitante.")
        local, visitante = cruce
        if local not in clasificados or visitante not in clasificados:
            raise ErrorTorneo("Ambos equipos del cruce deben ser clasificados.")
        if local == visitante:
            raise ErrorTorneo("Un equipo no puede enfrentarse a sí mismo.")
        usados.extend([local, visitante])
        normalizados.append((local, visitante))
    if len(usados) != len(set(usados)) or set(usados) != clasificados:
        raise ErrorTorneo("Cada equipo clasificado debe aparecer exactamente una vez en la primera ronda.")
    nuevo = copia_torneo(torneo)
    for pid, (local, visitante) in zip(nuevo["llave"]["rondas"][0]["partidos"], normalizados):
        partido = partido_por_id(nuevo, pid)
        partido["local"] = local
        partido["visitante"] = visitante
    _propagar_llave(nuevo, 0)
    reemplazar_torneo(torneo, nuevo)


def campeon(torneo: dict) -> str | None:
    rondas = torneo.get("llave", {}).get("rondas", [])
    if not rondas:
        return None
    partidos_final = rondas[-1].get("partidos", [])
    if not partidos_final:
        return None
    return _ganador_partido(partido_por_id(torneo, partidos_final[0]))


# ---------------------------------------------------------------------------
# Utilidades de presentación
# ---------------------------------------------------------------------------

def resultado_texto(partido: dict) -> str:
    if not partido.get("jugado"):
        return "—"
    return f"{partido.get('goles_local', 0)} - {partido.get('goles_visitante', 0)}"


def descripcion_penales(torneo: dict, partido: dict) -> str:
    if not (partido.get("jugado") and partido.get("goles_local") == partido.get("goles_visitante")):
        return ""
    pen = partido.get("penales")
    if pen in (partido.get("local"), partido.get("visitante")):
        return f"Penales: gan? {nombre_equipo(torneo, pen)}"
    if partido.get("fase") == "grupos":
        return "Empate sin penales"
    return ""


def descripcion_partido(torneo: dict, pid: str) -> str:
    partido = partido_por_id(torneo, pid)
    if partido is None:
        return f"Partido {pid} (inexistente)"
    ronda = partido.get("grupo") if partido.get("fase") == "grupos" else ""
    if partido.get("fase") == "llave":
        rondas = torneo.get("llave", {}).get("rondas", [])
        idx = partido.get("ronda", 0)
        ronda = rondas[idx]["nombre"] if 0 <= idx < len(rondas) else f"Ronda {idx + 1}"
    local = nombre_equipo(torneo, partido.get("local"))
    visitante = nombre_equipo(torneo, partido.get("visitante"))
    return f"{ronda}: {local} vs {visitante}"


def descripcion_invalidados(torneo: dict, ids: list[str]) -> str:
    return "\n".join(f"• {descripcion_partido(torneo, pid)}" for pid in ids)
