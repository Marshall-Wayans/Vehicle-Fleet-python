# frontend/views/sidebar.py
import customtkinter as ctk
from . import theme


class SidebarView(ctk.CTkFrame):
    def __init__(self, parent, switch_view_callback):
        super().__init__(parent, width=250, fg_color=theme.INK, corner_radius=16)
        self.switch_view = switch_view_callback
        self.buttons = {}
        self.active_view = "Dashboard"

        # --- Brand mark -------------------------------------------------
        brand = ctk.CTkFrame(self, fg_color="transparent")
        brand.pack(fill="x", padx=20, pady=(24, 20))

        badge = ctk.CTkLabel(brand, text="●", font=theme.font(22), text_color=theme.BEACON)
        badge.pack(side="left")
        ctk.CTkLabel(
            brand, text="VIHIGA FLEET", text_color=theme.TEXT_ON_DARK,
            font=theme.font(18, "bold")
        ).pack(side="left", padx=(8, 0))

        ctk.CTkFrame(self, fg_color=theme.INK_SOFT, height=1).pack(fill="x", padx=20, pady=(0, 16))

        # Grouped navigation reads like a dispatch console: overview, then the
        # fleet's moving parts, then admin. Groups are a real distinction here
        # (day-to-day ops vs. account), so the eyebrow labels earn their place.
        groups = [
            ("OVERVIEW", [
                ("📊", "Dashboard", "Dashboard"),
                ("📍", "Vehicle Tracking", "Location"),
            ]),
            ("FLEET OPERATIONS", [
                ("🚚", "Manage Fleet Assets", "Manage Fleet"),
                ("➕", "New Vehicle Form", "New Vehicle"),
                ("🪪", "Manage Drivers", "Manage Drivers"),
                ("🔧", "Service & Maintenance", "Maintenance"),
                ("⛽", "Fuel & Energy", "Fuel & Energy"),
            ]),
            ("MORE", [
                ("⚙️", "Equipment Logs", "Equipment"),
                ("📝", "Inspections", "Inspections"),
                ("⚠️", "Open Issues", "Issues"),
                ("📈", "Reports Center", "Reports"),
            ]),
        ]

        for label, items in groups:
            theme.eyebrow(self, label, text_color=theme.TEXT_ON_DARK_MUTED).pack(
                anchor="w", padx=22, pady=(10, 4)
            )
            for icon, display_name, internal_name in items:
                self._make_nav_button(icon, display_name, internal_name)

        # Push profile + logout to the bottom
        ctk.CTkFrame(self, fg_color="transparent").pack(fill="both", expand=True)
        ctk.CTkFrame(self, fg_color=theme.INK_SOFT, height=1).pack(fill="x", padx=20, pady=(4, 10))
        self._make_nav_button("👤", "User Profile", "Profile")
        self._make_nav_button("🔒", "Log Out", "Logout", is_logout=True)

        self._set_active("Dashboard")

    def _make_nav_button(self, icon, display_name, internal_name, is_logout=False):
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=2)

        # NOTE: an empty CTkFrame with no children doesn't shrink to fit content
        # (there's no content to fit), so it silently keeps customtkinter's
        # default 200px height unless you set one explicitly — that one bug is
        # what was stretching every nav row to ~200px tall.
        indicator = ctk.CTkFrame(row, width=3, height=38, fg_color="transparent", corner_radius=2)
        indicator.pack(side="left", fill="y", padx=(0, 4))

        text_color = "#F87171" if is_logout else theme.TEXT_ON_DARK
        btn = ctk.CTkButton(
            row, text=f"  {icon}   {display_name}", fg_color="transparent",
            text_color=text_color, hover_color=theme.INK_SOFT, anchor="w",
            height=38, font=theme.font(13, "bold" if is_logout else "normal"),
            corner_radius=8,
            command=lambda: self._handle_click(internal_name)
        )
        btn.pack(side="left", fill="x", expand=True)
        self.buttons[internal_name] = (btn, indicator)

    def _handle_click(self, internal_name):
        if internal_name != "Logout":
            self._set_active(internal_name)
        self.switch_view(internal_name)

    def _set_active(self, internal_name):
        """Highlights the current page with a beacon-colored bar, like an
        active lane marker, so it's always obvious where you are."""
        self.active_view = internal_name
        for name, (btn, indicator) in self.buttons.items():
            if name == "Logout":
                continue
            if name == internal_name:
                btn.configure(fg_color=theme.INK_SOFT, text_color=theme.TEXT_ON_DARK)
                indicator.configure(fg_color=theme.BEACON)
            else:
                btn.configure(fg_color="transparent", text_color=theme.TEXT_ON_DARK)
                indicator.configure(fg_color="transparent")