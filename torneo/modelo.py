"""Modelo de datos y validación estructural del torneo.

Todo el torneo es un único diccionario serializable a JSON. Las tablas,
estadísticas y la llave derivada se calculan siempre desde los partidos.
"""

from __future__ import annotations

import copy
import re
import unicodedata


VERSION = 1

FASES = ("equipos", "grupos", "llave", "finalizado")


class ErrorTorneo(ValueError):
    """Error de negocio con un mensaje claro para mostrar al administrador."""


class ImpactoPendiente(ErrorTorneo):
    """La edición afecta partidos ya jugados de la llave y requiere confirmación."""

    def __init__(self, partidos):
        self.partidos = list(partidos)
        super().__init__(
            "La edición cambia el avance de la llave y afecta partidos ya jugados."
        )


def nuevo_torneo(nombre: str = "Torneo nuevo") -> dict:
    return {
        "version": VERSION,
        "nombre": (nombre or "Torneo nuevo").strip() or "Torneo nuevo",
        "equipos": [],
        "grupos": [],
        "partidos": [],
        "clasificados": [],
        "llave": {"rondas": []},
        "estado": {"fase": "equipos", "grupos_finalizados": False},
    }


def copia_torneo(torneo: dict) -> dict:
    return copy.deepcopy(torneo)


def reemplazar_torneo(destino: dict, nuevo: dict) -> None:
    """Reemplaza el contenido manteniendo la identidad del diccionario."""
    destino.clear()
    destino.update(nuevo)


def clave_nombre(texto: str) -> str:
    """Clave para comparar nombres sin distinguir mayúsculas ni tildes."""
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return " ".join(texto.casefold().split())


def nombre_valido(nombre: str) -> bool:
    if not isinstance(nombre, str):
        return False
    limpio = nombre.strip()
    if not limpio or len(limpio) > 80:
        return False
    if any(ord(c) < 32 or ord(c) == 127 for c in limpio):
        return False
    return any(c.isalnum() for c in limpio)


def limpiar_nombre(nombre: str) -> str:
    return " ".join(str(nombre).strip().split())


def es_potencia_de_dos(n: int) -> bool:
    return isinstance(n, int) and n >= 4 and (n & (n - 1)) == 0


def _siguiente_id(torneo: dict, prefijo: str) -> str:
    maximo = 0
    patron = re.compile(rf"^{re.escape(prefijo)}(\d+)$")
    if prefijo == "E":
        ids = [e.get("id", "") for e in torneo.get("equipos", [])]
    elif prefijo == "J":
        ids = [
            j.get("id", "")
            for e in torneo.get("equipos", [])
            for j in e.get("jugadores", [])
        ]
    elif prefijo == "P":
        ids = [p.get("id", "") for p in torneo.get("partidos", [])]
    else:
        ids = []
    for valor in ids:
        m = patron.match(str(valor))
        if m:
            maximo = max(maximo, int(m.group(1)))
    return f"{prefijo}{maximo + 1}"


def nuevo_id_equipo(torneo: dict) -> str:
    return _siguiente_id(torneo, "E")


def nuevo_id_jugador(torneo: dict) -> str:
    return _siguiente_id(torneo, "J")


def nuevo_id_partido(torneo: dict) -> str:
    return _siguiente_id(torneo, "P")


def _validar_jugadores_de_equipo(equipo: dict, ids_globales: set, errores: list) -> None:
    if not isinstance(equipo.get("jugadores"), list):
        errores.append(f"El equipo {equipo.get('nombre', '?')} no tiene una lista de jugadores válida.")
        return
    nombres = set()
    for j in equipo["jugadores"]:
        if not isinstance(j, dict) or not isinstance(j.get("id"), str) or not j.get("id"):
            errores.append(f"Jugador inválido en el equipo {equipo.get('nombre', '?')}.")
            continue
        if j["id"] in ids_globales:
            errores.append(f"Id de jugador duplicado: {j['id']}.")
        ids_globales.add(j["id"])
        nombre = j.get("nombre")
        if not nombre_valido(nombre):
            errores.append(f"Nombre de jugador inválido en el equipo {equipo.get('nombre', '?')}: {nombre!r}.")
            continue
        clave = clave_nombre(nombre)
        if clave in nombres:
            errores.append(f"Jugador duplicado '{nombre}' en el equipo {equipo.get('nombre', '?')}.")
        nombres.add(clave)


