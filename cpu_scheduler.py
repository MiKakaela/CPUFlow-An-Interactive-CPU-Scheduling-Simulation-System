"""
CPU Scheduling Simulator

Algorithms : First Come, First Serve,
             Shortest Job First,
             Shortest Remaining Time First,
             Priority
Formulas   : CT (Completion Time)   = time the process finishes
             TAT (Turnaround Time)  = CT - AT (Arrival Time)
             WT (Waiting Time)      = TAT - BT (Burst Time)
             RT (Response Time)     = first start time - AT

Screens    : 1. Choose algorithm  ->  2. Enter processes  ->
             3. Loading           ->  4. Gantt chart + table + averages

Run:  python cpu_scheduler.py
"""

import time
from dataclasses import dataclass

try:
    import tkinter as tk
    from tkinter import ttk, messagebox
except ImportError:          # the scheduling logic still works without a GUI
    tk = ttk = messagebox = None

# ---------------------------------------------------------------------------
# Scheduling logic
# ---------------------------------------------------------------------------


@dataclass
class Process:
    pid: str
    at: int            # arrival time
    bt: int            # burst time
    priority: int = 0  # lower number = higher priority


def _simulate(processes, key, preemptive):
    """
    Generic scheduler.
    key(process, remaining) -> sort key; the smallest key runs next.
    Returns (gantt, first_start, completion)
      gantt = list of (label, start, end), label is a PID or "Idle"
    """
    order = {p.pid: i for i, p in enumerate(processes)}
    remaining = {p.pid: p.bt for p in processes}
    first_start, completion = {}, {}
    gantt = []
    t, done, n = 0, 0, len(processes)

    def add(label, start, end):
        # merge back-to-back slices of the same process
        if gantt and gantt[-1][0] == label and gantt[-1][2] == start:
            gantt[-1] = (label, gantt[-1][1], end)
        else:
            gantt.append((label, start, end))

    while done < n:
        ready = [p for p in processes if p.at <= t and remaining[p.pid] > 0]
        if not ready:                                    # CPU idle
            nxt = min(p.at for p in processes if remaining[p.pid] > 0)
            add("Idle", t, nxt)
            t = nxt
            continue

        # tie-breaker is always FCFS (arrival time, then input order)
        p = min(ready, key=lambda x: (key(x, remaining[x.pid]), x.at, order[x.pid]))
        first_start.setdefault(p.pid, t)

        if preemptive:
            later = [q.at for q in processes if q.at > t and remaining[q.pid] > 0]
            run = remaining[p.pid]
            if later:
                run = min(run, min(later) - t)   # re-decide at next arrival
        else:
            run = remaining[p.pid]               # runs to completion

        add(p.pid, t, t + run)
        t += run
        remaining[p.pid] -= run
        if remaining[p.pid] == 0:
            completion[p.pid] = t
            done += 1

    return gantt, first_start, completion


ALGORITHMS = {
    "First Come, First Serve":
        (lambda p, r: 0, False),
    "Shortest Job First":
        (lambda p, r: p.bt, False),
    "Shortest Remaining Time First":
        (lambda p, r: r, True),
    "Priority":
        (lambda p, r: p.priority, False),
}


def schedule(processes, algorithm):
    """Run an algorithm and compute the four core formulas for each process."""
    key, preemptive = ALGORITHMS[algorithm]
    gantt, first_start, completion = _simulate(processes, key, preemptive)

    rows = []
    for p in processes:
        ct = completion[p.pid]
        tat = ct - p.at                    # TAT = CT - AT
        wt = tat - p.bt                    # WT  = TAT - BT
        rt = first_start[p.pid] - p.at     # RT  = first start - AT
        rows.append({"pid": p.pid, "at": p.at, "bt": p.bt, "pr": p.priority,
                     "ct": ct, "tat": tat, "wt": wt, "rt": rt})

    n = len(rows)
    avg = {k: sum(r[k] for r in rows) / n for k in ("tat", "wt", "rt")}
    return gantt, rows, avg


# ---------------------------------------------------------------------------
# UI theme
# ---------------------------------------------------------------------------

