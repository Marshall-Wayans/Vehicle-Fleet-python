# frontend/views/fuel_consumption.py
import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime, timedelta
import requests
import threading
from . import theme

TELEMATICS_URL = "http://127.0.0.1:8000/api/v1/telematics"


class FuelConsumptionView(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")

        self.grid_columnconfigure(0, weight=2)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        theme.h1(self, "Fuel & Energy").grid(row=0, column=0, columnspan=2, sticky="w", padx=2, pady=(0, 16))

        self.left_panel = ctk.CTkFrame(self, fg_color="transparent")
        self.left_panel.grid(row=1, column=0, padx=(0, 10), sticky="nsew")

        self.right_panel = ctk.CTkFrame(self, fg_color="transparent")
        self.right_panel.grid(row=1, column=1, padx=(10, 0), sticky="nsew")

        self.setup_live_metrics_cards()
        self.setup_historical_calendar_widget()
        self.setup_forecasting_pane()

        self.refresh_fuel_analytics()

    def setup_live_metrics_cards(self):
        """Displays today's fleet-wide fuel volume and cost, sourced from /fleet/fuel-summary."""
        metrics_frame = theme.card(self.left_panel)
        metrics_frame.pack(fill="x", pady=(0, 16))

        theme.eyebrow(metrics_frame, "⚡ Fleet Energy Metrics — Today").pack(anchor="w", padx=theme.PAD, pady=(18, 5))
        self.lbl_active_today = theme.body(metrics_frame, "0 vehicles tracked today", text_color=theme.TEXT_MUTED)
        self.lbl_active_today.pack(anchor="w", padx=theme.PAD, pady=(0, 12))

        card_inner = ctk.CTkFrame(metrics_frame, fg_color="transparent")
        card_inner.pack(fill="x", padx=theme.PAD, pady=(0, 20))
        card_inner.grid_columnconfigure((0, 1), weight=1)

        c1 = ctk.CTkFrame(card_inner, fg_color=theme.TEAL_SOFT, corner_radius=theme.RADIUS_SM)
        c1.grid(row=0, column=0, padx=(0, 8), sticky="nsew")
        theme.body(c1, "Total Litres Consumed", text_color=theme.ROUTE_HOVER, font=theme.font(12)).pack(pady=(12, 2))
        self.lbl_total_litres = ctk.CTkLabel(c1, text="0.00 L", font=theme.font(22, "bold"), text_color=theme.ROUTE)
        self.lbl_total_litres.pack(pady=(0, 12))

        c2 = ctk.CTkFrame(card_inner, fg_color=theme.RED_SOFT, corner_radius=theme.RADIUS_SM)
        c2.grid(row=0, column=1, padx=(8, 0), sticky="nsew")
        theme.body(c2, "Total Fuel Cost", text_color="#991B1B", font=theme.font(12)).pack(pady=(12, 2))
        self.lbl_total_cost = ctk.CTkLabel(c2, text="KSh 0.00", font=theme.font(22, "bold"), text_color=theme.RED)
        self.lbl_total_cost.pack(pady=(0, 12))

    def setup_historical_calendar_widget(self):
        """Date filter that queries /fleet/daily-log for a precise day's per-vehicle breakdown."""
        cal_frame = theme.card(self.left_panel)
        cal_frame.pack(fill="both", expand=True)

        theme.eyebrow(cal_frame, "📅 Daily Consumption Logs By Date").pack(anchor="w", padx=theme.PAD, pady=(18, 10))

        filter_row = ctk.CTkFrame(cal_frame, fg_color="transparent")
        filter_row.pack(fill="x", padx=theme.PAD, pady=5)

        self.ent_date = theme.entry(filter_row, placeholder="YYYY-MM-DD", width=220)
        self.ent_date.pack(side="left", padx=(0, 10))
        self.ent_date.insert(0, datetime.now().strftime("%Y-%m-%d"))

        theme.secondary_button(
            filter_row, text="Inspect Date", height=38, width=130, command=self.fetch_daily_log_slice
        ).pack(side="left")

        self.txt_daily_report = ctk.CTkTextbox(
            cal_frame, fg_color=theme.SURFACE_MUTED, border_width=1, border_color=theme.BORDER,
            corner_radius=theme.RADIUS_SM, font=theme.font(12, mono=True), text_color=theme.TEXT_PRIMARY
        )
        self.txt_daily_report.pack(fill="both", expand=True, padx=theme.PAD, pady=15)
        self.txt_daily_report.insert("1.0", "Enter a target date above to inspect that day's per-vehicle consumption log…")

    def setup_forecasting_pane(self):
        """7-day rolling fleet trend, computed client-side from repeated /fleet/daily-log calls
        since the backend does not expose a dedicated forecast or per-vehicle-summary endpoint."""
        forecast_frame = theme.card(self.right_panel)
        forecast_frame.pack(fill="both", expand=True)

        theme.eyebrow(forecast_frame, "📊 7-Day Trend & Projection").pack(anchor="w", padx=theme.PAD, pady=(18, 15))

        box_prediction = ctk.CTkFrame(forecast_frame, fg_color=theme.GREEN_SOFT, corner_radius=theme.RADIUS_SM)
        box_prediction.pack(fill="x", padx=theme.PAD, pady=(0, 15))

        theme.body(
            box_prediction, "Projected Next-Month Fuel Budget\n(based on the last 7 days' average)",
            justify="center", text_color="#166534"
        ).pack(pady=(12, 2))
        self.lbl_forecast_cost = ctk.CTkLabel(box_prediction, text="KSh 0.00", font=theme.font(20, "bold"), text_color=theme.GREEN)
        self.lbl_forecast_cost.pack(pady=(0, 12))

        theme.eyebrow(forecast_frame, "Per-Vehicle Burn (Last 7 Days)").pack(anchor="w", padx=theme.PAD, pady=(5, 4))

        self.txt_vehicle_list = ctk.CTkTextbox(
            forecast_frame, fg_color=theme.SURFACE_MUTED, border_width=1, border_color=theme.BORDER,
            corner_radius=theme.RADIUS_SM, font=theme.font(12), text_color=theme.TEXT_PRIMARY
        )
        self.txt_vehicle_list.pack(fill="both", expand=True, padx=theme.PAD, pady=(0, 15))
        self.txt_vehicle_list.insert("1.0", "Crunching the last 7 days of logs…")

        theme.primary_button(
            forecast_frame, text="🔄 Synchronize Logs", height=40, command=self.refresh_fuel_analytics
        ).pack(fill="x", padx=theme.PAD, pady=(0, 20))

    # ------------------------------------------------------------------
    def refresh_fuel_analytics(self):
        """Kicks off both the 'today' summary card refresh and the 7-day trend crawl on a background thread."""
        self.txt_vehicle_list.delete("1.0", "end")
        self.txt_vehicle_list.insert("1.0", "Crunching the last 7 days of logs…")
        threading.Thread(target=self._async_refresh, daemon=True).start()

    def _async_refresh(self):
        # 1. Today's live summary card
        summary = None
        try:
            r = requests.get(f"{TELEMATICS_URL}/fleet/fuel-summary", timeout=8)
            if r.status_code == 200:
                summary = r.json()
        except Exception as e:
            print(f"[UI SYNC EXCEPTION] fuel-summary fetch failed: {e}")

        # 2. Roll up the last 7 days of /fleet/daily-log into a per-vehicle trend
        per_vehicle = {}
        rolling_total_cost = 0.0
        for offset in range(7):
            day_str = (datetime.now() - timedelta(days=offset)).strftime("%Y-%m-%d")
            try:
                r = requests.get(f"{TELEMATICS_URL}/fleet/daily-log", params={"target_date": day_str}, timeout=8)
                if r.status_code != 200:
                    continue
                for entry in r.json():
                    plate = entry.get("plate_number", "UNKNOWN")
                    bucket = per_vehicle.setdefault(plate, {"litres": 0.0, "cost": 0.0, "days_seen": 0})
                    bucket["litres"] += entry.get("litres", 0.0)
                    bucket["cost"] += entry.get("cost", 0.0)
                    bucket["days_seen"] += 1
                    rolling_total_cost += entry.get("cost", 0.0)
            except Exception as e:
                print(f"[UI SYNC EXCEPTION] daily-log fetch failed for {day_str}: {e}")

        forecast_next_month = (rolling_total_cost / 7.0) * 30.0 if rolling_total_cost else 0.0

        self.after(0, lambda: self._update_ui(summary, per_vehicle, forecast_next_month))

    def _update_ui(self, summary, per_vehicle, forecast_next_month):
        if summary:
            self.lbl_total_litres.configure(text=f"{summary.get('total_litres', 0.0):,.2f} L")
            self.lbl_total_cost.configure(text=f"KSh {summary.get('total_cost', 0.0):,.2f}")
            self.lbl_active_today.configure(text=f"{summary.get('active_vehicles', 0)} vehicle(s) tracked today")
        else:
            self.lbl_total_litres.configure(text="Offline")
            self.lbl_total_cost.configure(text="Offline")
            self.lbl_active_today.configure(text="Could not reach the backend", text_color=theme.RED)

        self.lbl_forecast_cost.configure(text=f"KSh {forecast_next_month:,.2f}")

        self.txt_vehicle_list.delete("1.0", "end")
        if not per_vehicle:
            self.txt_vehicle_list.insert("1.0", "No telemetry pings recorded in the last 7 days.")
            return

        for plate, stats in sorted(per_vehicle.items(), key=lambda kv: kv[1]["cost"], reverse=True):
            daily_avg_litres = stats["litres"] / 7.0
            row = (
                f"🚗 {plate}\n"
                f"   7-Day Total: {stats['litres']:.1f}L  ·  Cost: KSh {stats['cost']:,.2f}\n"
                f"   Daily Burn Avg: {daily_avg_litres:.2f}L/day\n"
                f"{'-'*40}\n"
            )
            self.txt_vehicle_list.insert("end", row)

    def fetch_daily_log_slice(self):
        """Queries a single day's per-vehicle breakdown from /fleet/daily-log."""
        target_date = self.ent_date.get().strip()
        if not target_date:
            messagebox.showerror("Validation Error", "Target evaluation date cannot be empty.")
            return

        try:
            datetime.strptime(target_date, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Validation Error", "Please use the YYYY-MM-DD date format.")
            return

        try:
            r = requests.get(f"{TELEMATICS_URL}/fleet/daily-log", params={"target_date": target_date}, timeout=8)
            self.txt_daily_report.delete("1.0", "end")

            if r.status_code == 200:
                logs = r.json()
                if not logs:
                    self.txt_daily_report.insert("1.0", f"No tracking data recorded for [{target_date}].")
                    return

                header = f"{'PLATE':<12}{'DIST(km)':<12}{'LITRES':<10}{'COST(KSh)':<12}{'AVG SPEED'}\n" + ("=" * 60) + "\n"
                self.txt_daily_report.insert("end", header)

                for item in logs:
                    line = f"{item['plate_number']:<12}{item['distance']:<12.2f}{item['litres']:<10.2f}{item['cost']:<12.2f}{item['speed']:.1f} km/h\n"
                    self.txt_daily_report.insert("end", line)
            else:
                self.txt_daily_report.insert("1.0", f"Error pulling historical data: {r.text}")
        except Exception as e:
            messagebox.showerror("Network Sync Failure", f"Failed connecting to server interface port: {e}")