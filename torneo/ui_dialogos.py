"""Diálogos de la interfaz: importación, equipos, sorteo, movimiento y partido."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from .logica import letra_grupo
from .modelo import ErrorTorneo, equipo_por_id, grupo_de_equipo, nombre_equipo, nombre_jugador
from .ui_comun import (
    COLOR_PELIGRO,
    MarcoDesplazable,
    centrar_ventana,
    crear_tree,
)


class DialogoImportacion(tk.Toplevel):
    def __init__(self, parent, parseo: dict, on_confirm):
        super().__init__(parent)
        self.title("Importar equipos desde .txt")
        self.transient(parent.winfo_toplevel())
        self.resizable(True, True)
        self.on_confirm = on_confirm
        self.errores = parseo.get("errores", [])
        contenedor = ttk.Frame(self, padding=16)
        contenedor.pack(fill="both", expand=True)

        ttk.Label(contenedor, text="Resumen de la importación", style="Seccion.TLabel").pack(anchor="w")
        if self.errores:
            ttk.Label(
                contenedor,
                text=f"Se encontraron {len(self.errores)} errores. Corrige el archivo y vuelve a intentarlo.",
                style="Peligro.TLabel",
                wraplength=680,
            ).pack(anchor="w", pady=(6, 8))
            texto = tk.Text(contenedor, width=86, height=15, wrap="word", relief="solid", borderwidth=1)
            texto.pack(fill="both", expand=True)
            texto.insert("1.0", "\n".join(f"• {e}" for e in self.errores))
            texto.configure(state="disabled")
            ttk.Button(contenedor, text="Cerrar", command=self.destroy).pack(anchor="e", pady=(12, 0))
        else:
            ttk.Label(
                contenedor,
                text=(
                    f"Se encontraron {parseo['total_equipos']} equipos y "
                    f"{parseo['total_jugadores']} jugadores listos para importar."
                ),
            ).pack(anchor="w", pady=(6, 8))
            frame, tree = crear_tree(
                contenedor,
                [("equipo", "Equipo"), ("cantidad", "Jugadores"), ("nombres", "Plantilla")],
                alto=13,
                anchos=[190, 80, 420],
                alineaciones=["w", "center", "w"],
            )
            frame.pack(fill="both", expand=True)
            for equipo in parseo.get("equipos", []):
                tree.insert(
                    "", "end",
                    values=(equipo["nombre"], len(equipo["jugadores"]), ", ".join(equipo["jugadores"])),
                )
            botones = ttk.Frame(contenedor)
            botones.pack(fill="x", pady=(12, 0))
            ttk.Button(botones, text="Cancelar", command=self.destroy).pack(side="right")
            ttk.Button(botones, text="Confirmar importación", style="Primario.TButton",
                       command=self._confirmar).pack(side="right", padx=(0, 8))
        centrar_ventana(self, parent.winfo_toplevel(), 780, 480)
        self.grab_set()

    def _confirmar(self):
        if self.on_confirm():
            self.destroy()


class DialogoEquipo(tk.Toplevel):
    """Alta manual de un equipo con su lista de jugadores."""

    def __init__(self, parent, on_accept):
        super().__init__(parent)
        self.title("Agregar equipo")
        self.transient(parent.winfo_toplevel())
        self.on_accept = on_accept
        contenedor = ttk.Frame(self, padding=16)
        contenedor.pack(fill="both", expand=True)
        ttk.Label(contenedor, text="Nombre del equipo:").pack(anchor="w")
        self.var_nombre = tk.StringVar()
        entrada = ttk.Entry(contenedor, textvariable=self.var_nombre, width=48)
        entrada.pack(fill="x", pady=(4, 12))
        ttk.Label(contenedor, text="Jugadores (uno por línea):").pack(anchor="w")
        self.texto = tk.Text(contenedor, width=48, height=12, wrap="none", relief="solid", borderwidth=1)
        self.texto.pack(fill="both", expand=True, pady=(4, 12))
        botones = ttk.Frame(contenedor)
        botones.pack(fill="x")
        ttk.Button(botones, text="Cancelar", command=self.destroy).pack(side="right")
        ttk.Button(botones, text="Agregar equipo", style="Primario.TButton",
                   command=self._aceptar).pack(side="right", padx=(0, 8))
        entrada.focus_set()
        self.bind("<Return>", lambda _e: self._aceptar() if self.focus_get() is entrada else None)
        centrar_ventana(self, parent.winfo_toplevel(), 460, 430)
        self.grab_set()

    def _aceptar(self):
        nombre = self.var_nombre.get()
        jugadores = [linea.strip() for linea in self.texto.get("1.0", "end").splitlines() if linea.strip()]
        if self.on_accept(nombre, jugadores):
            self.destroy()


class DialogoSorteo(tk.Toplevel):
    """Define cantidad de grupos y tamaños, y realiza el sorteo."""

    def __init__(self, parent, torneo: dict, on_accept):
        super().__init__(parent)
        self.title("Configurar grupos y sortear")
        self.transient(parent.winfo_toplevel())
        self.resizable(False, False)
        self.torneo = torneo
        self.on_accept = on_accept
        self.n_equipos = len(torneo.get("equipos", []))
        self.max_grupos = max(1, self.n_equipos // 2)

        contenedor = ttk.Frame(self, padding=16)
        contenedor.pack(fill="both", expand=True)
        ttk.Label(contenedor, text="Cantidad de grupos:").grid(row=0, column=0, sticky="w")
        grupos_previos = torneo.get("grupos", [])
        inicial = len(grupos_previos) if grupos_previos else (2 if self.n_equipos >= 4 else 1)
        inicial = max(1, min(inicial, self.max_grupos))
        self.var_grupos = tk.StringVar(value=str(inicial))
        self.spin_grupos = ttk.Spinbox(
            contenedor, from_=1, to=self.max_grupos, textvariable=self.var_grupos,
            width=6, command=self._cambiar_cantidad,
        )
        self.spin_grupos.grid(row=0, column=1, sticky="w", padx=(8, 0))
        ttk.Label(
            contenedor,
            text=f"Hay {self.n_equipos} equipos. Cada grupo necesita al menos 2.",
            style="Subtitulo.TLabel",
        ).grid(row=1, column=0, columnspan=3, sticky="w", pady=(4, 12))

        ttk.Label(contenedor, text="Equipos por grupo:", style="Seccion.TLabel").grid(
            row=2, column=0, columnspan=3, sticky="w"
        )
        self.frame_tamanos = ttk.Frame(contenedor)
        self.frame_tamanos.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(6, 6))
        self.frame_tamanos.columnconfigure(1, weight=1)
        self.filas: list[tuple[str, tk.StringVar, ttk.Spinbox]] = []

        self.lbl_suma = ttk.Label(contenedor, text="")
        self.lbl_suma.grid(row=4, column=0, columnspan=3, sticky="w", pady=(4, 12))

        botones = ttk.Frame(contenedor)
        botones.grid(row=5, column=0, columnspan=3, sticky="ew")
        ttk.Button(botones, text="Repartir automáticamente", command=self._repartir).pack(side="left")
        ttk.Button(botones, text="Cancelar", command=self.destroy).pack(side="right")
        ttk.Button(botones, text="Sortear", style="Primario.TButton", command=self._sortear).pack(
            side="right", padx=(0, 8)
        )
        self._repartir()
        centrar_ventana(self, parent.winfo_toplevel(), 430, max(300, 230 + 30 * inicial))
        self.grab_set()

    def _cantidad(self) -> int:
        try:
            g = int(self.var_grupos.get())
        except ValueError:
            g = 1
        return max(1, min(g, self.max_grupos))

    def _cambiar_cantidad(self):
        self._repartir()

    def _repartir(self):
        g = self._cantidad()
        self.var_grupos.set(str(g))
        base, resto = divmod(self.n_equipos, g)
        if base < 2:
            base = 2
            resto = max(0, self.n_equipos - base * g)
        tamanos = [base + (1 if i < resto else 0) for i in range(g)]
        for hijo in self.frame_tamanos.winfo_children():
            hijo.destroy()
        self.filas = []
        for i, tam in enumerate(tamanos):
            ttk.Label(self.frame_tamanos, text=f"{letra_grupo(i)}:").grid(
                row=i, column=0, sticky="w", pady=2, padx=(0, 8)
            )
            var = tk.StringVar(value=str(tam))
            spin = ttk.Spinbox(
                self.frame_tamanos, from_=2, to=max(2, self.n_equipos - 1),
                textvariable=var, width=6, command=self._actualizar_suma,
            )
            spin.grid(row=i, column=1, sticky="w", pady=2)
            var.trace_add("write", lambda *_a: self._actualizar_suma())
            self.filas.append((letra_grupo(i), var, spin))
        self._actualizar_suma()
        self.update_idletasks()
        try:
            self.geometry(f"430x{max(300, 200 + 30 * g)}")
        except tk.TclError:
            pass

    def _leer_tamanos(self) -> list[int] | None:
        tamanos = []
        for _nombre, var, _spin in self.filas:
            try:
                valor = int(var.get())
            except ValueError:
                return None
            tamanos.append(valor)
        return tamanos

    def _actualizar_suma(self):
        tamanos = self._leer_tamanos()
        if tamanos is None:
            self.lbl_suma.configure(text="Revisa los tamaños ingresados.", style="Peligro.TLabel")
            return
        suma = sum(tamanos)
        if suma == self.n_equipos:
            self.lbl_suma.configure(
                text=f"Suma: {suma} de {self.n_equipos} equipos. Listo para sortear.",
                style="Exito.TLabel",
            )
        else:
            self.lbl_suma.configure(
                text=f"Suma: {suma} de {self.n_equipos} equipos. Ajusta los tamaños.",
                style="Peligro.TLabel",
            )

    def _sortear(self):
        tamanos = self._leer_tamanos()
        if tamanos is None:
            messagebox.showwarning("Datos inválidos", "Los tamaños de los grupos deben ser números enteros.", parent=self)
            return
        if any(t < 2 for t in tamanos):
            messagebox.showwarning("Datos inválidos", "Cada grupo debe tener al menos 2 equipos.", parent=self)
            return
        if sum(tamanos) != self.n_equipos:
            messagebox.showwarning(
                "Datos inválidos",
                f"La suma de los equipos por grupo debe ser {self.n_equipos}.",
                parent=self,
            )
            return
        if self.on_accept(tamanos):
            self.destroy()


class DialogoMoverEquipo(tk.Toplevel):
    def __init__(self, parent, torneo: dict, on_accept):
        super().__init__(parent)
        self.title("Mover equipo de grupo")
        self.transient(parent.winfo_toplevel())
        self.resizable(False, False)
        self.torneo = torneo
        self.on_accept = on_accept
        grupos = torneo.get("grupos", [])
        if not grupos:
            self.destroy()
            return
        contenedor = ttk.Frame(self, padding=16)
        contenedor.pack(fill="both", expand=True)
        ttk.Label(contenedor, text="Equipo:").grid(row=0, column=0, sticky="w", pady=4)
        self.var_equipo = tk.StringVar()
        self.mapa_equipos: dict[str, str] = {}
        valores = []
        for eq in torneo["equipos"]:
            g = grupo_de_equipo(torneo, eq["id"]) or "Sin grupo"
            texto = f"{eq['nombre']} ({g})"
            self.mapa_equipos[texto] = eq["id"]
            valores.append(texto)
        self.combo_equipo = ttk.Combobox(contenedor, textvariable=self.var_equipo, values=valores,
                                         state="readonly", width=42)
        self.combo_equipo.grid(row=0, column=1, sticky="w", pady=4)
        ttk.Label(contenedor, text="Grupo de destino:").grid(row=1, column=0, sticky="w", pady=4)
        self.var_grupo = tk.StringVar()
        nombres = [g["nombre"] for g in grupos]
        self.combo_grupo = ttk.Combobox(contenedor, textvariable=self.var_grupo, values=nombres,
                                        state="readonly", width=42)
        self.combo_grupo.grid(row=1, column=1, sticky="w", pady=4)
        if valores:
            self.var_equipo.set(valores[0])
            actual = grupo_de_equipo(torneo, self.mapa_equipos[valores[0]])
            otra = next((n for n in nombres if n != actual), nombres[0])
            self.var_grupo.set(otra)
        botones = ttk.Frame(contenedor)
        botones.grid(row=2, column=0, columnspan=2, sticky="e", pady=(12, 0))
        ttk.Button(botones, text="Cancelar", command=self.destroy).pack(side="right")
        ttk.Button(botones, text="Mover", style="Primario.TButton", command=self._aceptar).pack(
            side="right", padx=(0, 8)
        )
        centrar_ventana(self, parent.winfo_toplevel(), 520, 160)
        self.grab_set()

    def _aceptar(self):
        eid = self.mapa_equipos.get(self.var_equipo.get())
        grupo = self.var_grupo.get()
        if not eid or not grupo:
            messagebox.showwarning("Faltan datos", "Elige un equipo y un grupo de destino.", parent=self)
            return
        if self.on_accept(eid, grupo):
            self.destroy()


class DialogoPartido(tk.Toplevel):
    """Carga o edici?n de un resultado (grupos o llave)."""

    def __init__(self, parent, torneo: dict, on_accept, *, partido=None,
                 local_id=None, visitante_id=None, titulo="Resultado del partido", subtitulo="",
                 fase="llave"):
        super().__init__(parent)
        self.title(titulo)
        self.transient(parent.winfo_toplevel())
        self.resizable(False, False)
        self.torneo = torneo
        self.on_accept = on_accept
        self._cargando = True
        if partido is not None:
            local_id = partido.get("local")
            visitante_id = partido.get("visitante")
            fase = partido.get("fase", fase)
        self.fase = fase
        self.local_id = local_id
        self.visitante_id = visitante_id
        self.eq_local = equipo_por_id(torneo, local_id)
        self.eq_visitante = equipo_por_id(torneo, visitante_id)
        if self.eq_local is None or self.eq_visitante is None:
            self.destroy()
            return
        self.jugadores_local = self.eq_local["jugadores"]
        self.jugadores_visitante = self.eq_visitante["jugadores"]
        self.nombres_local = [j["nombre"] for j in self.jugadores_local]
        self.mapa_local = {j["nombre"]: j["id"] for j in self.jugadores_local}
        self.nombres_visitante = [j["nombre"] for j in self.jugadores_visitante]
        self.mapa_visitante = {j["nombre"]: j["id"] for j in self.jugadores_visitante}
        self.filas = {"local": [], "visitante": []}

        contenedor = ttk.Frame(self, padding=16)
        contenedor.pack(fill="both", expand=True)
        ttk.Label(
            contenedor,
            text=f"{self.eq_local['nombre']}  vs  {self.eq_visitante['nombre']}",
            style="Seccion.TLabel",
        ).pack(anchor="w")
        if subtitulo:
            ttk.Label(contenedor, text=subtitulo, style="Subtitulo.TLabel").pack(anchor="w", pady=(2, 10))
        else:
            ttk.Frame(contenedor, height=8).pack()

        columnas = ttk.Frame(contenedor)
        columnas.pack(fill="both", expand=True)
        columnas.columnconfigure(0, weight=1, uniform="col")
        columnas.columnconfigure(1, weight=1, uniform="col")
        self.var_goles_local = tk.StringVar(value="0")
        self.var_goles_visitante = tk.StringVar(value="0")
        self.var_arq_local = tk.StringVar()
        self.var_arq_visitante = tk.StringVar()
        self.var_penales = tk.StringVar(value="")

        self._construir_lado(contenedor, columnas, 0, "local", self.eq_local, self.var_goles_local,
                             self.var_arq_local, self.nombres_local)
        self._construir_lado(contenedor, columnas, 1, "visitante", self.eq_visitante,
                             self.var_goles_visitante, self.var_arq_visitante, self.nombres_visitante)

        self.marco_penales = ttk.LabelFrame(contenedor, text="Definici?n por empate", padding=10)
        self.marco_penales.pack(fill="x", pady=(12, 4))
        self.lbl_penales = ttk.Label(self.marco_penales, text="")
        self.lbl_penales.pack(anchor="w")
        radios = ttk.Frame(self.marco_penales)
        radios.pack(anchor="w", pady=(6, 0))
        self.radio_sin = ttk.Radiobutton(
            radios, text="Sin penales (1 punto para cada equipo)", variable=self.var_penales, value="sin_penales"
        )
        self.radio_local = ttk.Radiobutton(
            radios, text=f"Gan? por penales: {self.eq_local['nombre']}", variable=self.var_penales, value=self.local_id
        )
        self.radio_visitante = ttk.Radiobutton(
            radios, text=f"Gan? por penales: {self.eq_visitante['nombre']}", variable=self.var_penales, value=self.visitante_id
        )
        self.radio_sin.pack(side="left", padx=(0, 18))
        self.radio_local.pack(side="left", padx=(0, 18))
        self.radio_visitante.pack(side="left")

        botones = ttk.Frame(contenedor)
        botones.pack(fill="x", pady=(14, 0))
        ttk.Button(botones, text="Cancelar", command=self.destroy).pack(side="right")
        ttk.Button(botones, text="Guardar resultado", style="Primario.TButton",
                   command=self._guardar).pack(side="right", padx=(0, 8))

        if partido is not None and partido.get("jugado"):
            self._cargar_partido(partido)
        else:
            self.var_arq_local.set("")
            self.var_arq_visitante.set("")

        self.var_goles_local.trace_add("write", lambda *_a: self._al_cambiar_marcador())
        self.var_goles_visitante.trace_add("write", lambda *_a: self._al_cambiar_marcador())
        self._cargando = False
        self._actualizar_penales(preservar=True)
        centrar_ventana(self, parent.winfo_toplevel(), 760, 590)
        self.grab_set()

    def _construir_lado(self, contenedor, columnas, columna, lado, equipo, var_goles, var_arq, nombres):
        panel = ttk.LabelFrame(columnas, text=equipo["nombre"], padding=10)
        panel.grid(row=0, column=columna, sticky="nsew", padx=(0, 8) if columna == 0 else (8, 0))
        fila_goles = ttk.Frame(panel)
        fila_goles.pack(fill="x", pady=(0, 8))
        ttk.Label(fila_goles, text="Goles:", font=("TkDefaultFont", 11, "bold")).pack(side="left")
        spin = ttk.Spinbox(fila_goles, from_=0, to=99, textvariable=var_goles, width=5, font=("TkDefaultFont", 11, "bold"))
        spin.pack(side="left", padx=(8, 0))
        ttk.Label(panel, text="Goleadores (opcional; pueden quedar goles sin autor):").pack(anchor="w")
        self._marcos_goleadores = getattr(self, "_marcos_goleadores", {})
        self._marcos_goleadores[lado] = ttk.Frame(panel)
        self._marcos_goleadores[lado].pack(fill="x", pady=(4, 2))
        ttk.Button(
            panel, text="+ Agregar goleador",
            command=lambda l=lado: self._agregar_fila(l),
        ).pack(anchor="w", pady=(0, 8))
        ttk.Label(panel, text="Arquero:").pack(anchor="w")
        combo = ttk.Combobox(panel, textvariable=var_arq, values=[""] + nombres, state="readonly", width=30)
        combo.pack(fill="x", pady=(3, 0))

    def _agregar_fila(self, lado, jugador_id=None, cantidad=1):
        nombres = self.nombres_local if lado == "local" else self.nombres_visitante
        if not nombres:
            return
        if jugador_id:
            nombre = nombre_jugador(self.torneo, jugador_id)
            if nombre not in nombres:
                nombre = nombres[0]
        else:
            nombre = nombres[0]
        marco = self._marcos_goleadores[lado]
        fila_frame = ttk.Frame(marco)
        fila_frame.pack(fill="x", pady=1)
        var_j = tk.StringVar(value=nombre)
        var_c = tk.StringVar(value=str(cantidad))
        combo = ttk.Combobox(fila_frame, textvariable=var_j, values=nombres, state="readonly", width=21)
        combo.pack(side="left")
        spin = ttk.Spinbox(fila_frame, from_=1, to=99, textvariable=var_c, width=5)
        spin.pack(side="left", padx=(4, 4))
        fila = {"frame": fila_frame, "var_jugador": var_j, "var_cantidad": var_c}
        btn = ttk.Button(fila_frame, text="Quitar", width=7,
                         command=lambda l=lado, f=fila: self._quitar_fila(l, f))
        btn.pack(side="left")
        self.filas[lado].append(fila)

    def _quitar_fila(self, lado, fila):
        if fila in self.filas[lado]:
            self.filas[lado].remove(fila)
        fila["frame"].destroy()

    def _cargar_partido(self, partido):
        self.var_goles_local.set(str(partido.get("goles_local", 0)))
        self.var_goles_visitante.set(str(partido.get("goles_visitante", 0)))
        for lado, campo, var_arq in (
            ("local", "goleadores_local", "var_arq_local"),
            ("visitante", "goleadores_visitante", "var_arq_visitante"),
        ):
            for g in partido.get(campo, []) or []:
                self._agregar_fila(lado, g.get("jugador"), g.get("cantidad", 1))
        if partido.get("arquero_local"):
            self.var_arq_local.set(nombre_jugador(self.torneo, partido["arquero_local"]))
        if partido.get("arquero_visitante"):
            self.var_arq_visitante.set(nombre_jugador(self.torneo, partido["arquero_visitante"]))
        if partido.get("penales"):
            self.var_penales.set(partido["penales"])
        elif partido.get("jugado") and partido.get("goles_local") == partido.get("goles_visitante") and self.fase == "grupos":
            self.var_penales.set("sin_penales")

    def _scores(self):
        try:
            gl = int(self.var_goles_local.get())
            gv = int(self.var_goles_visitante.get())
        except (ValueError, tk.TclError):
            return None
        if gl < 0 or gv < 0:
            return None
        return gl, gv

    def _al_cambiar_marcador(self):
        if not self._cargando:
            self._actualizar_penales(preservar=True)

    def _actualizar_penales(self, preservar=True):
        if not hasattr(self, "radio_local"):
            return
        scores = self._scores()
        empate = bool(scores and scores[0] == scores[1])
        if empate:
            self.radio_local.configure(state="normal")
            self.radio_visitante.configure(state="normal")
            if self.fase == "grupos":
                self.radio_sin.configure(state="normal")
                if not preservar or self.var_penales.get() not in (self.local_id, self.visitante_id, "sin_penales"):
                    self.var_penales.set("sin_penales")
                self.lbl_penales.configure(
                    text="El resultado es parejo: elige si hubo penales o si se reparte 1 punto a cada equipo.",
                    style="Aviso.TLabel",
                )
            else:
                self.radio_sin.configure(state="disabled")
                self.lbl_penales.configure(
                    text="El resultado es parejo: marca obligatoriamente qui?n gan? por penales.",
                    style="Aviso.TLabel",
                )
                if not preservar or self.var_penales.get() not in (self.local_id, self.visitante_id):
                    self.var_penales.set("")
        else:
            self.radio_local.configure(state="disabled")
            self.radio_visitante.configure(state="disabled")
            self.radio_sin.configure(state="disabled")
            self.var_penales.set("")
            self.lbl_penales.configure(text="Solo se habilita cuando el resultado es parejo.", style="TLabel")

    def _leer_goleadores(self, lado):
        filas = self.filas[lado]
        mapa = self.mapa_local if lado == "local" else self.mapa_visitante
        resultado = []
        for fila in filas:
            nombre = fila["var_jugador"].get()
            jid = mapa.get(nombre)
            if not jid:
                raise ErrorTorneo("Selecciona un jugador en cada fila de goleadores.")
            try:
                cantidad = int(fila["var_cantidad"].get())
            except (ValueError, tk.TclError):
                raise ErrorTorneo(
                    f"La cantidad de goles de {nombre} debe ser un número entero mayor que cero."
                )
            resultado.append({"jugador": jid, "cantidad": cantidad})
        return resultado

    def _datos(self):
        scores = self._scores()
        if scores is None:
            raise ErrorTorneo("Los goles deben ser números enteros mayores o iguales a cero.")
        gl, gv = scores
        goleadores_local = self._leer_goleadores("local")
        goleadores_visitante = self._leer_goleadores("visitante")
        arquero_local = self.mapa_local.get(self.var_arq_local.get())
        arquero_visitante = self.mapa_visitante.get(self.var_arq_visitante.get())
        if not arquero_local:
            raise ErrorTorneo(f"Debes elegir el arquero de {self.eq_local['nombre']}.")
        if not arquero_visitante:
            raise ErrorTorneo(f"Debes elegir el arquero de {self.eq_visitante['nombre']}.")
        penales = self.var_penales.get() if gl == gv else None
        if gl == gv:
            if self.fase == "grupos":
                if penales not in (self.local_id, self.visitante_id, "sin_penales"):
                    raise ErrorTorneo("El resultado es parejo: elige un ganador por penales o empate sin penales.")
                if penales == "sin_penales":
                    penales = None
            elif penales not in (self.local_id, self.visitante_id):
                raise ErrorTorneo("El resultado es parejo: debes marcar qui?n gan? por penales.")
        return {
            "goles_local": gl,
            "goles_visitante": gv,
            "goleadores_local": goleadores_local,
            "goleadores_visitante": goleadores_visitante,
            "arquero_local": arquero_local,
            "arquero_visitante": arquero_visitante,
            "penales": penales,
        }

    def _guardar(self):
        try:
            datos = self._datos()
        except ErrorTorneo as exc:
            messagebox.showwarning("Revisa el resultado", str(exc), parent=self)
            return
        if self.on_accept(datos):
            self.destroy()


__all__ = [
    "DialogoImportacion",
    "DialogoEquipo",
    "DialogoSorteo",
    "DialogoMoverEquipo",
    "DialogoPartido",
]
