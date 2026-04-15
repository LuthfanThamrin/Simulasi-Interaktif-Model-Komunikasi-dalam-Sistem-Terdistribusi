
import tkinter as tk
from tkinter import ttk, font as tkfont
import time
import threading
import random
import math

BG          = "#1a1a2e"
PANEL_BG    = "#16213e"
CARD_BG     = "#0f3460"
TEXT_MAIN   = "#e2e2e2"
TEXT_MUTED  = "#8892a4"
BORDER      = "#2a3a5c"

CLR_RR      = "#4fc3f7"   
CLR_PS      = "#81c784"   
CLR_RPC     = "#ffb74d"   
CLR_ACK     = "#ef9a9a"   

NODE_CLIENT = "#1565c0"
NODE_SERVER = "#2e7d32"
NODE_BROKER = "#6a1b9a"
NODE_SUB    = "#4a148c"
NODE_STUB   = "#bf360c"

CANVAS_W    = 760
CANVAS_H    = 300
ANIM_STEPS  = 40
ANIM_DELAY  = 0.012   


NODES = {
    "client" : (100, 170),
    "server" : (660, 170),
    "broker" : (380, 70),
    "sub_a"  : (560, 40),
    "sub_b"  : (660, 80),
    "sub_c"  : (560, 130),
    "stub"   : (380, 230),
}

NODE_LABELS = {
    "client" : ("CLIENT",  "Pengirim Request"),
    "server" : ("SERVER",  "Pemroses & Responder"),
    "broker" : ("BROKER",  "Message Broker"),
    "sub_a"  : ("SUB-A",   "Email Service"),
    "sub_b"  : ("SUB-B",   "Analytics"),
    "sub_c"  : ("SUB-C",   "Inventory"),
    "stub"   : ("STUB",    "RPC Proxy"),
}

NODE_COLORS = {
    "client" : NODE_CLIENT,
    "server" : NODE_SERVER,
    "broker" : NODE_BROKER,
    "sub_a"  : NODE_SUB,
    "sub_b"  : NODE_SUB,
    "sub_c"  : NODE_SUB,
    "stub"   : NODE_STUB,
}

# ──────────────────────────────────────────────
#  METRIK
# ──────────────────────────────────────────────
metrics = {
    "RR" : {"count": 0, "latencies": [], "msgs": 0},
    "PS" : {"count": 0, "latencies": [], "msgs": 0},
    "RPC": {"count": 0, "latencies": [], "msgs": 0},
}

