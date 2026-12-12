import ast
import os
import re
import shutil
import subprocess
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


def buscar_minizinc():
    """Intenta encontrar el ejecutable de MiniZinc en el sistema."""
    ruta = shutil.which("minizinc")
    if ruta:
        return ruta
    posibles_windows = [
        r"C:\Program Files\MiniZinc\minizinc.exe",
        r"C:\Program Files (x86)\MiniZinc\minizinc.exe",
        os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Programs\MiniZinc\minizinc.exe"),
    ]
    for p in posibles_windows:
        if p and os.path.isfile(p):
            return p
    return "minizinc"


class MinPolGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("MinPol - Minimización de Polarización (MiniZinc GUI)")
        self.root.geometry("1220x780")
        self.root.minsize(1000, 650)

        base_dir = os.path.dirname(os.path.abspath(__file__))
        parent_dir = os.path.dirname(base_dir)
        mzn_default = os.path.join(parent_dir, "Proyecto.mzn")
        if not os.path.isfile(mzn_default):
            mzn_default = os.path.join(os.getcwd(), "Proyecto.mzn")
        if not os.path.isfile(mzn_default):
            mzn_default = os.path.join(base_dir, "Proyecto.mzn")

        self.var_mzn_path = tk.StringVar(value=mzn_default)
        self.var_minizinc_exe = tk.StringVar(value=buscar_minizinc())
        self.var_solver = tk.StringVar(value="highs")
        self.var_timeout = tk.StringVar(value="180")

        # Parámetros globales
        self.var_n = tk.StringVar(value="20")
        self.var_m = tk.StringVar(value="5")
        self.var_ct = tk.StringVar(value="20")
        self.var_maxM = tk.StringVar(value="18")
        self.var_status = tk.StringVar(value="Listo. Cargue un archivo .mpl/.dzn o edite los datos.")

        # Celdas dinámicas de entrada y datos del último gráfico
        self.entries_p = []
        self.entries_v = []
        self.entries_ce = []
        self.entries_c = []
        self.last_chart_data = None

        self._construir_ui()
        self._cargar_ejemplo_enunciado()

    def _construir_ui(self):
        # Barra superior de configuración
        top_frame = ttk.LabelFrame(self.root, text="Configuración de Ejecución y Archivos", padding=8)
        top_frame.pack(fill="x", padx=10, pady=(8, 4))

        ttk.Label(top_frame, text="Modelo (.mzn):").grid(row=0, column=0, sticky="w", padx=4, pady=2)
        ttk.Entry(top_frame, textvariable=self.var_mzn_path, width=44).grid(row=0, column=1, sticky="ew", padx=4)
        ttk.Button(top_frame, text="Buscar .mzn", command=self._seleccionar_mzn).grid(row=0, column=2, padx=4)

        ttk.Label(top_frame, text="Solver:").grid(row=0, column=3, sticky="w", padx=(10, 4))
        solver_cb = ttk.Combobox(
            top_frame,
            textvariable=self.var_solver,
            values=["highs", "cbc", "coinbc", "gecode"],
            width=10,
            state="normal",
        )
        solver_cb.grid(row=0, column=4, padx=4)

        ttk.Label(top_frame, text="Timeout (s):").grid(row=0, column=5, sticky="w", padx=(10, 4))
        ttk.Entry(top_frame, textvariable=self.var_timeout, width=6).grid(row=0, column=6, padx=4)

        ttk.Label(top_frame, text="MiniZinc:").grid(row=0, column=7, sticky="w", padx=(10, 4))
        ttk.Entry(top_frame, textvariable=self.var_minizinc_exe, width=26).grid(row=0, column=8, padx=4)

        top_frame.columnconfigure(1, weight=1)

        # Fila 2: Botones de entrada / ejecución
        btn_frame = ttk.Frame(self.root, padding=(10, 4))
        btn_frame.pack(fill="x")

        ttk.Button(btn_frame, text="Cargar .mpl / .dzn", command=self._cargar_mpl).pack(side="left", padx=(0, 6))
        ttk.Button(btn_frame, text="Cargar ejemplo PDF (2.4)", command=self._cargar_ejemplo_enunciado).pack(
            side="left", padx=6
        )
        ttk.Button(btn_frame, text="Guardar como .mpl", command=self._guardar_mpl).pack(side="left", padx=6)

        self.btn_ejecutar = tk.Button(
            btn_frame,
            text="▶ Generar DatosProyecto.dzn y Ejecutar Modelo",
            command=self._ejecutar_modelo,
            bg="#1b6ca8",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            padx=14,
            pady=5,
            cursor="hand2",
        )
        self.btn_ejecutar.pack(side="right")

        # Panel principal dividido
        paned = ttk.PanedWindow(self.root, orient="horizontal")
        paned.pack(fill="both", expand=True, padx=10, pady=6)

        # ---------------- PANEL IZQUIERDO: ENTRADA ----------------
        left_panel = ttk.LabelFrame(paned, text="Datos de Entrada (Instancia MinPol)", padding=8)
        paned.add(left_panel, weight=1)

        scalars_frame = ttk.Frame(left_panel)
        scalars_frame.pack(fill="x", pady=(0, 8))

        ttk.Label(scalars_frame, text="Personas (n):").grid(row=0, column=0, sticky="w", padx=4)
        ttk.Entry(scalars_frame, textvariable=self.var_n, width=8).grid(row=0, column=1, padx=4)

        ttk.Label(scalars_frame, text="Opiniones (m):").grid(row=0, column=2, sticky="w", padx=(10, 4))
        ttk.Entry(scalars_frame, textvariable=self.var_m, width=6).grid(row=0, column=3, padx=4)
        ttk.Button(scalars_frame, text="Ajustar tabla a m", command=self._ajustar_m).grid(row=0, column=4, padx=4)

        ttk.Label(scalars_frame, text="Costo máx (ct):").grid(row=1, column=0, sticky="w", padx=4, pady=4)
        ttk.Entry(scalars_frame, textvariable=self.var_ct, width=8).grid(row=1, column=1, padx=4, pady=4)

        ttk.Label(scalars_frame, text="Movs máx (MaxMovs):").grid(row=1, column=2, sticky="w", padx=(10, 4), pady=4)
        ttk.Entry(scalars_frame, textvariable=self.var_maxM, width=6).grid(row=1, column=3, padx=4, pady=4)

        # Área con scroll para vectores y matriz
        canvas_container = ttk.Frame(left_panel)
        canvas_container.pack(fill="both", expand=True)

        self.in_canvas = tk.Canvas(canvas_container, highlightthickness=0)
        v_scroll = ttk.Scrollbar(canvas_container, orient="vertical", command=self.in_canvas.yview)
        h_scroll = ttk.Scrollbar(canvas_container, orient="horizontal", command=self.in_canvas.xview)

        self.in_scroll_frame = ttk.Frame(self.in_canvas)
        self.in_scroll_frame.bind(
            "<Configure>", lambda e: self.in_canvas.configure(scrollregion=self.in_canvas.bbox("all"))
        )
        self.in_canvas.create_window((0, 0), window=self.in_scroll_frame, anchor="nw")
        self.in_canvas.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        self.in_canvas.bind("<Enter>", lambda e: self.in_canvas.bind_all("<MouseWheel>", self._on_mousewheel))
        self.in_canvas.bind("<Leave>", lambda e: self.in_canvas.unbind_all("<MouseWheel>"))

        self.in_canvas.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")
        canvas_container.rowconfigure(0, weight=1)
        canvas_container.columnconfigure(0, weight=1)

        # ---------------- PANEL DERECHO: RESULTADOS ----------------
        right_panel = ttk.LabelFrame(paned, text="Resultados de la Solución", padding=8)
        paned.add(right_panel, weight=1)

        summary_frame = ttk.Frame(right_panel)
        summary_frame.pack(fill="x", pady=(0, 8))

        self.lbl_estado = ttk.Label(summary_frame, text="Estado: -", font=("Segoe UI", 10, "bold"))
        self.lbl_estado.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))

        self.lbl_pol = ttk.Label(summary_frame, text="Polarización mínima: -", font=("Segoe UI", 10, "bold"))
        self.lbl_pol.grid(row=1, column=0, sticky="w", padx=(0, 18))

        self.lbl_mediana = ttk.Label(summary_frame, text="Mediana: -")
        self.lbl_mediana.grid(row=1, column=1, sticky="w", padx=(0, 18))

        self.lbl_costo = ttk.Label(summary_frame, text="Costo usado: -")
        self.lbl_costo.grid(row=2, column=0, sticky="w", padx=(0, 18), pady=2)

        self.lbl_movs = ttk.Label(summary_frame, text="Movimientos usados: -")
        self.lbl_movs.grid(row=2, column=1, sticky="w", padx=(0, 18), pady=2)

        self.lbl_tiempo = ttk.Label(summary_frame, text="Tiempo ejecución: -")
        self.lbl_tiempo.grid(row=3, column=0, sticky="w", padx=(0, 18), pady=2)

        tabs = ttk.Notebook(right_panel)
        tabs.pack(fill="both", expand=True)

        # Tab 1: Movimientos y distribución
        tab_resumen = ttk.Frame(tabs, padding=6)
        tabs.add(tab_resumen, text="Movimientos y Distribución")

        self.txt_resumen = tk.Text(tab_resumen, wrap="word", font=("Consolas", 10), height=14)
        scroll_res = ttk.Scrollbar(tab_resumen, orient="vertical", command=self.txt_resumen.yview)
        self.txt_resumen.configure(yscrollcommand=scroll_res.set)
        self.txt_resumen.pack(side="left", fill="both", expand=True)
        scroll_res.pack(side="right", fill="y")

        # Tab 2: Gráfico comparativo
        tab_grafico = ttk.Frame(tabs, padding=6)
        tabs.add(tab_grafico, text="Gráfico Antes vs Después")

        self.chart_canvas = tk.Canvas(tab_grafico, bg="white", highlightthickness=1, highlightbackground="#cccccc")
        self.chart_canvas.pack(fill="both", expand=True)
        self.chart_canvas.bind("<Configure>", self._on_chart_resize)

        # Tab 3: Archivo .dzn y Log MiniZinc
        tab_log = ttk.Frame(tabs, padding=6)
        tabs.add(tab_log, text="DatosProyecto.dzn y Log MiniZinc")

        self.txt_log = tk.Text(tab_log, wrap="none", font=("Consolas", 9))
        scroll_log_y = ttk.Scrollbar(tab_log, orient="vertical", command=self.txt_log.yview)
        scroll_log_x = ttk.Scrollbar(tab_log, orient="horizontal", command=self.txt_log.xview)
        self.txt_log.configure(yscrollcommand=scroll_log_y.set, xscrollcommand=scroll_log_x.set)
        self.txt_log.grid(row=0, column=0, sticky="nsew")
        scroll_log_y.grid(row=0, column=1, sticky="ns")
        scroll_log_x.grid(row=1, column=0, sticky="ew")
        tab_log.rowconfigure(0, weight=1)
        tab_log.columnconfigure(0, weight=1)

        status_bar = ttk.Label(self.root, textvariable=self.var_status, relief="sunken", anchor="w", padding=(8, 3))
        status_bar.pack(fill="x", side="bottom")

    def _on_mousewheel(self, event):
        self.in_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _on_chart_resize(self, event):
        if self.last_chart_data and event.width > 50 and event.height > 50:
            p_ini, p_fin, v_vals = self.last_chart_data
            self._dibujar_grafico(p_ini, p_fin, v_vals, event.width, event.height)

    # ---------------- TABLAS DINÁMICAS ----------------
    def _construir_tablas_entrada(self, m, p_vals=None, v_vals=None, ce_vals=None, c_vals=None):
        for w in self.in_scroll_frame.winfo_children():
            w.destroy()

        self.entries_p = []
        self.entries_v = []
        self.entries_ce = []
        self.entries_c = []

        lbl1 = ttk.Label(self.in_scroll_frame, text="Opiniones (p_i, v_i, ce_i):", font=("Segoe UI", 9, "bold"))
        lbl1.grid(row=0, column=0, columnspan=4, sticky="w", pady=(2, 4))

        headers = ["Opinión", "Población inicial (p_i)", "Valor (v_i)", "Costo extra (ce_i)"]
        for col, h in enumerate(headers):
            ttk.Label(self.in_scroll_frame, text=h, font=("Segoe UI", 8, "bold")).grid(
                row=1, column=col, padx=4, pady=2
            )

        for i in range(m):
            ttk.Label(self.in_scroll_frame, text=f"Op. {i+1}").grid(row=i + 2, column=0, padx=4, pady=1)

            ep = ttk.Entry(self.in_scroll_frame, width=10, justify="center")
            ep.insert(0, str(p_vals[i]) if p_vals and i < len(p_vals) else "0")
            ep.grid(row=i + 2, column=1, padx=4, pady=1)
            self.entries_p.append(ep)

            ev = ttk.Entry(self.in_scroll_frame, width=10, justify="center")
            ev.insert(0, str(v_vals[i]) if v_vals and i < len(v_vals) else str(round(i / max(1, m - 1), 2)))
            ev.grid(row=i + 2, column=2, padx=4, pady=1)
            self.entries_v.append(ev)

            ece = ttk.Entry(self.in_scroll_frame, width=10, justify="center")
            ece.insert(0, str(ce_vals[i]) if ce_vals and i < len(ce_vals) else "0")
            ece.grid(row=i + 2, column=3, padx=4, pady=1)
            self.entries_ce.append(ece)

        row_offset = m + 3
        lbl2 = ttk.Label(
            self.in_scroll_frame, text="Matriz de costos base (costo[i,j]):", font=("Segoe UI", 9, "bold")
        )
        lbl2.grid(row=row_offset, column=0, columnspan=m + 1, sticky="w", pady=(12, 4))

        for j in range(m):
            ttk.Label(self.in_scroll_frame, text=f"Op.{j+1}", font=("Segoe UI", 8, "bold")).grid(
                row=row_offset + 1, column=j + 1, padx=2, pady=2
            )

        for i in range(m):
            ttk.Label(self.in_scroll_frame, text=f"Op.{i+1}", font=("Segoe UI", 8, "bold")).grid(
                row=row_offset + 2 + i, column=0, padx=4, pady=1, sticky="e"
            )
            fila_entries = []
            for j in range(m):
                ec = ttk.Entry(self.in_scroll_frame, width=6, justify="center")
                val = "0"
                if c_vals and i < len(c_vals) and j < len(c_vals[i]):
                    val = str(c_vals[i][j])
                ec.insert(0, val)
                ec.grid(row=row_offset + 2 + i, column=j + 1, padx=2, pady=1)
                fila_entries.append(ec)
            self.entries_c.append(fila_entries)

    def _ajustar_m(self):
        try:
            m = int(self.var_m.get())
            if m <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Valor inválido", "m debe ser un entero positivo.")
            return
        p_cur = [e.get() for e in self.entries_p]
        v_cur = [e.get() for e in self.entries_v]
        ce_cur = [e.get() for e in self.entries_ce]
        c_cur = [[cell.get() for cell in row] for row in self.entries_c]
        self._construir_tablas_entrada(m, p_cur, v_cur, ce_cur, c_cur)
        self.var_status.set(f"Tabla ajustada a m = {m} opiniones.")

    # ---------------- CARGAR / GUARDAR .MPL y .DZN ----------------
    def _cargar_ejemplo_enunciado(self):
        self.var_n.set("20")
        self.var_m.set("5")
        self.var_ct.set("20")
        self.var_maxM.set("18")
        p = [12, 4, 0, 4, 0]
        v = [0, 0.25, 0.5, 0.75, 1]
        ce = [1, 2, 1, 1, 3]
        c = [
            [0, 2, 4, 5, 7],
            [1, 0, 3, 4, 6],
            [3, 2, 0, 2, 4],
            [4, 2, 1, 0, 2],
            [8, 5, 3, 2, 0],
        ]
        self._construir_tablas_entrada(5, p, v, ce, c)
        self.var_status.set("Cargado ejemplo de la Sección 2.4 del PDF.")

    def _seleccionar_mzn(self):
        ruta = filedialog.askopenfilename(
            title="Seleccionar Proyecto.mzn",
            filetypes=[("Modelo MiniZinc", "*.mzn"), ("Todos los archivos", "*.*")],
        )
        if ruta:
            self.var_mzn_path.set(ruta)

    def _cargar_mpl(self):
        ruta = filedialog.askopenfilename(
            title="Abrir archivo de instancia (.mpl o .dzn)",
            filetypes=[
                ("Instancias MinPol (*.mpl;*.dzn)", "*.mpl *.dzn"),
                ("Archivos .mpl", "*.mpl"),
                ("Archivos .dzn", "*.dzn"),
                ("Todos", "*.*"),
            ],
        )
        if not ruta:
            return
        try:
            if ruta.lower().endswith(".dzn"):
                n, m, p, v, ce, c, ct, maxM = self._parsear_dzn(ruta)
            else:
                n, m, p, v, ce, c, ct, maxM = self._parsear_mpl(ruta)

            if len(p) != m or len(v) != m or len(ce) != m:
                raise ValueError("Las listas p, v o ce no coinciden con el tamaño m.")

            self.var_n.set(str(n))
            self.var_m.set(str(m))
            self.var_ct.set(str(ct))
            self.var_maxM.set(str(maxM))
            self._construir_tablas_entrada(m, p, v, ce, c)
            self.var_status.set(f"Instancia cargada desde: {os.path.basename(ruta)}")
        except Exception as e:
            messagebox.showerror("Error leyendo archivo", f"No se pudo leer el archivo:\n{e}")

    def _parsear_mpl(self, ruta):
        with open(ruta, "r", encoding="utf-8") as f:
            lineas = [ln.strip() for ln in f.readlines() if ln.strip()]

        n = int(lineas[0])
        m = int(lineas[1])
        if len(lineas) < 7 + m:
            raise ValueError(f"Se esperaban al menos {7 + m} líneas no vacías y se encontraron {len(lineas)}.")

        p = [int(x.strip()) for x in lineas[2].split(",")]
        v = [self._fmt_num(x.strip()) for x in lineas[3].split(",")]
        ce = [self._fmt_num(x.strip()) for x in lineas[4].split(",")]
        c = []
        for i in range(m):
            fila = [self._fmt_num(x.strip()) for x in lineas[5 + i].split(",")]
            if len(fila) != m:
                raise ValueError(f"La fila {i+1} de costos no tiene {m} valores.")
            c.append(fila)

        ct = self._fmt_num(lineas[5 + m])
        maxM = int(float(lineas[6 + m]))
        return n, m, p, v, ce, c, ct, maxM

    def _parsear_dzn(self, ruta):
        with open(ruta, "r", encoding="utf-8") as f:
            texto = f.read()

        texto = re.sub(r"/\*.*?\*/", "", texto, flags=re.S)
        texto = re.sub(r"%.*", "", texto)

        asignaciones = {}
        for sentencia in texto.split(";"):
            sentencia = sentencia.strip()
            if "=" in sentencia:
                k, val = sentencia.split("=", 1)
                asignaciones[k.strip()] = val.strip()

        def parse_1d(txt):
            txt = txt.strip()
            if txt.startswith("array1d"):
                txt = "[" + re.search(r"\[(.*)\]", txt, flags=re.S).group(1) + "]"
            return ast.literal_eval(txt)

        n = int(asignaciones["n"])
        m = int(asignaciones["m"])
        p = [int(x) for x in parse_1d(asignaciones["p"])]
        v = [self._fmt_num(x) for x in parse_1d(asignaciones["v"])]
        ce = [self._fmt_num(x) for x in parse_1d(asignaciones["ce"])]
        ct = self._fmt_num(asignaciones["ct"])

        max_key = "MaxMovs" if "MaxMovs" in asignaciones else "maxM"
        maxM = int(float(asignaciones[max_key]))

        c_key = "costo" if "costo" in asignaciones else "c"
        c_raw = asignaciones[c_key].strip()
        if c_raw.startswith("array2d"):
            inner = re.search(r"\[(.*)\]", c_raw, flags=re.S).group(1)
            nums = [self._fmt_num(x.strip()) for x in inner.split(",") if x.strip()]
            c = [nums[i * m : (i + 1) * m] for i in range(m)]
        else:
            if c_raw.startswith("[|"):
                c_raw = c_raw[2:]
            if c_raw.endswith("|]"):
                c_raw = c_raw[:-2]
            c = []
            for fila_txt in c_raw.split("|"):
                fila_txt = fila_txt.strip()
                if fila_txt:
                    c.append([self._fmt_num(x.strip()) for x in fila_txt.split(",") if x.strip()])

        if len(c) != m or any(len(f) != m for f in c):
            raise ValueError(f"La matriz de costos no coincide con tamaño {m}x{m}.")

        return n, m, p, v, ce, c, ct, maxM

    def _guardar_mpl(self):
        try:
            datos = self._leer_y_validar_datos()
        except ValueError as e:
            messagebox.showerror("Datos inválidos", str(e))
            return

        ruta = filedialog.asksaveasfilename(
            title="Guardar instancia como .mpl",
            defaultextension=".mpl",
            filetypes=[("Instancias MinPol", "*.mpl"), ("Todos", "*.*")],
        )
        if not ruta:
            return

        lineas = [
            str(datos["n"]),
            str(datos["m"]),
            ",".join(str(x) for x in datos["p"]),
            ",".join(str(self._fmt_num(str(x))) for x in datos["v"]),
            ",".join(str(self._fmt_num(str(x))) for x in datos["ce"]),
        ]
        for fila in datos["c"]:
            lineas.append(",".join(str(self._fmt_num(str(x))) for x in fila))
        lineas.append(str(self._fmt_num(str(datos["ct"]))))
        lineas.append(str(datos["maxM"]))

        with open(ruta, "w", encoding="utf-8") as f:
            f.write("\n".join(lineas) + "\n")
        self.var_status.set(f"Archivo guardado en: {ruta}")

    # ---------------- VALIDACIÓN Y .DZN ----------------
    @staticmethod
    def _fmt_num(txt):
        val = float(txt)
        return int(val) if val.is_integer() else val

    def _leer_y_validar_datos(self):
        try:
            n = int(self.var_n.get().strip())
            m = int(self.var_m.get().strip())
            ct = float(self.var_ct.get().strip())
            maxM = int(float(self.var_maxM.get().strip()))
        except ValueError:
            raise ValueError("n, m y MaxMovs deben ser enteros; ct debe ser un número válido.")

        if n <= 0 or m <= 0:
            raise ValueError("n y m deben ser mayores que 0.")
        if ct < 0 or maxM < 0:
            raise ValueError("ct y MaxMovs no pueden ser negativos.")
        if len(self.entries_p) != m:
            raise ValueError("Presione 'Ajustar tabla a m' antes de ejecutar.")

        p, v, ce, c = [], [], [], []
        try:
            for i in range(m):
                pi = int(self.entries_p[i].get().strip())
                vi = float(self.entries_v[i].get().strip())
                cei = float(self.entries_ce[i].get().strip())
                if pi < 0:
                    raise ValueError(f"p[{i+1}] no puede ser negativo.")
                if not (0.0 <= vi <= 1.0):
                    raise ValueError(f"v[{i+1}] = {vi} debe estar entre 0 y 1.")
                if cei < 0.0:
                    raise ValueError(f"ce[{i+1}] no puede ser negativo.")
                p.append(pi)
                v.append(vi)
                ce.append(cei)

            for i in range(m):
                fila = []
                for j in range(m):
                    cij = float(self.entries_c[i][j].get().strip())
                    if cij < 0.0:
                        raise ValueError(f"costo[{i+1},{j+1}] no puede ser negativo.")
                    fila.append(cij)
                c.append(fila)
        except ValueError as e:
            raise ValueError(f"Error en los valores de las tablas: {e}")

        if sum(p) != n:
            raise ValueError(f"La suma de p_i ({sum(p)}) debe ser exactamente igual a n ({n}).")

        return {"n": n, "m": m, "p": p, "v": v, "ce": ce, "c": c, "ct": ct, "maxM": maxM}

    def _generar_dzn(self, datos, ruta_dzn):
        filas_c = ["  " + ", ".join(f"{x}" for x in fila) for fila in datos["c"]]
        matriz_str = "[|\n" + " |\n".join(filas_c) + " |]"

        contenido = (
            f"n = {datos['n']};\n"
            f"m = {datos['m']};\n"
            f"p = [{', '.join(str(x) for x in datos['p'])}];\n"
            f"v = [{', '.join(str(x) for x in datos['v'])}];\n"
            f"ce = [{', '.join(str(x) for x in datos['ce'])}];\n"
            f"costo = {matriz_str};\n"
            f"ct = {datos['ct']};\n"
            f"MaxMovs = {datos['maxM']};\n"
        )
        with open(ruta_dzn, "w", encoding="utf-8") as f:
            f.write(contenido)
        return contenido

    # ---------------- EJECUCIÓN MINIZINC ----------------
    def _ejecutar_modelo(self):
        try:
            datos = self._leer_y_validar_datos()
            timeout_s = max(5, int(self.var_timeout.get().strip()))
        except ValueError as e:
            messagebox.showerror("Error de validación", str(e))
            return

        mzn_path = self.var_mzn_path.get().strip()
        if not os.path.isfile(mzn_path):
            messagebox.showerror("Modelo no encontrado", f"No existe el archivo:\n{mzn_path}")
            return

        dzn_dir = os.path.dirname(mzn_path) or os.getcwd()
        dzn_path = os.path.join(dzn_dir, "DatosProyecto.dzn")

        try:
            dzn_contenido = self._generar_dzn(datos, dzn_path)
        except Exception as e:
            messagebox.showerror("Error creando .dzn", str(e))
            return

        minizinc_exe = self.var_minizinc_exe.get().strip() or "minizinc"
        solver = self.var_solver.get().strip()

        self.btn_ejecutar.config(state="disabled")
        self.var_status.set("Ejecutando MiniZinc... Por favor espere.")
        self.lbl_estado.config(text="Estado: Ejecutando...", foreground="#b36b00")

        hilo = threading.Thread(
            target=self._worker_minizinc,
            args=(minizinc_exe, solver, mzn_path, dzn_path, dzn_contenido, datos, timeout_s),
            daemon=True,
        )
        hilo.start()

    def _worker_minizinc(self, minizinc_exe, solver, mzn_path, dzn_path, dzn_contenido, datos, timeout_s):
        cmd = [minizinc_exe]
        if solver:
            cmd += ["--solver", solver]
        cmd += [mzn_path, dzn_path]

        inicio = time.perf_counter()
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
            elapsed = time.perf_counter() - inicio
            self.root.after(
                0,
                self._mostrar_resultado,
                proc.returncode,
                proc.stdout,
                proc.stderr,
                elapsed,
                dzn_path,
                dzn_contenido,
                datos,
            )
        except FileNotFoundError:
            self.root.after(
                0,
                self._mostrar_error_ejecucion,
                f"No se encontró el ejecutable '{minizinc_exe}'. Verifica que MiniZinc esté instalado.",
            )
        except subprocess.TimeoutExpired:
            self.root.after(
                0, self._mostrar_error_ejecucion, f"La ejecución superó el límite de {timeout_s} segundos."
            )
        except Exception as e:
            self.root.after(0, self._mostrar_error_ejecucion, str(e))

    def _mostrar_error_ejecucion(self, msg):
        self.btn_ejecutar.config(state="normal")
        self.lbl_estado.config(text="Estado: Error de ejecución", foreground="red")
        self.var_status.set("Error al ejecutar MiniZinc.")
        messagebox.showerror("Error al ejecutar MiniZinc", msg)

    def _mostrar_resultado(self, returncode, stdout, stderr, elapsed, dzn_path, dzn_contenido, datos):
        self.btn_ejecutar.config(state="normal")
        self.lbl_tiempo.config(text=f"Tiempo ejecución: {elapsed:.3f} s")

        self.txt_log.delete("1.0", "end")
        self.txt_log.insert("end", f"=== Archivo generado: {dzn_path} ===\n{dzn_contenido}\n")
        self.txt_log.insert("end", f"=== STDOUT MiniZinc (código {returncode}) ===\n{stdout}\n")
        if stderr:
            self.txt_log.insert("end", f"=== STDERR ===\n{stderr}\n")

        if "=====UNSATISFIABLE=====" in stdout:
            self.lbl_estado.config(text="Estado: INSATISFACIBLE (sin solución factible)", foreground="red")
            self.lbl_pol.config(text="Polarización mínima: -")
            self.lbl_mediana.config(text="Mediana: -")
            self.lbl_costo.config(text="Costo usado: -")
            self.lbl_movs.config(text="Movimientos usados: -")
            self.txt_resumen.delete("1.0", "end")
            self.txt_resumen.insert("end", "No existe una solución que cumpla ct y MaxMovs con estos datos.")
            self.last_chart_data = None
            self.chart_canvas.delete("all")
            self.var_status.set("Ejecución finalizada: instancia insatisfacible.")
            return

        if returncode != 0 and "POLARIZACION_MINIMA=" not in stdout:
            self.lbl_estado.config(text="Estado: Error en modelo/solver", foreground="red")
            self.var_status.set("MiniZinc reportó un error. Revisa la pestaña de Log.")
            messagebox.showerror("Error en MiniZinc", stderr or stdout or "Error desconocido.")
            return

        bloques = [b.strip() for b in stdout.split("----------") if "POLARIZACION_MINIMA=" in b]
        if not bloques:
            self.lbl_estado.config(text="Estado: Salida no reconocida", foreground="#b36b00")
            self.txt_resumen.delete("1.0", "end")
            self.txt_resumen.insert("end", stdout)
            self.var_status.set("Salida no reconocida. Revisa la pestaña Log.")
            return

        ultimo = bloques[-1]
        parsed = {}
        x_mat = []
        leyendo_matriz = False

        for ln in [l.strip() for l in ultimo.splitlines() if l.strip()]:
            if leyendo_matriz:
                if ln.startswith("["):
                    x_mat.append(ast.literal_eval(ln))
                else:
                    leyendo_matriz = False
            if not leyendo_matriz and "=" in ln:
                k, val = ln.split("=", 1)
                k = k.strip()
                val = val.strip()
                if k == "MATRIZ_MOVIMIENTOS":
                    leyendo_matriz = True
                else:
                    parsed[k] = val

        es_optimo = "==========" in stdout
        if es_optimo:
            self.lbl_estado.config(text="Estado: ÓPTIMO ENCONTRADO", foreground="#137333")
        else:
            self.lbl_estado.config(text="Estado: Solución factible encontrada", foreground="#b36b00")

        self.lbl_pol.config(text=f"Polarización mínima: {parsed.get('POLARIZACION_MINIMA', '-')}")
        self.lbl_mediana.config(text=f"Mediana: {parsed.get('MEDIANA', '-')}")
        self.lbl_costo.config(text=f"Costo usado: {parsed.get('COSTO_USADO', '-')}")
        self.lbl_movs.config(text=f"Movimientos usados: {parsed.get('MOVIMIENTOS_USADOS', '-')}")

        m = datos["m"]
        p_ini = datos["p"]
        p_fin = ast.literal_eval(parsed["DISTRIBUCION_FINAL"]) if "DISTRIBUCION_FINAL" in parsed else None

        self.txt_resumen.delete("1.0", "end")
        if len(x_mat) == m:
            self.txt_resumen.insert("end", "=== ACCIONES DE CAMBIO DE OPINIÓN ===\n")
            hubo_cambios = False
            for i in range(m):
                for j in range(m):
                    if i != j and x_mat[i][j] > 0:
                        hubo_cambios = True
                        self.txt_resumen.insert(
                            "end", f"  • Mover {x_mat[i][j]} persona(s): Opinión {i+1} ➔ Opinión {j+1}\n"
                        )
            if not hubo_cambios:
                self.txt_resumen.insert("end", "  • No se realizaron movimientos (x[i,j] = 0 para i != j).\n")

            self.txt_resumen.insert("end", "\n=== MATRIZ RESULTANTE x[i,j] ===\n")
            header = "      " + " ".join(f"{'Op' + str(j+1):>5}" for j in range(m)) + "\n"
            self.txt_resumen.insert("end", header)
            for i in range(m):
                fila_txt = f"Op{i+1:<3} " + " ".join(f"{x_mat[i][j]:>5}" for j in range(m)) + "\n"
                self.txt_resumen.insert("end", fila_txt)

        if p_fin:
            self.txt_resumen.insert("end", "\n=== DISTRIBUCIÓN INICIAL vs FINAL ===\n")
            for i in range(m):
                diff = p_fin[i] - p_ini[i]
                signo = f"+{diff}" if diff > 0 else str(diff)
                self.txt_resumen.insert(
                    "end",
                    f"  Opinión {i+1} (v={datos['v'][i]}): {p_ini[i]} ➔ {p_fin[i]} ({signo})\n",
                )
            self.last_chart_data = (p_ini, p_fin, datos["v"])
            self._dibujar_grafico(p_ini, p_fin, datos["v"])

        self.var_status.set(f"Ejecución completada en {elapsed:.3f} s. DatosProyecto.dzn guardado.")

    def _dibujar_grafico(self, p_ini, p_fin, v_vals, w=None, h=None):
        c = self.chart_canvas
        c.delete("all")
        if w is None or h is None:
            w = max(c.winfo_width(), 440)
            h = max(c.winfo_height(), 280)

        pad_l, pad_r, pad_t, pad_b = 45, 20, 38, 52
        max_val = max(max(p_ini), max(p_fin), 1)
        m = len(p_ini)

        c.create_rectangle(pad_l, 10, pad_l + 14, 22, fill="#4a90d9", outline="")
        c.create_text(pad_l + 20, 16, text="Inicial (p)", anchor="w", font=("Segoe UI", 9))
        c.create_rectangle(pad_l + 105, 10, pad_l + 119, 22, fill="#2e9e5b", outline="")
        c.create_text(pad_l + 125, 16, text="Final (p_final)", anchor="w", font=("Segoe UI", 9))

        base_y = h - pad_b
        c.create_line(pad_l, pad_t, pad_l, base_y, fill="#555")
        c.create_line(pad_l, base_y, w - pad_r, base_y, fill="#555")

        plot_w = max(w - pad_l - pad_r, 100)
        plot_h = max(base_y - pad_t, 80)
        grupo_w = plot_w / max(m, 1)
        bar_w = min(28, max(4, grupo_w * 0.32))

        for i in range(m):
            cx = pad_l + grupo_w * (i + 0.5)
            h_ini = (p_ini[i] / max_val) * (plot_h - 15)
            h_fin = (p_fin[i] / max_val) * (plot_h - 15)

            c.create_rectangle(cx - bar_w - 2, base_y - h_ini, cx - 2, base_y, fill="#4a90d9", outline="")
            c.create_text(cx - bar_w / 2 - 2, base_y - h_ini - 8, text=str(p_ini[i]), font=("Segoe UI", 8))

            c.create_rectangle(cx + 2, base_y - h_fin, cx + bar_w + 2, base_y, fill="#2e9e5b", outline="")
            c.create_text(cx + bar_w / 2 + 2, base_y - h_fin - 8, text=str(p_fin[i]), font=("Segoe UI", 8))

            etiqueta_op = f"Op.{i+1}" if grupo_w >= 42 else f"{i+1}"
            c.create_text(cx, base_y + 14, text=etiqueta_op, font=("Segoe UI", 8, "bold"))
            if grupo_w >= 42:
                c.create_text(
                    cx, base_y + 28, text=f"v={self._fmt_num(str(v_vals[i]))}", font=("Segoe UI", 7), fill="#555"
                )


if __name__ == "__main__":
    root = tk.Tk()
    app = MinPolGUI(root)
    root.mainloop()