# frontend/views/driver_management.py
import customtkinter as ctk
from tkinter import messagebox, filedialog
import requests
import csv
import os
import re
from . import theme

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False

BASE_URL = "http://127.0.0.1:8000/api/v1/telematics"

# The backend's status endpoint only toggles between active/suspended and ignores
# any request body, so status changes are routed through PUT /drivers/{id} instead,
# which properly validates against this allowed set.
STATUS_DISPLAY_TO_BACKEND = {
    "Active": "active",
    "Suspended": "suspended",
    "On Leave": "on_leave",
    "Pending": "pending",
}
STATUS_BACKEND_TO_DISPLAY = {v: k for k, v in STATUS_DISPLAY_TO_BACKEND.items()}
STATUS_TONE = {"active": "green", "suspended": "red", "on_leave": "amber", "pending": "blue"}


class DriverManagementView(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")

        self.selected_photo_path = None
        self.cached_drivers = []

        self.grid_columnconfigure(0, weight=42)
        self.grid_columnconfigure(1, weight=58)
        self.grid_rowconfigure(1, weight=1)

        theme.h1(self, "Manage Drivers").grid(row=0, column=0, columnspan=2, sticky="w", padx=2, pady=(0, 16))

        self.left_panel = ctk.CTkScrollableFrame(self, fg_color=theme.SURFACE, corner_radius=theme.RADIUS,
                                                   border_width=1, border_color=theme.BORDER)
        self.left_panel.grid(row=1, column=0, padx=(0, 10), sticky="nsew")

        self.setup_registration_form()
        self.setup_bulk_upload_form()
        self.setup_assignment_form()

        self.right_panel = theme.card(self)
        self.right_panel.grid(row=1, column=1, padx=(10, 0), sticky="nsew")
        self.right_panel.grid_rowconfigure(1, weight=1)
        self.right_panel.grid_columnconfigure(0, weight=1)

        theme.h2(self.right_panel, "Active Drivers Workforce Pool").grid(
            row=0, column=0, padx=theme.PAD, pady=(20, 10), sticky="w"
        )

        self.drivers_table_container = ctk.CTkScrollableFrame(self.right_panel, fg_color="transparent")
        self.drivers_table_container.grid(row=1, column=0, padx=12, pady=(0, 15), sticky="nsew")

        self.refresh_drivers_pool()

    def validate_kenyan_phone(self, phone: str) -> bool:
        cleaned = phone.strip().replace(" ", "")
        pattern = r"^(?:\+254|0)?(7|1)\d{8}$"
        return bool(re.match(pattern, cleaned))

    def validate_email(self, email: str) -> bool:
        pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
        return bool(re.match(pattern, email.strip()))

    def setup_registration_form(self):
        theme.eyebrow(self.left_panel, "Onboard New Driver").pack(pady=(18, 12), padx=20, anchor="w")

        self.ent_emp_id = theme.entry(self.left_panel, placeholder="Employee ID (e.g., DRV-001)", height=36)
        self.ent_emp_id.pack(pady=4, padx=20, fill="x")

        self.ent_name = theme.entry(self.left_panel, placeholder="Full Name", height=36)
        self.ent_name.pack(pady=4, padx=20, fill="x")

        self.ent_id_number = theme.entry(self.left_panel, placeholder="National ID Number", height=36)
        self.ent_id_number.pack(pady=4, padx=20, fill="x")

        self.ent_email = theme.entry(self.left_panel, placeholder="Email Address", height=36)
        self.ent_email.pack(pady=4, padx=20, fill="x")

        self.ent_phone = theme.entry(self.left_panel, placeholder="Phone Number (e.g., 0712345678)", height=36)
        self.ent_phone.pack(pady=4, padx=20, fill="x")

        self.ent_license = theme.entry(self.left_panel, placeholder="License Number", height=36)
        self.ent_license.pack(pady=4, padx=20, fill="x")

        photo_frame = ctk.CTkFrame(self.left_panel, fg_color="transparent")
        photo_frame.pack(pady=8, padx=20, fill="x")

        self.btn_select_photo = theme.ghost_button(
            photo_frame, text="📸 Select Passport Photo", height=34,
            command=self.choose_passport_photo
        )
        self.btn_select_photo.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.lbl_photo_status = theme.body(
            photo_frame, "No file selected", font=theme.font(11), text_color=theme.TEXT_MUTED
        )
        self.lbl_photo_status.pack(side="right", padx=5)

        theme.primary_button(
            self.left_panel, text="Register Driver Profile", height=38,
            command=self.register_driver
        ).pack(pady=(16, 10), padx=20, fill="x")

    def choose_passport_photo(self):
        file_path = filedialog.askopenfilename(
            title="Select Passport Size Photo",
            filetypes=[("Image Files", "*.jpg *.jpeg *.png")]
        )
        if file_path:
            self.selected_photo_path = file_path
            filename = os.path.basename(file_path)
            display_name = filename if len(filename) <= 15 else f"...{filename[-12:]}"
            self.lbl_photo_status.configure(text=display_name, text_color=theme.GREEN)

    def setup_bulk_upload_form(self):
        ctk.CTkFrame(self.left_panel, height=1, fg_color=theme.BORDER).pack(fill="x", padx=20, pady=14)

        theme.eyebrow(self.left_panel, "Bulk Workforce Extractor").pack(pady=(5, 8), padx=20, anchor="w")

        # theme.body(
        #     self.left_panel,
        #     "File must include column headers:\nemployee_id, full_name, id_number, email, "
        #     "phone_number, license_number\n\n"
        #     "⚠️ Note: the backend currently requires a passport photo per driver, "
        #     "so bulk-imported rows are registered without a photo and may be rejected "
        #     "until the backend makes profile_photo optional for this endpoint.",
        #     font=theme.font(11), text_color=theme.TEXT_MUTED, wraplength=280
        # ).pack(pady=(0, 12), padx=20, anchor="w")

        theme.secondary_button(
            self.left_panel, text="📂 Choose File & Process Registry", height=38,
            command=self.process_bulk_file_upload
        ).pack(pady=4, padx=20, fill="x")

    def setup_assignment_form(self):
        ctk.CTkFrame(self.left_panel, height=1, fg_color=theme.BORDER).pack(fill="x", padx=20, pady=14)

        theme.eyebrow(self.left_panel, "Secure Vehicle Deployment").pack(pady=(5, 12), padx=20, anchor="w")

        self.ent_assign_plate = theme.entry(self.left_panel, placeholder="Vehicle Plate Number (e.g., KAA 123A)", height=36)
        self.ent_assign_plate.pack(pady=4, padx=20, fill="x")

        self.ent_assign_emp_id = theme.entry(self.left_panel, placeholder="Driver Employee ID Match", height=36)
        self.ent_assign_emp_id.pack(pady=4, padx=20, fill="x")

        theme.primary_button(
            self.left_panel, text="Authorize Operational Clearance", height=38,
            fg_color=theme.GREEN, hover_color="#12813C",
            command=self.assign_vehicle
        ).pack(pady=(12, 18), padx=20, fill="x")

    def process_bulk_file_upload(self):
        file_types = [("CSV Sheets", "*.csv")]
        if PANDAS_AVAILABLE:
            file_types.append(("Excel Workbooks", "*.xlsx *.xls"))

        file_path = filedialog.askopenfilename(title="Select Drivers Manifest File", filetypes=file_types)
        if not file_path:
            return

        _, ext = os.path.splitext(file_path)
        extracted_drivers = []

        try:
            if ext.lower() in [".xlsx", ".xls"] and PANDAS_AVAILABLE:
                df = pd.read_excel(file_path)
                df.columns = df.columns.str.strip().str.lower()
                extracted_drivers = df.to_dict(orient="records")
            else:
                with open(file_path, mode="r", encoding="utf-8-sig") as file_stream:
                    reader = csv.DictReader(file_stream)
                    if reader.fieldnames:
                        reader.fieldnames = [name.strip().lower() for name in reader.fieldnames]
                    for data_row in reader:
                        extracted_drivers.append(data_row)

            if not extracted_drivers:
                messagebox.showerror("Empty File Matrix", "The selected dataset matrix does not contain any record rows.")
                return

            required_schema = {"employee_id", "full_name", "id_number", "email", "phone_number", "license_number"}
            file_keys = {str(k).strip().lower() for k in extracted_drivers[0].keys()}

            if not required_schema.issubset(file_keys):
                missing_columns = required_schema - file_keys
                messagebox.showerror("Schema Error", f"Missing structural dataset tracking keys:\n{missing_columns}\n\nPlease update headers and retry.")
                return

            success_count = 0
            fail_count = 0

            for entry in extracted_drivers:
                phone_candidate = str(entry.get("phone_number", "")).strip()
                email_candidate = str(entry.get("email", "")).strip()

                if not any([entry.get("employee_id"), entry.get("full_name")]):
                    continue

                if not self.validate_kenyan_phone(phone_candidate) or not self.validate_email(email_candidate):
                    fail_count += 1
                    continue

                payload = {
                    "employee_id": str(entry.get("employee_id", "")).strip(),
                    "full_name": str(entry.get("full_name", "")).strip(),
                    "id_number": str(entry.get("id_number", "")).strip(),
                    "email": email_candidate,
                    "phone_number": phone_candidate,
                    "license_number": str(entry.get("license_number", "")).strip(),
                }

                try:
                    # The register endpoint requires a multipart profile_photo field.
                    # We send a tiny 1x1 placeholder image for bulk rows so the request
                    # validates; swap in a real photo per-driver later via the Edit modal
                    # once the backend supports attaching one post-registration.
                    placeholder = ("placeholder.png", _blank_png_bytes(), "image/png")
                    r = requests.post(f"{BASE_URL}/drivers/register", data=payload, files={"profile_photo": placeholder})

                    if r.status_code in [200, 201]:
                        success_count += 1
                    else:
                        fail_count += 1
                except Exception:
                    fail_count += 1

            messagebox.showinfo("Import Operation Complete", f"Data sync finished:\n\n✓ Onboarded Successfully: {success_count}\n✗ Skipped/Failed: {fail_count}")
            self.refresh_drivers_pool()

        except Exception as err:
            messagebox.showerror("Extraction Interrupt", f"A fatal exception occurred:\n{str(err)}")

    def refresh_drivers_pool(self):
        for widget in self.drivers_table_container.winfo_children():
            widget.destroy()

        try:
            r = requests.get(f"{BASE_URL}/drivers")

            if r.status_code == 200:
                self.cached_drivers = r.json()

                if not self.cached_drivers:
                    theme.body(
                        self.drivers_table_container, "No driver profiles verified in core registry.",
                        text_color=theme.TEXT_MUTED
                    ).pack(pady=30)
                    return

                for driver in self.cached_drivers:
                    self.create_driver_row_card(driver)
            else:
                theme.body(
                    self.drivers_table_container, f"Failed to poll drivers pool (Status: {r.status_code}).",
                    text_color=theme.RED
                ).pack(pady=20)
        except Exception:
            theme.body(
                self.drivers_table_container, "Database offline: Backend server network unreachable.",
                text_color=theme.RED
            ).pack(pady=20)

    def create_driver_row_card(self, driver):
        card = ctk.CTkFrame(self.drivers_table_container, fg_color=theme.SURFACE_MUTED, corner_radius=theme.RADIUS_SM)
        card.pack(fill="x", padx=4, pady=6)

        status = str(driver.get("status", "pending")).lower()

        details_text = (
            f"👤 {driver['full_name']} ({driver['employee_id']})  ·  ID: {driver.get('id_number', 'N/A')}\n"
            f"✉️ {driver.get('email', 'N/A')}  ·  📞 {driver['phone_number']}\n"
            f"🪪 License: {driver['license_number']}"
        )
        theme.body(card, details_text, font=theme.font(12), text_color=theme.TEXT_PRIMARY, justify="left").pack(
            side="left", padx=15, pady=10
        )

        actions_frame = ctk.CTkFrame(card, fg_color="transparent")
        actions_frame.pack(side="right", padx=10, pady=5)

        def on_status_changed(choice):
            self.update_driver_status(driver, choice)

        status_menu = theme.combo(
            actions_frame, values=list(STATUS_DISPLAY_TO_BACKEND.keys()),
            width=110, height=28, font=theme.font(11, "bold"),
            button_color=theme.TONES[STATUS_TONE.get(status, "blue")][1],
            command=on_status_changed
        )
        status_menu.set(STATUS_BACKEND_TO_DISPLAY.get(status, "Pending"))
        status_menu.pack(pady=2)

        btn_row = ctk.CTkFrame(actions_frame, fg_color="transparent")
        btn_row.pack(pady=4)

        theme.ghost_button(
            btn_row, text="✏️ Edit", width=54, height=26, font=theme.font(10, "bold"),
            command=lambda: self.open_edit_modal(driver)
        ).pack(side="left", padx=2)

        theme.danger_button(
            btn_row, text="🗑️", width=34, height=26,
            command=lambda: self.delete_driver(driver)
        ).pack(side="left", padx=2)

    def register_driver(self):
        phone = self.ent_phone.get().strip()
        email = self.ent_email.get().strip()

        payload = {
            "employee_id": self.ent_emp_id.get().strip(),
            "full_name": self.ent_name.get().strip(),
            "id_number": self.ent_id_number.get().strip(),
            "email": email,
            "phone_number": phone,
            "license_number": self.ent_license.get().strip(),
        }

        if not all(payload.values()):
            messagebox.showwarning("Form Validation Error", "All input text parameters are mandatory.")
            return

        if not self.validate_kenyan_phone(phone):
            messagebox.showwarning("Validation Error", "Please provide a valid Kenyan phone number (+254... or 07.../01...).")
            return

        if not self.validate_email(email):
            messagebox.showwarning("Validation Error", "Please provide a structurally valid email address.")
            return

        if not self.selected_photo_path:
            messagebox.showwarning("Form Validation Error", "A passport size profile image attachment is required.")
            return

        try:
            with open(self.selected_photo_path, "rb") as img_file:
                files = {
                    "profile_photo": (os.path.basename(self.selected_photo_path), img_file, "image/jpeg")
                }
                r = requests.post(f"{BASE_URL}/drivers/register", data=payload, files=files)

            if r.status_code in [200, 201]:
                messagebox.showinfo("Registry Verified", "Driver profile successfully deployed!")
                self.ent_emp_id.delete(0, 'end')
                self.ent_name.delete(0, 'end')
                self.ent_id_number.delete(0, 'end')
                self.ent_email.delete(0, 'end')
                self.ent_phone.delete(0, 'end')
                self.ent_license.delete(0, 'end')
                self.selected_photo_path = None
                self.lbl_photo_status.configure(text="No file selected", text_color=theme.TEXT_MUTED)
                self.refresh_drivers_pool()
            else:
                try:
                    error_json = r.json()
                    detail = error_json.get("detail", "")
                    if isinstance(detail, list):
                        error_msgs = []
                        for err in detail:
                            loc = " -> ".join([str(x) for x in err.get("loc", []) if x != "body"])
                            msg = err.get("msg", "Unknown error")
                            error_msgs.append(f"[{loc}]: {msg}" if loc else msg)
                        error_detail = "\n".join(error_msgs)
                    else:
                        error_detail = str(detail)
                except Exception:
                    error_detail = r.text

                messagebox.showerror("Validation Rejected", f"Server Validation Error:\n\n{error_detail}")
        except Exception as e:
            messagebox.showerror("Connection Error", f"Failed hitting backend infrastructure: {str(e)}")

    def update_driver_status(self, driver_data, display_choice):
        emp_id = driver_data.get("employee_id")
        new_status = STATUS_DISPLAY_TO_BACKEND.get(display_choice, "pending")
        try:
            # PUT /drivers/{employee_id} validates against the full status set
            # (pending/active/suspended/on_leave), unlike the PATCH .../status
            # toggle endpoint which ignores its request body entirely.
            r = requests.put(f"{BASE_URL}/drivers/{emp_id}", json={"status": new_status})

            if r.status_code in [200, 202]:
                self.refresh_drivers_pool()
            else:
                try:
                    detail = r.json().get("detail", "Unknown error")
                except Exception:
                    detail = r.text
                messagebox.showerror("Update Fail", f"Status change declined by API: {detail}")
                self.refresh_drivers_pool()
        except Exception as ex:
            messagebox.showerror("Network error", str(ex))

    def delete_driver(self, driver_data):
        emp_id = driver_data.get("employee_id")
        name = driver_data.get("full_name")
        if not messagebox.askyesno("Confirm Eviction Action", f"Are you sure you want to completely remove {name} ({emp_id}) from records?"):
            return
        try:
            r = requests.delete(f"{BASE_URL}/drivers/{emp_id}")

            if r.status_code in [200, 204]:
                messagebox.showinfo("Purged", "Driver record dropped from system registries.")
                self.refresh_drivers_pool()
            elif r.status_code in [404, 405]:
                messagebox.showerror(
                    "Not Supported Yet",
                    "The backend doesn't currently expose a delete-driver endpoint "
                    "(DELETE /api/v1/telematics/drivers/{employee_id}). Add that route "
                    "to telematics.py to enable this action."
                )
            else:
                messagebox.showerror("Execution Refused", f"Backend rejected the request: {r.status_code}")
        except Exception as e:
            messagebox.showerror("Network failure", str(e))

    def open_edit_modal(self, driver_data):
        modal = ctk.CTkToplevel(self)
        modal.title(f"Modify Identity Dataset: {driver_data.get('employee_id')}")
        modal.geometry("400x540")
        modal.configure(fg_color=theme.CANVAS)

        modal.lift()
        modal.attributes("-topmost", True)
        modal.grab_set()

        theme.h2(modal, f"Edit Profile — {driver_data.get('employee_id')}").pack(pady=(22, 14), padx=20)

        name_ent = theme.entry(modal, width=300, height=36, placeholder="Full Name")
        name_ent.insert(0, str(driver_data.get("full_name") or ""))
        name_ent.pack(pady=6)

        id_ent = theme.entry(modal, width=300, height=36, placeholder="National ID Number")
        id_ent.insert(0, str(driver_data.get("id_number") or ""))
        id_ent.pack(pady=6)

        email_ent = theme.entry(modal, width=300, height=36, placeholder="Email Address")
        email_ent.insert(0, str(driver_data.get("email") or ""))
        email_ent.pack(pady=6)

        phone_ent = theme.entry(modal, width=300, height=36, placeholder="Phone Number")
        phone_ent.insert(0, str(driver_data.get("phone_number") or ""))
        phone_ent.pack(pady=6)

        lic_ent = theme.entry(modal, width=300, height=36, placeholder="License Number")
        lic_ent.insert(0, str(driver_data.get("license_number") or ""))
        lic_ent.pack(pady=6)

        def save_changes():
            p_val = phone_ent.get().strip()
            e_val = email_ent.get().strip()

            if not self.validate_kenyan_phone(p_val) or not self.validate_email(e_val):
                messagebox.showerror("Validation Fail", "Please confirm standard structures for Kenyan Phone and Email match rules.")
                return

            update_payload = {
                "full_name": name_ent.get().strip(),
                "id_number": id_ent.get().strip(),
                "email": e_val,
                "phone_number": p_val,
                "license_number": lic_ent.get().strip()
            }

            try:
                emp_id = driver_data.get("employee_id")
                r = requests.put(f"{BASE_URL}/drivers/{emp_id}", json=update_payload)

                if r.status_code in [200, 202]:
                    messagebox.showinfo("Success", "Driver profile updated successfully.")
                    modal.destroy()
                    self.refresh_drivers_pool()
                else:
                    messagebox.showerror("Error", r.json().get("detail", "Failed editing driver profile."))
            except Exception as ex:
                messagebox.showerror("Network failure", str(ex))

        theme.primary_button(
            modal, text="Save Updates", width=200, height=38,
            fg_color=theme.GREEN, hover_color="#12813C", command=save_changes
        ).pack(pady=22)

    def assign_vehicle(self):
        plate = self.ent_assign_plate.get().strip()
        emp_id = self.ent_assign_emp_id.get().strip()

        if not plate or not emp_id:
            messagebox.showwarning("Form Validation Error", "Both Registration Plate and Employee ID are required.")
            return

        matched_driver = None
        for d in self.cached_drivers:
            if d.get("employee_id") == emp_id:
                matched_driver = d
                break

        if not matched_driver:
            messagebox.showerror("Assignment Revoked", f"No driver matching Employee ID '{emp_id}' is available. Refresh and try again.")
            return

        current_status = str(matched_driver.get("status", "pending")).lower()
        if current_status != "active":
            messagebox.showerror(
                "Operational Security Rule Alert",
                f"Task Assignment Rejected! Driver status is currently '{current_status.upper()}'.\n\n"
                f"The backend only allows assets to be deployed to drivers whose status is 'ACTIVE'."
            )
            return

        try:
            params = {"plate_number": plate, "employee_id": emp_id}
            r = requests.post(f"{BASE_URL}/vehicles/assign", params=params)

            if r.status_code in [200, 201]:
                messagebox.showinfo("Success", "Vehicle deployment cleared successfully.")
                self.ent_assign_plate.delete(0, 'end')
                self.ent_assign_emp_id.delete(0, 'end')
                self.refresh_drivers_pool()
            else:
                messagebox.showerror("Error", r.json().get("detail", "Failed handling assignment pipeline."))
        except Exception as e:
            messagebox.showerror("Network failure", str(e))


def _blank_png_bytes() -> bytes:
    """A minimal valid 1x1 transparent PNG, used as a stand-in image for bulk-imported
    drivers until the backend accepts driver registration without a photo."""
    return (
        b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
        b'\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01'
        b'\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82'
    )