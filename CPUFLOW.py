"""
CPU Scheduling Simulator

Algorithms : First Come, First Serve, Shortest Job First,
             Shortest Remaining Time First, Priority
Formulas   : CT (Completion Time)   = time the process finishes
             TAT (Turnaround Time)  = CT - AT (Arrival Time)
             WT (Waiting Time)      = TAT - BT (Burst Time)
             RT (Response Time)     = first start time - AT

Screens    : 1. Choose algorithm -> 2. Enter processes -> 3. Loading
             -> 4. Gantt chart + table + averages

Run:  python cpu_scheduler.py
"""

import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk

# ---------------------------------------------------------------------------
# Scheduling logic
# ---------------------------------------------------------------------------


@dataclass
class Process:
    pid: str
    at: int            # arrival time
    bt: int            # burst time
    priority: int = 0  # lower number = higher priority


# name -> (sort key, preemptive?).  The process with the smallest key runs next.
# Ties are broken by arrival time, then by input order (first come, first serve).
ALGORITHMS = {
    "First Come, First Serve":       (lambda p, left: 0, False),
    "Shortest Job First":            (lambda p, left: p.bt, False),
    "Shortest Remaining Time First": (lambda p, left: left, True),
    "Priority":                      (lambda p, left: p.priority, False),
}


def schedule(processes, algorithm):
    """Simulate one time unit at a time. Returns (gantt, rows, averages)."""
    key, preemptive = ALGORITHMS[algorithm]
    left = {p.pid: p.bt for p in processes}      # remaining burst time
    first_start, finish, gantt = {}, {}, []      # gantt = [label, start, end]
    t, current = 0, None

    while len(finish) < len(processes):
        # non-preemptive: keep the running process until it finishes
        if preemptive or current is None or left[current.pid] == 0:
            ready = [p for p in processes if p.at <= t and left[p.pid] > 0]
            current = min(ready, key=lambda p: (key(p, left[p.pid]), p.at)) if ready else None

        label = current.pid if current else "Idle"
        if gantt and gantt[-1][0] == label:
            gantt[-1][2] += 1
        else:
            gantt.append([label, t, t + 1])

        if current:
            first_start.setdefault(current.pid, t)
            left[current.pid] -= 1
            if left[current.pid] == 0:
                finish[current.pid] = t + 1
        t += 1

    rows = []
    for p in processes:
        ct = finish[p.pid]
        tat = ct - p.at                                  # TAT = CT - AT
        rows.append({"pid": p.pid, "at": p.at, "bt": p.bt, "ct": ct, "tat": tat,
                     "wt": tat - p.bt,                   # WT = TAT - BT
                     "rt": first_start[p.pid] - p.at})   # RT = first start - AT
    avg = {k: sum(r[k] for r in rows) / len(rows) for k in ("tat", "wt", "rt")}
    return gantt, rows, avg


# ---------------------------------------------------------------------------
# Theme
# ---------------------------------------------------------------------------

F = "Segoe UI"
BG_TOP, BG_BOTTOM, HEADER = "#0b1020", "#1b1640", "#080c1a"
CARD, CARD2, INPUT, BORDER = "#151d33", "#1c2745", "#2a3656", "#2f3b5c"
FG, MUTED, DARK = "#f1f5f9", "#94a3b8", "#06101f"
ACCENT, GREEN, RED, YELLOW, MINT = "#38bdf8", "#22c55e", "#ef4444", "#fbbf24", "#34d399"
PID_COLORS = ["#38bdf8", "#fbbf24", "#34d399", "#fb923c", "#c084fc", "#f472b6",
              "#2dd4bf", "#a3e635"]