BG_MAIN = "#0b1020"
BG_TOP = "#0b1020"        # page gradient, top
BG_BOTTOM = "#1b1640"     # page gradient, bottom (indigo tint)
HEADER_BG = "#080c1a"
BG_CARD = "#151d33"
BG_CARD2 = "#1c2745"
BG_INPUT = "#2a3656"
BORDER = "#2f3b5c"
FG = "#f1f5f9"
MUTED = "#94a3b8"
ACCENT = "#38bdf8"
SUCCESS = "#22c55e"
DANGER = "#ef4444"
DARK_TEXT = "#06101f"

PID_COLORS = ["#38bdf8", "#fbbf24", "#34d399", "#fb923c", "#c084fc",
              "#f472b6", "#2dd4bf", "#a3e635"]

ALGO_INFO = {
    "First Come, First Serve": {
        "num": "01", "accent": "#38bdf8", "tag": "Non-preemptive",
        "desc": "Processes run in the order they arrive. Simple and fair, "
                "but a long job at the front makes everyone else wait."},
    "Shortest Job First": {
        "num": "02", "accent": "#34d399", "tag": "Non-preemptive",
        "desc": "Among the processes that have arrived, the one with the "
                "smallest burst time runs next, until it finishes."},
    "Shortest Remaining Time First": {
        "num": "03", "accent": "#fbbf24", "tag": "Preemptive",
        "desc": "Always runs the process with the least time left. A newly "
                "arrived shorter process can interrupt the running one."},
    "Priority": {
        "num": "04", "accent": "#f472b6", "tag": "Non-preemptive  •  needs priority values",
        "desc": "The waiting process with the highest priority (lowest "
                "number) runs next, until it finishes."},
}


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(c1, c2, t):
    """Blend colour c1 towards c2 by t (0..1)."""
    t = max(0.0, min(1.0, t))
    a, b = _rgb(c1), _rgb(c2)
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------