def validar_torneo(datos: dict) -> dict:
    """Valida la estructura de un torneo importado y completa claves opcionales.

    Devuelve el mismo diccionario (normalizado). Lanza ErrorTorneo si algo
    estructural está roto.
    """
    if not isinstance(datos, dict):
        raise ErrorTorneo("El archivo no contiene un torneo válido (se esperaba un objeto JSON).")

    base = nuevo_torneo(datos.get("nombre") if isinstance(datos.get("nombre"), str) else "Torneo")
    for clave in base:
        if clave not in datos:
            datos[clave] = base[clave]
    datos.setdefault("version", VERSION)
    if not isinstance(datos["nombre"], str) or not datos["nombre"].strip():
        datos["nombre"] = "Torneo"
    if not isinstance(datos["equipos"], list):
        raise ErrorTorneo("El campo 'equipos' del torneo no es válido.")
    if not isinstance(datos["grupos"], list):
        raise ErrorTorneo("El campo 'grupos' del torneo no es válido.")
    if not isinstance(datos["partidos"], list):
        raise ErrorTorneo("El campo 'partidos' del torneo no es válido.")
    if not isinstance(datos["clasificados"], list):
        raise ErrorTorneo("El campo 'clasificados' del torneo no es válido.")
    if not isinstance(datos["llave"], dict) or not isinstance(datos["llave"].get("rondas", []), list):
        raise ErrorTorneo("El campo 'llave' del torneo no es válido.")
    datos["llave"].setdefault("rondas", [])
    if not isinstance(datos["estado"], dict):
        datos["estado"] = {"fase": "equipos", "grupos_finalizados": False}
    datos["estado"].setdefault("fase", "equipos")
    datos["estado"].setdefault("grupos_finalizados", False)
    if datos["estado"]["fase"] not in FASES:
        raise ErrorTorneo("La fase del torneo no es válida.")
    if not isinstance(datos["estado"]["grupos_finalizados"], bool):
        raise ErrorTorneo("El estado de la fase de grupos no es válido.")

    errores: list[str] = []
    ids_equipos: set[str] = set()
    ids_jugadores: set[str] = set()
    nombres_equipos: set[str] = set()

    for equipo in datos["equipos"]:
        if not isinstance(equipo, dict) or not isinstance(equipo.get("id"), str) or not equipo.get("id"):
            errores.append("Hay un equipo sin id válido.")
            continue
        eid = equipo["id"]
        if eid in ids_equipos:
            errores.append(f"Id de equipo duplicado: {eid}.")
        ids_equipos.add(eid)
        nombre = equipo.get("nombre")
        if not nombre_valido(nombre):
            errores.append(f"Nombre de equipo inválido: {nombre!r}.")
        else:
            clave = clave_nombre(nombre)
            if clave in nombres_equipos:
                errores.append(f"Equipo duplicado: '{nombre}'.")
            nombres_equipos.add(clave)
        _validar_jugadores_de_equipo(equipo, ids_jugadores, errores)

    jugador_equipo: dict[str, str] = {}
    for equipo in datos["equipos"]:
        if isinstance(equipo, dict):
            for j in equipo.get("jugadores", []) if isinstance(equipo.get("jugadores"), list) else []:
                if isinstance(j, dict) and isinstance(j.get("id"), str):
                    jugador_equipo[j["id"]] = equipo.get("id")
    equipo_por_id = {e.get("id"): e for e in datos["equipos"] if isinstance(e, dict)}

    grupos_vistos: set[str] = set()
    equipos_en_grupos: set[str] = set()
    for grupo in datos["grupos"]:
        if not isinstance(grupo, dict) or not isinstance(grupo.get("nombre"), str) or not grupo["nombre"].strip():
            errores.append("Hay un grupo sin nombre válido.")
            continue
        if grupo["nombre"] in grupos_vistos:
            errores.append(f"Grupo duplicado: '{grupo['nombre']}'.")
        grupos_vistos.add(grupo["nombre"])
        if not isinstance(grupo.get("equipos"), list):
            errores.append(f"El grupo '{grupo['nombre']}' no tiene una lista de equipos válida.")
            continue
        for eid in grupo["equipos"]:
            if eid not in ids_equipos:
                errores.append(f"El grupo '{grupo['nombre']}' referencia un equipo inexistente: {eid}.")
            if eid in equipos_en_grupos:
                errores.append(f"El equipo {eid} aparece en más de un grupo.")
            equipos_en_grupos.add(eid)

    partidos_por_id: dict[str, dict] = {}
    for p in datos["partidos"]:
        if not isinstance(p, dict) or not isinstance(p.get("id"), str) or not p.get("id"):
            errores.append("Hay un partido sin id válido.")
            continue
        pid = p["id"]
        if pid in partidos_por_id:
            errores.append(f"Id de partido duplicado: {pid}.")
        partidos_por_id[pid] = p
        fase = p.get("fase")
        if fase not in ("grupos", "llave"):
            errores.append(f"El partido {pid} tiene una fase inválida: {fase!r}.")
        for campo in ("local", "visitante"):
            eid = p.get(campo)
            if eid is not None and eid not in ids_equipos:
                errores.append(f"El partido {pid} referencia un equipo inexistente en {campo}: {eid}.")
        if not isinstance(p.get("jugado", False), bool):
            errores.append(f"El partido {pid} tiene un valor de 'jugado' inválido.")
        # Normalización de campos de resultado
        for campo, defecto in (
            ("goles_local", 0),
            ("goles_visitante", 0),
            ("goleadores_local", []),
            ("goleadores_visitante", []),
            ("arquero_local", None),
            ("arquero_visitante", None),
            ("penales", None),
        ):
            p.setdefault(campo, copy.deepcopy(defecto))
        if p.get("jugado"):
            if p.get("local") is None or p.get("visitante") is None:
                errores.append(f"El partido {pid} está jugado pero le faltan equipos.")
                continue
            if p["local"] == p["visitante"]:
                errores.append(f"El partido {pid} tiene el mismo equipo como local y visitante.")
            for campo in ("goles_local", "goles_visitante"):
                if not isinstance(p[campo], int) or isinstance(p[campo], bool) or p[campo] < 0:
                    errores.append(f"El partido {pid} tiene goles inválidos.")
            for campo_eq, campo_goles, campo_arq in (
                ("local", "goles_local", "arquero_local"),
                ("visitante", "goles_visitante", "arquero_visitante"),
            ):
                eid = p[campo_eq]
                for campo_gol in (f"goleadores_{campo_eq}",):
                    lista = p.get(campo_gol, [])
                    if not isinstance(lista, list):
                        errores.append(f"El partido {pid} tiene goleadores inválidos.")
                        continue
                    suma = 0
                    vistos = set()
                    for g in lista:
                        if not isinstance(g, dict):
                            errores.append(f"El partido {pid} tiene un goleador inválido.")
                            continue
                        jid = g.get("jugador")
                        cant = g.get("cantidad")
                        if jid not in jugador_equipo or jugador_equipo.get(jid) != eid:
                            errores.append(f"El partido {pid} tiene un goleador que no pertenece a su equipo.")
                        if not isinstance(cant, int) or isinstance(cant, bool) or cant < 1:
                            errores.append(f"El partido {pid} tiene una cantidad de goles inválida.")
                        else:
                            suma += cant
                        if jid in vistos:
                            errores.append(f"El partido {pid} repite un goleador.")
                        vistos.add(jid)
                    if isinstance(p.get(campo_goles), int) and suma > p[campo_goles]:
                        errores.append(f"El partido {pid} tiene más goles asignados que goles del equipo.")
                arq = p.get(campo_arq)
                if arq is None or arq not in jugador_equipo or jugador_equipo.get(arq) != eid:
                    errores.append(f"El partido {pid} tiene un arquero inválido.")
            gl, gv = p.get("goles_local"), p.get("goles_visitante")
            pen = p.get("penales")
            if isinstance(gl, int) and isinstance(gv, int):
                if gl == gv:
                    if fase == "grupos":
                        if pen not in (None, p.get("local"), p.get("visitante")):
                            errores.append(f"El partido {pid} est? empatado y no tiene un resultado de penales v?lido.")
                    elif pen not in (p.get("local"), p.get("visitante")):
                        errores.append(f"El partido {pid} est? empatado y no tiene ganador por penales v?lido.")
                elif pen is not None:
                    errores.append(f"El partido {pid} no est? empatado y no deber?a tener ganador por penales.")
        if fase == "grupos":
            grupo = p.get("grupo") or p.get("ronda")
            if grupo not in grupos_vistos:
                errores.append(f"El partido {pid} referencia un grupo inexistente.")
            elif p.get("local") is not None and p.get("visitante") is not None:
                ids_grupo = next((g["equipos"] for g in datos["grupos"] if g.get("nombre") == grupo), [])
                if p["local"] not in ids_grupo or p["visitante"] not in ids_grupo:
                    errores.append(f"El partido {pid} tiene equipos que no pertenecen al grupo '{grupo}'.")
        if fase == "llave":
            if not isinstance(p.get("ronda"), int) or isinstance(p.get("ronda"), bool) or p.get("ronda") < 0:
                errores.append(f"El partido {pid} de llave no tiene una ronda válida.")

    vistos_clasificados = set()
    for eid in datos["clasificados"]:
        if eid not in ids_equipos:
            errores.append(f"Los clasificados referencian un equipo inexistente: {eid}.")
        if eid in vistos_clasificados:
            errores.append(f"Equipo repetido en clasificados: {eid}.")
        vistos_clasificados.add(eid)
    if datos["clasificados"] and not es_potencia_de_dos(len(datos["clasificados"])):
        errores.append("La cantidad de clasificados debe ser potencia de 2 (4, 8, 16...).")

    rondas = datos["llave"].get("rondas", [])
    if not isinstance(rondas, list):
        errores.append("Las rondas de la llave no son válidas.")
        rondas = []
    partidos_en_llave = set()
    for r, ronda in enumerate(rondas):
        if not isinstance(ronda, dict) or not isinstance(ronda.get("partidos"), list):
            errores.append(f"La ronda {r + 1} de la llave no es válida.")
            continue
        ronda.setdefault("nombre", f"Ronda {r + 1}")
        for pid in ronda["partidos"]:
            p = partidos_por_id.get(pid)
            if p is None or p.get("fase") != "llave":
                errores.append(f"La llave referencia un partido de llave inexistente: {pid}.")
            elif p.get("ronda") != r:
                errores.append(f"El partido {pid} está en una ronda de la llave que no coincide.")
            if pid in partidos_en_llave:
                errores.append(f"El partido {pid} aparece más de una vez en la llave.")
            partidos_en_llave.add(pid)
    for pid, p in partidos_por_id.items():
        if p.get("fase") == "llave" and pid not in partidos_en_llave:
            errores.append(f"El partido de llave {pid} no pertenece a ninguna ronda de la llave.")

    if errores:
        resumen = "\n".join(f"• {e}" for e in errores[:12])
        if len(errores) > 12:
            resumen += f"\n… y {len(errores) - 12} errores más."
        raise ErrorTorneo("El archivo del torneo tiene datos inválidos:\n\n" + resumen)
    return datos


