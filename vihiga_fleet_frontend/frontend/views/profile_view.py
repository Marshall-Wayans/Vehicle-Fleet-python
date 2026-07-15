# frontend/views/profile_view.py
import customtkinter as ctk
from tkinter import filedialog
import os
from PIL import Image

class ProfileView(ctk.CTkScrollableFrame):
    def __init__(self, parent, current_username="User"):
        super().__init__(parent, fg_color="transparent")
        self.username = current_username
        self.avatar_path = None

        self.header = ctk.CTkLabel(self, text="User Account Profile", font=ctk.CTkFont(size=26, weight="bold"), text_color="#1E293B")
        self.header.pack(anchor="w", pady=(0, 20))

        self.container = ctk.CTkFrame(self, fg_color="#FFFFFF", border_width=1, border_color="#E2E8F0", corner_radius=12)
        self.container.pack(fill="x", pady=10, padx=5)

        self.avatar_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        self.avatar_frame.pack(side="left", padx=40, pady=40, anchor="n")

        self.img_label = ctk.CTkLabel(
            self.avatar_frame, text="👤", font=ctk.CTkFont(size=80),
            width=120, height=120, fg_color="#F1F5F9", corner_radius=60
        )
        self.img_label.pack(pady=(0, 15))

        self.btn_upload = ctk.CTkButton(
            self.avatar_frame,
            text="Upload Photo",
            width=110,
            height=32,
            fg_color="#F1F5F9",
            text_color="#334155",
            hover_color="#E2E8F0",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self.select_profile_image
        )
        self.btn_upload.pack()

        self.note_lbl = ctk.CTkLabel(
            self.avatar_frame,
            text="(Local preview only — the\nbackend has no profile-photo\nstorage endpoint yet.)",
            font=ctk.CTkFont(size=10, slant="italic"),
            text_color="#94A3B8",
            justify="center"
        )
        self.note_lbl.pack(pady=(8, 0))

        self.details_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        self.details_frame.pack(side="left", fill="both", expand=True, padx=(0, 40), pady=40)

        fields = [("Account Profile Username", self.username), ("Assigned Operational Role", "System Administrator"), ("Regional Fleet Office", "Vihiga County HQ")]
        for idx, (label, val) in enumerate(fields):
            lbl = ctk.CTkLabel(self.details_frame, text=label, font=ctk.CTkFont(size=12, weight="bold"), text_color="#64748B")
            lbl.pack(anchor="w", pady=(10 if idx > 0 else 0, 2))

            ent = ctk.CTkEntry(self.details_frame, height=36, fg_color="#F8FAFC")
            ent.insert(0, val)
            ent.configure(state="disabled")
            ent.pack(fill="x")

    def select_profile_image(self):
        file_path = filedialog.askopenfilename(
            title="Select Profile Avatar Image",
            filetypes=[("Image Files", "*.png *.jpg *.jpeg *.bmp")]
        )
        if file_path and os.path.exists(file_path):
            self.avatar_path = file_path
            try:
                pil_img = Image.open(file_path)
                ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(120, 120))
                self.img_label.configure(image=ctk_img, text="")
                print(f"Profile picture loaded locally from: {file_path}")
            except Exception as e:
                print(f"Failed to load image: {e}")
