# frontend/views/maintenance.py
import customtkinter as ctk
from tkinter import messagebox
import requests
import threading
from . import theme


class MaintenanceView(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.backend_base_url = "http://127.0.0.1:8000/api/v1/maintenance"

        self.grid_columnconfigure(0, weight=1, uniform="columns")
        self.grid_columnconfigure(1, weight=1, uniform="columns")
        self.grid_rowconfigure(1, weight=1)

        theme.h1(self, "Service & Maintenance").grid(row=0, column=0, columnspan=2, sticky="w", padx=2, pady=(0, 16))

        self.left_panel = ctk.CTkFrame(self, fg_color="transparent")
        self.left_panel.grid(row=1, column=0, padx=(0, 10), sticky="nsew")

        self.right_panel = ctk.CTkFrame(self, fg_color="transparent")
        self.right_panel.grid(row=1, column=1, padx=(10, 0), sticky="nsew")

        self.setup_mileage_status_panel()
        self.setup_add_part_form()
        self.setup_parts_sorting_dashboard()

        self.refresh_parts_ledger()

    def setup_mileage_status_panel(self):
        status_frame = theme.card(self.left_panel)
        status_frame.pack(fill="x", pady=(0, 16))

        theme.eyebrow(status_frame, "🚗 Vehicle Lifecycle Mileage Alerts").pack(anchor="w", padx=theme.PAD, pady=(18, 10))

        badge_frame = ctk.CTkFrame(status_frame, fg_color="transparent")
        badge_frame.pack(fill="x", padx=theme.PAD, pady=(0, 18))
        badge_frame.grid_columnconfigure((0, 1, 2), weight=1)

        badges = [
            ("Active", "< 4500 km", "green"),
            ("Soon", ">= 4500 km", "amber"),
            ("Lockout", ">= 5000 km", "red"),
        ]
        for idx, (title, sub, tone) in enumerate(badges):
            bg, fg = theme.TONES[tone]
            b = ctk.CTkFrame(badge_frame, fg_color=bg, corner_radius=theme.RADIUS_SM)
            b.grid(row=0, column=idx, padx=4, sticky="nsew")
            ctk.CTkLabel(b, text=f"{title}\n{sub}", text_color=fg, font=theme.font(11, "bold"), justify="center").pack(pady=12)

    def setup_add_part_form(self):
        form_frame = theme.card(self.left_panel)
        form_frame.pack(fill="both", expand=True)

        theme.eyebrow(form_frame, "🔧 Report Faulty Spare Part").pack(anchor="w", padx=theme.PAD, pady=(18, 15))

        theme.eyebrow(form_frame, "Vehicle Plate Number", text_color=theme.TEXT_SECONDARY).pack(anchor="w", padx=theme.PAD)
        self.ent_plate = theme.entry(form_frame, placeholder="e.g., KDM 420X")
        self.ent_plate.pack(fill="x", padx=theme.PAD, pady=(4, 14))

        theme.eyebrow(form_frame, "Part / Component Name", text_color=theme.TEXT_SECONDARY).pack(anchor="w", padx=theme.PAD)
        self.ent_part_name = theme.entry(form_frame, placeholder="e.g., Front Brake Pads, Timing Belt")
        self.ent_part_name.pack(fill="x", padx=theme.PAD, pady=(4, 14))

        theme.eyebrow(form_frame, "Urgency Level", text_color=theme.TEXT_SECONDARY).pack(anchor="w", padx=theme.PAD)
        self.cmb_urgency = theme.combo(form_frame, values=["Normal", "Urgent", "Critical"])
        self.cmb_urgency.pack(fill="x", padx=theme.PAD, pady=(4, 20))
        self.cmb_urgency.set("Normal")

        self.btn_submit = theme.primary_button(
            form_frame, text="Log Part & Request AI Quote", height=40, command=self.submit_part_defect
        )
        self.btn_submit.pack(fill="x", padx=theme.PAD, pady=(0, 20))

    def setup_parts_sorting_dashboard(self):
        dashboard_frame = theme.card(self.right_panel)
        dashboard_frame.pack(fill="both", expand=True)

        theme.eyebrow(dashboard_frame, "📋 Fleet Repair Integration Ledger").pack(anchor="w", padx=theme.PAD, pady=(18, 12))

        sort_row = ctk.CTkFrame(dashboard_frame, fg_color="transparent")
        sort_row.pack(fill="x", padx=theme.PAD, pady=(0, 10))

        theme.body(sort_row, "Order by:", font=theme.font(11, "bold"), text_color=theme.TEXT_MUTED).pack(side="left", padx=(0, 8))

        self.cmb_sort_axis = theme.combo(
            sort_row, values=["Agency Priority", "Cost: High to Low", "Cost: Low to High", "Vehicle Model"],
            width=190, height=30, command=lambda e: self.refresh_parts_ledger()
        )
        self.cmb_sort_axis.set("Agency Priority")
        self.cmb_sort_axis.pack(side="left")

        self.txt_parts_ledger = ctk.CTkTextbox(
            dashboard_frame, fg_color=theme.SURFACE_MUTED, border_width=1, border_color=theme.BORDER,
            corner_radius=theme.RADIUS_SM, font=theme.font(12), text_color=theme.TEXT_PRIMARY
        )
        self.txt_parts_ledger.pack(fill="both", expand=True, padx=theme.PAD, pady=(5, 15))

        theme.secondary_button(
            dashboard_frame, text="🔄 Sync Maintenance Stack", height=40, command=self.refresh_parts_ledger
        ).pack(fill="x", padx=theme.PAD, pady=(0, 20))

    def refresh_parts_ledger(self):
        self.txt_parts_ledger.delete("1.0", "end")
        self.txt_parts_ledger.insert("1.0", "⏳ Synching databases and fetching records from API endpoints…")

        thread = threading.Thread(target=self._async_fetch_ledger, daemon=True)
        thread.start()

    def _async_fetch_ledger(self):
        mapping = {
            "Agency Priority": "agency_priority",
            "Cost: High to Low": "cost_desc",
            "Cost: Low to High": "cost_asc",
            "Vehicle Model": "model_asc"
        }
        selected_filter = mapping.get(self.cmb_sort_axis.get(), "agency_priority")

        try:
            url = f"{self.backend_base_url}/admin/parts-ledger?sort_by={selected_filter}"
            r = requests.get(url, timeout=6.0)

            if r.status_code == 200:
                parts_data = r.json()
                self.after(0, lambda: self._update_ledger_ui(parts_data))
            else:
                self.after(0, lambda: self._show_ledger_error(f"HTTP Server Exception Status: {r.status_code}"))
        except requests.exceptions.Timeout:
            self.after(0, lambda: self._show_ledger_error("⏳ Network request timed out. Check if backend port 8000 is open."))
        except Exception as e:
            self.after(0, lambda: self._show_ledger_error(f"❌ Connection Dropped. Ensure Python/FastAPI backend is running.\n({e})"))

    def _update_ledger_ui(self, parts_data):
        self.txt_parts_ledger.delete("1.0", "end")

        if not parts_data:
            self.txt_parts_ledger.insert("1.0", "No parts replacement actions registered in the network currently.")
            return

        for p in parts_data:
            agency_name = p.get('agency', 'General Fleet')
            agency_tag = f"🚨 [{agency_name.upper()}]" if agency_name in ["Ambulance", "Governor Escort"] else f"🔹 [{agency_name}]"

            block = f"{agency_tag} Vehicle: {p.get('plate_number', 'N/A')} ({p.get('model', 'Unknown Model')})\n" \
                    f"   ⚠️ Defect Reported: {p.get('part_name', 'N/A')} | Urgency: {p.get('urgency', 'Normal')}\n" \
                    f"   💰 Real-time Estimate: {p.get('ai_quote', 'Processing...')}\n" \
                    f"   ℹ️ Market Spares Data: {p.get('notes', 'No description cataloged.')}\n" \
                    f"{'-'*55}\n"
            self.txt_parts_ledger.insert("end", block)

    def _show_ledger_error(self, message):
        self.txt_parts_ledger.delete("1.0", "end")
        self.txt_parts_ledger.insert("1.0", message)

    def submit_part_defect(self):
        plate = self.ent_plate.get().strip()
        part_name = self.ent_part_name.get().strip()
        urgency = self.cmb_urgency.get()

        if not plate or not part_name:
            messagebox.showerror("Validation Drop", "Plate and Spares Description input text blocks cannot be blank.")
            return

        self.btn_submit.configure(state="disabled", text="Submitting Action…")

        payload = {
            "plate_number": plate,
            "part_name": part_name,
            "urgency_level": urgency
        }

        thread = threading.Thread(target=self._async_post_defect, args=(payload,), daemon=True)
        thread.start()

    def _async_post_defect(self, payload):
        try:
            url = f"{self.backend_base_url}/report-defect"
            r = requests.post(url, json=payload, timeout=8.0)

            if r.status_code == 200:
                self.after(0, self._on_submit_success)
            else:
                try:
                    detail = r.json().get('detail', 'Unknown error context')
                except Exception:
                    detail = r.text
                self.after(0, lambda: self._on_submit_failure(f"Backend rejected submission: {detail}"))
        except requests.exceptions.Timeout:
            self.after(0, lambda: self._on_submit_failure("Post operation timed out. Is the VFM API operational?"))
        except Exception as e:
            self.after(0, lambda: self._on_submit_failure(f"Error establishing network channel: {e}"))

    def _on_submit_success(self):
        self.btn_submit.configure(state="normal", text="Log Part & Request AI Quote")
        messagebox.showinfo("Success", "Part recorded successfully! The AI engine is matching real-time market quotes across local suppliers.")
        self.ent_plate.delete(0, "end")
        self.ent_part_name.delete(0, "end")
        self.refresh_parts_ledger()

    def _on_submit_failure(self, error_message):
        self.btn_submit.configure(state="normal", text="Log Part & Request AI Quote")
        messagebox.showerror("Network Drop", error_message)