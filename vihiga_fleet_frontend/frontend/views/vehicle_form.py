# frontend/views/vehicle_form.py
import customtkinter as ctk
from tkinter import messagebox
import requests
import re
from . import theme


class VehicleFormView(ctk.CTkScrollableFrame):
    def __init__(self, parent, on_data_changed_callback=None, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.on_data_changed = on_data_changed_callback
        self.backend_url = "http://127.0.0.1:8000/api/v1/telematics/vehicles/add"

        theme.h1(self, "Add New Vehicle").pack(anchor="w", pady=(0, 20))

        self.id_card = theme.card(self)
        self.id_card.pack(fill="x", pady=10, padx=2)

        theme.h2(self.id_card, "Identification Details").grid(
            row=0, column=0, columnspan=2, padx=theme.PAD, pady=(18, 10), sticky="w"
        )

        # Only "License Plate Number", "Model", and "Engine Size (CC)" map to the backend's
        # VehicleCreateSchema (plate_number, model, engine_size_cc). The rest are collected
        # for future backend fields but aren't sent yet, since the API doesn't accept them.
        labels = [
            "License Plate Number *", "Model *", "Engine Size (CC) *",
            "VIN / Serial Number", "Model Year", "Make"
        ]
        self.inputs = {}

        for idx, label_text in enumerate(labels):
            row = (idx // 2) + 1
            col = idx % 2

            cell = ctk.CTkFrame(self.id_card, fg_color="transparent")
            cell.grid(row=row, column=col, padx=theme.PAD, pady=10, sticky="ew")
            self.id_card.grid_columnconfigure(col, weight=1)

            theme.eyebrow(cell, label_text).pack(anchor="w", pady=(0, 6))
            entry = theme.entry(cell, placeholder=f"Enter {label_text.replace('*', '').strip()}")
            entry.pack(fill="x")

            self.inputs[label_text] = entry

        ctk.CTkFrame(self.id_card, fg_color="transparent", height=10).grid(row=4, column=0)

        self.driver_rule_card = theme.card(
            self, fg_color=theme.TEAL_SOFT, border_color=theme.ROUTE
        )
        self.driver_rule_card.pack(fill="x", pady=15, padx=2)

        rule_txt = (
            "🛡️  Business logic rule\n"
            "Drivers are structural multi-tenant assets. The system automatically prevents "
            "duplicate assignment checkouts until previous logs are closed."
        )
        theme.body(
            self.driver_rule_card, rule_txt, text_color=theme.ROUTE_HOVER,
            font=theme.font(12), justify="left", wraplength=560
        ).pack(padx=theme.PAD, pady=16, anchor="w")

        theme.primary_button(
            self, text="Save Vehicle Asset", width=190, command=self.submit_data
        ).pack(anchor="e", pady=20, padx=2)

    def submit_data(self):
        plate = self.inputs["License Plate Number *"].get().strip()
        model = self.inputs["Model *"].get().strip()
        engine_raw = self.inputs["Engine Size (CC) *"].get().strip()
        engine_clean = re.sub(r"\D", "", engine_raw)

        if not plate or not model or not engine_clean:
            messagebox.showerror("Validation Error", "License Plate, Model, and Engine Size (CC) are required.")
            return

        payload = {
            "plate_number": plate,
            "model": model,
            "engine_size_cc": int(engine_clean),
        }

        try:
            response = requests.post(self.backend_url, json=payload, timeout=10)
            if response.status_code == 200:
                messagebox.showinfo("Success", f"Vehicle '{plate}' has been added.")
                for entry in self.inputs.values():
                    entry.delete(0, "end")
                if self.on_data_changed:
                    self.on_data_changed()
            else:
                try:
                    detail = response.json().get("detail", "Failed to save.")
                except ValueError:
                    detail = f"Failed to save (status {response.status_code})."
                messagebox.showerror("Server Error", detail)
        except Exception as e:
            messagebox.showerror("Connection Error", str(e))