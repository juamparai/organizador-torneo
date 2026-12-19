"""Pestañas de equipos, grupos y partidos de la fase de grupos."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from .logica import (
    agregar_equipo,
    agregar_jugador,
    cruces_pendientes_grupo,
    descripcion_penales,
    editar_resultado_partido,
    eliminar_equipo,
    importar_equipos_parseados,
    leer_archivo_equipos,
    mover_equipo_grupo,
    parsear_archivo_equipos,
    quitar_jugador,
    registrar_resultado_grupo,
    renombrar_equipo,
    renombrar_jugador,
    resultado_texto,
    sortear_grupos,
    tabla_grupo,
    borrar_resultado_partido,
)
from .modelo import equipo_por_id, jugador_por_id, nombre_equipo, nombre_jugador, partido_por_id
from .ui_comun import crear_tree, seleccion_unica
from .ui_dialogos import (
    DialogoEquipo,
    DialogoImportacion,
    DialogoMoverEquipo,
    DialogoPartido,
    DialogoSorteo,
)


class EquiposTab(ttk.Frame):
    def __init__(self, parent, marco):
        super().__init__(parent, padding=12)
        self.marco = marco
        self.equipo_actual: str | None = None

        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=(0, 8))
        ttk.Button(barra, text="Importar .txt", style="Primario.TButton",
                   command=self._importar).pack(side="left")
        ttk.Button(barra, text="Agregar equipo", command=self._agregar_equipo).pack(side="left", padx=(8, 0))
        ttk.Button(barra, text="Renombrar equipo", command=self._renombrar_equipo).pack(side="left", padx=(8, 0))
        ttk.Button(barra, text="Eliminar equipo", command=self._eliminar_equipo).pack(side="left", padx=(8, 0))
        self.lbl_resumen = ttk.Label(barra, text="", style="Subtitulo.TLabel")
        self.lbl_resumen.pack(side="right")

        paned = ttk.PanedWindow(self, orient="horizontal")
        paned.pack(fill="both", expand=True)

        panel_eq = ttk.LabelFrame(paned, text="Equipos", padding=8)
        frame_eq, self.tree_eq = crear_tree(panel_eq, [("nombre", "Equipo")], alto=16, anchos=[260])
        frame_eq.pack(fill="both", expand=True)
        self.tree_eq.bind("<<TreeviewSelect>>", self._al_seleccionar_equipo)
        self.tree_eq.bind("<Double-1>", lambda _e: self._renombrar_equipo())
        paned.add(panel_eq, weight=1)

        panel_jug = ttk.LabelFrame(paned, text="Jugadores del equipo", padding=8)
        barra_jug = ttk.Frame(panel_jug)
        barra_jug.pack(fill="x", pady=(0, 6))
        ttk.Button(barra_jug, text="Agregar jugador", command=self._agregar_jugador).pack(side="left")
        ttk.Button(barra_jug, text="Renombrar", command=self._renombrar_jugador).pack(side="left", padx=(6, 0))
        ttk.Button(barra_jug, text="Quitar jugador", command=self._quitar_jugador).pack(side="left", padx=(6, 0))
        frame_jug, self.tree_jug = crear_tree(panel_jug, [("nombre", "Jugador")], alto=14, anchos=[300])
        frame_jug.pack(fill="both", expand=True)
        self.tree_jug.bind("<Double-1>", lambda _e: self._renombrar_jugador())
        paned.add(panel_jug, weight=2)

    # -- refresco -----------------------------------------------------------

    def refrescar(self):
        torneo = self.marco.torneo
        self.tree_eq.delete(*self.tree_eq.get_children())
        for eq in torneo.get("equipos", []):
            self.tree_eq.insert("", "end", iid=eq["id"], values=(eq["nombre"],))
        total_jug = sum(len(eq.get("jugadores", [])) for eq in torneo.get("equipos", []))
        self.lbl_resumen.configure(
            text=f"{len(torneo.get('equipos', []))} equipos · {total_jug} jugadores"
        )
        if self.equipo_actual and torneo.get("equipos") and equipo_por_id(torneo, self.equipo_actual):
            self.tree_eq.selection_set(self.equipo_actual)
            self.tree_eq.focus(self.equipo_actual)
        elif torneo.get("equipos"):
            self.equipo_actual = torneo["equipos"][0]["id"]
            self.tree_eq.selection_set(self.equipo_actual)
        else:
            self.equipo_actual = None
        self._mostrar_jugadores()

    def _al_seleccionar_equipo(self, _event=None):
        seleccion = seleccion_unica(self.tree_eq)
        if seleccion and seleccion != self.equipo_actual:
            self.equipo_actual = seleccion
        self._mostrar_jugadores()

    def _mostrar_jugadores(self):
        self.tree_jug.delete(*self.tree_jug.get_children())
        torneo = self.marco.torneo
        equipo = equipo_por_id(torneo, self.equipo_actual)
        if equipo is None:
            return
        for jug in equipo.get("jugadores", []):
            self.tree_jug.insert("", "end", iid=jug["id"], values=(jug["nombre"],))

    # -- acciones -----------------------------------------------------------

    def _importar(self):
        ruta = filedialog.askopenfilename(
            parent=self,
            title="Elegir archivo de equipos (.txt)",
            filetypes=[("Archivos de texto", "*.txt"), ("Todos los archivos", "*.*")],
        )
        if not ruta:
            return
        try:
            contenido = leer_archivo_equipos(ruta)
        except OSError as exc:
            messagebox.showerror("No se pudo leer el archivo", str(exc), parent=self)
            return
        parseo = parsear_archivo_equipos(contenido)
        DialogoImportacion(
            self, parseo,
            on_confirm=lambda: self.marco.aplicar_cambio(
                importar_equipos_parseados, parseo["equipos"]
            ) is not None,
        )

    def _agregar_equipo(self):
        DialogoEquipo(
            self,
            on_accept=lambda nombre, jugadores: self.marco.aplicar_cambio(
                agregar_equipo, nombre, jugadores
            ) is not None,
        )

    def _renombrar_equipo(self):
        eid = seleccion_unica(self.tree_eq)
        if not eid:
            messagebox.showinfo("Selecciona un equipo", "Elige un equipo de la lista.", parent=self)
            return
        equipo = equipo_por_id(self.marco.torneo, eid)
        nuevo = simpledialog.askstring(
            "Renombrar equipo", "Nuevo nombre del equipo:", initialvalue=equipo["nombre"], parent=self
        )
        if nuevo is not None:
            self.marco.aplicar_cambio(renombrar_equipo, eid, nuevo)

    def _eliminar_equipo(self):
        eid = seleccion_unica(self.tree_eq)
        if not eid:
            messagebox.showinfo("Selecciona un equipo", "Elige un equipo de la lista.", parent=self)
            return
        nombre = nombre_equipo(self.marco.torneo, eid)
        if not messagebox.askyesno(
            "Eliminar equipo",
            f"¿Eliminar el equipo «{nombre}» y todos sus jugadores?",
            parent=self,
        ):
            return
        if self.marco.aplicar_cambio(eliminar_equipo, eid) is not None:
            self.equipo_actual = None

    def _agregar_jugador(self):
        eid = seleccion_unica(self.tree_eq)
        if not eid:
            messagebox.showinfo("Selecciona un equipo", "Elige el equipo al que agregarás el jugador.", parent=self)
            return
        nombre = simpledialog.askstring("Agregar jugador", "Nombre del jugador:", parent=self)
        if nombre is not None:
            self.marco.aplicar_cambio(agregar_jugador, eid, nombre)

    def _renombrar_jugador(self):
        jid = seleccion_unica(self.tree_jug)
        if not jid:
            messagebox.showinfo("Selecciona un jugador", "Elige un jugador de la lista.", parent=self)
            return
        _, jugador = jugador_por_id(self.marco.torneo, jid)
        nuevo = simpledialog.askstring(
            "Renombrar jugador", "Nuevo nombre del jugador:", initialvalue=jugador["nombre"], parent=self
        )
        if nuevo is not None:
            self.marco.aplicar_cambio(renombrar_jugador, jid, nuevo)

    def _quitar_jugador(self):
        jid = seleccion_unica(self.tree_jug)
        if not jid:
            messagebox.showinfo("Selecciona un jugador", "Elige un jugador de la lista.", parent=self)
            return
        nombre = nombre_jugador(self.marco.torneo, jid)
        if not messagebox.askyesno("Quitar jugador", f"¿Quitar a «{nombre}» del equipo?", parent=self):
            return
        self.marco.aplicar_cambio(quitar_jugador, jid)


class GruposTab(ttk.Frame):
    def __init__(self, parent, marco):
        super().__init__(parent, padding=12)
        self.marco = marco
        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=(0, 6))
        ttk.Button(barra, text="Configurar grupos y sortear", style="Primario.TButton",
                   command=self._configurar).pack(side="left")
        ttk.Button(barra, text="Volver a sortear", command=self._resortear).pack(side="left", padx=(8, 0))
        ttk.Button(barra, text="Mover equipo", command=self._mover).pack(side="left", padx=(8, 0))
        self.lbl_info = ttk.Label(self, text="", style="Subtitulo.TLabel")
        self.lbl_info.pack(anchor="w", pady=(0, 8))
        self.cards = ttk.Frame(self)
        self.cards.pack(fill="both", expand=True)
        for col in range(3):
            self.cards.columnconfigure(col, weight=1, uniform="card")

    def refrescar(self):
        torneo = self.marco.torneo
        for hijo in self.cards.winfo_children():
            hijo.destroy()
        grupos = torneo.get("grupos", [])
        if not torneo.get("equipos"):
            self.lbl_info.configure(text="Primero importa o agrega equipos en la pestaña «Equipos».")
            return
        if not grupos:
            self.lbl_info.configure(
                text="Aún no hay grupos. Usa «Configurar grupos y sortear» para definirlos."
            )
            return
        hay_jugados = any(p.get("fase") == "grupos" and p.get("jugado") for p in torneo.get("partidos", []))
        texto = "Haz clic en «Configurar grupos y sortear» para definir los grupos."
        if hay_jugados:
            texto = "Hay partidos de grupos cargados: no se puede volver a sortear. Puedes mover equipos sin partidos."
        else:
            texto = "Puedes volver a sortear mientras no haya partidos cargados, o mover equipos entre grupos."
        self.lbl_info.configure(text=texto)
        for indice, grupo in enumerate(grupos):
            card = ttk.LabelFrame(
                self.cards, text=f"{grupo['nombre']} · {len(grupo['equipos'])} equipos", padding=10
            )
            card.grid(row=indice // 3, column=indice % 3, sticky="nsew", padx=6, pady=6)
            tabla = tabla_grupo(torneo, grupo["nombre"])
            puestos = {f["equipo"]: f for f in tabla}
            jugado = any(f["pj"] > 0 for f in tabla)
            if not grupo["equipos"]:
                ttk.Label(card, text="(Sin equipos)", style="Subtitulo.TLabel").pack(anchor="w")
            for eid in grupo["equipos"]:
                nombre = nombre_equipo(torneo, eid)
                if jugado and eid in puestos:
                    f = puestos[eid]
                    ttk.Label(card, text=f"{f['posicion']}. {nombre}  ·  {f['pts']} pts").pack(anchor="w", pady=2)
                else:
                    ttk.Label(card, text=f"• {nombre}").pack(anchor="w", pady=2)

    def _configurar(self):
        torneo = self.marco.torneo
        if len(torneo.get("equipos", [])) < 2:
            messagebox.showwarning(
                "Faltan equipos",
                "Necesitas al menos 2 equipos para formar grupos. Agrégalos en la pestaña «Equipos».",
                parent=self,
            )
            return
        if any(p.get("jugado") for p in torneo.get("partidos", [])):
            messagebox.showwarning(
                "No se puede sortear",
                "Ya hay partidos cargados. Borra primero los resultados para volver a sortear.",
                parent=self,
            )
            return
        DialogoSorteo(
            self, torneo,
            on_accept=lambda tamanos: self.marco.aplicar_cambio(sortear_grupos, tamanos) is not None,
        )

    def _resortear(self):
        torneo = self.marco.torneo
        grupos = torneo.get("grupos", [])
        if not grupos:
            self._configurar()
            return
        if any(p.get("jugado") for p in torneo.get("partidos", [])):
            messagebox.showwarning(
                "No se puede sortear",
                "Ya hay partidos cargados. Borra primero los resultados para volver a sortear.",
                parent=self,
            )
            return
        if torneo.get("clasificados") or torneo.get("llave", {}).get("rondas"):
            if not messagebox.askyesno(
                "Volver a sortear",
                "Se reiniciarán los clasificados y la llave (que aún no tienen partidos jugados). ¿Continuar?",
                parent=self,
            ):
                return
        tamanos = [len(g["equipos"]) for g in grupos]
        if any(t < 2 for t in tamanos) or sum(tamanos) != len(torneo["equipos"]):
            messagebox.showwarning(
                "Tamaños irregulares",
                "Los grupos actuales tienen tamaños irregulares. Usa «Configurar grupos y sortear» para definirlos de nuevo.",
                parent=self,
            )
            return
        self.marco.aplicar_cambio(sortear_grupos, tamanos)

    def _mover(self):
        if not self.marco.torneo.get("grupos"):
            messagebox.showinfo("Sin grupos", "Primero configura los grupos.", parent=self)
            return
        DialogoMoverEquipo(
            self, self.marco.torneo,
            on_accept=lambda eid, grupo: self.marco.aplicar_cambio(mover_equipo_grupo, eid, grupo) is not None,
        )


class PartidosTab(ttk.Frame):
    def __init__(self, parent, marco):
        super().__init__(parent, padding=12)
        self.marco = marco
        self.grupo_actual: str | None = None
        self._pendientes: list[tuple[str, str]] = []

        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=(0, 8))
        ttk.Label(barra, text="Grupo:").pack(side="left")
        self.var_grupo = tk.StringVar()
        self.combo_grupo = ttk.Combobox(barra, textvariable=self.var_grupo, state="readonly", width=24)
        self.combo_grupo.pack(side="left", padx=(6, 0))
        self.combo_grupo.bind("<<ComboboxSelected>>", self._al_elegir_grupo)
        self.lbl_info = ttk.Label(barra, text="", style="Subtitulo.TLabel")
        self.lbl_info.pack(side="left", padx=(14, 0))

        panel_pend = ttk.LabelFrame(self, text="Cruces pendientes (elige el que se jugó)", padding=8)
        panel_pend.pack(fill="both", expand=True, pady=(0, 8))
        frame_p, self.tree_pend = crear_tree(
            panel_pend, [("local", "Local"), ("visitante", "Visitante")],
            alto=7, anchos=[280, 280],
        )
        frame_p.pack(fill="both", expand=True)
        self.tree_pend.bind("<Double-1>", lambda _e: self._cargar_pendiente())
        pie_p = ttk.Frame(panel_pend)
        pie_p.pack(fill="x", pady=(8, 0))
        ttk.Button(pie_p, text="Cargar resultado del cruce seleccionado", style="Primario.TButton",
                   command=self._cargar_pendiente).pack(side="left")

        panel_jug = ttk.LabelFrame(self, text="Partidos cargados", padding=8)
        panel_jug.pack(fill="both", expand=True)
        frame_j, self.tree_jug = crear_tree(
            panel_jug,
            [("local", "Local"), ("marcador", "Resultado"), ("visitante", "Visitante"), ("penales", "Definición")],
            alto=8, anchos=[240, 100, 240, 240], alineaciones=["w", "center", "w", "w"],
        )
        frame_j.pack(fill="both", expand=True)
        self.tree_jug.bind("<Double-1>", lambda _e: self._editar())
        pie_j = ttk.Frame(panel_jug)
        pie_j.pack(fill="x", pady=(8, 0))
        ttk.Button(pie_j, text="Editar resultado", command=self._editar).pack(side="left")
        ttk.Button(pie_j, text="Borrar resultado", command=self._borrar).pack(side="left", padx=(8, 0))

    def refrescar(self):
        torneo = self.marco.torneo
        grupos = [g["nombre"] for g in torneo.get("grupos", [])]
        self.combo_grupo.configure(values=grupos)
        if not grupos:
            self.grupo_actual = None
            self.var_grupo.set("")
            self.tree_pend.delete(*self.tree_pend.get_children())
            self.tree_jug.delete(*self.tree_jug.get_children())
            self.lbl_info.configure(text="Configura los grupos en la pestaña «Grupos».")
            return
        if self.grupo_actual not in grupos:
            self.grupo_actual = grupos[0]
        self.var_grupo.set(self.grupo_actual)
        self._refrescar_vista()

    def _al_elegir_grupo(self, _event=None):
        self.grupo_actual = self.var_grupo.get() or None
        self._refrescar_vista()

    def _refrescar_vista(self):
        torneo = self.marco.torneo
        grupo = self.grupo_actual
        self.tree_pend.delete(*self.tree_pend.get_children())
        self.tree_jug.delete(*self.tree_jug.get_children())
        if not grupo:
            return
        self._pendientes = cruces_pendientes_grupo(torneo, grupo)
        for i, (local, visitante) in enumerate(self._pendientes):
            self.tree_pend.insert(
                "", "end", iid=str(i),
                values=(nombre_equipo(torneo, local), nombre_equipo(torneo, visitante)),
            )
        jugados = [
            p for p in torneo.get("partidos", [])
            if p.get("fase") == "grupos" and p.get("grupo") == grupo and p.get("jugado")
        ]
        for p in jugados:
            self.tree_jug.insert(
                "", "end", iid=p["id"],
                values=(
                    nombre_equipo(torneo, p.get("local")),
                    resultado_texto(p),
                    nombre_equipo(torneo, p.get("visitante")),
                    descripcion_penales(torneo, p),
                ),
            )
        total_cruces = len(self._pendientes) + len(jugados)
        self.lbl_info.configure(text=f"{len(jugados)} de {total_cruces} cruces cargados")

    def _cargar_pendiente(self):
        iid = seleccion_unica(self.tree_pend)
        if iid is None:
            messagebox.showinfo(
                "Selecciona un cruce",
                "Elige de la lista el cruce que se jugó.",
                parent=self,
            )
            return
        indice = int(iid)
        if not (0 <= indice < len(self._pendientes)):
            return
        local, visitante = self._pendientes[indice]
        grupo = self.grupo_actual
        torneo = self.marco.torneo
        DialogoPartido(
            self, torneo,
            lambda datos: self.marco.aplicar_cambio(
                registrar_resultado_grupo, grupo, local, visitante, **datos
            ) is not None,
            local_id=local, visitante_id=visitante,
            titulo="Cargar resultado de grupos",
            fase="grupos",
            subtitulo=f"{grupo} · {nombre_equipo(torneo, local)} vs {nombre_equipo(torneo, visitante)}",
        )

    def _editar(self):
        pid = seleccion_unica(self.tree_jug)
        if not pid:
            messagebox.showinfo("Selecciona un partido", "Elige un partido cargado de la lista.", parent=self)
            return
        torneo = self.marco.torneo
        partido = partido_por_id(torneo, pid)
        DialogoPartido(
            self, torneo,
            lambda datos: self.marco.aplicar_cambio(editar_resultado_partido, pid, **datos) is not None,
            partido=partido,
            titulo="Editar resultado de grupos",
            subtitulo=f"{partido.get('grupo', '')} - {nombre_equipo(torneo, partido.get('local'))} vs {nombre_equipo(torneo, partido.get('visitante'))}",
            fase="grupos",
        )

    def _borrar(self):
        pid = seleccion_unica(self.tree_jug)
        if not pid:
            messagebox.showinfo("Selecciona un partido", "Elige un partido cargado de la lista.", parent=self)
            return
        torneo = self.marco.torneo
        partido = partido_por_id(torneo, pid)
        texto = (
            f"¿Borrar el resultado de {nombre_equipo(torneo, partido.get('local'))} vs "
            f"{nombre_equipo(torneo, partido.get('visitante'))}?\n\n"
            "El cruce volverá a quedar pendiente y las tablas se recalcularán."
        )
        if messagebox.askyesno("Borrar resultado", texto, parent=self):
            self.marco.aplicar_cambio(borrar_resultado_partido, pid)


__all__ = ["EquiposTab", "GruposTab", "PartidosTab"]
