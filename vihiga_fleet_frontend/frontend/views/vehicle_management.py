# frontend/views/vehicle_management.py
import customtkinter as ctk
from tkinter import filedialog, messagebox
import requests
import re
from . import theme


class VehicleManagementView(ctk.CTkFrame):
    def __init__(self, parent, on_data_changed_callback=None):
        super().__init__(parent, fg_color="transparent")
        self.on_data_changed = on_data_changed_callback
        self.backend_url = "http://127.0.0.1:8000/api/v1/telematics/vehicles"

        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure((0, 1, 2), weight=0)

        theme.h1(self, "Manage Fleet Assets").grid(row=0, column=0, columnspan=2, sticky="w", padx=2, pady=(0, 16))

        self.setup_manual_form()
        self.setup_bulk_upload_pane()
        self.setup_assignment_pane()

        self.vehicles = []
        self.refresh_vehicle_list()

    def refresh_vehicle_list(self):
        """Fetches latest vehicle list from backend."""
        try:
            response = requests.get(self.backend_url)
            if response.status_code == 200:
                self.vehicles = response.json()
            else:
                print(f"[DEBUG] Failed to fetch vehicles. Status: {response.status_code}")
        except Exception as e:
            print(f"[DEBUG] Error connecting to backend: {e}")

    def setup_manual_form(self):
        form_frame = theme.card(self)
        form_frame.grid(row=1, column=0, padx=(0, 10), pady=10, sticky="nsew")
        form_frame.grid_columnconfigure(0, weight=1)

        theme.eyebrow(form_frame, "Add Single Vehicle Asset").pack(anchor="w", padx=theme.PAD, pady=(20, 15))

        self.ent_plate = theme.entry(form_frame, placeholder="Plate Number (e.g., KDM 420X)", height=40)
        self.ent_plate.pack(fill="x", padx=theme.PAD, pady=8)

        self.ent_model = theme.entry(form_frame, placeholder="Vehicle Model (e.g., Toyota Hiace)", height=40)
        self.ent_model.pack(fill="x", padx=theme.PAD, pady=8)

        self.ent_engine = theme.entry(form_frame, placeholder="Engine Capacity in CC (e.g., 2500)", height=40)
        self.ent_engine.pack(fill="x", padx=theme.PAD, pady=8)

        theme.primary_button(
            form_frame, text="Save Vehicle Asset", height=42, command=self.submit_single_asset
        ).pack(fill="x", padx=theme.PAD, pady=(12, 20))

    def setup_bulk_upload_pane(self):
        bulk_frame = theme.card(self)
        bulk_frame.grid(row=1, column=1, padx=(10, 0), pady=10, sticky="nsew")
        bulk_frame.grid_columnconfigure(0, weight=1)

        theme.eyebrow(bulk_frame, "Batch Excel / CSV Import").pack(anchor="w", padx=theme.PAD, pady=(20, 15))

        theme.body(
            bulk_frame,
            "Upload data sheet files (.csv, .xlsx) directly.\nEnsure headings include exactly:\n"
            "•  plate_number\n•  model\n•  engine_size_cc",
        ).pack(anchor="w", padx=theme.PAD, pady=6)

        theme.secondary_button(
            bulk_frame, text="📂  Choose Spreadsheet File…", height=45,
            command=self.trigger_file_upload
        ).pack(fill="x", padx=theme.PAD, pady=(24, 20))

    def setup_assignment_pane(self):
        assign_frame = theme.card(self)
        assign_frame.grid(row=2, column=0, columnspan=2, padx=0, pady=(10, 0), sticky="nsew")

        theme.eyebrow(assign_frame, "Secure Driver Assignment").pack(anchor="w", padx=theme.PAD, pady=(18, 10))

        row = ctk.CTkFrame(assign_frame, fg_color="transparent")
        row.pack(fill="x", padx=theme.PAD, pady=(0, 20))

        self.ent_assign_plate = theme.entry(row, placeholder="Plate Number")
        self.ent_assign_plate.pack(side="left", padx=(0, 10), fill="x", expand=True)

        self.ent_assign_driver = theme.entry(row, placeholder="Driver Employee ID")
        self.ent_assign_driver.pack(side="left", padx=(0, 10), fill="x", expand=True)

        theme.secondary_button(
            row, text="Authorize Assignment", height=38, width=180,
            command=self.assign_driver_to_vehicle
        ).pack(side="left")

    def assign_driver_to_vehicle(self):
        plate = self.ent_assign_plate.get().strip()
        emp_id = self.ent_assign_driver.get().strip()

        if not plate or not emp_id:
            messagebox.showwarning("Validation Error", "Both Plate Number and Employee ID are required.")
            return

        try:
            url = "http://127.0.0.1:8000/api/v1/telematics/vehicles/assign"
            params = {"plate_number": plate, "employee_id": emp_id}
            r = requests.post(url, params=params)

            if r.status_code == 200:
                messagebox.showinfo("Success", r.json().get("detail"))
                self.ent_assign_plate.delete(0, "end")
                self.ent_assign_driver.delete(0, "end")
                self.refresh_vehicle_list()
            else:
                messagebox.showerror("Assignment Denied", r.json().get("detail", "Error"))
        except Exception as e:
            messagebox.showerror("Error", f"Failed to connect: {e}")

    def submit_single_asset(self):
        plate = self.ent_plate.get().strip()
        model = self.ent_model.get().strip()
        engine_str = self.ent_engine.get().strip()
        clean_engine_str = re.sub(r'\D', '', engine_str)

        if not plate or not model or not clean_engine_str:
            messagebox.showerror("Error", "All configuration inputs must be declared.")
            return

        try:
            payload = {"plate_number": plate, "model": model, "engine_size_cc": int(clean_engine_str)}
            r = requests.post(f"{self.backend_url}/add", json=payload)
            if r.status_code == 200:
                messagebox.showinfo("Success", f"Asset {plate} added!")
                self.clear_fields()
                self.refresh_vehicle_list()
                if self.on_data_changed:
                    self.on_data_changed()
            else:
                messagebox.showerror("Error", r.json().get("detail", "Request failed."))
        except Exception as e:
            messagebox.showerror("Connection Error", str(e))

    def trigger_file_upload(self):
        file_path = filedialog.askopenfilename(filetypes=[("Files", "*.xlsx *.xls *.csv")])
        if not file_path:
            return
        try:
            with open(file_path, "rb") as f:
                r = requests.post(f"{self.backend_url}/bulk-upload", files={"file": f})
                if r.status_code == 200:
                    messagebox.showinfo("Success", r.json().get("detail"))
                    self.refresh_vehicle_list()
                    if self.on_data_changed:
                        self.on_data_changed()
                else:
                    messagebox.showerror("Error", r.json().get("detail"))
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def clear_fields(self):
        self.ent_plate.delete(0, 'end')
        self.ent_model.delete(0, 'end')
        self.ent_engine.delete(0, 'end')