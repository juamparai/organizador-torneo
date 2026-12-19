"""Persistencia: archivo de trabajo atómico, respaldo, importar y exportar."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from .modelo import ErrorTorneo, copia_torneo, nuevo_torneo, validar_torneo


FORMATO_TRABAJO = "torneo-trabajo"
NOMBRE_TRABAJO = "torneo_trabajo.json"
NOMBRE_RESPALDO = "torneo_trabajo.bak.json"


def _ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _directorio_escribible(directorio: Path) -> bool:
    try:
        directorio.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=directorio, prefix=".prueba_escritura_", delete=True):
            pass
        return True
    except OSError:
        return False


def directorio_datos() -> Path:
    """Junto al ejecutable (o al proyecto) si se puede escribir; si no, en
    %APPDATA% (Windows) o en el directorio de datos del usuario."""
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).resolve().parent
    else:
        base = Path(__file__).resolve().parent.parent
    if _directorio_escribible(base):
        return base
    if os.name == "nt":
        appdata = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        destino = Path(appdata) / "TorneoCategorias"
    else:
        xdg = os.environ.get("XDG_DATA_HOME")
        destino = (Path(xdg) if xdg else Path.home() / ".local" / "share") / "torneo-categorias"
    destino.mkdir(parents=True, exist_ok=True)
    return destino


def _escribir_bytes_atomico(ruta: Path, contenido: bytes) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fd, temporal = tempfile.mkstemp(dir=str(ruta.parent), prefix=f".{ruta.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as archivo:
            archivo.write(contenido)
            archivo.flush()
            os.fsync(archivo.fileno())
        os.replace(temporal, ruta)
        # Sincronizar el directorio ayuda a que el reemplazo sobreviva a un corte.
        try:
            if hasattr(os, "O_DIRECTORY"):
                dfd = os.open(str(ruta.parent), os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(dfd)
                finally:
                    os.close(dfd)
        except OSError:
            pass
    except Exception:
        try:
            if os.path.exists(temporal):
                os.remove(temporal)
        except OSError:
            pass
        raise


def _escribir_json_atomico(ruta: Path, datos) -> None:
    texto = json.dumps(datos, ensure_ascii=False, indent=2) + "\n"
    _escribir_bytes_atomico(ruta, texto.encode("utf-8"))


def _leer_json(ruta: Path):
    with open(ruta, "r", encoding="utf-8-sig") as archivo:
        return json.load(archivo)


class GestorArchivos:
    """Administra el archivo de trabajo, su respaldo y el archivo del administrador."""

    def __init__(self, directorio=None):
        self.directorio = Path(directorio) if directorio is not None else directorio_datos()
        self.ruta_trabajo = self.directorio / NOMBRE_TRABAJO
        self.ruta_respaldo = self.directorio / NOMBRE_RESPALDO
        self.torneo: dict | None = None
        self.dirty: bool = False
        self.ruta_admin: str | None = None
        self.exportado_en: str | None = None
        self.ultimo_origen = "principal"

    # -- lectura ------------------------------------------------------------

    def _extraer_trabajo(self, ruta: Path) -> tuple[dict, dict]:
        try:
            datos = _leer_json(ruta)
        except (OSError, json.JSONDecodeError) as exc:
            raise ErrorTorneo(f"No se pudo leer el archivo de trabajo ({ruta.name}): {exc}") from exc
        if isinstance(datos, dict) and "torneo" in datos and "meta" in datos:
            meta = datos.get("meta") if isinstance(datos.get("meta"), dict) else {}
            torneo_datos = datos.get("torneo")
        else:
            meta = {"cambios_sin_exportar": True}
            torneo_datos = datos
        torneo = validar_torneo(copia_torneo(torneo_datos))
        meta_normalizada = {
            "cambios_sin_exportar": bool(meta.get("cambios_sin_exportar", True)),
            "ruta_admin": meta.get("ruta_admin") if isinstance(meta.get("ruta_admin"), str) else None,
            "exportado_en": meta.get("exportado_en") if isinstance(meta.get("exportado_en"), str) else None,
        }
        return torneo, meta_normalizada

    def _leer_trabajo_con_respaldo(self) -> tuple[dict, dict, str]:
        errores = []
        if self.ruta_trabajo.exists():
            try:
                torneo, meta = self._extraer_trabajo(self.ruta_trabajo)
                return torneo, meta, "principal"
            except ErrorTorneo as exc:
                errores.append(str(exc))
        if self.ruta_respaldo.exists():
            try:
                torneo, meta = self._extraer_trabajo(self.ruta_respaldo)
                return torneo, meta, "respaldo"
            except ErrorTorneo as exc:
                errores.append(str(exc))
        if errores:
            raise ErrorTorneo("No se pudo recuperar el archivo de trabajo:\n" + "\n".join(errores))
        raise ErrorTorneo("No hay archivo de trabajo guardado.")

    def hay_trabajo(self) -> bool:
        return self.ruta_trabajo.exists() or self.ruta_respaldo.exists()

    def leer_estado(self) -> dict:
        """Lee el estado del archivo de trabajo sin cargarlo en la sesión."""
        if not self.hay_trabajo():
            return {"hay_trabajo": False, "cambios_sin_exportar": False, "ruta_admin": None, "error": None, "origen": None}
        try:
            _, meta, origen = self._leer_trabajo_con_respaldo()
            return {
                "hay_trabajo": True,
                "cambios_sin_exportar": meta["cambios_sin_exportar"],
                "ruta_admin": meta["ruta_admin"],
                "exportado_en": meta["exportado_en"],
                "origen": origen,
                "error": None,
            }
        except ErrorTorneo as exc:
            return {
                "hay_trabajo": False,
                "cambios_sin_exportar": False,
                "ruta_admin": None,
                "exportado_en": None,
                "origen": None,
                "error": str(exc),
            }

    # -- escritura ----------------------------------------------------------

    def _meta(self, dirty: bool) -> dict:
        return {
            "cambios_sin_exportar": bool(dirty),
            "ruta_admin": self.ruta_admin,
            "exportado_en": self.exportado_en,
        }

    def _guardar_trabajo(self, torneo: dict, meta: dict) -> None:
        self.directorio.mkdir(parents=True, exist_ok=True)
        # Respaldo del estado anterior antes de reemplazar el archivo principal.
        if self.ruta_trabajo.exists():
            try:
                anterior = self.ruta_trabajo.read_bytes()
                _escribir_bytes_atomico(self.ruta_respaldo, anterior)
            except OSError as exc:
                raise ErrorTorneo(f"No se pudo conservar el respaldo del archivo de trabajo: {exc}") from exc
        envoltura = {
            "formato": FORMATO_TRABAJO,
            "version": 1,
            "meta": meta,
            "torneo": torneo,
        }
        try:
            _escribir_json_atomico(self.ruta_trabajo, envoltura)
        except OSError as exc:
            raise ErrorTorneo(f"No se pudo guardar el archivo de trabajo: {exc}") from exc

    # -- operaciones de sesión ---------------------------------------------

    def importar_admin(self, ruta) -> dict:
        ruta = Path(ruta)
        try:
            datos = _leer_json(ruta)
        except (OSError, json.JSONDecodeError) as exc:
            raise ErrorTorneo(f"No se pudo leer el archivo JSON:\n{exc}") from exc
        torneo = validar_torneo(copia_torneo(datos))
        self.torneo = torneo
        self.dirty = False
        self.ruta_admin = str(ruta.resolve())
        self.exportado_en = _ahora()
        self._guardar_trabajo(self.torneo, self._meta(False))
        return copia_torneo(self.torneo)

    def crear_nuevo(self, nombre: str = "Torneo nuevo") -> dict:
        self.torneo = nuevo_torneo(nombre)
        self.dirty = True
        self.ruta_admin = None
        self.exportado_en = None
        self._guardar_trabajo(self.torneo, self._meta(True))
        return copia_torneo(self.torneo)

    def cargar_trabajo(self) -> dict:
        torneo, meta, origen = self._leer_trabajo_con_respaldo()
        self.torneo = torneo
        self.dirty = meta["cambios_sin_exportar"]
        self.ruta_admin = meta["ruta_admin"]
        self.exportado_en = meta["exportado_en"]
        self.ultimo_origen = origen
        return copia_torneo(self.torneo)

    def guardar_cambio(self, torneo: dict) -> None:
        """Guarda automáticamente después de cada cambio (estado sin exportar)."""
        self.torneo = copia_torneo(torneo)
        self.dirty = True
        self._guardar_trabajo(self.torneo, self._meta(True))

    def exportar(self, ruta) -> str:
        if self.torneo is None:
            raise ErrorTorneo("No hay ningún torneo abierto para exportar.")
        ruta = Path(ruta)
        if not ruta.suffix:
            ruta = ruta.with_suffix(".json")
        validado = validar_torneo(copia_torneo(self.torneo))
        try:
            _escribir_json_atomico(ruta, validado)
        except OSError as exc:
            raise ErrorTorneo(f"No se pudo exportar el torneo:\n{exc}") from exc
        self.ruta_admin = str(ruta.resolve())
        self.exportado_en = _ahora()
        self.dirty = False
        try:
            self._guardar_trabajo(self.torneo, self._meta(False))
        except ErrorTorneo:
            self.dirty = True
            raise
        return self.ruta_admin

    def tiene_cambios_sin_exportar(self) -> bool:
        if self.torneo is not None:
            return self.dirty
        return bool(self.leer_estado().get("cambios_sin_exportar"))


def leer_estado_trabajo(directorio=None) -> dict:
    return GestorArchivos(directorio).leer_estado()
