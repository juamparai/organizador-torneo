import random
import unittest

from torneo.modelo import (
    ErrorTorneo,
    ImpactoPendiente,
    equipo_por_id,
    es_potencia_de_dos,
    nombre_equipo,
    nuevo_torneo,
    partido_por_id,
)
from torneo.logica import (
    agregar_equipo,
    agregar_jugador,
    ajustar_cruces_primera_ronda,
    borrar_resultado_partido,
    campeon,
    cruces_pendientes_grupo,
    editar_resultado_partido,
    eliminar_equipo,
    establecer_clasificados,
    finalizar_fase_grupos,
    generar_llave,
    importar_equipos_parseados,
    mover_equipo_grupo,
    parsear_archivo_equipos,
    quitar_jugador,
    registrar_resultado_grupo,
    renombrar_equipo,
    renombrar_jugador,
    sortear_grupos,
    sugerir_orden_clasificados,
    tabla_arqueros,
    tabla_goleadores,
    tabla_grupo,
)


def crear_torneo(cantidad_equipos=8, jugadores_por_equipo=3, prefijo="Equipo"):
    torneo = nuevo_torneo("Torneo de prueba")
    equipos = []
    for i in range(1, cantidad_equipos + 1):
        equipos.append({
            "nombre": f"{prefijo} {i}",
            "jugadores": [f"Jugador {i}-{j}" for j in range(1, jugadores_por_equipo + 1)],
        })
    importar_equipos_parseados(torneo, equipos)
    return torneo


def equipo_nombre(torneo, nombre):
    for eq in torneo["equipos"]:
        if eq["nombre"] == nombre:
            return eq
    raise AssertionError(f"No existe el equipo {nombre}")


def jugador(equipo, indice=0):
    return equipo["jugadores"][indice]["id"]


def cargar_grupo(torneo, grupo, eq_local, eq_visitante, gl, gv, penales_eq=None,
                 goles_local=None, goles_visitante=None, arquero_local=None, arquero_visitante=None):
    a = equipo_nombre(torneo, eq_local) if isinstance(eq_local, str) else eq_local
    b = equipo_nombre(torneo, eq_visitante) if isinstance(eq_visitante, str) else eq_visitante
    return registrar_resultado_grupo(
        torneo,
        grupo,
        a["id"],
        b["id"],
        gl,
        gv,
        goles_local or [],
        goles_visitante or [],
        arquero_local or jugador(a, 0),
        arquero_visitante or jugador(b, 0),
        penales_eq["id"] if isinstance(penales_eq, dict) else penales_eq,
    )


def torneo_con_grupos_2x4():
    torneo = crear_torneo(8, 3)
    sortear_grupos(torneo, [4, 4], rng=random.Random(1))
    return torneo