# name -> (accent colour, tag, description)
ALGO_INFO = {
    "First Come, First Serve": (
        "#38bdf8", "Non-preemptive",
        "Processes run in the order they arrive. Simple and fair, but a long "
        "job at the front makes everyone else wait."),
    "Shortest Job First": (
        "#34d399", "Non-preemptive",
        "Among the processes that have arrived, the one with the smallest "
        "burst time runs next, until it finishes."),
    "Shortest Remaining Time First": (
        "#fbbf24", "Preemptive",
        "Always runs the process with the least time left. A newly arrived "
        "shorter process can interrupt the running one."),
    "Priority": (
        "#f472b6", "Non-preemptive  •  needs priority values",
        "The waiting process with the highest priority (lowest number) runs "
        "next, until it finishes."),
}


def mix(c1, c2, t):
    """Blend hex colour c1 towards c2 by t (0..1)."""
    a, b = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (c1, c2))
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def bind_all(widget, sequence, func):
    """Bind an event on a widget and all of its children."""
    widget.bind(sequence, func)
    for child in widget.winfo_children():
        bind_all(child, sequence, func)


def fill_table(tree, rows):
    tree.delete(*tree.get_children())
    for i, values in enumerate(rows):
        tree.insert("", "end", values=values, tags=("odd",) if i % 2 else ())


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

