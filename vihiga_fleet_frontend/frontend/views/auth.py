# frontend/views/auth.py
import customtkinter as ctk
import re
from services.api import APIService
from . import theme


class AuthView(ctk.CTkFrame):
    def __init__(self, parent, on_auth_success_callback):
        super().__init__(parent, fg_color=theme.CANVAS)
        self.on_auth_success = on_auth_success_callback

        self.is_login_mode = True
        self.awaiting_otp = False
        self.cached_username = "User"
        self.cached_email = ""

        self.card = ctk.CTkFrame(
            self, fg_color=theme.SURFACE, border_width=1, border_color=theme.BORDER,
            corner_radius=theme.RADIUS, width=420, height=560
        )
        self.card.place(relx=0.5, rely=0.5, anchor="center")
        self.card.grid_propagate(False)
        self.card.grid_columnconfigure(0, weight=1)

        self.render_interface()

    def render_interface(self):
        for widget in self.card.winfo_children():
            try:
                if widget.winfo_exists():
                    widget.grid_forget()
                    widget.pack_forget()
                    widget.place_forget()
                    widget.destroy()
            except Exception:
                pass

        self.lbl_error = ctk.CTkLabel(self.card, text="", text_color=theme.RED, font=theme.font(12, "bold"))
        self.lbl_error.grid(row=0, column=0, pady=(20, 0), padx=40, sticky="w")

        if self.awaiting_otp:
            self.render_otp_view()
            return

        title_text = "Welcome Back" if self.is_login_mode else "Create Account"
        subtitle_text = "Sign in to your Vihiga Fleet account" if self.is_login_mode else "Register your enterprise identity"

        lbl_title = ctk.CTkLabel(self.card, text=title_text, font=theme.font(24, "bold"), text_color=theme.TEXT_PRIMARY)
        lbl_title.grid(row=1, column=0, pady=(10, 5), padx=40, sticky="w")

        lbl_sub = theme.body(self.card, subtitle_text)
        lbl_sub.grid(row=2, column=0, pady=(0, 20), padx=40, sticky="w")

        current_row = 3

        if not self.is_login_mode:
            self.ent_name = self.create_input_field("Full Name", current_row)
            current_row += 1
            self.ent_work_id = self.create_input_field("Work ID (e.g., VFM-XXXX)", current_row)
            current_row += 1

        self.ent_email = self.create_input_field("Email Address", current_row)
        current_row += 1

        self.ent_password = self.create_input_field("Password", current_row, show="*")
        current_row += 1

        btn_action_text = "Send Login OTP" if self.is_login_mode else "Register & Send OTP"
        self.btn_action = theme.primary_button(
            self.card, text=btn_action_text, height=42, command=self.validate_and_submit
        )
        self.btn_action.grid(row=current_row, column=0, pady=(20, 10), padx=40, sticky="ew")
        current_row += 1

        toggle_text = "Don't have an account? Sign Up" if self.is_login_mode else "Already registered? Sign In"
        self.btn_toggle = ctk.CTkButton(
            self.card, text=toggle_text, fg_color="transparent", text_color=theme.ROUTE, hover=False,
            font=theme.font(12, "bold"), command=self.toggle_mode
        )
        self.btn_toggle.grid(row=current_row, column=0, pady=(5, 20), padx=40, sticky="ew")

    def render_otp_view(self):
        lbl_title = ctk.CTkLabel(self.card, text="Verify Your Email", font=theme.font(24, "bold"), text_color=theme.TEXT_PRIMARY)
        lbl_title.grid(row=1, column=0, pady=(40, 5), padx=40, sticky="w")

        lbl_sub = theme.body(
            self.card,
            "We sent a secure One-Time Password (OTP) to your email address. "
            "Enter it below to secure your session context.",
            justify="left", wraplength=340
        )
        lbl_sub.grid(row=2, column=0, pady=(0, 25), padx=40, sticky="w")

        self.ent_otp = ctk.CTkEntry(
            self.card, height=48, placeholder_text="Enter 6-Digit OTP Token",
            font=theme.font(18, "bold"), justify="center",
            fg_color=theme.SURFACE_MUTED, border_color=theme.BORDER, corner_radius=theme.RADIUS_SM
        )
        self.ent_otp.grid(row=3, column=0, pady=15, padx=40, sticky="ew")

        self.btn_verify = theme.primary_button(
            self.card, text="Verify Token & Access Workspace", height=42,
            fg_color=theme.GREEN, hover_color="#12813C", command=self.verify_otp_token
        )
        self.btn_verify.grid(row=4, column=0, pady=(15, 10), padx=40, sticky="ew")

        self.btn_cancel_otp = ctk.CTkButton(
            self.card, text="Back to Authentication Screen", fg_color="transparent",
            text_color=theme.TEXT_SECONDARY, hover=False, font=theme.font(12),
            command=self.cancel_otp_flow
        )
        self.btn_cancel_otp.grid(row=5, column=0, pady=5, padx=40, sticky="ew")

    def create_input_field(self, placeholder, row_index, show=None):
        entry = theme.entry(self.card, placeholder=placeholder, height=42, show=show)
        entry.grid(row=row_index, column=0, pady=6, padx=40, sticky="ew")
        return entry

    def toggle_mode(self):
        self.is_login_mode = not self.is_login_mode
        self.awaiting_otp = False
        self.render_interface()

    def cancel_otp_flow(self):
        self.awaiting_otp = False
        self.render_interface()

    def show_error(self, message):
        if hasattr(self, 'lbl_error') and self.lbl_error.winfo_exists():
            self.lbl_error.configure(text=message)

    def validate_and_submit(self):
        self.show_error("")

        email = self.ent_email.get().strip()
        password = self.ent_password.get()

        if not email or not password:
            self.show_error("Error: All fields are strictly required.")
            return

        self.cached_email = email
        self.cached_username = email.split('@')[0].capitalize()

        full_name = "" if self.is_login_mode else self.ent_name.get().strip()
        work_id = "" if self.is_login_mode else self.ent_work_id.get().strip()

        if not self.is_login_mode:
            if not full_name or not work_id:
                self.show_error("Error: Full Name and Work ID are required.")
                return

            if password.lower() in email.lower() or email.lower() in password.lower():
                self.show_error("Security Error: Password cannot match or contain Email.")
                return

            if password.lower() in full_name.lower() or full_name.lower() in password.lower():
                self.show_error("Security Error: Password cannot contain your identity Name.")
                return

            if not any(char.isupper() for char in password) or not any(char.islower() for char in password):
                self.show_error("Policy Error: Password must use CamelCase character structure.")
                return

            special_chars = re.compile(r'[@_!#$%^&*()<>?/\|}{~:]')
            if not special_chars.search(password):
                self.show_error("Policy Error: Password requires at least one Special Key.")
                return

        success, message = APIService.request_otp(
            email=email,
            password=password,
            is_login=self.is_login_mode,
            work_id=work_id,
            full_name=full_name
        )

        if success:
            print(f"[AUTH] OTP successfully requested via backend client relay for: {email}")
            self.awaiting_otp = True
            self.render_interface()
        else:
            self.show_error(f"{message}")

    def verify_otp_token(self):
        token = self.ent_otp.get().strip()
        email = self.cached_email

        if not token:
            self.show_error("Validation Error: Please type the verification OTP.")
            return

        success, token_or_error = APIService.verify_otp(email, token)

        if success:
            print(f"[AUTH] OTP Token matching verified successfully. Access granted.")
            self.on_auth_success(self.cached_username)
        else:
            self.show_error(f"Access Denied: {token_or_error}")