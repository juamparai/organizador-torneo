"""Utilidades visuales compartidas por la interfaz Tkinter."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk


COLOR_FONDO = "#f4f6f9"
COLOR_PANEL = "#ffffff"
COLOR_PRIMARIO = "#1f4e79"
COLOR_PRIMARIO_OSCURO = "#163a5a"
COLOR_TEXTO = "#1c2733"
COLOR_PELIGRO = "#b3261e"
COLOR_EXITO = "#1e6b3a"
COLOR_AVISO = "#a15c00"


def configurar_estilos(root: tk.Tk) -> None:
    style = ttk.Style(root)
    try:
        if "clam" in style.theme_names():
            style.theme_use("clam")
    except tk.TclError:
        pass
    root.configure(background=COLOR_FONDO)
    root.option_add("*Font", ("TkDefaultFont", 10))
    style.configure(".", background=COLOR_FONDO, foreground=COLOR_TEXTO)
    style.configure("TFrame", background=COLOR_FONDO)
    style.configure("Panel.TFrame", background=COLOR_PANEL)
    style.configure("TLabel", background=COLOR_FONDO, foreground=COLOR_TEXTO)
    style.configure("Panel.TLabel", background=COLOR_PANEL, foreground=COLOR_TEXTO)
    style.configure("Titulo.TLabel", font=("TkDefaultFont", 22, "bold"), foreground=COLOR_PRIMARIO)
    style.configure("Subtitulo.TLabel", font=("TkDefaultFont", 11), foreground="#44515e")
    style.configure("Seccion.TLabel", font=("TkDefaultFont", 12, "bold"), foreground=COLOR_PRIMARIO)
    style.configure("Estado.TLabel", font=("TkDefaultFont", 10, "bold"))
    style.configure("Peligro.TLabel", foreground=COLOR_PELIGRO)
    style.configure("Exito.TLabel", foreground=COLOR_EXITO)
    style.configure("Aviso.TLabel", foreground=COLOR_AVISO)
    style.configure("Campeon.TLabel", font=("TkDefaultFont", 18, "bold"), foreground=COLOR_EXITO)
    style.configure("Ronda.TLabel", font=("TkDefaultFont", 11, "bold"), foreground=COLOR_PRIMARIO)
    style.configure("TButton", padding=(10, 5))
    style.configure("Primario.TButton", padding=(12, 6), font=("TkDefaultFont", 10, "bold"))
    style.configure("TLabelframe", background=COLOR_FONDO)
    style.configure("TLabelframe.Label", background=COLOR_FONDO, foreground=COLOR_PRIMARIO,
                    font=("TkDefaultFont", 10, "bold"))
    style.configure("Treeview", rowheight=26, fieldbackground=COLOR_PANEL, background=COLOR_PANEL)
    style.configure("Treeview.Heading", font=("TkDefaultFont", 10, "bold"))
    style.map("Treeview", background=[("selected", COLOR_PRIMARIO)], foreground=[("selected", "white")])
    style.configure("TNotebook", background=COLOR_FONDO)
    style.configure("TNotebook.Tab", padding=(14, 7), font=("TkDefaultFont", 10))


def crear_tree(parent, columnas, *, alto=10, seleccion="browse", anchos=None, alineaciones=None):
    """Crea un Treeview con scrollbar dentro de un frame.

    columnas: lista de (id, titulo). Devuelve (frame, tree).
    """
    frame = ttk.Frame(parent)
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)
    ids = [c[0] for c in columnas]
    tree = ttk.Treeview(frame, columns=ids, show="headings", selectmode=seleccion, height=alto)
    for indice, (cid, titulo) in enumerate(columnas):
        tree.heading(cid, text=titulo)
        ancho = anchos[indice] if anchos else 120
        alineacion = alineaciones[indice] if alineaciones else "w"
        tree.column(cid, width=ancho, minwidth=50, anchor=alineacion, stretch=True)
    vsb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=vsb.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")
    return frame, tree


def seleccion_unica(tree) -> str | None:
    seleccion = tree.selection()
    return seleccion[0] if seleccion else None


def centrar_ventana(ventana: tk.Toplevel, padre: tk.Misc, ancho: int, alto: int) -> None:
    ventana.update_idletasks()
    try:
        x = padre.winfo_rootx() + max(0, (padre.winfo_width() - ancho) // 2)
        y = padre.winfo_rooty() + max(0, (padre.winfo_height() - alto) // 2)
    except tk.TclError:
        x = y = 100
    ventana.geometry(f"{ancho}x{alto}+{x}+{y}")


class MarcoDesplazable(ttk.Frame):
    """Frame con canvas y scrollbar vertical para contenido variable."""

    def __init__(self, parent, *, ancho=360, alto=320, **kwargs):
        super().__init__(parent, **kwargs)
        fondo = ttk.Style().lookup("TFrame", "background") or COLOR_FONDO
        self.canvas = tk.Canvas(self, width=ancho, height=alto, highlightthickness=0, background=fondo)
        self.scroll = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scroll.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.scroll.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.interior = ttk.Frame(self.canvas)
        self._window = self.canvas.create_window((0, 0), window=self.interior, anchor="nw")
        self.interior.bind("<Configure>", self._al_cambiar_interior)
        self.canvas.bind("<Configure>", self._al_cambiar_canvas)

    def _al_cambiar_interior(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _al_cambiar_canvas(self, event):
        self.canvas.itemconfigure(self._window, width=event.width)

    def limpiar(self):
        for hijo in self.interior.winfo_children():
            hijo.destroy()
