# frontend/views/dashboard.py
import customtkinter as ctk
import requests
import threading
from . import theme

TELEMATICS_URL = "http://127.0.0.1:8000/api/v1/telematics"
MAINTENANCE_URL = "http://127.0.0.1:8000/api/v1/maintenance"


class DashboardView(ctk.CTkScrollableFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")

        theme.h1(self, "My Dashboard").pack(anchor="w", pady=(0, 4))
        theme.body(self, "Live snapshot of the fleet, pulled straight from the field.").pack(
            anchor="w", pady=(0, 20)
        )

        # --- SECTION 1: METRIC SUMMARY CARDS ---
        self.metrics_grid = ctk.CTkFrame(self, fg_color="transparent")
        self.metrics_grid.pack(fill="x", pady=(0, 20))
        self.metrics_grid.grid_columnconfigure((0, 1, 2, 3), weight=1)

        card_defs = [
            ("Open Repair Issues", theme.RED),
            ("Critical Priority Parts", theme.AMBER),
            ("Active Vehicle Assignments", theme.GREEN),
            ("Fleet Operational Status", theme.ROUTE),
        ]

        self.stat_labels = []
        for idx, (title, color) in enumerate(card_defs):
            c, value_lbl = theme.stat_card(self.metrics_grid, title, color)
            c.grid(row=0, column=idx, padx=8, pady=5, sticky="ew")
            value_lbl.configure(text="Loading…")
            self.stat_labels.append(value_lbl)

        # --- SECTION 2: REPAIR PRIORITY BREAKDOWN ---
        self.trends_card = theme.card(self)
        self.trends_card.pack(fill="x", pady=10)

        theme.h2(self.trends_card, "Repair Priority Class Breakdown").pack(
            anchor="w", padx=theme.PAD, pady=(18, 12)
        )

        self.trends_body = ctk.CTkFrame(self.trends_card, fg_color="transparent")
        self.trends_body.pack(fill="x", padx=theme.PAD, pady=(0, 20))

        self.trends_placeholder = theme.body(
            self.trends_body, "Fetching live parts-ledger data…",
            font=theme.font(13, slant="italic"), text_color=theme.TEXT_MUTED
        )
        self.trends_placeholder.pack(anchor="w", pady=10)

        self.refresh_dashboard()

    # -------------------------------------------------------------------
    def refresh_dashboard(self):
        for lbl in self.stat_labels:
            lbl.configure(text="Loading…")
        threading.Thread(target=self._load_data, daemon=True).start()

    def _load_data(self):
        vehicles, drivers, parts = [], [], []
        error_message = None
        try:
            r = requests.get(f"{TELEMATICS_URL}/vehicles", timeout=8)
            vehicles = r.json() if r.status_code == 200 else []

            r = requests.get(f"{TELEMATICS_URL}/drivers", timeout=8)
            drivers = r.json() if r.status_code == 200 else []

            r = requests.get(f"{MAINTENANCE_URL}/admin/parts-ledger", timeout=8)
            parts = r.json() if r.status_code == 200 else []
        except Exception as e:
            error_message = str(e)

        self.after(0, lambda: self._render_results(vehicles, drivers, parts, error_message))

    def _render_results(self, vehicles, drivers, parts, error_message):
        if error_message:
            for lbl in self.stat_labels:
                lbl.configure(text="Offline")
            self.trends_placeholder.configure(
                text=f"⚠️ Backend unreachable: {error_message}", text_color=theme.RED
            )
            return

        total_open_issues = len(parts)
        critical_parts = [p for p in parts if str(p.get("urgency", "")).lower() == "critical"]
        active_assignments = len([v for v in vehicles if v.get("current_driver_id")])
        functional_vehicles = len([v for v in vehicles if str(v.get("status", "")).lower() != "in_repair"])
        total_vehicles = len(vehicles)

        values = [
            f"{total_open_issues} Logged",
            f"{len(critical_parts)} Critical",
            f"{active_assignments} Active",
            f"{functional_vehicles}/{total_vehicles} Functional",
        ]
        for lbl, val in zip(self.stat_labels, values):
            lbl.configure(text=val)

        # Render priority breakdown bars
        for widget in self.trends_body.winfo_children():
            widget.destroy()

        if not parts:
            theme.body(
                self.trends_body, "No repair parts have been logged into the ledger yet.",
                font=theme.font(13, slant="italic"), text_color=theme.TEXT_MUTED
            ).pack(anchor="w", pady=10)
            return

        buckets = {"Critical": 0, "Urgent": 0, "Normal": 0}
        for p in parts:
            level = str(p.get("urgency", "Normal")).capitalize()
            buckets[level] = buckets.get(level, 0) + 1

        max_count = max(buckets.values()) if buckets else 1
        tones = {"Critical": "red", "Urgent": "amber", "Normal": "teal"}

        for label, count in buckets.items():
            row = ctk.CTkFrame(self.trends_body, fg_color="transparent")
            row.pack(fill="x", pady=6)

            theme.status_pill(row, f"{label} · {count}", tone=tones.get(label, "teal")).pack(
                side="left"
            )

            bar_track = ctk.CTkFrame(row, fg_color=theme.SURFACE_MUTED, height=14, corner_radius=7)
            bar_track.pack(side="left", fill="x", expand=True, padx=(14, 0))

            ratio = (count / max_count) if max_count else 0
            _, fg_color = theme.TONES.get(tones.get(label, "teal"))
            bar_fill = ctk.CTkFrame(bar_track, fg_color=fg_color, height=14, corner_radius=7,
                                     width=max(int(320 * ratio), 4))
            bar_fill.pack(side="left", anchor="w")