# Funciones de consulta básicas ------------------------------------------------

def equipo_por_id(torneo: dict, eid: str | None) -> dict | None:
    if eid is None:
        return None
    for equipo in torneo.get("equipos", []):
        if equipo.get("id") == eid:
            return equipo
    return None


def nombre_equipo(torneo: dict, eid: str | None) -> str:
    equipo = equipo_por_id(torneo, eid)
    return equipo["nombre"] if equipo else "Por definir"


def jugador_por_id(torneo: dict, jid: str | None) -> tuple[dict, dict] | tuple[None, None]:
    if jid is None:
        return None, None
    for equipo in torneo.get("equipos", []):
        for jugador in equipo.get("jugadores", []):
            if jugador.get("id") == jid:
                return equipo, jugador
    return None, None


def nombre_jugador(torneo: dict, jid: str | None) -> str:
    _, jugador = jugador_por_id(torneo, jid)
    return jugador["nombre"] if jugador else "?"


def partido_por_id(torneo: dict, pid: str) -> dict | None:
    for partido in torneo.get("partidos", []):
        if partido.get("id") == pid:
            return partido
    return None


def grupo_de_equipo(torneo: dict, eid: str) -> str | None:
    for grupo in torneo.get("grupos", []):
        if eid in grupo.get("equipos", []):
            return grupo["nombre"]
    return None