def avg_lat(key):
    lats = metrics[key]["latencies"]
    return round(sum(lats) / len(lats)) if lats else 0

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Distributed System Communication Simulator")
        self.configure(bg=BG)
        self.resizable(True, True)
        self.state('zoomed')  

        self._build_fonts()
        self._build_ui()
        self._draw_static_topology()

   
    def _build_fonts(self):
        self.f_title  = tkfont.Font(family="Segoe UI", size=13, weight="bold")
        self.f_label  = tkfont.Font(family="Segoe UI", size=9)
        self.f_node   = tkfont.Font(family="Segoe UI", size=8, weight="bold")
        self.f_sub    = tkfont.Font(family="Segoe UI", size=7)
        self.f_mono   = tkfont.Font(family="Courier New", size=9)
        self.f_metric = tkfont.Font(family="Segoe UI", size=16, weight="bold")
        self.f_ins    = tkfont.Font(family="Segoe UI", size=9, slant="italic")

   
    def _build_ui(self):
        main_canvas = tk.Canvas(self, bg=BG, highlightthickness=0)
        scrollbar = tk.Scrollbar(self, command=main_canvas.yview)
        scrollable_frame = tk.Frame(main_canvas, bg=BG)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: main_canvas.configure(scrollregion=main_canvas.bbox("all"))
        )
        
        main_canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        main_canvas.configure(yscrollcommand=scrollbar.set)
        
        
        def _mousewheel(event):
            main_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        main_canvas.bind_all("<MouseWheel>", _mousewheel)
        
        main_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.scrollable_frame = scrollable_frame
        
      
        tk.Label(scrollable_frame, text="Distributed System Communication Simulator",
                 bg=BG, fg=TEXT_MAIN, font=self.f_title).pack(pady=(12, 2))
        tk.Label(scrollable_frame, text="Request-Response  •  Publish-Subscribe  •  Remote Procedure Call",
                 bg=BG, fg=TEXT_MUTED, font=self.f_label).pack(pady=(0, 8))

        
        self.canvas = tk.Canvas(scrollable_frame, width=1200, height=CANVAS_H,
                                bg=PANEL_BG, highlightthickness=1,
                                highlightbackground=BORDER)
        self.canvas.pack(padx=16, fill="x")

        
        leg = tk.Frame(scrollable_frame, bg=BG)
        leg.pack(pady=4)
        for color, label in [(CLR_RR, "Request-Response"),
                              (CLR_PS, "Publish-Subscribe"),
                              (CLR_RPC, "RPC")]:
            dot = tk.Canvas(leg, width=12, height=12, bg=BG, highlightthickness=0)
            dot.create_oval(1, 1, 11, 11, fill=color, outline="")
            dot.pack(side="left", padx=(10, 3))
            tk.Label(leg, text=label, bg=BG, fg=TEXT_MUTED,
                     font=self.f_label).pack(side="left", padx=(0, 6))

      
        btn_row = tk.Frame(scrollable_frame, bg=BG)
        btn_row.pack(pady=6)
        self._make_btn(btn_row, "Request-Response\n(REST API Login)", CLR_RR,   self.run_rr)
        self._make_btn(btn_row, "Publish-Subscribe\n(Event Order Dibuat)", CLR_PS, self.run_ps)
        self._make_btn(btn_row, "Remote Procedure Call\n(Panggil Fungsi Remote)", CLR_RPC, self.run_rpc)
        self._make_btn(btn_row, "Reset", "#546e7a", self.reset_all, width=9)

      
        tk.Label(scrollable_frame, text="Log Komunikasi", bg=BG, fg=TEXT_MUTED,
                 font=self.f_label, anchor="w").pack(padx=16, anchor="w")
        log_frame = tk.Frame(scrollable_frame, bg=BORDER, bd=1)
        log_frame.pack(padx=16, fill="x")
        self.log_box = tk.Text(log_frame, height=7, bg=PANEL_BG, fg=TEXT_MAIN,
                               font=self.f_mono, bd=0, wrap="word",
                               state="disabled", cursor="arrow")
        scroll = tk.Scrollbar(log_frame, command=self.log_box.yview)
        self.log_box.configure(yscrollcommand=scroll.set)
        self.log_box.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        
        self.log_box.tag_config("rr",  foreground=CLR_RR)
        self.log_box.tag_config("ps",  foreground=CLR_PS)
        self.log_box.tag_config("rpc", foreground=CLR_RPC)
        self.log_box.tag_config("ok",  foreground="#a5d6a7")
        self.log_box.tag_config("sys", foreground=TEXT_MUTED)

        met_row = tk.Frame(scrollable_frame, bg=BG)
        met_row.pack(padx=16, fill="x", pady=8)

        self.metric_cards = {}
        for key, color, title in [
            ("RR",  CLR_RR,  "Request-Response"),
            ("PS",  CLR_PS,  "Pub-Subscribe"),
            ("RPC", CLR_RPC, "RPC"),
        ]:
            card = tk.Frame(met_row, bg=CARD_BG, padx=12, pady=8)
            card.pack(side="left", expand=True, fill="x", padx=6)
            tk.Label(card, text=title, bg=CARD_BG, fg=color,
                     font=self.f_label).pack(anchor="w")
            lv = tk.Label(card, text="—", bg=CARD_BG, fg=color,
                          font=self.f_metric)
            lv.pack(anchor="w")
            ls = tk.Label(card, text="0 percobaan · 0 pesan", bg=CARD_BG,
                          fg=TEXT_MUTED, font=self.f_label)
            ls.pack(anchor="w")
            self.metric_cards[key] = (lv, ls)

       
        self.insight_var = tk.StringVar(value="Jalankan simulasi untuk melihat perbandingan model komunikasi.")
        tk.Label(scrollable_frame, textvariable=self.insight_var, bg=BG, fg="#ffe082",
                 font=self.f_ins, wraplength=740, justify="left").pack(
                 padx=16, pady=(0, 10), anchor="w")

    def _make_btn(self, parent, text, color, cmd, width=20):
        btn = tk.Button(parent, text=text, command=cmd,
                        bg=PANEL_BG, fg=color,
                        activebackground=color, activeforeground=BG,
                        font=self.f_label, relief="flat",
                        bd=0, highlightthickness=1,
                        highlightbackground=color,
                        cursor="hand2", width=width, pady=6)
        btn.pack(side="left", padx=6)

    
    def _draw_static_topology(self):
        c = self.canvas
        
        edges = [
            ("client", "server"),
            ("client", "broker"),
            ("broker", "sub_a"),
            ("broker", "sub_b"),
            ("broker", "sub_c"),
            ("client", "stub"),
            ("stub",   "server"),
        ]
        for a, b in edges:
            x1, y1 = NODES[a]
            x2, y2 = NODES[b]
            c.create_line(x1, y1, x2, y2, fill="#2a3a5c", width=1, dash=(4, 4))

        
        for key, (cx, cy) in NODES.items():
            color = NODE_COLORS[key]
            r = 30
            c.create_oval(cx-r, cy-r, cx+r, cy+r, fill=color, outline="#ffffff", width=1)
            lbl, sub = NODE_LABELS[key]
            c.create_text(cx, cy-5, text=lbl, fill="white",
                          font=self.f_node, anchor="center")
            c.create_text(cx, cy+9, text=sub, fill="#ffffff",
                          font=self.f_sub, anchor="center")

    
    def _animate(self, from_key, to_key, color, label="", on_done=None):
        
        x1, y1 = NODES[from_key]
        x2, y2 = NODES[to_key]
        c = self.canvas
        r = 6
        pkt = c.create_oval(x1-r, y1-r, x1+r, y1+r, fill=color, outline="white", width=1)
        txt = None
        if label:
            txt = c.create_text(x1, y1-14, text=label, fill=color,
                                font=self.f_sub)

        def step(i):
            if i > ANIM_STEPS:
                c.delete(pkt)
                if txt:
                    c.delete(txt)
                if on_done:
                    on_done()
                return
            t     = i / ANIM_STEPS
            ease  = t * t * (3 - 2 * t)   
            nx    = x1 + (x2 - x1) * ease
            ny    = y1 + (y2 - y1) * ease
            c.coords(pkt, nx-r, ny-r, nx+r, ny+r)
            if txt:
                c.coords(txt, nx, ny-14)
            self.after(int(ANIM_DELAY * 1000), step, i + 1)

        step(0)

    def _animate_seq(self, steps, on_done=None):
        
        if not steps:
            if on_done:
                on_done()
            return
        frm, to, color, label, delay = steps[0]
        rest = steps[1:]

        def next_step():
            self.after(delay, lambda: self._animate_seq(rest, on_done))

        self._animate(frm, to, color, label, on_done=next_step)


    def log(self, msg, tag="sys"):
        self.log_box.configure(state="normal")
        ts = time.strftime("%H:%M:%S")
        self.log_box.insert("end", f"[{ts}] {msg}\n", tag)
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _update_metrics(self):
        totals = []
        for key in ("RR", "PS", "RPC"):
            lv, ls = self.metric_cards[key]
            a = avg_lat(key)
            cnt = metrics[key]["count"]
            msgs = metrics[key]["msgs"]
            lv.config(text=f"{a} ms" if cnt else "—")
            ls.config(text=f"{cnt} percobaan · {msgs} pesan")
            if cnt:
                totals.append((key, a))

        if len(totals) >= 2:
            totals.sort(key=lambda x: x[1])
            fastest = totals[0]
            slowest = totals[-1]
            names = {"RR": "Request-Response", "PS": "Publish-Subscribe", "RPC": "RPC"}
            self.insight_var.set(
                f"Analisis: {names[fastest[0]]} TERCEPAT ({fastest[1]} ms avg). "
                f"{names[slowest[0]]} TERLAMBAT ({slowest[1]} ms avg). "
                "PubSub unggul saat banyak layanan harus dinotifikasi sekaligus. "
                "RR cocok untuk komunikasi langsung yang butuh jawaban segera. "
                "RPC terbaik ketika ingin menyembunyikan kompleksitas jaringan di balik abstraksi fungsi."
            )
        elif len(totals) == 1:
            self.insight_var.set("Jalankan lebih banyak model untuk melihat perbandingan.")

   
    def run_rr(self):
        t0 = time.time()
        self.log("══ [RR] Skenario: Client login ke sistem ══", "rr")
        self.log("[RR] 1. Client mengirim HTTP POST /auth/login ke Server...", "rr")

        steps = [
            ("client", "server", CLR_RR,  "request", 200),
        ]

        def after_req():
            self.log("[RR] 2. Server memvalidasi credentials (username + password hash)...", "rr")
            self.after(500, send_resp)

        def send_resp():
            self.log("[RR] 3. Server mengirim response: 200 OK + JWT token", "rr")
            self._animate("server", "client", CLR_ACK, "200 OK", on_done=finish)

        def finish():
            lat = round((time.time() - t0) * 1000)
            metrics["RR"]["count"] += 1
            metrics["RR"]["latencies"].append(lat)
            metrics["RR"]["msgs"] += 2   # request + response
            self.log(f"[RR] Selesai. Latency total: {lat} ms | Pesan: 2 (request + response)", "ok")
            self.log("[RR] Client kini punya token dan bisa akses resource terproteksi.\n", "sys")
            self._update_metrics()

        self._animate_seq(steps, on_done=after_req)


    def run_ps(self):
        t0 = time.time()
        self.log("══ [PS] Skenario: Order dibuat di platform e-commerce ══", "ps")
        self.log("[PS] 1. Publisher (Client) menerbitkan event 'order.created' ke Broker...", "ps")

        def after_pub():
            self.log("[PS] 2. Broker menerima event, routing ke semua subscriber...", "ps")
            self.after(300, fan_out)

        def fan_out():
            self.log("[PS] 3. Broadcast PARALEL ke 3 subscriber:", "ps")
            self.log("      → Sub-A (Email Service): kirim email konfirmasi ke pelanggan", "ps")
            self.log("      → Sub-B (Analytics): catat event di dashboard penjualan", "ps")
            self.log("      → Sub-C (Inventory): kurangi stok produk yang dipesan", "ps")
            
            self._animate("broker", "sub_a", CLR_PS, "event")
            self.after(80,  lambda: self._animate("broker", "sub_b", CLR_PS, "event"))
            self.after(160, lambda: self._animate("broker", "sub_c", CLR_PS, "event",
                                                   on_done=finish))

        def finish():
            lat = round((time.time() - t0) * 1000)
            metrics["PS"]["count"] += 1
            metrics["PS"]["latencies"].append(lat)
            metrics["PS"]["msgs"] += 4  
            self.log(f"[PS] Selesai. Latency total: {lat} ms | Pesan: 4 (1 publish + 3 delivery)", "ok")
            self.log("[PS] Semua layanan diperbarui TANPA client perlu tahu siapa subscriber-nya.\n", "sys")
            self._update_metrics()

        self._animate("client", "broker", CLR_PS, "publish", on_done=after_pub)

    
    def run_rpc(self):
        t0 = time.time()
        self.log("══ [RPC] Skenario: Client memanggil getWeather('Semarang') ══", "rpc")
        self.log("[RPC] 1. Client memanggil fungsi → terlihat seperti pemanggilan lokal", "rpc")

        def to_stub():
            self.log("[RPC] 2. Stub/Proxy SERIALIZE parameter: {city: 'Semarang'} → binary", "rpc")
            self._animate("client", "stub", CLR_RPC, "call()", on_done=to_server)

        def to_server():
            self.after(300, lambda: None)
            self.log("[RPC] 3. Stub mengirim request via jaringan ke Server remote...", "rpc")
            self._animate("stub", "server", CLR_RPC, "invoke", on_done=server_proc)

        def server_proc():
            self.log("[RPC] 4. Server mengeksekusi fungsi: query DB cuaca → menyusun response", "rpc")
            self.after(500, send_back)

        def send_back():
            self.log("[RPC] 5. Server mengirim result → Stub DESERIALIZE → dikembalikan ke Client", "rpc")
            self._animate("server", "stub", CLR_ACK, "result", on_done=stub_to_client)

        def stub_to_client():
            self._animate("stub", "client", CLR_ACK, "return", on_done=finish)

        def finish():
            lat = round((time.time() - t0) * 1000)
            metrics["RPC"]["count"] += 1
            metrics["RPC"]["latencies"].append(lat)
            metrics["RPC"]["msgs"] += 4  
            self.log(f"[RPC] Selesai. Latency total: {lat} ms | Pesan: 4 (call→stub→server→stub→return)", "ok")
            self.log("[RPC] Client menerima hasil seolah memanggil fungsi lokal — network tersembunyi.\n", "sys")
            self._update_metrics()

        to_stub()

    
    def reset_all(self):
        for key in metrics:
            metrics[key]["count"] = 0
            metrics[key]["latencies"] = []
            metrics[key]["msgs"] = 0
        for lv, ls in self.metric_cards.values():
            lv.config(text="—")
            ls.config(text="0 percobaan · 0 pesan")
        self.insight_var.set("Jalankan simulasi untuk melihat perbandingan model komunikasi.")
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")
        self.log("Simulator direset. Pilih model komunikasi untuk memulai.", "sys")



if __name__ == "__main__":
    app = App()
    app.mainloop()