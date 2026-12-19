"""Aplicación de escritorio Tkinter: pantalla inicial, ventana principal y flujo."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from . import __version__
from .logica import descripcion_invalidados
from .modelo import ErrorTorneo, ImpactoPendiente
from .persistencia import GestorArchivos
from .ui_comun import configurar_estilos
from .ui_pestanas_analisis import EstadisticasTab, LlaveTab
from .ui_pestanas_basicas import EquiposTab, GruposTab, PartidosTab


class MarcoPrincipal(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        self.gestor = app.gestor

        cabecera = ttk.Frame(self, padding=(16, 12, 16, 8))
        cabecera.pack(fill="x")
        izq = ttk.Frame(cabecera)
        izq.pack(side="left", fill="x", expand=True)
        self.lbl_titulo = ttk.Label(izq, text="", font=("TkDefaultFont", 18, "bold"),
                                    foreground="#1f4e79")
        self.lbl_titulo.pack(anchor="w")
        self.lbl_admin = ttk.Label(izq, text="", style="Subtitulo.TLabel")
        self.lbl_admin.pack(anchor="w", pady=(2, 0))
        self.lbl_estado = ttk.Label(izq, text="", style="Estado.TLabel")
        self.lbl_estado.pack(anchor="w", pady=(4, 0))

        der = ttk.Frame(cabecera)
        der.pack(side="right", anchor="n")
        ttk.Button(der, text="Exportar torneo", style="Primario.TButton",
                   command=lambda: self.exportar()).pack(side="left")
        ttk.Button(der, text="Nuevo torneo", command=self.nuevo_torneo).pack(side="left", padx=(8, 0))

        self.cuaderno = ttk.Notebook(self)
        self.cuaderno.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.tab_equipos = EquiposTab(self.cuaderno, self)
        self.tab_grupos = GruposTab(self.cuaderno, self)
        self.tab_partidos = PartidosTab(self.cuaderno, self)
        self.tab_estadisticas = EstadisticasTab(self.cuaderno, self)
        self.tab_llave = LlaveTab(self.cuaderno, self)
        self.cuaderno.add(self.tab_equipos, text="Equipos")
        self.cuaderno.add(self.tab_grupos, text="Grupos")
        self.cuaderno.add(self.tab_partidos, text="Partidos")
        self.cuaderno.add(self.tab_estadisticas, text="Estadísticas")
        self.cuaderno.add(self.tab_llave, text="Llave")
        self.tabs = [
            self.tab_equipos, self.tab_grupos, self.tab_partidos,
            self.tab_estadisticas, self.tab_llave,
        ]
        self.cuaderno.bind("<<NotebookTabChanged>>", self._al_cambiar_pestana)

    @property
    def torneo(self) -> dict:
        return self.app.torneo

    def _al_cambiar_pestana(self, _event=None):
        try:
            indice = self.cuaderno.index(self.cuaderno.select())
            if 0 <= indice < len(self.tabs):
                self.tabs[indice].refrescar()
        except (tk.TclError, IndexError):
            pass

    def refrescar_todo(self):
        torneo = self.torneo
        self.lbl_titulo.configure(text=torneo.get("nombre", "Torneo"))
        if self.gestor.dirty:
            self.lbl_estado.configure(text="● Cambios sin exportar", style="Aviso.TLabel")
        else:
            self.lbl_estado.configure(text="● Torneo exportado (sin cambios pendientes)", style="Exito.TLabel")
        if self.gestor.ruta_admin:
            self.lbl_admin.configure(text=f"Archivo del administrador: {self.gestor.ruta_admin}")
        else:
            self.lbl_admin.configure(text="Este torneo todavía no fue exportado.")
        for tab in self.tabs:
            tab.refrescar()

    # -- edición con guardado automático ------------------------------------

    def aplicar_cambio(self, accion, *args, **kwargs):
        """Ejecuta una operación de lógica, avisa impacto si corresponde,
        guarda automáticamente y refresca la interfaz."""
        try:
            resultado = accion(self.torneo, *args, **kwargs)
        except ImpactoPendiente as exc:
            detalle = descripcion_invalidados(self.torneo, exc.partidos)
            mensaje = (
                "La edición cambia el avance de la llave y afecta partidos ya jugados.\n\n"
                f"Partidos que se invalidarán:\n{detalle}\n\n"
                "¿Deseas continuar? Los resultados de esos partidos se borrarán."
            )
            if not messagebox.askyesno("Impacto en la llave", mensaje, icon="warning", parent=self):
                return None
            try:
                resultado = accion(self.torneo, *args, forzar=True, **kwargs)
            except ErrorTorneo as exc2:
                messagebox.showwarning("No se pudo aplicar", str(exc2), parent=self)
                return None
        except ErrorTorneo as exc:
            messagebox.showwarning("No se pudo aplicar", str(exc), parent=self)
            return None
        try:
            self.gestor.guardar_cambio(self.torneo)
        except ErrorTorneo as exc:
            messagebox.showerror(
                "Error al guardar",
                f"El cambio se aplicó en pantalla pero no se pudo guardar:\n{exc}",
                parent=self,
            )
        self.refrescar_todo()
        return resultado

    # -- archivo del administrador ------------------------------------------

    def exportar(self, silencioso: bool = False) -> bool:
        torneo = self.torneo
        sugerido = Path(self.gestor.ruta_admin).name if self.gestor.ruta_admin else "torneo.json"
        opciones = {
            "parent": self,
            "title": "Exportar torneo a JSON",
            "defaultextension": ".json",
            "filetypes": [("Torneo JSON", "*.json"), ("Todos los archivos", "*.*")],
            "initialfile": sugerido,
        }
        if self.gestor.ruta_admin:
            opciones["initialdir"] = str(Path(self.gestor.ruta_admin).parent)
        ruta = filedialog.asksaveasfilename(**opciones)
        if not ruta:
            return False
        try:
            ruta_final = self.gestor.exportar(ruta)
        except ErrorTorneo as exc:
            messagebox.showerror("No se pudo exportar", str(exc), parent=self)
            return False
        self.refrescar_todo()
        if not silencioso:
            messagebox.showinfo(
                "Torneo exportado",
                f"El torneo se exportó correctamente:\n{ruta_final}",
                parent=self,
            )
        return True

    def nuevo_torneo(self):
        if self.gestor.dirty:
            if not messagebox.askyesno(
                "Nuevo torneo",
                "El torneo actual tiene cambios sin exportar.\n\n"
                "Para crear uno nuevo primero debes exportarlo. ¿Exportar ahora?",
                parent=self,
            ):
                return
            if not self.exportar(silencioso=True):
                return
        nombre = simpledialog.askstring(
            "Nuevo torneo", "Nombre del nuevo torneo:", initialvalue="Torneo", parent=self
        )
        if nombre is None:
            return
        try:
            self.app.torneo = self.gestor.crear_nuevo((nombre or "").strip() or "Torneo")
        except ErrorTorneo as exc:
            messagebox.showerror("No se pudo crear el torneo", str(exc), parent=self)
            return
        self.app.mostrar_principal()


class Aplicacion(tk.Tk):
    def __init__(self, directorio_trabajo=None):
        super().__init__()
        self.title("Gestor de Torneo")
        self.geometry("1240x820")
        self.minsize(1040, 680)
        configurar_estilos(self)
        self.gestor = GestorArchivos(directorio_trabajo)
        self.torneo: dict | None = None
        self.principal: MarcoPrincipal | None = None
        self.contenedor = ttk.Frame(self)
        self.contenedor.pack(fill="both", expand=True)
        self.protocol("WM_DELETE_WINDOW", self._al_cerrar)
        self.mostrar_inicio()

    def _limpiar(self):
        self.principal = None
        for hijo in self.contenedor.winfo_children():
            hijo.destroy()

    # -- pantalla inicial ---------------------------------------------------

    def mostrar_inicio(self):
        self._limpiar()
        self.title("Gestor de Torneo — Inicio")
        estado = self.gestor.leer_estado()
        marco_exterior = ttk.Frame(self.contenedor)
        marco_exterior.pack(fill="both", expand=True)
        centro = ttk.Frame(marco_exterior, padding=32)
        centro.pack(expand=True)

        ttk.Label(centro, text="Gestor de Torneo", style="Titulo.TLabel").pack(anchor="w")
        ttk.Label(
            centro,
            text="Equipos, grupos, llave, estadísticas y edición total. Funciona sin conexión.",
            style="Subtitulo.TLabel",
        ).pack(anchor="w", pady=(4, 22))

        hay_trabajo = bool(estado.get("hay_trabajo"))
        error = estado.get("error")
        sin_exportar = bool(estado.get("cambios_sin_exportar"))
        if error:
            ttk.Label(
                centro,
                text=f"No se pudo leer el archivo de trabajo:\n{error}",
                style="Peligro.TLabel",
                wraplength=720,
                justify="left",
            ).pack(anchor="w", pady=(0, 10))
            resumen = "Puedes importar un torneo exportado o crear uno nuevo."
        elif hay_trabajo and sin_exportar:
            ttk.Label(
                centro,
                text="Hay un torneo recuperado con cambios sin exportar.",
                style="Aviso.TLabel",
                wraplength=720,
                justify="left",
            ).pack(anchor="w")
            resumen = (
                "Puedes continuar exactamente donde quedaste, con todos los cambios guardados. "
                "Para crear un torneo nuevo primero debes continuar con este y exportarlo."
            )
            if estado.get("origen") == "respaldo":
                resumen += "\n(Se recuperó desde la copia de respaldo del archivo de trabajo.)"
        elif hay_trabajo:
            resumen = (
                "Hay un torneo guardado y ya exportado. Puedes continuar con él, "
                "importar otro archivo JSON o crear uno nuevo."
            )
        else:
            resumen = "Elige un archivo JSON de torneo para importar o crea un torneo nuevo."
        ttk.Label(centro, text=resumen, wraplength=720, justify="left").pack(anchor="w", pady=(0, 16))
        if hay_trabajo and estado.get("ruta_admin"):
            ttk.Label(
                centro,
                text=f"Último archivo del administrador: {estado['ruta_admin']}",
                style="Subtitulo.TLabel",
                wraplength=720,
            ).pack(anchor="w", pady=(0, 14))

        botones = ttk.Frame(centro)
        botones.pack(anchor="w")
        btn_continuar = ttk.Button(
            botones, text="Continuar con el torneo recuperado", style="Primario.TButton",
            command=self._continuar_recuperado,
        )
        btn_continuar.configure(state="normal" if (hay_trabajo and not error) else "disabled")
        btn_continuar.pack(side="left")
        ttk.Button(botones, text="Importar torneo (JSON)", command=self._importar_inicio).pack(
            side="left", padx=(10, 0)
        )
        btn_nuevo = ttk.Button(botones, text="Crear torneo nuevo", command=self._nuevo_inicio)
        btn_nuevo.configure(state="disabled" if (hay_trabajo and sin_exportar) else "normal")
        btn_nuevo.pack(side="left", padx=(10, 0))
        if hay_trabajo and sin_exportar:
            ttk.Label(
                centro,
                text="«Crear torneo nuevo» se habilita cuando el torneo recuperado esté exportado.",
                style="Subtitulo.TLabel",
            ).pack(anchor="w", pady=(10, 0))

        ttk.Label(
            marco_exterior,
            text=f"Versión {__version__} · Uso interno · Archivo de trabajo: {self.gestor.directorio}",
            style="Subtitulo.TLabel",
        ).pack(side="bottom", pady=14)

    def _continuar_recuperado(self):
        try:
            self.torneo = self.gestor.cargar_trabajo()
        except ErrorTorneo as exc:
            messagebox.showerror("No se pudo recuperar", str(exc), parent=self)
            self.mostrar_inicio()
            return
        self.mostrar_principal()
        if getattr(self.gestor, "ultimo_origen", "principal") == "respaldo":
            messagebox.showwarning(
                "Recuperado desde el respaldo",
                "El archivo de trabajo principal no se pudo leer, así que se recuperó la copia "
                "de respaldo (el estado anterior al último cambio).",
                parent=self,
            )

    def _importar_inicio(self):
        estado = self.gestor.leer_estado()
        if estado.get("cambios_sin_exportar"):
            if not messagebox.askyesno(
                "Hay cambios sin exportar",
                "El archivo de trabajo tiene cambios sin exportar. Si importas otro torneo, "
                "esos cambios dejarán de ser el torneo actual (queda una copia de respaldo).\n\n"
                "¿Importar otro torneo de todos modos?",
                icon="warning",
                parent=self,
            ):
                return
        ruta = filedialog.askopenfilename(
            parent=self,
            title="Importar torneo desde JSON",
            filetypes=[("Torneo JSON", "*.json"), ("Todos los archivos", "*.*")],
        )
        if not ruta:
            return
        try:
            self.torneo = self.gestor.importar_admin(ruta)
        except ErrorTorneo as exc:
            messagebox.showerror("No se pudo importar", str(exc), parent=self)
            return
        self.mostrar_principal()

    def _nuevo_inicio(self):
        estado = self.gestor.leer_estado()
        if estado.get("cambios_sin_exportar"):
            messagebox.showwarning(
                "Primero exporta",
                "Hay un torneo recuperado con cambios sin exportar. Continúa con él y expórtalo "
                "antes de crear un torneo nuevo.",
                parent=self,
            )
            return
        if estado.get("hay_trabajo"):
            if not messagebox.askyesno(
                "Crear torneo nuevo",
                "Se reemplazará el torneo guardado (que ya está exportado) por uno nuevo. ¿Continuar?",
                parent=self,
            ):
                return
        nombre = simpledialog.askstring(
            "Nuevo torneo", "Nombre del nuevo torneo:", initialvalue="Torneo", parent=self
        )
        if nombre is None:
            return
        try:
            self.torneo = self.gestor.crear_nuevo((nombre or "").strip() or "Torneo")
        except ErrorTorneo as exc:
            messagebox.showerror("No se pudo crear el torneo", str(exc), parent=self)
            return
        self.mostrar_principal()

    # -- ventana principal --------------------------------------------------

    def mostrar_principal(self):
        if self.torneo is None:
            self.mostrar_inicio()
            return
        self._limpiar()
        self.title(f"Gestor de Torneo — {self.torneo.get('nombre', 'Torneo')}")
        self.principal = MarcoPrincipal(self.contenedor, self)
        self.principal.pack(fill="both", expand=True)
        self.principal.refrescar_todo()

    def _al_cerrar(self):
        if self.gestor.torneo is not None and self.gestor.dirty:
            if not messagebox.askyesno(
                "Salir",
                "Hay cambios sin exportar.\n\nEl torneo quedará guardado en el archivo de trabajo "
                "para que puedas continuar al volver a abrir la aplicación.\n\n¿Salir igualmente?",
                parent=self,
            ):
                return
        self.destroy()


def main():
    if hasattr(tk, "TkVersion"):
        try:
            import ctypes
            if hasattr(ctypes, "windll"):
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    app = Aplicacion()
    app.mainloop()


__all__ = ["Aplicacion", "MarcoPrincipal", "main"]
