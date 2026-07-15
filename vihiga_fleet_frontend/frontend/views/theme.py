# frontend/views/theme.py
import customtkinter as ctk


INK             = "#111827"   
INK_SOFT        = "#1F2A3D"   
CANVAS          = "#F4F6FA"   
SURFACE         = "#FFFFFF"  
SURFACE_MUTED   = "#F8FAFC"   
BORDER          = "#E5E9F1"

TEXT_PRIMARY        = "#111827"
TEXT_SECONDARY      = "#5B6478"
TEXT_MUTED          = "#94A0B4"
TEXT_ON_DARK        = "#EDEFF3"
TEXT_ON_DARK_MUTED  = "#8B93A7"

BEACON        = "#F5A524"   
BEACON_HOVER  = "#DB8F14"
ROUTE         = "#0D9488"   
ROUTE_HOVER   = "#0B7A70"

GREEN, GREEN_SOFT   = "#16A34A", "#DCFCE7"
AMBER, AMBER_SOFT   = "#D97706", "#FEF3C7"
RED,   RED_SOFT     = "#DC2626", "#FEE2E2"
BLUE,  BLUE_SOFT    = "#2563EB", "#DBEAFE"
TEAL,  TEAL_SOFT    = ROUTE, "#CCFBF1"

TONES = {
    "green": (GREEN_SOFT, GREEN),
    "amber": (AMBER_SOFT, AMBER),
    "red":   (RED_SOFT, RED),
    "blue":  (BLUE_SOFT, BLUE),
    "teal":  (TEAL_SOFT, TEAL),
}


FONT_FAMILY = "Segoe UI"
FONT_MONO = "Consolas"

def font(size=13, weight="normal", slant="roman", mono=False):
    return ctk.CTkFont(family=FONT_MONO if mono else FONT_FAMILY,
                        size=size, weight=weight, slant=slant)

def h1(parent, text, **kw):
    d = dict(font=font(26, "bold"), text_color=TEXT_PRIMARY, anchor="w")
    d.update(kw)
    return ctk.CTkLabel(parent, text=text, **d)

def h2(parent, text, **kw):
    d = dict(font=font(15, "bold"), text_color=TEXT_PRIMARY, anchor="w")
    d.update(kw)
    return ctk.CTkLabel(parent, text=text, **d)

def eyebrow(parent, text, **kw):
    """Small uppercase label used above a section, e.g. 'FLEET STATUS FILTERS'."""
    d = dict(font=font(11, "bold"), text_color=TEXT_MUTED, anchor="w")
    d.update(kw)
    return ctk.CTkLabel(parent, text=text.upper(), **d)

def body(parent, text, **kw):
    d = dict(font=font(13), text_color=TEXT_SECONDARY, anchor="w", justify="left")
    d.update(kw)
    return ctk.CTkLabel(parent, text=text, **d)


RADIUS = 14
RADIUS_SM = 9
RADIUS_PILL = 999
PAD = 20

def card(parent, **kw):
    """The standard white panel used across every screen."""
    d = dict(fg_color=SURFACE, border_width=1, border_color=BORDER, corner_radius=RADIUS)
    d.update(kw)
    return ctk.CTkFrame(parent, **d)

def entry(parent, placeholder="", **kw):
    d = dict(placeholder_text=placeholder, height=38, fg_color=SURFACE_MUTED,
             border_color=BORDER, corner_radius=RADIUS_SM, font=font(13),
             text_color=TEXT_PRIMARY)
    d.update(kw)
    return ctk.CTkEntry(parent, **d)

def combo(parent, values, **kw):
    d = dict(values=values, height=38, fg_color=SURFACE_MUTED, border_color=BORDER,
              button_color=ROUTE, button_hover_color=ROUTE_HOVER, corner_radius=RADIUS_SM,
              font=font(13), dropdown_font=font(13))
    d.update(kw)
    return ctk.CTkComboBox(parent, **d)

def primary_button(parent, **kw):
    """The beacon-colored call to action — one per screen, reserved for the main action."""
    d = dict(fg_color=BEACON, hover_color=BEACON_HOVER, text_color=INK,
              font=font(13, "bold"), corner_radius=RADIUS_SM, height=40)
    d.update(kw)
    return ctk.CTkButton(parent, **d)

def secondary_button(parent, **kw):
    d = dict(fg_color=ROUTE, hover_color=ROUTE_HOVER, text_color="#FFFFFF",
              font=font(13, "bold"), corner_radius=RADIUS_SM, height=40)
    d.update(kw)
    return ctk.CTkButton(parent, **d)

def ghost_button(parent, **kw):
    d = dict(fg_color="transparent", hover_color=CANVAS, text_color=TEXT_SECONDARY,
              border_width=1, border_color=BORDER, font=font(12, "bold"),
              corner_radius=RADIUS_SM, height=34)
    d.update(kw)
    return ctk.CTkButton(parent, **d)

def danger_button(parent, **kw):
    d = dict(fg_color=RED_SOFT, hover_color="#FECACA", text_color=RED,
              font=font(12, "bold"), corner_radius=RADIUS_SM, height=34)
    d.update(kw)
    return ctk.CTkButton(parent, **d)

def status_pill(parent, text, tone="teal"):
    """The signature element: every status/urgency/priority value in the app
    is shown this same way — a small rounded pill, never a bare colored word."""
    bg, fg = TONES.get(tone, TONES["teal"])
    pill = ctk.CTkFrame(parent, fg_color=bg, corner_radius=RADIUS_PILL)
    ctk.CTkLabel(pill, text=text, font=font(11, "bold"), text_color=fg).pack(padx=12, pady=4)
    return pill

def stat_card(parent, title, color=BEACON):
    """One of the metric cards on the dashboard. Returns (card_frame, value_label)
    so the caller can update value_label.configure(text=...) as data arrives."""
    c = card(parent)
    eyebrow(c, title, text_color=TEXT_MUTED).pack(anchor="w", padx=18, pady=(16, 6))
    value = ctk.CTkLabel(c, text="—", font=font(24, "bold"), text_color=color, anchor="w")
    value.pack(anchor="w", padx=18, pady=(0, 16))
    return c, value