def torneo_listo_para_llave(cantidad=8):
    """Torneo con grupos de 4, fase finalizada y clasificados 1..n en orden."""
    torneo = crear_torneo(cantidad, 3)
    sortear_grupos(torneo, [cantidad // 2, cantidad // 2], rng=random.Random(2))
    finalizar_fase_grupos(torneo)
    ids = [e["id"] for e in torneo["equipos"]]
    establecer_clasificados(torneo, ids)
    return torneo


class TestParseoEquipos(unittest.TestCase):
    def test_importa_8_equipos_5_jugadores(self):
        lineas = []
        for i in range(1, 9):
            lineas.append(f"Equipo {i}")
            for j in range(1, 6):
                lineas.append(f"Jugador {i}-{j}")
            lineas.append("")
        parseo = parsear_archivo_equipos("\n".join(lineas))
        self.assertEqual(parseo["errores"], [])
        self.assertEqual(parseo["total_equipos"], 8)
        self.assertEqual(parseo["total_jugadores"], 40)
        torneo = nuevo_torneo()
        importar_equipos_parseados(torneo, parseo["equipos"])
        self.assertEqual(len(torneo["equipos"]), 8)
        self.assertEqual(sum(len(e["jugadores"]) for e in torneo["equipos"]), 40)
        ids_jugadores = [j["id"] for e in torneo["equipos"] for j in e["jugadores"]]
        self.assertEqual(len(ids_jugadores), len(set(ids_jugadores)))

    def test_errores_claros(self):
        texto = "\n".join([
            "Equipo A",
            "Juan",
            "Juan",
            "",
            "Equipo B",
            "",
            "equipo a",
            "Pedro",
        ])
        parseo = parsear_archivo_equipos(texto)
        unido = "\n".join(parseo["errores"])
        self.assertIn("duplicado 'Juan'", unido)
        self.assertIn("no tiene jugadores", unido)
        self.assertIn("equipo duplicado", unido.lower())

    def test_archivo_vacio(self):
        parseo = parsear_archivo_equipos("  \n\n ")
        self.assertTrue(parseo["errores"])
        self.assertEqual(parseo["equipos"], [])

    def test_nombre_invalido(self):
        parseo = parsear_archivo_equipos("###\nJugador\n")
        self.assertTrue(parseo["errores"])


class TestEquiposYJugadores(unittest.TestCase):
    def setUp(self):
        self.t = crear_torneo(4, 2)

    def test_agregar_y_renombrar(self):
        eq = agregar_equipo(self.t, "Nuevo", ["Uno", "Dos"])
        self.assertEqual(len(eq["jugadores"]), 2)
        renombrar_equipo(self.t, eq["id"], "Renombrado")
        self.assertEqual(equipo_por_id(self.t, eq["id"])["nombre"], "Renombrado")
        with self.assertRaises(ErrorTorneo):
            agregar_equipo(self.t, "renombrado", ["Alguien"])
        j = agregar_jugador(self.t, eq["id"], "Tres")
        renombrar_jugador(self.t, j["id"], "Tres bis")
        self.assertEqual(equipo_por_id(self.t, eq["id"])["jugadores"][-1]["nombre"], "Tres bis")
        with self.assertRaises(ErrorTorneo):
            agregar_jugador(self.t, eq["id"], "uno")

    def test_no_quitar_jugador_referenciado(self):
        t = crear_torneo(4, 3)
        sortear_grupos(t, [4], rng=random.Random(0))
        grupo = t["grupos"][0]
        a, b = [equipo_por_id(t, eid) for eid in grupo["equipos"][:2]]
        cargar_grupo(t, grupo["nombre"], a, b, 1, 0,
                     goles_local=[{"jugador": jugador(a, 0), "cantidad": 1}],
                     arquero_local=jugador(a, 2))
        with self.assertRaises(ErrorTorneo):
            quitar_jugador(t, jugador(a, 0))  # goleador
        with self.assertRaises(ErrorTorneo):
            quitar_jugador(t, jugador(a, 2))  # arquero
        quitar_jugador(t, jugador(a, 1))  # no referenciado
        self.assertEqual(len(equipo_por_id(t, a["id"])["jugadores"]), 2)

    def test_no_eliminar_equipo_con_partidos(self):
        t = crear_torneo(4, 2)
        sortear_grupos(t, [4], rng=random.Random(0))
        grupo = t["grupos"][0]
        a, b = [equipo_por_id(t, eid) for eid in grupo["equipos"][:2]]
        cargar_grupo(t, grupo["nombre"], a, b, 1, 0)
        with self.assertRaises(ErrorTorneo):
            eliminar_equipo(t, a["id"])
        extra = agregar_equipo(t, "Sin grupo", ["Solo"])
        eliminar_equipo(t, extra["id"])
        self.assertIsNone(equipo_por_id(t, extra["id"]))


class TestGrupos(unittest.TestCase):
    def test_sorteo_10_en_4_3_3(self):
        t = crear_torneo(10, 1)
        grupos = sortear_grupos(t, [4, 3, 3], rng=random.Random(42))
        self.assertEqual([len(g["equipos"]) for g in grupos], [4, 3, 3])
        todos = [eid for g in grupos for eid in g["equipos"]]
        self.assertEqual(len(todos), 10)
        self.assertEqual(set(todos), {e["id"] for e in t["equipos"]})

    def test_tamanos_invalidos(self):
        t = crear_torneo(8, 1)
        with self.assertRaises(ErrorTorneo):
            sortear_grupos(t, [4, 3])
        with self.assertRaises(ErrorTorneo):
            sortear_grupos(t, [1, 7])

    def test_no_resortear_con_partidos(self):
        t = crear_torneo(4, 1)
        sortear_grupos(t, [4], rng=random.Random(0))
        g = t["grupos"][0]
        a, b = [equipo_por_id(t, eid) for eid in g["equipos"][:2]]
        cargar_grupo(t, g["nombre"], a, b, 1, 0)
        with self.assertRaises(ErrorTorneo):
            sortear_grupos(t, [4], rng=random.Random(0))

    def test_mover_equipo(self):
        t = crear_torneo(6, 1)
        sortear_grupos(t, [3, 3], rng=random.Random(0))
        mover = t["grupos"][0]["equipos"][0]
        mover_equipo_grupo(t, mover, t["grupos"][1]["nombre"])
        self.assertEqual([len(g["equipos"]) for g in t["grupos"]], [2, 4])
        self.assertIn(mover, t["grupos"][1]["equipos"])

    def test_cruces_pendientes_solo_ida(self):
        t = crear_torneo(4, 1)
        sortear_grupos(t, [4], rng=random.Random(0))
        nombre_g = t["grupos"][0]["nombre"]
        self.assertEqual(len(cruces_pendientes_grupo(t, nombre_g)), 6)
        a, b = [equipo_por_id(t, eid) for eid in t["grupos"][0]["equipos"][:2]]
        cargar_grupo(t, nombre_g, a, b, 1, 0)
        self.assertEqual(len(cruces_pendientes_grupo(t, nombre_g)), 5)
        with self.assertRaises(ErrorTorneo):
            cargar_grupo(t, nombre_g, b, a, 1, 0)  # repetido en cualquier orden


class TestPartidosYTablas(unittest.TestCase):
    def setUp(self):
        self.t = crear_torneo(4, 3)
        sortear_grupos(self.t, [4], rng=random.Random(0))
        self.g = self.t["grupos"][0]["nombre"]
        self.equipos = [equipo_por_id(self.t, eid) for eid in self.t["grupos"][0]["equipos"]]

    def test_3_1_suma_puntos_y_goles(self):
        a, b = self.equipos[0], self.equipos[1]
        cargar_grupo(self.t, self.g, a, b, 3, 1,
                     goles_local=[{"jugador": jugador(a, 0), "cantidad": 2},
                                  {"jugador": jugador(a, 1), "cantidad": 1}],
                     goles_visitante=[{"jugador": jugador(b, 0), "cantidad": 1}])
        tabla = {f["equipo"]: f for f in tabla_grupo(self.t, self.g)}
        self.assertEqual(tabla[a["id"]]["pts"], 3)
        self.assertEqual(tabla[a["id"]]["g"], 1)
        self.assertEqual(tabla[a["id"]]["gf"], 3)
        self.assertEqual(tabla[a["id"]]["gc"], 1)
        self.assertEqual(tabla[a["id"]]["dg"], 2)
        self.assertEqual(tabla[b["id"]]["pts"], 0)
        self.assertEqual(tabla[b["id"]]["p"], 1)
        self.assertEqual(tabla[b["id"]]["gf"], 1)
        self.assertEqual(tabla[b["id"]]["gc"], 3)
        self.assertEqual(tabla[b["id"]]["dg"], -2)

    def test_2_2_sin_penales_reparte_1_y_1(self):
        a, b = self.equipos[0], self.equipos[1]
        cargar_grupo(self.t, self.g, a, b, 2, 2,
                     goles_local=[{"jugador": jugador(a, 0), "cantidad": 2}],
                     goles_visitante=[{"jugador": jugador(b, 0), "cantidad": 2}])
        tabla = {f["equipo"]: f for f in tabla_grupo(self.t, self.g)}
        self.assertEqual(tabla[a["id"]]["pts"], 1)
        self.assertEqual(tabla[b["id"]]["pts"], 1)
        self.assertEqual(tabla[a["id"]]["gp"], 0)
        self.assertEqual(tabla[a["id"]]["pp"], 0)
        self.assertEqual(tabla[b["id"]]["gp"], 0)
        self.assertEqual(tabla[b["id"]]["pp"], 0)
        self.assertEqual(tabla[a["id"]]["dg"], 0)
        self.assertEqual(tabla[b["id"]]["dg"], 0)

    def test_2_2_con_penales_reparte_2_y_1(self):
        a, b = self.equipos[0], self.equipos[1]
        cargar_grupo(self.t, self.g, a, b, 2, 2, penales_eq=a,
                     goles_local=[{"jugador": jugador(a, 0), "cantidad": 2}],
                     goles_visitante=[{"jugador": jugador(b, 0), "cantidad": 2}])
        tabla = {f["equipo"]: f for f in tabla_grupo(self.t, self.g)}
        self.assertEqual(tabla[a["id"]]["pts"], 2)
        self.assertEqual(tabla[a["id"]]["gp"], 1)
        self.assertEqual(tabla[b["id"]]["pts"], 1)
        self.assertEqual(tabla[b["id"]]["pp"], 1)
        self.assertEqual(tabla[a["id"]]["gf"], 2)
        self.assertEqual(tabla[a["id"]]["gc"], 2)
        self.assertEqual(tabla[a["id"]]["dg"], 0)
        self.assertEqual(tabla[a["id"]]["p"], 0)
        self.assertEqual(tabla[b["id"]]["p"], 0)

    def test_validacion_goleadores(self):
        a, b = self.equipos[0], self.equipos[1]
        with self.assertRaises(ErrorTorneo):
            cargar_grupo(self.t, self.g, a, b, 3, 1,
                         goles_local=[{"jugador": jugador(a, 0), "cantidad": 4}])
        # Sin goleadores del perdedor: el gol en contra queda sin autor
        cargar_grupo(self.t, self.g, a, b, 3, 1,
                     goles_local=[{"jugador": jugador(a, 0), "cantidad": 3}])
        self.assertEqual(len(self.t["partidos"]), 1)
        c, d = self.equipos[2], self.equipos[3]
        with self.assertRaises(ErrorTorneo):
            cargar_grupo(self.t, self.g, c, d, 1, 0,
                         goles_local=[{"jugador": jugador(a, 0), "cantidad": 1}])  # jugador de otro equipo
        with self.assertRaises(ErrorTorneo):
            cargar_grupo(self.t, self.g, c, d, 1, 0,
                         goles_local=[{"jugador": jugador(c, 0), "cantidad": 1},
                                      {"jugador": jugador(c, 0), "cantidad": 1}])

    def test_validacion_arquero(self):
        a, b = self.equipos[0], self.equipos[1]
        with self.assertRaises(ErrorTorneo):
            cargar_grupo(self.t, self.g, a, b, 1, 0, arquero_local=jugador(b, 0))
        with self.assertRaises(ErrorTorneo):
            registrar_resultado_grupo(
                self.t, self.g, a["id"], b["id"], 1, 0, [], [],
                jugador(a, 0), None, None,
            )
        with self.assertRaises(ErrorTorneo):
            registrar_resultado_grupo(
                self.t, self.g, a["id"], b["id"], 1, 0, [], [],
                "", jugador(b, 0), None,
            )

    def test_penales_no_permitidos_si_no_empatan(self):
        a, b = self.equipos[0], self.equipos[1]
        with self.assertRaises(ErrorTorneo):
            cargar_grupo(self.t, self.g, a, b, 2, 1, penales_eq=a)

    def test_tabla_orden_puntos_dg_gf(self):
        a, b, c, d = self.equipos
        cargar_grupo(self.t, self.g, a, b, 2, 0)
        cargar_grupo(self.t, self.g, c, d, 1, 0)
        cargar_grupo(self.t, self.g, a, c, 0, 1)
        cargar_grupo(self.t, self.g, b, d, 3, 0)
        # a:3pts +2 (2-0,0-1) = 3pts dg+1 gf2; c:6pts dg+2 gf2; b:3pts dg+1 gf3; d:0
        orden = [f["equipo"] for f in tabla_grupo(self.t, self.g)]
        self.assertEqual(orden, [c["id"], b["id"], a["id"], d["id"]])

    def test_enfrentamiento_directo_desempata(self):
        # Renombramos para que el orden alfabético no coincida con el directo.
        a, b, c, d = self.equipos
        renombrar_equipo(self.t, a["id"], "Zeta")
        renombrar_equipo(self.t, b["id"], "Alfa")
        renombrar_equipo(self.t, c["id"], "Bravo")
        renombrar_equipo(self.t, d["id"], "Delta")
        # Tres equipos con 6 puntos: Bravo queda primero por DG; Zeta y Alfa
        # quedan igualados en Pts, DG y GF, y el duelo directo gana Zeta.
        cargar_grupo(self.t, self.g, "Bravo", "Zeta", 1, 0)
        cargar_grupo(self.t, self.g, "Zeta", "Alfa", 1, 0)
        cargar_grupo(self.t, self.g, "Alfa", "Bravo", 1, 0)
        cargar_grupo(self.t, self.g, "Bravo", "Delta", 5, 0)
        cargar_grupo(self.t, self.g, "Zeta", "Delta", 1, 0)
        cargar_grupo(self.t, self.g, "Alfa", "Delta", 1, 0)
        tabla = tabla_grupo(self.t, self.g)
        orden = [f["nombre"] for f in tabla]
        self.assertEqual(orden, ["Bravo", "Zeta", "Alfa", "Delta"])
        self.assertEqual(tabla[1]["pts"], 6)
        self.assertEqual(tabla[2]["pts"], 6)
        self.assertEqual(tabla[1]["dg"], tabla[2]["dg"])
        self.assertEqual(tabla[1]["gf"], tabla[2]["gf"])

    def test_borrar_resultado_grupo_libera_cruce(self):
        a, b = self.equipos[0], self.equipos[1]
        p = cargar_grupo(self.t, self.g, a, b, 1, 0)
        borrar_resultado_partido(self.t, p["id"])
        self.assertEqual(len(cruces_pendientes_grupo(self.t, self.g)), 6)
        self.assertEqual(tabla_grupo(self.t, self.g)[0]["pts"], 0)

    def test_editar_resultado_grupo_recalcula(self):
        a, b = self.equipos[0], self.equipos[1]
        p = cargar_grupo(self.t, self.g, a, b, 1, 0)
        editar_resultado_partido(self.t, p["id"], 0, 1, [], [], jugador(a, 0), jugador(b, 0), None)
        tabla = {f["equipo"]: f for f in tabla_grupo(self.t, self.g)}
        self.assertEqual(tabla[a["id"]]["pts"], 0)
        self.assertEqual(tabla[b["id"]]["pts"], 3)

    def test_goleadores_y_arqueros(self):
        t = crear_torneo(4, 3)
        sortear_grupos(t, [4], rng=random.Random(0))
        g = t["grupos"][0]["nombre"]
        ids = {e["nombre"]: e for e in t["equipos"]}
        A, B, C, D = ids["Equipo 1"], ids["Equipo 2"], ids["Equipo 3"], ids["Equipo 4"]
        cargar_grupo(t, g, A, B, 3, 1,
                     goles_local=[{"jugador": jugador(A, 0), "cantidad": 2},
                                  {"jugador": jugador(A, 1), "cantidad": 1}],
                     goles_visitante=[{"jugador": jugador(B, 1), "cantidad": 1}],
                     arquero_local=jugador(A, 2), arquero_visitante=jugador(B, 2))
        cargar_grupo(t, g, C, D, 2, 0,
                     goles_local=[{"jugador": jugador(C, 0), "cantidad": 2}],
                     arquero_local=jugador(C, 2), arquero_visitante=jugador(D, 2))
        p = cargar_grupo(t, g, A, C, 1, 1, penales_eq=A,
                         goles_local=[{"jugador": jugador(A, 0), "cantidad": 1}],
                         goles_visitante=[{"jugador": jugador(C, 0), "cantidad": 1}],
                         arquero_local=jugador(A, 2), arquero_visitante=jugador(C, 2))
        self.assertTrue(p["jugado"])
        goleadores = tabla_goleadores(t)
        self.assertEqual(goleadores[0]["nombre"], "Jugador 1-1")
        self.assertEqual(goleadores[0]["goles"], 3)
        self.assertEqual(goleadores[0]["pj"], 2)  # PJ de su equipo
        self.assertTrue(all(f["goles"] > 0 for f in goleadores))

        arq_gec = tabla_arqueros(t, "gec")
        self.assertEqual([f["nombre"] for f in arq_gec], ["Jugador 3-3", "Jugador 1-3", "Jugador 4-3", "Jugador 2-3"])
        self.assertEqual([f["gec"] for f in arq_gec], [1, 2, 2, 3])
        self.assertEqual(arq_gec[0]["pj"], 2)
        arq_prom = tabla_arqueros(t, "promedio")
        self.assertEqual([f["nombre"] for f in arq_prom], ["Jugador 3-3", "Jugador 1-3", "Jugador 4-3", "Jugador 2-3"])
        self.assertAlmostEqual(arq_prom[0]["promedio"], 0.5)
        self.assertAlmostEqual(arq_prom[1]["promedio"], 1.0)
        self.assertAlmostEqual(arq_prom[2]["promedio"], 2.0)
        self.assertAlmostEqual(arq_prom[3]["promedio"], 3.0)


class TestClasificadosYLLave(unittest.TestCase):
    def test_finalizar_y_clasificados_potencia_de_dos(self):
        t = crear_torneo(8, 1)
        sortear_grupos(t, [4, 4], rng=random.Random(0))
        with self.assertRaises(ErrorTorneo):
            establecer_clasificados(t, [e["id"] for e in t["equipos"][:4]])
        finalizar_fase_grupos(t)
        ids = [e["id"] for e in t["equipos"]]
        with self.assertRaises(ErrorTorneo):
            establecer_clasificados(t, ids[:6])
        with self.assertRaises(ErrorTorneo):
            establecer_clasificados(t, ids[:2])
        with self.assertRaises(ErrorTorneo):
            establecer_clasificados(t, ids[:4] + [ids[0]])
        establecer_clasificados(t, ids[:4])
        self.assertEqual(t["clasificados"], ids[:4])

    def test_sugerencia_orden_clasificados(self):
        t = crear_torneo(8, 1)
        sortear_grupos(t, [4, 4], rng=random.Random(5))
        g1, g2 = t["grupos"][0]["nombre"], t["grupos"][1]["nombre"]
        # Usamos los equipos tal como quedaron sorteados: el local del primer cruce gana todo
        for g in t["grupos"]:
            a, b, c, d = [equipo_por_id(t, eid) for eid in g["equipos"]]
            cargar_grupo(t, g["nombre"], a, b, 2, 0)
            cargar_grupo(t, g["nombre"], a, c, 2, 0)
            cargar_grupo(t, g["nombre"], a, d, 2, 0)
            cargar_grupo(t, g["nombre"], b, c, 1, 0)
            cargar_grupo(t, g["nombre"], b, d, 1, 0)
            cargar_grupo(t, g["nombre"], c, d, 1, 0)
        finalizar_fase_grupos(t)
        primeros = [tabla_grupo(t, g["nombre"])[0]["equipo"] for g in t["grupos"]]
        segundos = [tabla_grupo(t, g["nombre"])[1]["equipo"] for g in t["grupos"]]
        sugerido = sugerir_orden_clasificados(t, primeros + segundos)
        self.assertEqual(set(sugerido[:2]), set(primeros))
        self.assertEqual(set(sugerido[2:]), set(segundos))
        # Sugerencia determinista: a igualdad de posición y estadísticas, alfabética
        self.assertEqual(sugerido, sorted(primeros + segundos, key=lambda eid: (
            (0 if eid in primeros else 2), nombre_equipo(t, eid).casefold(), eid)))

    def test_llave_balanceada_8(self):
        t = torneo_listo_para_llave(8)
        generar_llave(t)
        primera = t["llave"]["rondas"][0]["partidos"]
        self.assertEqual(len(primera), 4)
        clasificados = t["clasificados"]
        top4 = set(clasificados[:4])
        for pid in primera:
            p = partido_por_id(t, pid)
            self.assertFalse(p["jugado"])
            self.assertEqual(len({p["local"], p["visitante"]}), 2)
            self.assertEqual(len(top4 & {p["local"], p["visitante"]}), 1)
        usados = [eid for pid in primera for eid in (partido_por_id(t, pid)["local"], partido_por_id(t, pid)["visitante"])]
        self.assertEqual(set(usados), set(clasificados))
        self.assertEqual(len(t["partidos"]), 4 + 2 + 1)

    def test_llave_evita_mismo_grupo(self):
        t = torneo_listo_para_llave(8)
        ids = t["clasificados"]
        # Forzamos grupos con seeds {1,4,5,8} y {2,3,6,7}
        t["grupos"] = [
            {"nombre": "Grupo A", "equipos": [ids[0], ids[3], ids[4], ids[7]]},
            {"nombre": "Grupo B", "equipos": [ids[1], ids[2], ids[5], ids[6]]},
        ]
        generar_llave(t)
        grupo_de = {}
        for g in t["grupos"]:
            for eid in g["equipos"]:
                grupo_de[eid] = g["nombre"]
        primera = [partido_por_id(t, pid) for pid in t["llave"]["rondas"][0]["partidos"]]
        self.assertTrue(all(grupo_de[p["local"]] != grupo_de[p["visitante"]] for p in primera))
        top4 = set(ids[:4])
        self.assertTrue(all(len(top4 & {p["local"], p["visitante"]}) == 1 for p in primera))

    def test_avance_automatico_y_campeon(self):
        t = torneo_listo_para_llave(4)
        generar_llave(t)
        s1, s2 = t["llave"]["rondas"][0]["partidos"]
        p1, p2 = partido_por_id(t, s1), partido_por_id(t, s2)
        final_id = t["llave"]["rondas"][1]["partidos"][0]
        final = partido_por_id(t, final_id)
        self.assertIsNone(final["local"])
        a, b = p1["local"], p1["visitante"]
        c, d = p2["local"], p2["visitante"]
        eq_a, eq_b, eq_c, eq_d = [equipo_por_id(t, x) for x in (a, b, c, d)]
        editar_resultado_partido(t, s1, 2, 1, [], [], jugador(eq_a), jugador(eq_b), None)
        final = partido_por_id(t, final_id)
        self.assertEqual(final["local"], a)
        self.assertIsNone(final["visitante"])
        editar_resultado_partido(t, s2, 1, 1, [], [], jugador(eq_c), jugador(eq_d), d)  # gana d por penales
        final = partido_por_id(t, final_id)
        self.assertEqual(final["visitante"], d)
        with self.assertRaises(ErrorTorneo):
            editar_resultado_partido(t, final_id, 1, 1, [], [], jugador(eq_a), jugador(eq_d), None)
        editar_resultado_partido(t, final_id, 0, 1, [], [], jugador(eq_a), jugador(eq_d), None)
        self.assertEqual(campeon(t), d)
        self.assertEqual(t["estado"]["fase"], "finalizado")

    def test_impacto_al_cambiar_ganador_ya_avanzado(self):
        t = torneo_listo_para_llave(4)
        generar_llave(t)
        s1, s2 = t["llave"]["rondas"][0]["partidos"]
        p1, p2 = partido_por_id(t, s1), partido_por_id(t, s2)
        final_id = t["llave"]["rondas"][1]["partidos"][0]
        a, b = p1["local"], p1["visitante"]
        c, d = p2["local"], p2["visitante"]
        eq_a, eq_b, eq_c, eq_d = [equipo_por_id(t, x) for x in (a, b, c, d)]
        editar_resultado_partido(t, s1, 2, 1, [], [], jugador(eq_a), jugador(eq_b), None)
        editar_resultado_partido(t, s2, 2, 0, [], [], jugador(eq_c), jugador(eq_d), None)
        editar_resultado_partido(t, final_id, 1, 0, [], [], jugador(eq_a), jugador(eq_c), None, forzar=True)
        self.assertEqual(campeon(t), a)
        # Cambiar solo el marcador sin cambiar el ganador no pide confirmación
        editar_resultado_partido(t, s1, 3, 1, [], [], jugador(eq_a), jugador(eq_b), None)
        self.assertEqual(partido_por_id(t, final_id)["jugado"], True)
        # Cambiar el ganador de la semifinal sí afecta la final ya jugada
        estado_antes = __import__("copy").deepcopy(t)
        with self.assertRaises(ImpactoPendiente) as ctx:
            editar_resultado_partido(t, s1, 1, 2, [], [], jugador(eq_a), jugador(eq_b), None)
        self.assertEqual(ctx.exception.partidos, [final_id])
        self.assertEqual(t, estado_antes)  # no se modificó nada
        editar_resultado_partido(t, s1, 1, 2, [], [], jugador(eq_a), jugador(eq_b), None, forzar=True)
        final = partido_por_id(t, final_id)
        self.assertFalse(final["jugado"])
        self.assertEqual(final["local"], b)
        self.assertIsNone(campeon(t))
        self.assertEqual(t["estado"]["fase"], "llave")

    def test_borrar_resultado_llave_con_impacto(self):
        t = torneo_listo_para_llave(4)
        generar_llave(t)
        s1, s2 = t["llave"]["rondas"][0]["partidos"]
        p1, p2 = partido_por_id(t, s1), partido_por_id(t, s2)
        final_id = t["llave"]["rondas"][1]["partidos"][0]
        a, b, c, d = p1["local"], p1["visitante"], p2["local"], p2["visitante"]
        eq_a, eq_b, eq_c, eq_d = [equipo_por_id(t, x) for x in (a, b, c, d)]
        editar_resultado_partido(t, s1, 2, 0, [], [], jugador(eq_a), jugador(eq_b), None)
        editar_resultado_partido(t, s2, 2, 0, [], [], jugador(eq_c), jugador(eq_d), None)
        editar_resultado_partido(t, final_id, 2, 0, [], [], jugador(eq_a), jugador(eq_c), None)
        with self.assertRaises(ImpactoPendiente) as ctx:
            borrar_resultado_partido(t, s1)
        self.assertEqual(ctx.exception.partidos, [final_id])
        borrar_resultado_partido(t, s1, forzar=True)
        self.assertFalse(partido_por_id(t, final_id)["jugado"])
        self.assertIsNone(partido_por_id(t, final_id)["local"])
        self.assertFalse(partido_por_id(t, s1)["jugado"])

    def test_ajustar_cruces_solo_antes_de_jugar(self):
        t = torneo_listo_para_llave(4)
        generar_llave(t)
        r0 = t["llave"]["rondas"][0]["partidos"]
        p1, p2 = partido_por_id(t, r0[0]), partido_por_id(t, r0[1])
        # Intercambiar visitantes
        nuevos = [(p1["local"], p2["visitante"]), (p2["local"], p1["visitante"])]
        ajustar_cruces_primera_ronda(t, nuevos)
        p1, p2 = partido_por_id(t, r0[0]), partido_por_id(t, r0[1])
        self.assertEqual((p1["visitante"], p2["visitante"]), (nuevos[0][1], nuevos[1][1]))
        # Validación de duplicados
        with self.assertRaises(ErrorTorneo):
            ajustar_cruces_primera_ronda(t, [(p1["local"], p1["visitante"]), (p1["local"], p2["visitante"])])
        # Con un partido jugado ya no se puede ajustar
        a = equipo_por_id(t, p1["local"])
        b = equipo_por_id(t, p1["visitante"])
        editar_resultado_partido(t, r0[0], 1, 0, [], [], jugador(a), jugador(b), None)
        with self.assertRaises(ErrorTorneo):
            ajustar_cruces_primera_ronda(t, [(p1["local"], p1["visitante"]), (p2["local"], p2["visitante"])])

    def test_llave_requiere_validaciones_de_resultado(self):
        t = torneo_listo_para_llave(4)
        generar_llave(t)
        s1 = t["llave"]["rondas"][0]["partidos"][0]
        p = partido_por_id(t, s1)
        a, b = equipo_por_id(t, p["local"]), equipo_por_id(t, p["visitante"])
        with self.assertRaises(ErrorTorneo):
            editar_resultado_partido(t, s1, 1, 1, [], [], jugador(a), jugador(b), None)  # falta penales
        with self.assertRaises(ErrorTorneo):
            editar_resultado_partido(t, s1, 1, 0, [{"jugador": jugador(b), "cantidad": 1}], [], jugador(a), jugador(b), None)
        with self.assertRaises(ErrorTorneo):
            editar_resultado_partido(t, s1, 1, 0, [], [], jugador(a), jugador(a), None)


if __name__ == "__main__":
    unittest.main()
