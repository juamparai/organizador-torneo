"""Diálogos de clasificados (con reordenamiento por arrastre) y ajuste de cruces."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from .logica import sugerir_orden_clasificados, tabla_grupo
from .modelo import equipo_por_id, es_potencia_de_dos, nombre_equipo, partido_por_id
from .ui_comun import COLOR_PELIGRO, MarcoDesplazable, centrar_ventana


class DialogoClasificados(tk.Toplevel):
    def __init__(self, parent, torneo: dict, on_accept):
        super().__init__(parent)
        self.title("Elegir y ordenar clasificados")
        self.transient(parent.winfo_toplevel())
        self.torneo = torneo
        self.on_accept = on_accept
        existentes = [e for e in torneo.get("clasificados", []) if equipo_por_id(torneo, e)]
        self.seleccion: set[str] = set(existentes)
        self.orden: list[str] = list(existentes)
        self.orden_manual = bool(existentes)
        self._drag_idx: int | None = None
        self.vars_equipos: dict[str, tk.BooleanVar] = {}

        contenedor = ttk.Frame(self, padding=14)
        contenedor.pack(fill="both", expand=True)
        contenedor.columnconfigure(0, weight=1)
        contenedor.columnconfigure(1, weight=1)
        contenedor.rowconfigure(0, weight=1)

        # Panel izquierdo: selección de equipos
        izq = ttk.Frame(contenedor)
        izq.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        ttk.Label(izq, text="Marca los equipos clasificados", style="Seccion.TLabel").pack(anchor="w")
        ttk.Label(
            izq,
            text="La cantidad debe ser 4, 8, 16… (potencia de 2).",
            style="Subtitulo.TLabel",
        ).pack(anchor="w", pady=(2, 6))
        marco = MarcoDesplazable(izq, ancho=380, alto=360)
        marco.pack(fill="both", expand=True)

        info: dict[str, tuple[str, int, int]] = {}
        for grupo in torneo.get("grupos", []):
            for fila in tabla_grupo(torneo, grupo["nombre"]):
                info[fila["equipo"]] = (grupo["nombre"], fila["posicion"], fila["pts"])

        orden_equipos: list[str] = []
        for grupo in torneo.get("grupos", []):
            for eid in grupo["equipos"]:
                if eid not in orden_equipos:
                    orden_equipos.append(eid)
        for eq in torneo.get("equipos", []):
            if eq["id"] not in orden_equipos:
                orden_equipos.append(eq["id"])

        for eid in orden_equipos:
            eq = equipo_por_id(torneo, eid)
            if eq is None:
                continue
            var = tk.BooleanVar(value=eid in self.seleccion)
            self.vars_equipos[eid] = var
            if eid in info:
                grupo, pos, pts = info[eid]
                detalle = f"  ·  {grupo}, {pos}° con {pts} pts"
            else:
                detalle = "  ·  Sin grupo"
            cb = ttk.Checkbutton(
                marco.interior,
                text=f"{eq['nombre']}{detalle}",
                variable=var,
                command=lambda e=eid: self._al_marcar(e),
            )
            cb.pack(anchor="w", padx=8, pady=3)

        # Panel derecho: orden de seed
        der = ttk.Frame(contenedor)
        der.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        ttk.Label(der, text="Orden de clasificados (seed)", style="Seccion.TLabel").pack(anchor="w")
        ttk.Label(
            der,
            text="Arrastra un equipo o usa Subir/Bajar para ajustar el orden.",
            style="Subtitulo.TLabel",
        ).pack(anchor="w", pady=(2, 6))
        marco_lista = ttk.Frame(der)
        marco_lista.pack(fill="both", expand=True)
        self.lista = tk.Listbox(
            marco_lista, height=14, width=36, exportselection=False, activestyle="dotbox",
            font=("TkDefaultFont", 10), selectbackground="#1f4e79", selectforeground="white",
        )
        vsb = ttk.Scrollbar(marco_lista, orient="vertical", command=self.lista.yview)
        self.lista.configure(yscrollcommand=vsb.set)
        self.lista.pack(side="left", fill="both", expand=True)
        vsb.pack(side="left", fill="y")
        self.lista.bind("<ButtonPress-1>", self._iniciar_arrastre)
        self.lista.bind("<B1-Motion>", self._arrastrar)
        self.lista.bind("<ButtonRelease-1>", self._soltar)

        botones_orden = ttk.Frame(der)
        botones_orden.pack(fill="x", pady=(8, 0))
        ttk.Button(botones_orden, text="Subir", command=lambda: self._mover(-1)).pack(side="left")
        ttk.Button(botones_orden, text="Bajar", command=lambda: self._mover(1)).pack(side="left", padx=(6, 0))
        ttk.Button(botones_orden, text="Sugerir orden", command=self._sugerir).pack(side="left", padx=(6, 0))

        inferiores = ttk.Frame(contenedor)
        inferiores.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        self.lbl_estado = ttk.Label(inferiores, text="")
        self.lbl_estado.pack(side="left")
        self.btn_aceptar = ttk.Button(inferiores, text="Aceptar", style="Primario.TButton", command=self._aceptar)
        self.btn_aceptar.pack(side="right")
        ttk.Button(inferiores, text="Cancelar", command=self.destroy).pack(side="right", padx=(0, 8))

        self._refrescar_lista()
        centrar_ventana(self, parent.winfo_toplevel(), 900, 590)
        self.grab_set()

    def _al_marcar(self, eid: str):
        var = self.vars_equipos[eid]
        if var.get():
            self.seleccion.add(eid)
            if self.orden_manual:
                if eid not in self.orden:
                    self.orden.append(eid)
            else:
                self.orden = sugerir_orden_clasificados(self.torneo, list(self.seleccion))
        else:
            self.seleccion.discard(eid)
            self.orden = [x for x in self.orden if x != eid]
            if not self.orden_manual:
                self.orden = sugerir_orden_clasificados(self.torneo, list(self.seleccion))
        self._refrescar_lista()

    def _refrescar_lista(self):
        self.lista.delete(0, "end")
        for i, eid in enumerate(self.orden, start=1):
            self.lista.insert("end", f"{i}. {nombre_equipo(self.torneo, eid)}")
        cantidad = len(self.orden)
        valido = es_potencia_de_dos(cantidad)
        if valido:
            self.lbl_estado.configure(
                text=f"Seleccionados: {cantidad}. Cantidad válida.",
                style="Exito.TLabel",
            )
            self.btn_aceptar.configure(state="normal")
        else:
            self.lbl_estado.configure(
                text=f"Seleccionados: {cantidad}. Debe ser 4, 8, 16… (potencia de 2).",
                style="Peligro.TLabel",
            )
            self.btn_aceptar.configure(state="disabled")

    def _iniciar_arrastre(self, event):
        indice = self.lista.nearest(event.y)
        if 0 <= indice < self.lista.size():
            self._drag_idx = indice
            self.lista.selection_clear(0, "end")
            self.lista.selection_set(indice)
            self.lista.activate(indice)
            self.orden_manual = True
        else:
            self._drag_idx = None

    def _arrastrar(self, event):
        if self._drag_idx is None or not self.orden:
            return
        nuevo = self.lista.nearest(event.y)
        nuevo = max(0, min(nuevo, len(self.orden) - 1))
        if nuevo != self._drag_idx:
            item = self.orden.pop(self._drag_idx)
            self.orden.insert(nuevo, item)
            self._drag_idx = nuevo
            self.lista.delete(0, "end")
            for i, eid in enumerate(self.orden, start=1):
                self.lista.insert("end", f"{i}. {nombre_equipo(self.torneo, eid)}")
            self.lista.selection_set(nuevo)
            self.lista.activate(nuevo)

    def _soltar(self, _event):
        self._drag_idx = None

    def _mover(self, delta: int):
        sel = self.lista.curselection()
        if not sel:
            return
        i = sel[0]
        j = i + delta
        if 0 <= j < len(self.orden):
            self.orden[i], self.orden[j] = self.orden[j], self.orden[i]
            self.orden_manual = True
            self._refrescar_lista()
            self.lista.selection_set(j)
            self.lista.activate(j)

    def _sugerir(self):
        self.orden_manual = False
        self.orden = sugerir_orden_clasificados(self.torneo, list(self.seleccion))
        self._refrescar_lista()

    def _aceptar(self):
        if not es_potencia_de_dos(len(self.orden)):
            messagebox.showwarning(
                "Cantidad inválida",
                "La cantidad de clasificados debe ser una potencia de 2 (4, 8, 16...).",
                parent=self,
            )
            return
        if self.on_accept(list(self.orden)):
            self.destroy()


class DialogoAjustarCruces(tk.Toplevel):
    def __init__(self, parent, torneo: dict, on_accept):
        super().__init__(parent)
        self.title("Ajustar cruces de primera ronda")
        self.transient(parent.winfo_toplevel())
        self.resizable(False, False)
        self.torneo = torneo
        self.on_accept = on_accept
        clasificados = [e for e in torneo.get("clasificados", []) if equipo_por_id(torneo, e)]
        self.nombres = [nombre_equipo(torneo, eid) for eid in clasificados]
        self.mapa = {nombre_equipo(torneo, eid): eid for eid in clasificados}
        rondas = torneo.get("llave", {}).get("rondas", [])
        if not rondas or not clasificados:
            self.destroy()
            return
        self.partidos_ronda = rondas[0]["partidos"]

        contenedor = ttk.Frame(self, padding=16)
        contenedor.pack(fill="both", expand=True)
        ttk.Label(contenedor, text="Cruces de primera ronda", style="Seccion.TLabel").pack(anchor="w")
        ttk.Label(
            contenedor,
            text="Cada clasificado debe aparecer exactamente una vez. Podrás ajustar mientras no se haya jugado ningún partido de llave.",
            style="Subtitulo.TLabel",
            wraplength=620,
        ).pack(anchor="w", pady=(2, 10))
        self.filas = []
        for i, pid in enumerate(self.partidos_ronda):
            p = partido_por_id(torneo, pid)
            fila = ttk.Frame(contenedor)
            fila.pack(fill="x", pady=4)
            ttk.Label(fila, text=f"Cruce {i + 1}:", width=10).pack(side="left")
            var_l = tk.StringVar(value=nombre_equipo(torneo, p.get("local")) if p.get("local") else "")
            combo_l = ttk.Combobox(fila, textvariable=var_l, values=self.nombres, state="readonly", width=25)
            combo_l.pack(side="left")
            ttk.Label(fila, text="  vs  ").pack(side="left")
            var_v = tk.StringVar(value=nombre_equipo(torneo, p.get("visitante")) if p.get("visitante") else "")
            combo_v = ttk.Combobox(fila, textvariable=var_v, values=self.nombres, state="readonly", width=25)
            combo_v.pack(side="left")
            self.filas.append((var_l, var_v))
        botones = ttk.Frame(contenedor)
        botones.pack(fill="x", pady=(14, 0))
        ttk.Button(botones, text="Cancelar", command=self.destroy).pack(side="right")
        ttk.Button(botones, text="Guardar cruces", style="Primario.TButton",
                   command=self._aceptar).pack(side="right", padx=(0, 8))
        centrar_ventana(self, parent.winfo_toplevel(), 650, 150 + 38 * len(self.filas))
        self.grab_set()

    def _aceptar(self):
        cruces = []
        for var_l, var_v in self.filas:
            local = self.mapa.get(var_l.get())
            visitante = self.mapa.get(var_v.get())
            if not local or not visitante:
                messagebox.showwarning("Faltan datos", "Elige ambos equipos en cada cruce.", parent=self)
                return
            cruces.append((local, visitante))
        if self.on_accept(cruces):
            self.destroy()


__all__ = ["DialogoClasificados", "DialogoAjustarCruces"]
