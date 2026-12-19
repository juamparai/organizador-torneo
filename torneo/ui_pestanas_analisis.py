"""Pestañas de estadísticas y llave de eliminación directa."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from .logica import (
    ajustar_cruces_primera_ronda,
    borrar_resultado_partido,
    campeon,
    cruces_pendientes_grupo,
    descripcion_partido,
    descripcion_penales,
    editar_resultado_partido,
    establecer_clasificados,
    finalizar_fase_grupos,
    generar_llave,
    tabla_arqueros,
    tabla_goleadores,
    tabla_grupo,
)
from .modelo import es_potencia_de_dos, nombre_equipo, partido_por_id
from .ui_comun import COLOR_FONDO, crear_tree, seleccion_unica
from .ui_dialogos import DialogoPartido
from .ui_llave_dialogos import DialogoAjustarCruces, DialogoClasificados


class EstadisticasTab(ttk.Frame):
    def __init__(self, parent, marco):
        super().__init__(parent, padding=8)
        self.marco = marco
        self.grupo_actual: str | None = None
        self.cuaderno = ttk.Notebook(self)
        self.cuaderno.pack(fill="both", expand=True)

        # Posiciones
        tab_pos = ttk.Frame(self.cuaderno, padding=10)
        self.cuaderno.add(tab_pos, text="Posiciones")
        barra = ttk.Frame(tab_pos)
        barra.pack(fill="x", pady=(0, 8))
        ttk.Label(barra, text="Grupo:").pack(side="left")
        self.var_grupo = tk.StringVar()
        self.combo_grupo = ttk.Combobox(barra, textvariable=self.var_grupo, state="readonly", width=22)
        self.combo_grupo.pack(side="left", padx=(6, 0))
        self.combo_grupo.bind("<<ComboboxSelected>>", self._al_elegir_grupo)
        ttk.Label(
            barra,
            text="Orden: Pts, DG, GF y enfrentamiento directo. Si persiste el empate: alfabético.",
            style="Subtitulo.TLabel",
        ).pack(side="left", padx=(14, 0))
        frame, self.tree_pos = crear_tree(
            tab_pos,
            [
                ("pos", "Pos"), ("equipo", "Equipo"), ("pj", "PJ"), ("g", "G"), ("gp", "GP"),
                ("pp", "PP"), ("p", "P"), ("gf", "GF"), ("gc", "GC"), ("dg", "DG"), ("pts", "Pts"),
            ],
            alto=16,
            anchos=[45, 240, 50, 45, 50, 50, 45, 55, 55, 55, 60],
            alineaciones=["center", "w", "center", "center", "center", "center", "center",
                          "center", "center", "center", "center"],
        )
        frame.pack(fill="both", expand=True)

        # Goleadores
        tab_gol = ttk.Frame(self.cuaderno, padding=10)
        self.cuaderno.add(tab_gol, text="Goleadores")
        ttk.Label(
            tab_gol,
            text="Goles y partidos jugados (PJ de su equipo) sumando fase de grupos y llave.",
            style="Subtitulo.TLabel",
        ).pack(anchor="w", pady=(0, 8))
        frame_g, self.tree_gol = crear_tree(
            tab_gol,
            [("jugador", "Jugador"), ("equipo", "Equipo"), ("goles", "Goles"), ("pj", "PJ")],
            alto=16,
            anchos=[260, 260, 80, 70],
            alineaciones=["w", "w", "center", "center"],
        )
        frame_g.pack(fill="both", expand=True)

        # Arqueros
        tab_arq = ttk.Frame(self.cuaderno, padding=10)
        self.cuaderno.add(tab_arq, text="Arqueros")
        barra_a = ttk.Frame(tab_arq)
        barra_a.pack(fill="x", pady=(0, 8))
        ttk.Label(barra_a, text="Ordenar por:").pack(side="left")
        self.var_orden = tk.StringVar(value="GEC (menor primero)")
        self.combo_orden = ttk.Combobox(
            barra_a, textvariable=self.var_orden, state="readonly", width=26,
            values=["GEC (menor primero)", "GEC/PJ (menor primero)"],
        )
        self.combo_orden.pack(side="left", padx=(6, 0))
        self.combo_orden.bind("<<ComboboxSelected>>", lambda _e: self._cargar_arqueros())
        frame_a, self.tree_arq = crear_tree(
            tab_arq,
            [("jugador", "Jugador"), ("equipo", "Equipo"), ("gec", "GEC"), ("pj", "PJ"), ("promedio", "GEC/PJ")],
            alto=16,
            anchos=[260, 260, 80, 70, 100],
            alineaciones=["w", "w", "center", "center", "center"],
        )
        frame_a.pack(fill="both", expand=True)

    def refrescar(self):
        torneo = self.marco.torneo
        grupos = [g["nombre"] for g in torneo.get("grupos", [])]
        self.combo_grupo.configure(values=grupos)
        if not grupos:
            self.grupo_actual = None
            self.var_grupo.set("")
        else:
            if self.grupo_actual not in grupos:
                self.grupo_actual = grupos[0]
            self.var_grupo.set(self.grupo_actual)
        self._cargar_posiciones()
        self._cargar_goleadores()
        self._cargar_arqueros()

    def _al_elegir_grupo(self, _event=None):
        self.grupo_actual = self.var_grupo.get() or None
        self._cargar_posiciones()

    def _cargar_posiciones(self):
        self.tree_pos.delete(*self.tree_pos.get_children())
        if not self.grupo_actual:
            return
        for f in tabla_grupo(self.marco.torneo, self.grupo_actual):
            self.tree_pos.insert(
                "", "end",
                values=(
                    f["posicion"], f["nombre"], f["pj"], f["g"], f["gp"], f["pp"], f["p"],
                    f["gf"], f["gc"], f["dg"], f["pts"],
                ),
            )

    def _cargar_goleadores(self):
        self.tree_gol.delete(*self.tree_gol.get_children())
        for f in tabla_goleadores(self.marco.torneo):
            self.tree_gol.insert("", "end", values=(f["nombre"], f["equipo_nombre"], f["goles"], f["pj"]))

    def _cargar_arqueros(self):
        self.tree_arq.delete(*self.tree_arq.get_children())
        orden = "promedio" if self.var_orden.get().startswith("GEC/PJ") else "gec"
        for f in tabla_arqueros(self.marco.torneo, orden):
            self.tree_arq.insert(
                "", "end",
                values=(f["nombre"], f["equipo_nombre"], f["gec"], f["pj"], f"{f['promedio']:.2f}"),
            )


class LlaveTab(ttk.Frame):
    def __init__(self, parent, marco):
        super().__init__(parent, padding=10)
        self.marco = marco

        barra = ttk.Frame(self)
        barra.pack(fill="x", pady=(0, 6))
        self.btn_finalizar = ttk.Button(
            barra, text="Finalizar fase de grupos", style="Primario.TButton", command=self._finalizar
        )
        self.btn_finalizar.pack(side="left")
        self.btn_clasificados = ttk.Button(
            barra, text="Elegir y ordenar clasificados", command=self._elegir_clasificados
        )
        self.btn_clasificados.pack(side="left", padx=(8, 0))
        self.btn_generar = ttk.Button(barra, text="Generar llave", command=self._generar)
        self.btn_generar.pack(side="left", padx=(8, 0))
        self.btn_ajustar = ttk.Button(barra, text="Ajustar cruces", command=self._ajustar)
        self.btn_ajustar.pack(side="left", padx=(8, 0))

        self.lbl_estado = ttk.Label(self, text="", style="Subtitulo.TLabel")
        self.lbl_estado.pack(anchor="w", pady=(0, 2))
        self.lbl_clasificados = ttk.Label(self, text="", wraplength=1080, justify="left")
        self.lbl_clasificados.pack(anchor="w", pady=(0, 2))
        self.lbl_campeon = ttk.Label(self, text="", style="Campeon.TLabel")
        self.lbl_campeon.pack(anchor="w", pady=(4, 6))

        cont = ttk.Frame(self)
        cont.pack(fill="both", expand=True)
        cont.rowconfigure(0, weight=1)
        cont.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(cont, highlightthickness=0, background=COLOR_FONDO)
        self.vsb = ttk.Scrollbar(cont, orient="vertical", command=self.canvas.yview)
        self.hsb = ttk.Scrollbar(cont, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=self.vsb.set, xscrollcommand=self.hsb.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.vsb.grid(row=0, column=1, sticky="ns")
        self.hsb.grid(row=1, column=0, sticky="ew")
        self.inner = ttk.Frame(self.canvas)
        self._ventana = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", self._actualizar_scroll)
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._ventana, height=e.height))

    def _actualizar_scroll(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def refrescar(self):
        torneo = self.marco.torneo
        grupos = torneo.get("grupos", [])
        finalizado = bool(torneo.get("estado", {}).get("grupos_finalizados"))
        clasificados = torneo.get("clasificados", [])
        clasif_validos = es_potencia_de_dos(len(clasificados))
        rondas = torneo.get("llave", {}).get("rondas", [])
        hay_jugados_llave = any(
            p.get("fase") == "llave" and p.get("jugado") for p in torneo.get("partidos", [])
        )

        self.btn_finalizar.configure(
            state="normal" if (grupos and not finalizado and len(torneo.get("equipos", [])) >= 4) else "disabled"
        )
        self.btn_clasificados.configure(state="normal" if finalizado else "disabled")
        self.btn_generar.configure(
            state="normal" if (finalizado and clasif_validos and not hay_jugados_llave) else "disabled"
        )
        self.btn_ajustar.configure(state="normal" if (rondas and not hay_jugados_llave) else "disabled")
        self.btn_generar.configure(
            text="Regenerar llave" if (rondas and not hay_jugados_llave) else "Generar llave"
        )

        if not grupos:
            estado = "Primero configura los grupos y carga los partidos de la fase de grupos."
        elif not finalizado:
            estado = (
                "Cuando termines los partidos de grupos, pulsa «Finalizar fase de grupos». "
                "Luego elige y ordena los clasificados."
            )
        elif not clasif_validos:
            estado = "Elige los clasificados (4, 8, 16… equipos) y ordénalos según el seed."
        elif not rondas:
            estado = "Clasificados listos. Pulsa «Generar llave» para armar los cruces."
        elif campeon(torneo):
            estado = "Torneo finalizado."
        else:
            estado = "Llave en juego: carga los resultados a medida que se juegan los partidos."
        self.lbl_estado.configure(text=estado)

        if clasificados:
            partes = [f"{i}. {nombre_equipo(torneo, eid)}" for i, eid in enumerate(clasificados, start=1)]
            self.lbl_clasificados.configure(text="Seed:   " + "   ·   ".join(partes))
        else:
            self.lbl_clasificados.configure(text="")

        campeon_id = campeon(torneo)
        self.lbl_campeon.configure(
            text=f"CAMPEÓN: {nombre_equipo(torneo, campeon_id)}" if campeon_id else ""
        )

        for hijo in self.inner.winfo_children():
            hijo.destroy()
        if not rondas:
            ttk.Label(
                self.inner,
                text="Todavía no hay llave generada.",
                style="Subtitulo.TLabel",
            ).pack(padx=16, pady=16)
        else:
            for ronda in rondas:
                columna = ttk.Frame(self.inner)
                columna.pack(side="left", anchor="n", padx=8, pady=8)
                ttk.Label(columna, text=ronda["nombre"], style="Ronda.TLabel").pack(pady=(0, 6))
                for pid in ronda["partidos"]:
                    partido = partido_por_id(torneo, pid)
                    if partido is not None:
                        self._construir_tarjeta(columna, partido)
        self.inner.update_idletasks()
        self._actualizar_scroll()

    def _construir_tarjeta(self, parent, partido: dict):
        torneo = self.marco.torneo
        pid = partido["id"]
        card = ttk.LabelFrame(parent, text=f"Partido {pid}", padding=8)
        card.pack(fill="x", pady=5)
        local_id, visitante_id = partido.get("local"), partido.get("visitante")
        local = nombre_equipo(torneo, local_id) if local_id else "Por definir"
        visitante = nombre_equipo(torneo, visitante_id) if visitante_id else "Por definir"

        ganador = None
        if partido.get("jugado"):
            gl, gv = partido.get("goles_local", 0), partido.get("goles_visitante", 0)
            if gl > gv:
                ganador = local_id
            elif gv > gl:
                ganador = visitante_id
            else:
                ganador = partido.get("penales")

        fila_l = ttk.Frame(card)
        fila_l.pack(fill="x")
        ttk.Label(
            fila_l, text=local,
            font=("TkDefaultFont", 10, "bold" if ganador == local_id else "normal"),
        ).pack(side="left")
        if partido.get("jugado"):
            ttk.Label(
                fila_l, text=str(partido.get("goles_local", 0)),
                font=("TkDefaultFont", 10, "bold"),
            ).pack(side="right")
        fila_v = ttk.Frame(card)
        fila_v.pack(fill="x", pady=(2, 0))
        ttk.Label(
            fila_v, text=visitante,
            font=("TkDefaultFont", 10, "bold" if ganador == visitante_id else "normal"),
        ).pack(side="left")
        if partido.get("jugado"):
            ttk.Label(
                fila_v, text=str(partido.get("goles_visitante", 0)),
                font=("TkDefaultFont", 10, "bold"),
            ).pack(side="right")
        if partido.get("jugado") and partido.get("goles_local") == partido.get("goles_visitante"):
            ttk.Label(card, text=descripcion_penales(torneo, partido), style="Aviso.TLabel").pack(
                anchor="w", pady=(4, 0)
            )

        botones = ttk.Frame(card)
        botones.pack(fill="x", pady=(7, 0))
        if not partido.get("jugado"):
            if local_id and visitante_id:
                ttk.Button(
                    botones, text="Cargar resultado", command=lambda p=pid: self._cargar(p)
                ).pack(side="left")
            else:
                ttk.Label(botones, text="Esperando ganadores…", style="Subtitulo.TLabel").pack(side="left")
        else:
            ttk.Button(botones, text="Editar", command=lambda p=pid: self._cargar(p)).pack(side="left")
            ttk.Button(botones, text="Borrar", command=lambda p=pid: self._borrar(p)).pack(
                side="left", padx=(6, 0)
            )

    # -- acciones -----------------------------------------------------------

    def _finalizar(self):
        torneo = self.marco.torneo
        pendientes = sum(len(cruces_pendientes_grupo(torneo, g["nombre"])) for g in torneo.get("grupos", []))
        if pendientes:
            if not messagebox.askyesno(
                "Finalizar fase de grupos",
                f"Quedan {pendientes} cruces de grupos sin cargar.\n\n"
                "¿Finalizar la fase de grupos de todos modos? Podrás seguir editando resultados.",
                parent=self,
            ):
                return
        self.marco.aplicar_cambio(finalizar_fase_grupos)

    def _elegir_clasificados(self):
        DialogoClasificados(
            self, self.marco.torneo,
            on_accept=lambda ids: self.marco.aplicar_cambio(establecer_clasificados, ids) is not None,
        )

    def _generar(self):
        torneo = self.marco.torneo
        if torneo.get("llave", {}).get("rondas"):
            if not messagebox.askyesno(
                "Regenerar llave",
                "Se generará nuevamente la llave y se perderán los cruces ajustados a mano. ¿Continuar?",
                parent=self,
            ):
                return
        self.marco.aplicar_cambio(generar_llave)

    def _ajustar(self):
        DialogoAjustarCruces(
            self, self.marco.torneo,
            on_accept=lambda cruces: self.marco.aplicar_cambio(
                ajustar_cruces_primera_ronda, cruces
            ) is not None,
        )

    def _cargar(self, pid: str):
        torneo = self.marco.torneo
        partido = partido_por_id(torneo, pid)
        if partido is None:
            return
        DialogoPartido(
            self, torneo,
            lambda datos: self.marco.aplicar_cambio(editar_resultado_partido, pid, **datos) is not None,
            partido=partido,
            titulo="Resultado de llave",
            subtitulo=descripcion_partido(torneo, pid),
        )

    def _borrar(self, pid: str):
        torneo = self.marco.torneo
        if not messagebox.askyesno(
            "Borrar resultado",
            f"¿Borrar el resultado de {descripcion_partido(torneo, pid)}?\n\n"
            "Si hay partidos posteriores ya jugados, se te pedirá confirmación antes de invalidarlos.",
            parent=self,
        ):
            return
        self.marco.aplicar_cambio(borrar_resultado_partido, pid)


__all__ = ["EstadisticasTab", "LlaveTab"]