class App:
    STEPS = ("Algorithm", "Inputs", "Processing", "Results")
    LOAD_FRAMES = 87                       # about 2.6 seconds at 30 ms per frame

    def __init__(self):
        self.root = root = tk.Tk()
        root.title("CPU Scheduling Simulator")
        root.geometry("1140x860")
        root.minsize(980, 740)
        root.protocol("WM_DELETE_WINDOW", self.close)

        self.algorithm = None
        self.processes = []
        self.result = None
        self.use_priority = False
        self.job = None                    # pending after() callback

        self.setup_style()
        self.bg = tk.Canvas(root, bg=BG_TOP, highlightthickness=0)
        self.bg.pack(fill="both", expand=True)
        self.bg.bind("<Configure>", self.paint_background)
        self.build_header()
        self.stage = tk.Frame(self.bg, bg=BG_TOP)
        self.stage.place(relx=0.5, y=86, anchor="n", relwidth=0.94,
                         relheight=1.0, height=-106)
        self.show_algorithms()

    # ---- shared pieces -----------------------------------------------------

    def close(self):
        if self.job:
            self.root.after_cancel(self.job)
        self.root.destroy()

    def setup_style(self):
        s = ttk.Style(self.root)
        s.theme_use("clam")
        s.configure("Treeview", background=CARD, foreground=FG, fieldbackground=CARD,
                    rowheight=27, borderwidth=0, bordercolor=CARD, lightcolor=CARD,
                    darkcolor=CARD, font=(F, 10))
        s.configure("Treeview.Heading", background="#0b1120", foreground=ACCENT,
                    font=(F, 9, "bold"), relief="flat", padding=6)
        s.map("Treeview", background=[("selected", "#0284c7")])
        s.configure("Vertical.TScrollbar", background=INPUT, troughcolor=CARD,
                    bordercolor=CARD, lightcolor=INPUT, darkcolor=INPUT,
                    arrowcolor=FG, relief="flat", gripcount=0)
        s.map("Vertical.TScrollbar", background=[("active", "#3b4a73")])

    def paint_background(self, e):
        """Textured page background: gradient, diagonal lines and a dot grid."""
        c = self.bg
        c.delete("art")
        for i in range(48):
            col = mix(BG_TOP, BG_BOTTOM, i / 47)
            c.create_rectangle(0, e.height * i / 48, e.width, e.height * (i + 1) / 48 + 1,
                               fill=col, outline=col, tags="art")
        for k in range(-e.height, e.width, 110):
            c.create_line(k, e.height, k + e.height, 0, fill="#131a36", tags="art")
        for x in range(14, e.width, 26):
            for y in range(80, e.height, 26):
                c.create_rectangle(x, y, x + 2, y + 2, fill="#232d4f", outline="", tags="art")
        c.tag_lower("art")

    def build_header(self):
        header = tk.Frame(self.bg, bg=HEADER)
        header.place(x=0, y=0, relwidth=1, height=66)
        tk.Frame(header, bg=ACCENT, height=2).pack(side="bottom", fill="x")
        tk.Label(header, text="CPU Scheduling Simulator", bg=HEADER, fg=FG,
                 font=(F, 16, "bold")).pack(side="left", padx=22, pady=(18, 0), anchor="n")

        tracker = tk.Frame(header, bg=HEADER)
        tracker.pack(side="right", padx=22)
        self.step_labels = []
        for i in range(len(self.STEPS)):
            if i:
                tk.Label(tracker, text="›", bg=HEADER, fg=MUTED, font=(F, 12)).pack(side="left", padx=4)
            label = tk.Label(tracker, font=(F, 9, "bold"), padx=8, pady=5)
            label.pack(side="left", pady=16)
            self.step_labels.append(label)

    def screen(self, step, title, subtitle):
        """Clear the stage and build an empty screen. Returns (body, footer)."""
        if self.job:
            self.root.after_cancel(self.job)
            self.job = None
        for w in self.stage.winfo_children():
            w.destroy()

        for i, label in enumerate(self.step_labels):          # step tracker
            name = self.STEPS[i]
            if i < step:
                label.config(text=f" ✓  {name} ", bg=HEADER, fg=GREEN)
            else:
                label.config(text=f" {i + 1}  {name} ",
                             bg=ACCENT if i == step else HEADER,
                             fg=DARK if i == step else MUTED)

        card = tk.Frame(self.stage, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill="both", expand=True)

        banner = tk.Canvas(card, height=86, highlightthickness=0, bg=CARD)
        banner.pack(fill="x")

        def paint(e):                                         # gradient + hatch texture
            banner.delete("all")
            for i in range(64):
                banner.create_rectangle(e.width * i / 64, 0, e.width * (i + 1) / 64 + 1, 86,
                                        fill=mix("#0369a1", "#4338ca", i / 63), outline="")
            for k in range(-86, e.width, 14):
                base = mix("#0369a1", "#4338ca", max(k, 0) / e.width)
                banner.create_line(k, 86, k + 86, 0, fill=mix(base, "#ffffff", 0.08))
            banner.create_text(26, 32, text=title, anchor="w", fill="#ffffff", font=(F, 18, "bold"))
            banner.create_text(26, 61, text=subtitle, anchor="w", fill="#dbeafe", font=(F, 10))

        banner.bind("<Configure>", paint)

        footer = tk.Frame(card, bg=CARD)
        footer.pack(side="bottom", fill="x", padx=26, pady=(0, 18))
        body = tk.Frame(card, bg=CARD)
        body.pack(fill="both", expand=True, padx=24, pady=(16, 8))
        return body, footer

    def button(self, parent, text, command, bg=INPUT, fg=FG, size=10):
        hover = mix(bg, "#ffffff", 0.16)
        b = tk.Button(parent, text=text, command=command, bg=bg, fg=fg, activebackground=hover,
                      activeforeground=fg, relief="flat", bd=0, highlightthickness=0,
                      font=(F, size, "bold"), padx=18, pady=8, cursor="hand2",
                      disabledforeground="#64748b")
        b.bind("<Enter>", lambda e: b["state"] == "normal" and b.config(bg=hover))
        b.bind("<Leave>", lambda e: b["state"] == "normal" and b.config(bg=bg))
        return b

    def title(self, parent, text, **pack):
        tk.Label(parent, text=text, bg=CARD, fg=ACCENT, font=(F, 10, "bold")).pack(anchor="w", **pack)

    def table(self, parent, columns, widths, height, scroll=True):
        """A dark Treeview. columns = [(id, heading), ...]. Returns (frame, tree)."""
        wrap = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        tree = ttk.Treeview(wrap, columns=[c for c, _ in columns], show="headings", height=height)
        for (col, heading), width in zip(columns, widths):
            tree.heading(col, text=heading)
            tree.column(col, width=width, minwidth=90, anchor="center")
        tree.tag_configure("odd", background="#1a2440")
        if scroll:
            bar = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
            tree.configure(yscrollcommand=bar.set)
            bar.pack(side="right", fill="y")
        tree.pack(side="left", fill="both", expand=True)
        return wrap, tree

    # ---- screen 1: choose algorithm ----------------------------------------

    def show_algorithms(self):
        body, footer = self.screen(0, "Choose a scheduling algorithm",
                                   "Step 1 of 4   •   Pick how the CPU should order your processes")
        self.hint = tk.Label(footer, text="Select an algorithm to continue", bg=CARD,
                             fg=MUTED, font=(F, 10))
        self.hint.pack(side="left")
        self.next_btn = self.button(footer, "Continue  →", self.show_inputs, ACCENT, DARK, 11)
        self.next_btn.pack(side="right")

        body.grid_columnconfigure((0, 1), weight=1, uniform="c")
        body.grid_rowconfigure((0, 1), weight=1, uniform="r")
        self.cards = {}
        for i, (name, (accent, tag, desc)) in enumerate(ALGO_INFO.items()):
            card = tk.Frame(body, bg=CARD2, highlightthickness=2, highlightbackground=BORDER,
                            cursor="hand2")
            card.grid(row=i // 2, column=i % 2, sticky="nsew", padx=8, pady=8)
            tk.Frame(card, bg=accent, width=7).pack(side="left", fill="y")
            inner = tk.Frame(card, bg=CARD2)
            inner.pack(side="left", fill="x", expand=True, padx=18, pady=14)

            top = tk.Frame(inner, bg=CARD2)
            top.pack(fill="x")
            tk.Label(top, text=f"0{i + 1}", bg=CARD2, fg=accent, font=(F, 22, "bold")).pack(side="left")
            check = tk.Label(top, bg=CARD2, fg=accent, font=(F, 10, "bold"))
            check.pack(side="right")
            tk.Label(inner, text=name, bg=CARD2, fg=FG, anchor="w",
                     font=(F, 14, "bold")).pack(fill="x", pady=(4, 3))
            tk.Label(inner, text=desc, bg=CARD2, fg=MUTED, anchor="w", justify="left",
                     wraplength=380, font=(F, 10)).pack(fill="x")
            tk.Label(inner, text=tag, bg=mix(CARD2, accent, 0.16), fg=accent, padx=9, pady=2,
                     font=(F, 8, "bold")).pack(anchor="w", pady=(12, 0))

            self.cards[name] = (card, check, accent)
            bind_all(card, "<Button-1>", lambda e, n=name: self.pick(n))
            bind_all(card, "<Enter>", lambda e, c=card, a=accent, n=name: self.algorithm != n
                     and c.config(highlightbackground=mix(BORDER, a, 0.55)))
            bind_all(card, "<Leave>", lambda e, c=card, a=accent, n=name: self.algorithm != n
                     and c.config(highlightbackground=BORDER))
        self.pick(self.algorithm)

    def pick(self, name):
        self.algorithm = name
        for n, (card, check, accent) in self.cards.items():
            card.config(highlightbackground=accent if n == name else BORDER)
            check.config(text="✓  Selected" if n == name else "")
        self.hint.config(text=f"Selected:  {name}" if name else "Select an algorithm to continue",
                         fg=FG if name else MUTED)
        self.next_btn.config(state="normal" if name else "disabled",
                             bg=ACCENT if name else "#222c47")

    # ---- screen 2: enter processes -----------------------------------------

    def show_inputs(self):
        pr = self.algorithm == "Priority"
        if pr != self.use_priority:         # priority values no longer apply
            self.processes.clear()
            self.use_priority = pr

        body, footer = self.screen(
            1, "Enter your processes",
            f"Step 2 of 4   •   {self.algorithm}" + ("   •   priority values required" if pr else ""))
        self.button(footer, "←  Back", self.show_algorithms).pack(side="left")
        self.button(footer, "Run Simulation  →", self.run, GREEN, DARK, 11).pack(side="right")
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        # left: entry form
        form = tk.Frame(body, bg=CARD2, highlightbackground=BORDER, highlightthickness=1,
                        padx=20, pady=16)
        form.grid(row=0, column=0, sticky="ns", padx=(0, 18))
        tk.Label(form, text="NEW PROCESS", bg=CARD2, fg=ACCENT, font=(F, 10, "bold")).pack(anchor="w")
        self.pid_label = tk.Label(form, bg=CARD2, fg=FG, font=(F, 18, "bold"))
        self.pid_label.pack(anchor="w")

        fields = [("at", "AT (Arrival Time)", "0"), ("bt", "BT (Burst Time)", "1")]
        if pr:
            fields.append(("pr", "Priority", "1"))
        self.entries = {}
        for key, label, default in fields:
            tk.Label(form, text=label, bg=CARD2, fg=FG, anchor="w",
                     font=(F, 9, "bold")).pack(fill="x", pady=(12, 3))
            entry = tk.Entry(form, width=20, bg=INPUT, fg=FG, insertbackground=FG, relief="flat",
                             font=(F, 12), highlightthickness=1, highlightbackground=BORDER,
                             highlightcolor=ACCENT)
            entry.insert(0, default)
            entry.pack(fill="x", ipady=5)
            entry.bind("<Return>", lambda e: self.add())
            self.entries[key] = entry
        if pr:
            tk.Label(form, text="Lower number = higher priority", bg=CARD2, fg=MUTED,
                     font=(F, 8)).pack(anchor="w", pady=(4, 0))
        self.button(form, "+  Add Process", self.add, ACCENT, DARK).pack(fill="x", pady=(18, 6))
        self.button(form, "Load Sample Data", self.load_sample).pack(fill="x")

        # right: process queue
        right = tk.Frame(body, bg=CARD)
        right.grid(row=0, column=1, sticky="nsew")
        head = tk.Frame(right, bg=CARD)
        head.pack(fill="x", pady=(0, 6))
        self.title(head, "PROCESS QUEUE", side="left")
        self.count_label = tk.Label(head, bg=CARD, fg=MUTED, font=(F, 9))
        self.count_label.pack(side="right")

        tools = tk.Frame(right, bg=CARD)
        tools.pack(side="bottom", fill="x", pady=(8, 0))
        self.button(tools, "Remove Last", self.remove_last, size=9).pack(side="left")
        self.button(tools, "Clear All", self.clear_all, RED, "#ffffff", 9).pack(side="left", padx=8)

        columns = [("pid", "Process"), ("at", "AT (Arrival Time)"), ("bt", "BT (Burst Time)")]
        if pr:
            columns.append(("pr", "Priority"))
        wrap, self.tree = self.table(right, columns, [150] * len(columns), height=10)
        wrap.pack(fill="both", expand=True)
        self.refresh()

    def refresh(self):
        fill_table(self.tree, [(p.pid, p.at, p.bt) + ((p.priority,) if self.use_priority else ())
                               for p in self.processes])
        n = len(self.processes)
        self.count_label.config(text=f"{n} process{'es' if n != 1 else ''}" if n else "No processes yet")
        self.pid_label.config(text=f"P{n + 1}")

    def add(self):
        try:
            at, bt = int(self.entries["at"].get()), int(self.entries["bt"].get())
            pr = int(self.entries["pr"].get()) if "pr" in self.entries else 0
        except ValueError:
            return messagebox.showerror("Invalid input", "Please enter whole numbers.")
        if at < 0 or bt <= 0:
            return messagebox.showerror(
                "Invalid input", "Arrival Time must be >= 0 and Burst Time must be > 0.")
        self.processes.append(Process(f"P{len(self.processes) + 1}", at, bt, pr))
        self.refresh()
        self.entries["at"].focus_set()
        self.entries["at"].select_range(0, "end")

    def remove_last(self):
        if self.processes:
            self.processes.pop()
            self.refresh()

    def clear_all(self):
        self.processes.clear()
        self.refresh()

    def load_sample(self):
        sample = [(0, 5, 3), (1, 3, 1), (2, 8, 4), (3, 6, 2)]
        self.processes = [Process(f"P{i}", at, bt, pr if self.use_priority else 0)
                          for i, (at, bt, pr) in enumerate(sample, start=1)]
        self.refresh()

    def run(self):
        if not self.processes:
            return messagebox.showinfo("No processes", "Add at least one process first.")
        self.show_loading()

    # ---- screen 3: loading --------------------------------------------------

    def show_loading(self):
        body, _ = self.screen(2, "Crunching the numbers", f"Step 3 of 4   •   {self.algorithm}")
        self.result = schedule(self.processes, self.algorithm)

        mid = tk.Frame(body, bg=CARD)
        mid.place(relx=0.5, rely=0.46, anchor="center")
        size = 170
        spin = tk.Canvas(mid, width=size, height=size, bg=CARD, highlightthickness=0)
        spin.pack()
        box = (15, 15, size - 15, size - 15)
        spin.create_oval(*box, outline="#26324f", width=12)
        arc1 = spin.create_arc(*box, start=90, extent=110, style="arc", outline=ACCENT, width=12)
        arc2 = spin.create_arc(*box, start=270, extent=50, style="arc", outline="#818cf8", width=12)
        spin.create_oval(48, 48, size - 48, size - 48, fill=CARD2, outline=BORDER)
        spin.create_text(size / 2, size / 2, text="CPU", fill=FG, font=(F, 16, "bold"))

        tk.Label(mid, text=f"Running {self.algorithm}", bg=CARD, fg=FG,
                 font=(F, 16, "bold")).pack(pady=(18, 4))
        status = tk.Label(mid, bg=CARD, fg=MUTED, font=(F, 10))
        status.pack()
        bar_w, bar_h = 440, 16
        bar = tk.Canvas(mid, width=bar_w, height=bar_h, bg=CARD, highlightthickness=0)
        bar.pack(pady=(16, 4))
        percent = tk.Label(mid, bg=CARD, fg=ACCENT, font=(F, 11, "bold"))
        percent.pack()

        messages = ["Reading the process queue…", f"Applying {self.algorithm}…",
                    "Computing CT, TAT, WT and RT…", "Building the Gantt chart…"]

        def tick(frame=0):
            p = frame / self.LOAD_FRAMES
            eased = p * p * (3 - 2 * p)
            spin.itemconfigure(arc1, start=90 - frame * 13)
            spin.itemconfigure(arc2, start=270 - frame * 13)
            status.config(text=messages[min(int(p * len(messages)), len(messages) - 1)])
            percent.config(text=f"{int(eased * 100)}%")

            bar.delete("all")
            fill_w = bar_w * eased
            bar.create_rectangle(0, 0, bar_w, bar_h, fill="#26324f", outline="")
            bar.create_rectangle(0, 0, fill_w, bar_h, fill=ACCENT, outline="")
            for x in range(-bar_h, bar_w, 16):                # moving stripes
                x += frame * 1.2 % 16
                bar.create_line(x, bar_h, x + bar_h, 0, fill=mix(ACCENT, "#ffffff", 0.35), width=3)
            bar.create_rectangle(fill_w, 0, bar_w + 20, bar_h, fill="#26324f", outline="")

            if frame < self.LOAD_FRAMES:
                self.job = self.root.after(30, tick, frame + 1)
            else:
                self.job = self.root.after(250, self.show_results)

        tick()

    # ---- screen 4: results --------------------------------------------------

    def show_results(self):
        gantt, rows, avg = self.result
        body, footer = self.screen(3, "Simulation results", f"Step 4 of 4   •   {self.algorithm}")
        self.button(footer, "←  Edit Processes", self.show_inputs).pack(side="left")
        self.button(footer, "↻  New Simulation", self.new_simulation, ACCENT, DARK, 11).pack(side="right")
        self.button(footer, "⚖  Compare Algorithms", self.show_compare, "#818cf8", DARK, 11).pack(side="right", padx=10)

        # Gantt chart
        self.title(body, "GANTT CHART", pady=(0, 4))
        frame = tk.Frame(body, bg=CARD2, highlightbackground=BORDER, highlightthickness=1)
        frame.pack(fill="x")
        canvas = tk.Canvas(frame, height=128, bg=CARD2, highlightthickness=0)
        canvas.pack(fill="x", padx=4, pady=4)
        canvas.bind("<Configure>", lambda e: self.draw_gantt(canvas, gantt))

        # Table
        self.title(body, "PROCESS TABLE", pady=(14, 4))
        columns = [("pid", "Process"), ("at", "AT (Arrival Time)"), ("bt", "BT (Burst Time)"),
                   ("ct", "CT (Completion Time)"), ("tat", "TAT (Turnaround Time)"),
                   ("wt", "WT (Waiting Time)"), ("rt", "RT (Response Time)")]
        wrap, tree = self.table(body, columns, [90, 146, 146, 146, 172, 146, 146],
                                height=max(4, min(len(rows), 6)), scroll=len(rows) > 6)
        wrap.pack(fill="x")
        fill_table(tree, [tuple(r[c] for c, _ in columns) for r in rows])

        # Averages, below the table
        tiles = tk.Frame(body, bg=CARD)
        tiles.pack(fill="x", pady=(14, 0))
        for col, (text, key, color) in enumerate([("Average TAT (Turnaround Time)", "tat", ACCENT),
                                                  ("Average WT (Waiting Time)", "wt", YELLOW),
                                                  ("Average RT (Response Time)", "rt", MINT)]):
            tiles.grid_columnconfigure(col, weight=1, uniform="t")
            tile = tk.Frame(tiles, bg=CARD2, highlightthickness=1,
                            highlightbackground=mix(BORDER, color, 0.5))
            tile.grid(row=0, column=col, sticky="ew", padx=6)
            tk.Frame(tile, bg=color, height=3).pack(fill="x")
            tk.Label(tile, text=text, bg=CARD2, fg=MUTED, font=(F, 9, "bold")).pack(pady=(8, 0))
            tk.Label(tile, text=f"{avg[key]:.2f}", bg=CARD2, fg=color, font=(F, 24, "bold")).pack()
            n = len(rows)
            tk.Label(tile, text=f"{sum(r[key] for r in rows)} ÷ {n} process{'es' if n != 1 else ''}",
                     bg=CARD2, fg=MUTED, font=(F, 8)).pack(pady=(0, 8))

        tk.Label(body, bg=CARD, fg=MUTED, font=(F, 8),
                 text="TAT (Turnaround Time) = CT (Completion Time) - AT (Arrival Time)"
                      "     WT (Waiting Time) = TAT - BT (Burst Time)"
                      "     RT (Response Time) = first start time - AT"
                 ).pack(anchor="w", pady=(10, 0))

    # ---- compare: the same processes through every algorithm ----------------

    def show_compare(self):
        # Priority only makes sense if the user entered priority values
        names = [n for n in ALGORITHMS if n != "Priority" or self.use_priority]
        results = {n: schedule(self.processes, n) for n in names}
        keys = ("tat", "wt", "rt")
        best = {k: min(results[n][2][k] for n in names) for k in keys}   # lowest is best

        body, footer = self.screen(3, "Compare algorithms",
                                   "Step 4 of 4   •   The same processes, run through every algorithm")
        self.button(footer, "←  Back to Results", self.show_results).pack(side="left")
        self.button(footer, "↻  New Simulation", self.new_simulation, ACCENT, DARK, 11).pack(side="right")

        winners = " / ".join(n for n in names if results[n][2]["wt"] == best["wt"])
        tk.Label(body, bg=CARD, fg=GREEN, anchor="w", font=(F, 12, "bold"),
                 text=f"★  Lowest average waiting time:  {winners}  ({best['wt']:.2f})").pack(fill="x")
        note = "★ marks the lowest value in each column.   Highlighted row = the algorithm you ran."
        if "Priority" not in names:
            note += "   Priority is not compared because no priority values were entered."
        tk.Label(body, bg=CARD, fg=MUTED, anchor="w", font=(F, 9), text=note).pack(fill="x", pady=(2, 10))

        columns = [("algo", "Algorithm"), ("tat", "Average TAT (Turnaround Time)"),
                   ("wt", "Average WT (Waiting Time)"), ("rt", "Average RT (Response Time)")]
        wrap, tree = self.table(body, columns, [230, 215, 190, 190], height=len(names), scroll=False)
        wrap.pack(fill="x")
        tree.tag_configure("mine", background="#16385a")
        fill_table(tree, [(n, *(f"{results[n][2][k]:.2f}" + ("  ★" if results[n][2][k] == best[k] else "")
                                for k in keys)) for n in names])
        for item, n in zip(tree.get_children(), names):
            if n == self.algorithm:
                tree.item(item, tags=("mine",))

        self.title(body, "GANTT CHARTS SIDE BY SIDE  (same time scale)", pady=(14, 4))
        frame = tk.Frame(body, bg=CARD2, highlightbackground=BORDER, highlightthickness=1)
        frame.pack(fill="x")
        for n in names:
            canvas = tk.Canvas(frame, height=52, bg=CARD2, highlightthickness=0)
            canvas.pack(fill="x", padx=4, pady=1)
            canvas.bind("<Configure>", lambda e, c=canvas, g=results[n][0], n=n: self.draw_gantt(c, g, n))

    def new_simulation(self):
        self.processes.clear()
        self.algorithm = None
        self.show_algorithms()

    @staticmethod
    def draw_gantt(canvas, gantt, name=None):
        """Draw a Gantt chart. Giving a name draws a compact row for the compare screen."""
        canvas.delete("all")
        mini = name is not None
        left, top, height = (270, 5, 28) if mini else (26, 16, 50)
        label_y = top + height + (11 if mini else 22)
        total = gantt[-1][2]
        scale = (max(canvas.winfo_width(), 400) - left - 26) / total

        if mini:
            canvas.create_text(12, top + height / 2, text=name, anchor="w", fill=FG, font=(F, 10, "bold"))
        else:
            step = 1 if total <= 30 else (2 if total <= 60 else 5)
            for t in range(0, total + 1, step):               # grid lines
                canvas.create_line(left + t * scale, 6, left + t * scale, top + height + 8, fill="#26324f")

        for label, start, end in gantt:
            x1, x2 = left + start * scale, left + end * scale
            idle = label == "Idle"
            color = "#475569" if idle else PID_COLORS[(int(label[1:]) - 1) % len(PID_COLORS)]
            canvas.create_rectangle(x1, top, x2, top + height, fill=color, outline=CARD2, width=2)
            canvas.create_rectangle(x1 + 2, top + 2, x2 - 2, top + (6 if mini else 10),
                                    fill=mix(color, "#ffffff", 0.28), outline="")
            canvas.create_text((x1 + x2) / 2, top + height / 2 + 2, text=label,
                               fill=FG if idle else DARK, font=(F, 9 if mini else 10, "bold"))
            canvas.create_text(x1, label_y, text=str(start), fill=FG, font=(F, 8))
        canvas.create_text(left + total * scale, label_y, text=str(total), fill=FG, font=(F, 8))


if __name__ == "__main__":
    App().root.mainloop()