class SchedulerApp:
    STEPS = ("Algorithm", "Inputs", "Processing", "Results")
    LOAD_SECONDS = 2.6

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("CPU Scheduling Simulator")
        self.root.geometry("1140x860")
        self.root.minsize(980, 740)
        self.root.configure(bg=BG_MAIN)
        self.root.protocol("WM_DELETE_WINDOW", self._close)

        self.algorithm = None
        self.processes = []
        self.result = None
        self._priority_mode = False
        self._jobs = []

        self._setup_style()

        # textured page background (gradient + dot grid + diagonal lines)
        self.bg = tk.Canvas(self.root, bg=BG_MAIN, highlightthickness=0)
        self.bg.pack(fill="both", expand=True)
        self.bg.bind("<Configure>", self._paint_background)

        self._build_header()
        self.stage = tk.Frame(self.bg, bg=BG_MAIN)
        self.stage.place(relx=0.5, y=86, anchor="n", relwidth=0.94,
                         relheight=1.0, height=-106)

        self.show_algorithm_screen()

    # ---- infrastructure ----------------------------------------------------

    def _close(self):
        self._cancel_jobs()
        self.root.destroy()

    def _later(self, ms, fn):
        job = self.root.after(ms, fn)
        self._jobs.append(job)
        return job

    def _cancel_jobs(self):
        for j in self._jobs:
            try:
                self.root.after_cancel(j)
            except tk.TclError:
                pass
        self._jobs.clear()

    def _setup_style(self):
        s = ttk.Style(self.root)
        s.theme_use("clam")
        s.configure("Treeview", background=BG_CARD, foreground=FG,
                    fieldbackground=BG_CARD, rowheight=27, borderwidth=0,
                    bordercolor=BG_CARD, lightcolor=BG_CARD, darkcolor=BG_CARD,
                    font=("Segoe UI", 10))
        s.configure("Treeview.Heading", background="#0b1120", foreground=ACCENT,
                    font=("Segoe UI", 9, "bold"), relief="flat", padding=6)
        s.map("Treeview", background=[("selected", "#0284c7")],
              foreground=[("selected", "#ffffff")])
        s.configure("Vertical.TScrollbar", background=BG_INPUT, troughcolor=BG_CARD,
                    bordercolor=BG_CARD, lightcolor=BG_INPUT, darkcolor=BG_INPUT,
                    arrowcolor=FG, relief="flat", gripcount=0)
        s.map("Vertical.TScrollbar", background=[("active", "#3b4a73")])

    def _paint_background(self, event):
        c, w, h = self.bg, event.width, event.height
        c.delete("art")
        bands = 48
        for i in range(bands):
            col = mix(BG_TOP, BG_BOTTOM, i / (bands - 1))
            c.create_rectangle(0, h * i / bands, w, h * (i + 1) / bands + 1,
                               fill=col, outline=col, tags="art")
        for k in range(-h, w, 110):                       # faint diagonal lines
            c.create_line(k, h, k + h, 0, fill="#131a36", tags="art")
        for x in range(14, w, 26):                        # dot grid
            for y in range(80, h, 26):
                c.create_rectangle(x, y, x + 2, y + 2, fill="#232d4f",
                                   outline="", tags="art")
        c.tag_lower("art")

    def _build_header(self):
        self.header = tk.Frame(self.bg, bg=HEADER_BG)
        self.header.place(x=0, y=0, relwidth=1, height=66)
        tk.Frame(self.header, bg=ACCENT, height=2).pack(side="bottom", fill="x")

        left = tk.Frame(self.header, bg=HEADER_BG)
        left.pack(side="left", padx=22)
        tk.Label(left, text="CPU Scheduling Simulator", bg=HEADER_BG, fg=FG,
                 font=("Segoe UI", 16, "bold")).pack(anchor="w", pady=(18, 0))

        right = tk.Frame(self.header, bg=HEADER_BG)
        right.pack(side="right", padx=22)
        self.step_labels = []
        for i, name in enumerate(self.STEPS):
            if i:
                tk.Label(right, text="›", bg=HEADER_BG, fg=MUTED,
                         font=("Segoe UI", 12)).pack(side="left", padx=4)
            lb = tk.Label(right, font=("Segoe UI", 9, "bold"), padx=8, pady=5)
            lb.pack(side="left", pady=16)
            self.step_labels.append(lb)

    def _set_step(self, active):
        for i, lb in enumerate(self.step_labels):
            name = self.STEPS[i]
            if i < active:
                lb.config(text=f" ✓  {name} ", bg=HEADER_BG, fg=SUCCESS)
            elif i == active:
                lb.config(text=f" {i + 1}  {name} ", bg=ACCENT, fg=DARK_TEXT)
            else:
                lb.config(text=f" {i + 1}  {name} ", bg=HEADER_BG, fg=MUTED)

    def _clear(self):
        self._cancel_jobs()
        for w in self.stage.winfo_children():
            w.destroy()

    # ---- reusable widgets --------------------------------------------------

    def _card(self, parent):
        return tk.Frame(parent, bg=BG_CARD, highlightbackground=BORDER,
                        highlightthickness=1)

    def _banner(self, parent, title, subtitle):
        """Gradient + diagonal-hatch banner for the top of a screen."""
        h = 86
        cv = tk.Canvas(parent, height=h, highlightthickness=0, bg=BG_CARD)
        cv.pack(fill="x")

        def paint(_e=None):
            w = max(cv.winfo_width(), 2)
            cv.delete("all")
            steps = 64
            for i in range(steps):
                col = mix("#0369a1", "#4338ca", i / (steps - 1))
                cv.create_rectangle(w * i / steps, 0, w * (i + 1) / steps + 1, h,
                                    fill=col, outline=col)
            for k in range(-h, w, 14):                    # hatch texture
                base = mix("#0369a1", "#4338ca", max(k, 0) / w)
                cv.create_line(k, h, k + h, 0, fill=mix(base, "#ffffff", 0.08))
            cv.create_text(26, 32, text=title, anchor="w", fill="#ffffff",
                           font=("Segoe UI", 18, "bold"))
            cv.create_text(26, 61, text=subtitle, anchor="w", fill="#dbeafe",
                           font=("Segoe UI", 10))

        cv.bind("<Configure>", paint)
        return cv

    def _btn(self, parent, text, cmd, bg=BG_INPUT, fg=FG, size=10):
        hover = mix(bg, "#ffffff", 0.16)
        b = tk.Button(parent, text=text, command=cmd, bg=bg, fg=fg,
                      activebackground=hover, activeforeground=fg, relief="flat",
                      bd=0, highlightthickness=0, font=("Segoe UI", size, "bold"),
                      padx=18, pady=8, cursor="hand2", disabledforeground="#64748b")
        b._base, b._hover = bg, hover
        b.bind("<Enter>", lambda e: b["state"] == "normal" and b.config(bg=b._hover))
        b.bind("<Leave>", lambda e: b["state"] == "normal" and b.config(bg=b._base))
        return b

    @staticmethod
    def _bind_tree(widget, seq, fn):
        widget.bind(seq, fn)
        for ch in widget.winfo_children():
            SchedulerApp._bind_tree(ch, seq, fn)

    # ---- screen 1: choose algorithm ----------------------------------------

    def show_algorithm_screen(self):
        self._clear()
        self._set_step(0)
        card = self._card(self.stage)
        card.pack(fill="both", expand=True)
        self._banner(card, "Choose a scheduling algorithm",
                     "Step 1 of 4   •   Pick how the CPU should order your processes")

        footer = tk.Frame(card, bg=BG_CARD)
        footer.pack(side="bottom", fill="x", padx=26, pady=(0, 20))
        self.pick_hint = tk.Label(footer, text="Select an algorithm to continue",
                                  bg=BG_CARD, fg=MUTED, font=("Segoe UI", 10))
        self.pick_hint.pack(side="left")
        self.next_btn = self._btn(footer, "Continue  →", self._goto_inputs,
                                  ACCENT, DARK_TEXT, 11)
        self.next_btn.pack(side="right")

        body = tk.Frame(card, bg=BG_CARD)
        body.pack(fill="both", expand=True, padx=22, pady=(18, 8))
        body.grid_columnconfigure((0, 1), weight=1, uniform="c")
        body.grid_rowconfigure((0, 1), weight=1, uniform="r")

        self.algo_cards = {}
        for i, name in enumerate(ALGORITHMS):
            r, c = divmod(i, 2)
            self._algo_card(body, name).grid(row=r, column=c, sticky="nsew",
                                             padx=8, pady=8)
        self._select_algorithm(self.algorithm)

    def _algo_card(self, parent, name):
        info = ALGO_INFO[name]
        f = tk.Frame(parent, bg=BG_CARD2, highlightthickness=2,
                     highlightbackground=BORDER, cursor="hand2")
        tk.Frame(f, bg=info["accent"], width=7).pack(side="left", fill="y")
        inner = tk.Frame(f, bg=BG_CARD2)
        inner.pack(side="left", fill="x", expand=True, padx=18, pady=14)

        top = tk.Frame(inner, bg=BG_CARD2)
        top.pack(fill="x")
        tk.Label(top, text=info["num"], bg=BG_CARD2, fg=info["accent"],
                 font=("Segoe UI", 22, "bold")).pack(side="left")
        check = tk.Label(top, text="", bg=BG_CARD2, fg=info["accent"],
                         font=("Segoe UI", 10, "bold"))
        check.pack(side="right")

        tk.Label(inner, text=name, bg=BG_CARD2, fg=FG, anchor="w",
                 font=("Segoe UI", 14, "bold")).pack(fill="x", pady=(4, 3))
        tk.Label(inner, text=info["desc"], bg=BG_CARD2, fg=MUTED, anchor="w",
                 justify="left", wraplength=380,
                 font=("Segoe UI", 10)).pack(fill="x")
        tk.Label(inner, text=info["tag"], bg=mix(BG_CARD2, info["accent"], 0.16),
                 fg=info["accent"], padx=9, pady=2,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(12, 0))

        self.algo_cards[name] = (f, check, info["accent"])

        def on_enter(_e):
            if self.algorithm != name:
                f.config(highlightbackground=mix(BORDER, info["accent"], 0.55))

        def on_leave(_e):
            f.config(highlightbackground=info["accent"] if self.algorithm == name
                     else BORDER)

        self._bind_tree(f, "<Button-1>", lambda e: self._select_algorithm(name))
        self._bind_tree(f, "<Enter>", on_enter)
        self._bind_tree(f, "<Leave>", on_leave)
        return f

    def _select_algorithm(self, name):
        self.algorithm = name
        for n, (f, check, accent) in self.algo_cards.items():
            sel = n == name
            f.config(highlightbackground=accent if sel else BORDER)
            check.config(text="✓  Selected" if sel else "")
        if name:
            self.pick_hint.config(text=f"Selected:  {name}", fg=FG)
            self.next_btn.config(state="normal", bg=ACCENT)
        else:
            self.next_btn.config(state="disabled", bg="#222c47")

    def _goto_inputs(self):
        if not self.algorithm:
            return
        needs = self.algorithm == "Priority"
        if needs != self._priority_mode:           # inputs mean something else now
            self.processes.clear()
            self._priority_mode = needs
        self.show_input_screen()

    # ---- screen 2: enter processes -----------------------------------------

    def show_input_screen(self):
        self._clear()
        self._set_step(1)
        use_pr = self.algorithm == "Priority"

        card = self._card(self.stage)
        card.pack(fill="both", expand=True)
        self._banner(card, "Enter your processes",
                     f"Step 2 of 4   •   {self.algorithm}"
                     + ("   •   priority values required" if use_pr else ""))

        footer = tk.Frame(card, bg=BG_CARD)
        footer.pack(side="bottom", fill="x", padx=26, pady=(0, 20))
        self._btn(footer, "←  Back", self.show_algorithm_screen).pack(side="left")
        self._btn(footer, "Run Simulation  →", self._run_simulation,
                  SUCCESS, DARK_TEXT, 11).pack(side="right")

        body = tk.Frame(card, bg=BG_CARD)
        body.pack(fill="both", expand=True, padx=24, pady=(18, 10))
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        # --- left: entry form
        form = tk.Frame(body, bg=BG_CARD2, highlightbackground=BORDER,
                        highlightthickness=1, padx=20, pady=16)
        form.grid(row=0, column=0, sticky="ns", padx=(0, 18))
        tk.Label(form, text="NEW PROCESS", bg=BG_CARD2, fg=ACCENT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.pid_label = tk.Label(form, text="", bg=BG_CARD2, fg=FG,
                                  font=("Segoe UI", 18, "bold"))
        self.pid_label.pack(anchor="w", pady=(2, 0))

        fields = [("at", "AT (Arrival Time)", "0"), ("bt", "BT (Burst Time)", "1")]
        if use_pr:
            fields.append(("pr", "Priority", "1"))
        self.entries = {}
        for key, label, default in fields:
            tk.Label(form, text=label, bg=BG_CARD2, fg=FG, anchor="w",
                     font=("Segoe UI", 9, "bold")).pack(fill="x", pady=(12, 3))
            e = tk.Entry(form, width=20, bg=BG_INPUT, fg=FG, insertbackground=FG,
                         relief="flat", font=("Segoe UI", 12), highlightthickness=1,
                         highlightbackground=BORDER, highlightcolor=ACCENT)
            e.insert(0, default)
            e.pack(fill="x", ipady=5)
            e.bind("<Return>", lambda ev: self._add_process())
            self.entries[key] = e
        if use_pr:
            tk.Label(form, text="Lower number = higher priority", bg=BG_CARD2,
                     fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w", pady=(4, 0))

        self._btn(form, "+  Add Process", self._add_process, ACCENT,
                  DARK_TEXT).pack(fill="x", pady=(18, 6))
        self._btn(form, "Load Sample Data", self._load_sample).pack(fill="x")

        # --- right: process queue
        right = tk.Frame(body, bg=BG_CARD)
        right.grid(row=0, column=1, sticky="nsew")
        head = tk.Frame(right, bg=BG_CARD)
        head.pack(fill="x", pady=(0, 6))
        tk.Label(head, text="PROCESS QUEUE", bg=BG_CARD, fg=ACCENT,
                 font=("Segoe UI", 10, "bold")).pack(side="left")
        self.count_label = tk.Label(head, text="", bg=BG_CARD, fg=MUTED,
                                    font=("Segoe UI", 9))
        self.count_label.pack(side="right")

        tools = tk.Frame(right, bg=BG_CARD)
        tools.pack(side="bottom", fill="x", pady=(8, 0))
        self._btn(tools, "Remove Last", self._remove_last, size=9).pack(side="left")
        self._btn(tools, "Clear All", self._clear_all, DANGER, "#ffffff",
                  9).pack(side="left", padx=8)

        wrap = tk.Frame(right, bg=BG_CARD, highlightbackground=BORDER,
                        highlightthickness=1)
        wrap.pack(fill="both", expand=True)
        cols = ("pid", "at", "bt", "pr")
        self.tree = ttk.Treeview(wrap, columns=cols, show="headings")
        for c, h in zip(cols, ("Process", "AT (Arrival Time)", "BT (Burst Time)",
                               "Priority")):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=150, anchor="center")
        self.tree["displaycolumns"] = cols if use_pr else cols[:3]
        self.tree.tag_configure("odd", background="#1a2440")
        sb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)

        self._refresh_table()

    def _refresh_table(self):
        self.tree.delete(*self.tree.get_children())
        for i, p in enumerate(self.processes):
            self.tree.insert("", "end", values=(p.pid, p.at, p.bt, p.priority),
                             tags=("odd",) if i % 2 else ())
        n = len(self.processes)
        self.count_label.config(
            text="No processes yet" if n == 0 else f"{n} process{'es' if n != 1 else ''}")
        self.pid_label.config(text=f"P{n + 1}")

    def _add_process(self):
        try:
            at = int(self.entries["at"].get())
            bt = int(self.entries["bt"].get())
            pr = int(self.entries["pr"].get()) if "pr" in self.entries else 0
        except ValueError:
            messagebox.showerror("Invalid input", "Please enter whole numbers.")
            return
        if at < 0 or bt <= 0:
            messagebox.showerror("Invalid input",
                                 "Arrival Time must be >= 0 and Burst Time must be > 0.")
            return
        self.processes.append(Process(f"P{len(self.processes) + 1}", at, bt, pr))
        self._refresh_table()
        self.entries["at"].focus_set()
        self.entries["at"].select_range(0, "end")

    def _remove_last(self):
        if self.processes:
            self.processes.pop()
            self._refresh_table()

    def _clear_all(self):
        self.processes.clear()
        self._refresh_table()

    def _load_sample(self):
        self.processes.clear()
        sample = [(0, 5, 3), (1, 3, 1), (2, 8, 4), (3, 6, 2)]
        for i, (at, bt, pr) in enumerate(sample, start=1):
            self.processes.append(
                Process(f"P{i}", at, bt, pr if self.algorithm == "Priority" else 0))
        self._refresh_table()

    def _run_simulation(self):
        if not self.processes:
            messagebox.showinfo("No processes", "Add at least one process first.")
            return
        self.show_loading_screen()

    # ---- screen 3: loading --------------------------------------------------

    def show_loading_screen(self):
        self._clear()
        self._set_step(2)
        card = self._card(self.stage)
        card.pack(fill="both", expand=True)
        self._banner(card, "Crunching the numbers",
                     f"Step 3 of 4   •   {self.algorithm}")

        body = tk.Frame(card, bg=BG_CARD)
        body.pack(fill="both", expand=True)
        mid = tk.Frame(body, bg=BG_CARD)
        mid.place(relx=0.5, rely=0.46, anchor="center")

        size = 170
        spin = tk.Canvas(mid, width=size, height=size, bg=BG_CARD,
                         highlightthickness=0)
        spin.pack()
        box = (15, 15, size - 15, size - 15)
        spin.create_oval(*box, outline="#26324f", width=12)
        arc1 = spin.create_arc(*box, start=90, extent=110, style="arc",
                               outline=ACCENT, width=12)
        arc2 = spin.create_arc(*box, start=270, extent=50, style="arc",
                               outline="#818cf8", width=12)
        spin.create_oval(48, 48, size - 48, size - 48, fill=BG_CARD2,
                         outline=BORDER)
        spin.create_text(size / 2, size / 2, text="CPU", fill=FG,
                         font=("Segoe UI", 16, "bold"))

        tk.Label(mid, text=f"Running {self.algorithm}", bg=BG_CARD, fg=FG,
                 font=("Segoe UI", 16, "bold")).pack(pady=(18, 4))
        status = tk.Label(mid, text="", bg=BG_CARD, fg=MUTED, font=("Segoe UI", 10))
        status.pack()

        bar_w, bar_h = 440, 16
        bar = tk.Canvas(mid, width=bar_w, height=bar_h, bg=BG_CARD,
                        highlightthickness=0)
        bar.pack(pady=(16, 4))
        pct = tk.Label(mid, text="0%", bg=BG_CARD, fg=ACCENT,
                       font=("Segoe UI", 11, "bold"))
        pct.pack()

        messages = ["Reading the process queue…",
                    f"Applying {self.algorithm}…",
                    "Computing CT, TAT, WT and RT…",
                    "Building the Gantt chart…"]

        self.result = schedule(self.processes, self.algorithm)
        start = time.time()

        def tick():
            elapsed = time.time() - start
            p = min(elapsed / self.LOAD_SECONDS, 1.0)
            eased = p * p * (3 - 2 * p)

            ang = (elapsed * 420) % 360
            spin.itemconfigure(arc1, start=90 - ang)
            spin.itemconfigure(arc2, start=270 - ang)

            status.config(text=messages[min(int(p * len(messages)), len(messages) - 1)])
            pct.config(text=f"{int(eased * 100)}%")

            bar.delete("all")
            fw = bar_w * eased
            bar.create_rectangle(0, 0, bar_w, bar_h, fill="#26324f", outline="")
            bar.create_rectangle(0, 0, fw, bar_h, fill=ACCENT, outline="")
            off = (elapsed * 40) % 16                  # moving stripes
            for x in range(-bar_h, bar_w, 16):
                bar.create_line(x + off, bar_h, x + off + bar_h, 0,
                                fill=mix(ACCENT, "#ffffff", 0.35), width=3)
            bar.create_rectangle(fw, 0, bar_w + 20, bar_h, fill="#26324f", outline="")

            if p < 1.0:
                self._later(30, tick)
            else:
                self._later(250, self.show_results_screen)

        tick()

    # ---- screen 4: results --------------------------------------------------

    def show_results_screen(self):
        self._clear()
        self._set_step(3)
        gantt, rows, avg = self.result

        card = self._card(self.stage)
        card.pack(fill="both", expand=True)
        self._banner(card, "Simulation results",
                     f"Step 4 of 4   •   {self.algorithm}")

        footer = tk.Frame(card, bg=BG_CARD)
        footer.pack(side="bottom", fill="x", padx=26, pady=(0, 18))
        self._btn(footer, "←  Edit Processes", self.show_input_screen).pack(side="left")
        self._btn(footer, "↻  New Simulation", self._new_simulation, ACCENT,
                  DARK_TEXT, 11).pack(side="right")

        body = tk.Frame(card, bg=BG_CARD)
        body.pack(fill="both", expand=True, padx=24, pady=(14, 6))

        # Gantt chart
        tk.Label(body, text="GANTT CHART", bg=BG_CARD, fg=ACCENT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 4))
        gframe = tk.Frame(body, bg=BG_CARD2, highlightbackground=BORDER,
                          highlightthickness=1)
        gframe.pack(fill="x")
        gcv = tk.Canvas(gframe, height=128, bg=BG_CARD2, highlightthickness=0)
        gcv.pack(fill="x", padx=4, pady=4)
        gcv.bind("<Configure>", lambda e: self._draw_gantt(gcv, gantt))

        # Table
        tk.Label(body, text="PROCESS TABLE", bg=BG_CARD, fg=ACCENT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(14, 4))
        twrap = tk.Frame(body, bg=BG_CARD, highlightbackground=BORDER,
                         highlightthickness=1)
        twrap.pack(fill="x")
        rcols = ("pid", "at", "bt", "ct", "tat", "wt", "rt")
        tree = ttk.Treeview(twrap, columns=rcols, show="headings",
                            height=max(4, min(len(rows), 6)))
        heads = ("Process", "AT (Arrival Time)", "BT (Burst Time)",
                 "CT (Completion Time)", "TAT (Turnaround Time)",
                 "WT (Waiting Time)", "RT (Response Time)")
        for c, h in zip(rcols, heads):
            tree.heading(c, text=h)
            tree.column(c, width={"pid": 90, "tat": 172}.get(c, 146), minwidth=90,
                        anchor="center")
        tree.tag_configure("odd", background="#1a2440")
        for i, r in enumerate(rows):
            tree.insert("", "end", tags=("odd",) if i % 2 else (),
                        values=(r["pid"], r["at"], r["bt"], r["ct"],
                                r["tat"], r["wt"], r["rt"]))
        if len(rows) > 6:                       # only needed for long tables
            sb = ttk.Scrollbar(twrap, orient="vertical", command=tree.yview)
            tree.configure(yscrollcommand=sb.set)
            sb.pack(side="right", fill="y")
        tree.pack(side="left", fill="x", expand=True)

        # Averages, below the table
        tiles = tk.Frame(body, bg=BG_CARD)
        tiles.pack(fill="x", pady=(14, 0))
        n = len(rows)
        specs = [("Average TAT (Turnaround Time)", "tat", ACCENT),
                 ("Average WT (Waiting Time)", "wt", "#fbbf24"),
                 ("Average RT (Response Time)", "rt", "#34d399")]
        for col, (title, key, color) in enumerate(specs):
            tiles.grid_columnconfigure(col, weight=1, uniform="t")
            tile = tk.Frame(tiles, bg=BG_CARD2, highlightthickness=1,
                            highlightbackground=mix(BORDER, color, 0.5))
            tile.grid(row=0, column=col, sticky="ew", padx=6)
            tk.Frame(tile, bg=color, height=3).pack(fill="x")
            tk.Label(tile, text=title, bg=BG_CARD2, fg=MUTED,
                     font=("Segoe UI", 9, "bold")).pack(pady=(8, 0))
            tk.Label(tile, text=f"{avg[key]:.2f}", bg=BG_CARD2, fg=color,
                     font=("Segoe UI", 24, "bold")).pack()
            total = sum(r[key] for r in rows)
            tk.Label(tile, text=f"{total} ÷ {n} process{'es' if n != 1 else ''}",
                     bg=BG_CARD2, fg=MUTED,
                     font=("Segoe UI", 8)).pack(pady=(0, 8))

        tk.Label(body, bg=BG_CARD, fg=MUTED, font=("Segoe UI", 8), justify="left",
                 text="TAT (Turnaround Time) = CT (Completion Time) - AT (Arrival Time)"
                      "     WT (Waiting Time) = TAT - BT (Burst Time)"
                      "     RT (Response Time) = first start time - AT"
                 ).pack(anchor="w", pady=(10, 0))

    def _new_simulation(self):
        self.processes.clear()
        self.algorithm = None
        self.result = None
        self.show_algorithm_screen()

    def _draw_gantt(self, cv, gantt):
        cv.delete("all")
        w = max(cv.winfo_width(), 400)
        total = gantt[-1][2] or 1
        left, right, top, h = 26, 26, 16, 50
        scale = (w - left - right) / total

        step = 1 if total <= 30 else (2 if total <= 60 else 5)
        for t in range(0, total + 1, step):               # grid texture
            x = left + t * scale
            cv.create_line(x, 6, x, top + h + 8, fill="#26324f")

        for label, s, e in gantt:
            x1, x2 = left + s * scale, left + e * scale
            if label == "Idle":
                base, txt = "#475569", FG
            else:
                base = PID_COLORS[(int(label[1:]) - 1) % len(PID_COLORS)]
                txt = DARK_TEXT
            cv.create_rectangle(x1, top, x2, top + h, fill=base,
                                outline=BG_CARD2, width=2)
            cv.create_rectangle(x1 + 2, top + 2, x2 - 2, top + 10,
                                fill=mix(base, "#ffffff", 0.28), outline="")
            cv.create_text((x1 + x2) / 2, top + h / 2 + 3, text=label, fill=txt,
                           font=("Segoe UI", 10, "bold"))
            cv.create_text(x1, top + h + 22, text=str(s), fill=FG,
                           font=("Segoe UI", 8))
        cv.create_text(left + total * scale, top + h + 22, text=str(total),
                       fill=FG, font=("Segoe UI", 8))


def run_ui():
    if tk is None:
        raise SystemExit("tkinter is not installed. On Linux: "
                         "sudo apt install python3-tk")
    SchedulerApp().root.mainloop()


if __name__ == "__main__":
    run_ui()
