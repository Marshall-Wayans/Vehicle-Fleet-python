# frontend/views/location.py
import customtkinter as ctk
from datetime import datetime
import requests
import threading
from . import theme

TELEMATICS_URL = "http://127.0.0.1:8000/api/v1/telematics"


class LocationView(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=3)
        self.grid_rowconfigure(1, weight=1)

        theme.h1(self, "Vehicle Tracking").grid(row=0, column=0, columnspan=2, sticky="w", padx=2, pady=(0, 16))

        # Live state, populated from the backend
        self.vehicles = []
        self.drivers_by_id = {}
        self.selected_vehicle = None
        self.active_filter = "All"

        self.setup_left_panel()
        self.setup_right_panel()
        self.refresh_fleet_data()

    def setup_left_panel(self):
        left_frame = theme.card(self)
        left_frame.grid(row=1, column=0, padx=(0, 10), sticky="nsew")
        left_frame.grid_columnconfigure(0, weight=1)
        left_frame.grid_rowconfigure(4, weight=1)

        theme.eyebrow(left_frame, "Fleet Status Filters").grid(row=0, column=0, padx=18, pady=(18, 6), sticky="w")

        self.filter_menu = ctk.CTkSegmentedButton(
            left_frame, values=["All", "In Motion", "Parked", "In Repair"],
            command=self.handle_filter_change, fg_color=theme.SURFACE_MUTED,
            selected_color=theme.ROUTE, selected_hover_color=theme.ROUTE_HOVER,
            font=theme.font(12, "bold")
        )
        self.filter_menu.set("All")
        self.filter_menu.grid(row=1, column=0, padx=18, pady=(0, 16), sticky="ew")

        theme.eyebrow(left_frame, "Historical Route Logs").grid(row=2, column=0, padx=18, pady=(6, 6), sticky="w")

        hist_frame = ctk.CTkFrame(left_frame, fg_color="transparent")
        hist_frame.grid(row=3, column=0, padx=18, pady=(0, 16), sticky="ew")
        hist_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        days = [str(i).zfill(2) for i in range(1, 32)]
        months = [str(i).zfill(2) for i in range(1, 13)]
        years = [str(y) for y in range(datetime.now().year - 1, datetime.now().year + 1)]

        self.drop_day = theme.combo(hist_frame, values=days, height=32, width=55)
        self.drop_day.set(str(datetime.now().day).zfill(2))
        self.drop_day.grid(row=0, column=0, padx=2)

        self.drop_month = theme.combo(hist_frame, values=months, height=32, width=55)
        self.drop_month.set(str(datetime.now().month).zfill(2))
        self.drop_month.grid(row=0, column=1, padx=2)

        self.drop_year = theme.combo(hist_frame, values=years, height=32, width=70)
        self.drop_year.set(str(datetime.now().year))
        self.drop_year.grid(row=0, column=2, padx=2)

        theme.primary_button(
            hist_frame, text="Query", height=32, font=theme.font(12, "bold"),
            command=self.load_historical_route_metrics
        ).grid(row=0, column=3, padx=2, sticky="ew")

        self.vehicle_list_container = ctk.CTkScrollableFrame(
            left_frame, fg_color=theme.SURFACE_MUTED, label_text="Monitored Fleet List",
            label_font=theme.font(12, "bold"), label_text_color=theme.TEXT_SECONDARY,
            corner_radius=theme.RADIUS_SM
        )
        self.vehicle_list_container.grid(row=4, column=0, padx=18, pady=(0, 18), sticky="nsew")

    def setup_right_panel(self):
        self.right_frame = theme.card(self)
        self.right_frame.grid(row=1, column=1, padx=(10, 0), sticky="nsew")
        self.right_frame.grid_columnconfigure(0, weight=1)
        self.right_frame.grid_rowconfigure(1, weight=1)

        self.details_header = ctk.CTkFrame(self.right_frame, fg_color=theme.SURFACE_MUTED, height=120,
                                            corner_radius=theme.RADIUS_SM)
        self.details_header.grid(row=0, column=0, padx=15, pady=15, sticky="ew")
        self.details_header.grid_propagate(False)
        self.details_header.grid_columnconfigure((0, 1), weight=1)

        self.map_mock_canvas = ctk.CTkFrame(self.right_frame, fg_color=theme.INK, corner_radius=theme.RADIUS_SM)
        self.map_mock_canvas.grid(row=1, column=0, padx=15, pady=(0, 15), sticky="nsew")
        self.map_mock_canvas.grid_columnconfigure(0, weight=1)
        self.map_mock_canvas.grid_rowconfigure(0, weight=1)

        self.lbl_canvas_placeholder = ctk.CTkLabel(
            self.map_mock_canvas,
            text="🗺️ Select a vehicle on the left to inspect its live/historical telemetry.",
            font=theme.font(14), text_color=theme.TEXT_ON_DARK, justify="center", wraplength=520
        )
        self.lbl_canvas_placeholder.grid(row=0, column=0)

    # ------------------------------------------------------------------
    def refresh_fleet_data(self):
        """Pulls live vehicles + drivers from the backend on a background thread."""
        threading.Thread(target=self._async_load_fleet, daemon=True).start()

    def _async_load_fleet(self):
        vehicles, drivers = [], []
        error_message = None
        try:
            r = requests.get(f"{TELEMATICS_URL}/vehicles", timeout=8)
            if r.status_code == 200:
                vehicles = r.json()

            r = requests.get(f"{TELEMATICS_URL}/drivers", timeout=8)
            if r.status_code == 200:
                drivers = r.json()
        except Exception as e:
            error_message = str(e)

        self.after(0, lambda: self._on_fleet_loaded(vehicles, drivers, error_message))

    def _on_fleet_loaded(self, vehicles, drivers, error_message):
        if error_message:
            self.lbl_canvas_placeholder.configure(
                text=f"⚠️ Could not reach the backend: {error_message}", text_color="#F87171"
            )
            return

        self.vehicles = vehicles
        self.drivers_by_id = {d["id"]: d for d in drivers if "id" in d}

        if self.vehicles and not self.selected_vehicle:
            self.selected_vehicle = self.vehicles[0]

        self.refresh_vehicle_list()
        self.update_details_pane()

    def driver_for(self, vehicle):
        driver_id = vehicle.get("current_driver_id")
        return self.drivers_by_id.get(driver_id)

    def refresh_vehicle_list(self):
        for widget in self.vehicle_list_container.winfo_children():
            widget.destroy()

        status_map = {"In Motion": "in_motion", "Parked": "parked", "In Repair": "in_repair"}
        status_tone = {"in_motion": "green", "parked": "blue", "in_repair": "amber"}

        if not self.vehicles:
            theme.body(self.vehicle_list_container, "No vehicles registered yet.", text_color=theme.TEXT_MUTED).pack(pady=20)
            return

        for vehicle in self.vehicles:
            if self.active_filter != "All" and vehicle.get("status") != status_map.get(self.active_filter):
                continue

            status_key = str(vehicle.get("status", "unknown")).lower()
            status_label = status_key.replace("_", " ").title()

            row = ctk.CTkFrame(self.vehicle_list_container, fg_color="transparent")
            row.pack(fill="x", padx=3, pady=3)

            btn = ctk.CTkButton(
                row, text=f"🚗 {vehicle['plate_number']}",
                anchor="w", fg_color="transparent", text_color=theme.TEXT_PRIMARY, hover_color=theme.CANVAS,
                height=36, font=theme.font(13, "bold"),
                command=lambda v=vehicle: self.select_active_vehicle(v)
            )
            btn.pack(side="left", fill="x", expand=True)

            theme.status_pill(row, status_label, tone=status_tone.get(status_key, "blue")).pack(side="right", padx=6)

    def select_active_vehicle(self, vehicle_context):
        self.selected_vehicle = vehicle_context
        self.update_details_pane()

    def handle_filter_change(self, value):
        self.active_filter = value
        self.refresh_vehicle_list()

    def update_details_pane(self):
        for widget in self.details_header.winfo_children():
            widget.destroy()

        v = self.selected_vehicle
        if not v:
            theme.body(self.details_header, "No vehicle selected.", text_color=theme.TEXT_MUTED).pack(padx=15, pady=15)
            return

        driver = self.driver_for(v)
        driver_text = f"{driver['full_name']} ({driver['employee_id']})" if driver else "Unassigned"

        meta_frame = ctk.CTkFrame(self.details_header, fg_color="transparent")
        meta_frame.grid(row=0, column=0, padx=15, pady=12, sticky="nw")

        ctk.CTkLabel(meta_frame, text=v["plate_number"], font=theme.font(20, "bold"), text_color=theme.TEXT_PRIMARY).pack(anchor="w")
        theme.body(meta_frame, f"Model: {v.get('model', 'N/A')}").pack(anchor="w")
        theme.body(meta_frame, f"Driver: {driver_text}", text_color=theme.TEXT_PRIMARY, font=theme.font(13, "bold")).pack(anchor="w", pady=(5, 0))

        action_frame = ctk.CTkFrame(self.details_header, fg_color="transparent")
        action_frame.grid(row=0, column=1, padx=15, pady=12, sticky="ne")

        is_authorized = bool(v.get("is_authorized"))
        assignment_age_mins = self._assignment_age_minutes(v)
        is_delayed_violation = (not is_authorized) and (v.get("status") == "in_motion" or assignment_age_mins >= 30)

        if is_authorized:
            locate_color, policy_desc, tone = theme.GREEN, "System Authorization Verified", "green"
        elif is_delayed_violation:
            locate_color, policy_desc, tone = theme.RED, "CRITICAL ALERT: Unauthorized Movement!", "red"
        else:
            locate_color, policy_desc, tone = theme.AMBER, "Authorization Pending…", "amber"

        theme.status_pill(action_frame, policy_desc, tone=tone).pack(anchor="e", pady=(0, 8))

        btn_locate = ctk.CTkButton(
            action_frame, text="LOCATE VEHICLE", fg_color=locate_color, hover_color=locate_color,
            text_color="#FFFFFF", font=theme.font(13, "bold"), height=38, corner_radius=theme.RADIUS_SM,
            command=self.trigger_gps_satellite_ping
        )
        btn_locate.pack(anchor="e")

    def _assignment_age_minutes(self, vehicle):
        dispatch_time = vehicle.get("dispatch_time")
        if not dispatch_time:
            return 0
        try:
            dt = datetime.fromisoformat(dispatch_time.replace("Z", ""))
            return (datetime.utcnow() - dt).total_seconds() / 60.0
        except Exception:
            return 0

    def trigger_gps_satellite_ping(self):
        v = self.selected_vehicle
        if not v:
            return
        self.lbl_canvas_placeholder.configure(text=f"📡 Pinging GPS history for {v['plate_number']}…", text_color=theme.BEACON)
        threading.Thread(target=self._async_latest_position, args=(v["plate_number"],), daemon=True).start()

    def _async_latest_position(self, plate_number):
        today_str = datetime.now().strftime("%Y-%m-%d")
        result, error = None, None
        try:
            r = requests.get(f"{TELEMATICS_URL}/history/{plate_number}", params={"query_date": today_str}, timeout=8)
            if r.status_code == 200:
                result = r.json()
            else:
                error = r.text
        except Exception as e:
            error = str(e)

        self.after(0, lambda: self._render_latest_position(plate_number, result, error))

    def _render_latest_position(self, plate_number, result, error):
        if error or not result:
            self.lbl_canvas_placeholder.configure(
                text=f"📡 No live GPS pings received for {plate_number} yet today.\n\n"
                     f"Once the vehicle's tracker device starts posting to /telematics/ping "
                     f"or /telematics/device-payload, its position will appear here.",
                text_color=theme.TEXT_ON_DARK_MUTED
            )
            return

        vectors = result.get("route_vectors", [])
        if not vectors:
            self.lbl_canvas_placeholder.configure(
                text=f"📡 {plate_number}: No telemetry pings logged today ({result.get('date')}).",
                text_color=theme.TEXT_ON_DARK_MUTED
            )
            return

        last = vectors[-1]
        self.lbl_canvas_placeholder.configure(
            text=f"📡 Last known position for {plate_number}\n\n"
                 f"Latitude: {last['lat']:.4f}  |  Longitude: {last['lon']:.4f}\n"
                 f"Speed: {last['speed']:.1f} km/h  |  Logged at: {last['time']}\n"
                 f"Distance covered today: {result.get('total_distance_km', 0):.2f} km",
            text_color=theme.BEACON
        )

    def load_historical_route_metrics(self):
        v = self.selected_vehicle
        if not v:
            return

        day, month, year = self.drop_day.get(), self.drop_month.get(), self.drop_year.get()
        query_date = f"{year}-{month}-{day}"

        self.lbl_canvas_placeholder.configure(
            text=f"📉 Querying route history for {v['plate_number']} on {query_date}…", text_color=theme.TEXT_ON_DARK
        )
        threading.Thread(target=self._async_history, args=(v["plate_number"], query_date), daemon=True).start()

    def _async_history(self, plate_number, query_date):
        result, error = None, None
        try:
            r = requests.get(f"{TELEMATICS_URL}/history/{plate_number}", params={"query_date": query_date}, timeout=8)
            if r.status_code == 200:
                result = r.json()
            else:
                try:
                    error = r.json().get("detail", r.text)
                except Exception:
                    error = r.text
        except Exception as e:
            error = str(e)

        self.after(0, lambda: self._render_history(plate_number, query_date, result, error))

    def _render_history(self, plate_number, query_date, result, error):
        if error or not result:
            self.lbl_canvas_placeholder.configure(
                text=f"⚠️ Could not load history for {plate_number} on {query_date}:\n{error or 'Unknown error'}",
                text_color="#F87171"
            )
            return

        waypoints = result.get("total_ping_waypoints", 0)
        distance = result.get("total_distance_km", 0.0)

        driver = self.driver_for(self.selected_vehicle) if self.selected_vehicle else None
        driver_text = driver["full_name"] if driver else "Unassigned"

        self.lbl_canvas_placeholder.configure(
            text=f"📉 Historical Route Log: {query_date}\n\n"
                 f"Vehicle: {plate_number}  |  Operator: {driver_text}\n"
                 f"Distance Traveled: {distance:.2f} KM  |  GPS Waypoints Logged: {waypoints}",
            text_color=theme.TEXT_ON_DARK
        )