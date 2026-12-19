import json
import tempfile
import unittest
from pathlib import Path

from torneo.logica import importar_equipos_parseados, sortear_grupos
from torneo.modelo import ErrorTorneo, nuevo_torneo
from torneo.persistencia import GestorArchivos, NOMBRE_RESPALDO, NOMBRE_TRABAJO, leer_estado_trabajo


def torneo_base():
    t = nuevo_torneo("Torneo persistente")
    equipos = [
        {"nombre": f"Equipo {i}", "jugadores": [f"Jugador {i}-1", f"Jugador {i}-2"]}
        for i in range(1, 5)
    ]
    importar_equipos_parseados(t, equipos)
    sortear_grupos(t, [4], rng=__import__("random").Random(0))
    return t


class TestPersistencia(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.ruta_admin = self.dir / "torneo_admin.json"
        self.ruta_admin.write_text(json.dumps(torneo_base(), ensure_ascii=False), encoding="utf-8")
        self.gestor = GestorArchivos(self.dir / "datos")

    def tearDown(self):
        self.tmp.cleanup()

    def test_importar_crea_trabajo_sin_cambios(self):
        t = self.gestor.importar_admin(self.ruta_admin)
        self.assertEqual(len(t["equipos"]), 4)
        self.assertTrue(self.gestor.ruta_trabajo.exists())
        self.assertFalse(self.gestor.dirty)
        estado = leer_estado_trabajo(self.dir / "datos")
        self.assertTrue(estado["hay_trabajo"])
        self.assertFalse(estado["cambios_sin_exportar"])
        self.assertEqual(estado["ruta_admin"], str(self.ruta_admin.resolve()))

    def test_guardado_automatico_y_respaldo(self):
        t = self.gestor.importar_admin(self.ruta_admin)
        importar_equipos_parseados(t, [{"nombre": "Nuevo", "jugadores": ["A"]}])
        self.gestor.guardar_cambio(t)
        self.assertTrue(self.gestor.dirty)
        self.assertTrue(self.gestor.ruta_trabajo.exists())
        self.assertTrue(self.gestor.ruta_respaldo.exists())
        # El respaldo conserva el estado anterior (4 equipos)
        respaldo = json.loads(self.gestor.ruta_respaldo.read_text(encoding="utf-8"))
        self.assertEqual(len(respaldo["torneo"]["equipos"]), 4)
        # El principal tiene el estado nuevo (5 equipos)
        principal = json.loads(self.gestor.ruta_trabajo.read_text(encoding="utf-8"))
        self.assertEqual(len(principal["torneo"]["equipos"]), 5)
        self.assertTrue(principal["meta"]["cambios_sin_exportar"])

    def test_recuperar_tras_caida(self):
        t = self.gestor.importar_admin(self.ruta_admin)
        importar_equipos_parseados(t, [{"nombre": "Nuevo", "jugadores": ["A"]}])
        self.gestor.guardar_cambio(t)
        # Simulamos cierre brusco: instancia nueva del gestor
        otro = GestorArchivos(self.dir / "datos")
        estado = otro.leer_estado()
        self.assertTrue(estado["hay_trabajo"])
        self.assertTrue(estado["cambios_sin_exportar"])
        recuperado = otro.cargar_trabajo()
        self.assertEqual(len(recuperado["equipos"]), 5)
        self.assertTrue(otro.dirty)
        self.assertEqual(otro.ruta_admin, str(self.ruta_admin.resolve()))

    def test_recuperar_desde_respaldo_si_principal_corrupto(self):
        t = self.gestor.importar_admin(self.ruta_admin)
        importar_equipos_parseados(t, [{"nombre": "Nuevo", "jugadores": ["A"]}])
        self.gestor.guardar_cambio(t)  # respaldo = importado (4 equipos)
        # Corrompemos el principal como si un corte lo hubiera dañado
        self.gestor.ruta_trabajo.write_text("{ esto no es json", encoding="utf-8")
        otro = GestorArchivos(self.dir / "datos")
        recuperado = otro.cargar_trabajo()
        self.assertEqual(len(recuperado["equipos"]), 4)
        self.assertEqual(otro.ultimo_origen, "respaldo")

    def test_exportar_actualiza_admin_y_limpia_cambios(self):
        t = self.gestor.importar_admin(self.ruta_admin)
        importar_equipos_parseados(t, [{"nombre": "Nuevo", "jugadores": ["A"]}])
        self.gestor.guardar_cambio(t)
        self.assertTrue(self.gestor.tiene_cambios_sin_exportar())
        destino = self.dir / "exportado"
        ruta = self.gestor.exportar(destino)
        self.assertTrue(ruta.endswith(".json"))
        self.assertFalse(self.gestor.dirty)
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
        self.assertEqual(len(datos["equipos"]), 5)
        self.assertEqual(datos["nombre"], "Torneo persistente")
        estado = leer_estado_trabajo(self.dir / "datos")
        self.assertFalse(estado["cambios_sin_exportar"])
        # El respaldo conserva el estado anterior del archivo de trabajo
        respaldo = json.loads(self.gestor.ruta_respaldo.read_text(encoding="utf-8"))
        self.assertTrue(respaldo["meta"]["cambios_sin_exportar"])

    def test_crear_nuevo_y_exportar(self):
        t = self.gestor.crear_nuevo("Otro torneo")
        self.assertEqual(t["equipos"], [])
        self.assertTrue(self.gestor.dirty)
        self.assertTrue(self.gestor.tiene_cambios_sin_exportar())
        self.gestor.exportar(self.dir / "nuevo.json")
        self.assertFalse(self.gestor.dirty)
        datos = json.loads((self.dir / "nuevo.json").read_text(encoding="utf-8"))
        self.assertEqual(datos["nombre"], "Otro torneo")

    def test_importar_json_invalido(self):
        malo = self.dir / "malo.json"
        malo.write_text("{no es json", encoding="utf-8")
        with self.assertRaises(ErrorTorneo):
            self.gestor.importar_admin(malo)
        malo.write_text(json.dumps({"equipos": "no"}), encoding="utf-8")
        with self.assertRaises(ErrorTorneo):
            self.gestor.importar_admin(malo)

    def test_no_queda_temporal_huerfano(self):
        t = self.gestor.importar_admin(self.ruta_admin)
        importar_equipos_parseados(t, [{"nombre": "Nuevo", "jugadores": ["A"]}])
        self.gestor.guardar_cambio(t)
        archivos = [p.name for p in (self.dir / "datos").iterdir()]
        self.assertIn(NOMBRE_TRABAJO, archivos)
        self.assertIn(NOMBRE_RESPALDO, archivos)
        self.assertFalse(any(n.endswith(".tmp") for n in archivos))

    def test_estado_inicial_sin_trabajo(self):
        estado = leer_estado_trabajo(self.dir / "vacio")
        self.assertFalse(estado["hay_trabajo"])
        self.assertFalse(estado["cambios_sin_exportar"])


if __name__ == "__main__":
    unittest.main()
