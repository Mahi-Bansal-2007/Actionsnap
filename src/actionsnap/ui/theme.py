"""Google Material Design 3 (M3) theme system seeded from ActionSnap's logo (#5A85D7).

Follows Material 3 tonal surface container hierarchy, HCT-derived semantic color roles,
shape radii scale, and type scale adapted for Windows 10/11 PySide6 desktop rendering.
"""

from __future__ import annotations

from dataclasses import dataclass

from actionsnap.core.win32_utils import get_system_prefers_dark
from actionsnap.models.settings import ThemeMode


@dataclass(frozen=True, slots=True)
class M3Palette:
    """Material Design 3 color roles + semantic tokens for ActionSnap cards."""

    is_dark: bool

    # Brand / Accent roles (seeded from #5A85D7)
    primary: str
    on_primary: str
    primary_container: str
    on_primary_container: str
    primary_hover: str

    secondary: str
    on_secondary: str
    secondary_container: str
    on_secondary_container: str

    tertiary: str
    on_tertiary: str
    tertiary_container: str
    on_tertiary_container: str

    # Error & Risk roles
    error: str
    on_error: str
    error_container: str
    on_error_container: str

    # Semantic M3-harmonized roles (Warning / Success / Info)
    warning: str
    warning_container: str
    on_warning_container: str
    success: str
    success_container: str
    on_success_container: str

    # Tonal Surface & Container roles (M3 elevation without heavy shadows)
    surface: str
    surface_dim: str
    surface_bright: str
    surface_container_lowest: str
    surface_container_low: str
    surface_container: str
    surface_container_high: str
    surface_container_highest: str

    # Content & Border roles
    on_surface: str
    on_surface_variant: str
    outline: str
    outline_variant: str
    scrim: str

    # Skeleton shimmer tones
    skeleton_base: str
    skeleton_highlight: str


LIGHT_PALETTE = M3Palette(
    is_dark=False,
    # Primary (#5A85D7 tonal family)
    primary="#3761B2",
    on_primary="#FFFFFF",
    primary_container="#DAE3FF",
    on_primary_container="#001B4A",
    primary_hover="#2D5299",
    # Secondary (slate blue-gray)
    secondary="#565F72",
    on_secondary="#FFFFFF",
    secondary_container="#DAE2F9",
    on_secondary_container="#131C2C",
    # Tertiary (harmonized indigo-plum)
    tertiary="#6E5676",
    on_tertiary="#FFFFFF",
    tertiary_container="#F8D8FF",
    on_tertiary_container="#271430",
    # Error / High severity
    error="#B3261E",
    on_error="#FFFFFF",
    error_container="#F9DEDC",
    on_error_container="#410E0B",
    # Warning / Medium severity (M3 amber-ochre harmonized)
    warning="#8C5000",
    warning_container="#FFEBCD",
    on_warning_container="#311B00",
    # Success / Checklist done & Low risk (M3 tonal green)
    success="#1B6D38",
    success_container="#D5F2DB",
    on_success_container="#00210C",
    # Surfaces (clean cool-neutral M3 containers)
    surface="#F9F9FE",
    surface_dim="#D9DAE0",
    surface_bright="#F9F9FE",
    surface_container_lowest="#FFFFFF",
    surface_container_low="#F3F3F9",
    surface_container="#EDEDFA",
    surface_container_high="#E7E8F3",
    surface_container_highest="#E1E2ED",
    # Content & Outlines
    on_surface="#1A1B20",
    on_surface_variant="#44474F",
    outline="#747780",
    outline_variant="#C4C6D0",
    scrim="#000000",
    skeleton_base="#E6E8F2",
    skeleton_highlight="#F4F5FC",
)

DARK_PALETTE = M3Palette(
    is_dark=True,
    # Primary (#5A85D7 lifted for dark mode contrast)
    primary="#B1C6FF",
    on_primary="#0B2E6E",
    primary_container="#1F4896",
    on_primary_container="#DAE3FF",
    primary_hover="#C5D5FF",
    # Secondary
    secondary="#BEC6DC",
    on_secondary="#283041",
    secondary_container="#3E4759",
    on_secondary_container="#DAE2F9",
    # Tertiary
    tertiary="#DABDE2",
    on_tertiary="#3D2846",
    tertiary_container="#553F5D",
    on_tertiary_container="#F8D8FF",
    # Error / High severity
    error="#F2B8B5",
    on_error="#601410",
    error_container="#8C1D18",
    on_error_container="#F9DEDC",
    # Warning / Medium severity
    warning="#FFB95C",
    warning_container="#5B3500",
    on_warning_container="#FFE0B5",
    # Success
    success="#8BD89D",
    success_container="#0F5227",
    on_success_container="#C4F5CD",
    # Surfaces (authentic M3 dark tonal ladder)
    surface="#111318",
    surface_dim="#111318",
    surface_bright="#37393E",
    surface_container_lowest="#0C0E13",
    surface_container_low="#191C22",
    surface_container="#1E2027",
    surface_container_high="#282A31",
    surface_container_highest="#33353D",
    # Content & Outlines
    on_surface="#E2E2E9",
    on_surface_variant="#C4C6D0",
    outline="#8E9099",
    outline_variant="#44474F",
    scrim="#000000",
    skeleton_base="#272A33",
    skeleton_highlight="#343844",
)

# Material 3 Shape Scale (px)
RADIUS_XS = 4
RADIUS_SM = 8
RADIUS_MD = 12
RADIUS_LG = 16
RADIUS_XL = 24
RADIUS_FULL = 999

FONT_FAMILY = '"Segoe UI Variable Text", "Segoe UI", "Inter", system-ui, sans-serif'


def resolve_palette(theme_mode: ThemeMode) -> M3Palette:
    """Resolve light/dark/system preference into a concrete M3Palette."""
    if theme_mode == "dark":
        return DARK_PALETTE
    if theme_mode == "light":
        return LIGHT_PALETTE
    return DARK_PALETTE if get_system_prefers_dark() else LIGHT_PALETTE


def build_qss(p: M3Palette) -> str:
    """Generate the Material Design 3 QSS stylesheet for all ActionSnap windows."""
    return f"""
/* ── Base & Typography ─────────────────────────────────────────────── */
QWidget {{
    font-family: {FONT_FAMILY};
    font-size: 13px;
    color: {p.on_surface};
}}

QToolTip {{
    background-color: {p.on_surface};
    color: {p.surface};
    border: none;
    border-radius: {RADIUS_SM}px;
    padding: 6px 10px;
    font-size: 12px;
}}

/* ── Floating Mini-Pill ────────────────────────────────────────────── */
QFrame#FloatingPill {{
    background-color: {p.surface_container_high};
    border: 1px solid {p.outline_variant};
    border-radius: 25px;
    min-height: 48px;
}}

QFrame#FloatingPill[dragHover="true"] {{
    background-color: {p.primary_container};
    border: 2px dashed {p.primary};
}}

QPushButton#PillPrimaryBtn {{
    background-color: {p.primary};
    color: {p.on_primary};
    border: none;
    border-radius: 17px;
    padding: 0px 15px;
    min-height: 34px;
    max-height: 34px;
    font-size: 13px;
    font-weight: 600;
}}

QPushButton#PillPrimaryBtn:hover {{
    background-color: {p.primary_hover};
}}

QPushButton#PillPrimaryBtn:focus-visible {{
    border: 2px solid {p.primary_container};
}}

QPushButton#PillIconBtn {{
    background-color: transparent;
    color: {p.on_surface_variant};
    border: none;
    border-radius: 17px;
    min-width: 34px;
    max-width: 34px;
    min-height: 34px;
    max-height: 34px;
    font-size: 14px;
    font-weight: 600;
}}

QPushButton#PillIconBtn:hover {{
    background-color: {p.surface_container_highest};
    color: {p.on_surface};
}}

/* ── Main Panel / Dialog Surfaces ──────────────────────────────────── */
QWidget#ResultPanelRoot, QDialog#SettingsDialogRoot {{
    background-color: {p.surface};
    color: {p.on_surface};
}}

QFrame#PanelSurface {{
    background-color: {p.surface};
    border: 1px solid {p.outline_variant};
    border-radius: 24px;
}}

QFrame#M3Card {{
    background-color: {p.surface_container_low};
    border: 1px solid {p.outline_variant};
    border-radius: {RADIUS_LG}px;
}}

QFrame#M3CardPrimary {{
    background-color: {p.surface_container_lowest};
    border: 1px solid {p.outline_variant};
    border-radius: {RADIUS_LG}px;
}}

QFrame#M3CardWarning {{
    background-color: {p.warning_container};
    border: 1px solid {p.warning};
    border-radius: {RADIUS_LG}px;
}}

QFrame#M3CardError {{
    background-color: {p.error_container};
    border: 1px solid {p.error};
    border-radius: {RADIUS_LG}px;
}}

QFrame#M3CardSuccess {{
    background-color: {p.success_container};
    border: 1px solid {p.success};
    border-radius: {RADIUS_LG}px;
}}

QFrame#M3DisclaimerBanner {{
    background-color: {p.secondary_container};
    border: none;
    border-radius: {RADIUS_MD}px;
}}

QFrame#M3Divider {{
    background-color: {p.outline_variant};
    max-height: 1px;
    min-height: 1px;
    border: none;
}}

/* ── Typography Labels ─────────────────────────────────────────────── */
QLabel#TitleLarge {{
    font-size: 18px;
    font-weight: 700;
    color: {p.on_surface};
}}

QLabel#TitleMedium {{
    font-size: 14px;
    font-weight: 700;
    color: {p.on_surface};
}}

QLabel#SectionTitle {{
    font-size: 12px;
    font-weight: 700;
    color: {p.primary};
    letter-spacing: 0.4px;
}}

QLabel#SectionTitleRisk {{
    font-size: 12px;
    font-weight: 700;
    color: {p.error};
    letter-spacing: 0.4px;
}}

QLabel#SectionTitleAction {{
    font-size: 12px;
    font-weight: 700;
    color: {p.success};
    letter-spacing: 0.4px;
}}

QLabel#BodyText {{
    font-size: 13px;
    color: {p.on_surface};
}}

QLabel#BodyMuted {{
    font-size: 12px;
    color: {p.on_surface_variant};
}}

QLabel#DisclaimerText {{
    font-size: 12px;
    color: {p.on_secondary_container};
}}

QLabel#FieldLabel {{
    font-size: 12px;
    font-weight: 600;
    color: {p.on_surface_variant};
}}

QLabel#FieldError {{
    font-size: 12px;
    color: {p.error};
}}

QLabel#KbdHint {{
    background-color: {p.surface_container_highest};
    color: {p.on_surface_variant};
    border: 1px solid {p.outline_variant};
    border-radius: 5px;
    padding: 1px 5px;
    font-size: 11px;
    font-weight: 600;
}}

/* ── M3 Chips & Badges ─────────────────────────────────────────────── */
QLabel#CategoryChip {{
    background-color: {p.primary_container};
    color: {p.on_primary_container};
    border: none;
    border-radius: {RADIUS_SM}px;
    padding: 3px 9px;
    font-size: 11px;
    font-weight: 700;
}}

QLabel#MetaChip {{
    background-color: {p.surface_container_high};
    color: {p.on_surface_variant};
    border: none;
    border-radius: {RADIUS_SM}px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 600;
}}

QLabel#SeverityHigh {{
    background-color: {p.error_container};
    color: {p.on_error_container};
    border-radius: 6px;
    padding: 2px 7px;
    font-size: 10px;
    font-weight: 700;
}}

QLabel#SeverityMedium {{
    background-color: {p.warning_container};
    color: {p.on_warning_container};
    border-radius: 6px;
    padding: 2px 7px;
    font-size: 10px;
    font-weight: 700;
}}

QLabel#SeverityLow {{
    background-color: {p.secondary_container};
    color: {p.on_secondary_container};
    border-radius: 6px;
    padding: 2px 7px;
    font-size: 10px;
    font-weight: 700;
}}

QLabel#ValueBadge {{
    background-color: {p.surface_container_highest};
    color: {p.on_surface};
    border-radius: 6px;
    padding: 2px 7px;
    font-size: 11px;
    font-weight: 700;
}}

/* ── M3 Buttons (Filled / Tonal / Outlined / Text / Icon) ──────────── */
QPushButton#M3FilledBtn {{
    background-color: {p.primary};
    color: {p.on_primary};
    border: none;
    border-radius: 18px;
    padding: 0px 18px;
    min-height: 36px;
    font-size: 13px;
    font-weight: 600;
}}

QPushButton#M3FilledBtn:hover {{
    background-color: {p.primary_hover};
}}

QPushButton#M3FilledBtn:disabled {{
    background-color: {p.surface_container_highest};
    color: {p.outline};
}}

QPushButton#M3TonalBtn {{
    background-color: {p.secondary_container};
    color: {p.on_secondary_container};
    border: none;
    border-radius: 17px;
    padding: 0px 15px;
    min-height: 34px;
    font-size: 12px;
    font-weight: 600;
}}

QPushButton#M3TonalBtn:hover {{
    background-color: {p.primary_container};
    color: {p.on_primary_container};
}}

QPushButton#M3OutlinedBtn {{
    background-color: transparent;
    color: {p.primary};
    border: 1px solid {p.outline};
    border-radius: 17px;
    padding: 0px 15px;
    min-height: 34px;
    font-size: 12px;
    font-weight: 600;
}}

QPushButton#M3OutlinedBtn:hover {{
    background-color: {p.primary_container};
    color: {p.on_primary_container};
    border-color: {p.primary};
}}

QPushButton#M3TextBtn {{
    background-color: transparent;
    color: {p.primary};
    border: none;
    border-radius: 15px;
    padding: 0px 10px;
    min-height: 30px;
    font-size: 12px;
    font-weight: 600;
}}

QPushButton#M3TextBtn:hover {{
    background-color: {p.surface_container_high};
}}

QPushButton#M3IconBtn {{
    background-color: transparent;
    color: {p.on_surface_variant};
    border: none;
    border-radius: 16px;
    min-width: 32px;
    max-width: 32px;
    min-height: 32px;
    max-height: 32px;
    font-size: 14px;
    font-weight: 600;
}}

QPushButton#M3IconBtn:hover {{
    background-color: {p.surface_container_high};
    color: {p.on_surface};
}}

QPushButton#M3IconBtn:focus-visible,
QPushButton#M3FilledBtn:focus-visible,
QPushButton#M3TonalBtn:focus-visible,
QPushButton#M3OutlinedBtn:focus-visible {{
    border: 2px solid {p.primary};
}}

/* ── M3 Inputs & Selectors ─────────────────────────────────────────── */
QLineEdit, QComboBox {{
    background-color: {p.surface_container_lowest};
    color: {p.on_surface};
    border: 1px solid {p.outline};
    border-radius: {RADIUS_MD}px;
    padding: 7px 11px;
    font-size: 13px;
    selection-background-color: {p.primary_container};
    selection-color: {p.on_primary_container};
}}

QLineEdit:focus, QComboBox:focus {{
    border: 2px solid {p.primary};
    padding: 6px 10px;
}}

QLineEdit[error="true"] {{
    border: 2px solid {p.error};
    padding: 6px 10px;
}}

QComboBox::drop-down {{
    border: none;
    width: 24px;
}}

QComboBox QAbstractItemView {{
    background-color: {p.surface_container_high};
    color: {p.on_surface};
    border: 1px solid {p.outline_variant};
    border-radius: {RADIUS_MD}px;
    padding: 4px;
    selection-background-color: {p.primary_container};
    selection-color: {p.on_primary_container};
    outline: none;
}}

/* ── M3 Checkboxes (Interactive Checklist) ─────────────────────────── */
QCheckBox#M3ChecklistBox {{
    spacing: 0px;
    font-size: 13px;
    color: {p.on_surface};
    padding: 2px 0px;
}}

QCheckBox#M3ChecklistBox::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 5px;
    border: 2px solid {p.outline};
    background-color: {p.surface_container_lowest};
}}

QCheckBox#M3ChecklistBox::indicator:hover {{
    border-color: {p.primary};
}}

QCheckBox#M3ChecklistBox::indicator:checked {{
    background-color: {p.success};
    border-color: {p.success};
}}

QLabel#ChecklistStepLabel {{
    font-size: 13px;
    color: {p.on_surface};
}}

QLabel#ChecklistStepLabel[checked="true"] {{
    color: {p.on_surface_variant};
}}

/* ── M3 Linear Progress Bar ────────────────────────────────────────── */
QProgressBar#M3Progress {{
    background-color: {p.surface_container_highest};
    border: none;
    border-radius: 3px;
    min-height: 6px;
    max-height: 6px;
    text-align: center;
}}

QProgressBar#M3Progress::chunk {{
    background-color: {p.success};
    border-radius: 3px;
}}

QProgressBar#M3LoadingBar {{
    background-color: {p.primary_container};
    border: none;
    border-radius: 2px;
    min-height: 4px;
    max-height: 4px;
}}

QProgressBar#M3LoadingBar::chunk {{
    background-color: {p.primary};
    border-radius: 2px;
}}

/* ── Toast / Snackbar (M3 Inverse Surface) ─────────────────────────── */
QFrame#M3Snackbar {{
    background-color: {p.on_surface};
    color: {p.surface};
    border: none;
    border-radius: {RADIUS_MD}px;
}}

QLabel#M3SnackbarText {{
    color: {p.surface};
    font-size: 12px;
    font-weight: 500;
}}

QPushButton#M3SnackbarAction {{
    background-color: transparent;
    color: {p.primary_container};
    border: none;
    font-size: 12px;
    font-weight: 700;
    padding: 4px 8px;
}}

/* ── Scroll Area & Minimal M3 Scrollbars ───────────────────────────── */
QScrollArea {{
    background: transparent;
    border: none;
}}

QScrollArea > QWidget > QWidget {{
    background: transparent;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 2px 0px;
}}

QScrollBar::handle:vertical {{
    background: {p.outline_variant};
    border-radius: 4px;
    min-height: 28px;
}}

QScrollBar::handle:vertical:hover {{
    background: {p.outline};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}

/* ── Segmented Toggle / Theme Buttons ──────────────────────────────── */
QPushButton#M3SegmentBtn {{
    background-color: transparent;
    color: {p.on_surface_variant};
    border: 1px solid {p.outline_variant};
    border-radius: 16px;
    padding: 0px 14px;
    min-height: 32px;
    font-size: 12px;
    font-weight: 600;
}}

QPushButton#M3SegmentBtn:checked {{
    background-color: {p.secondary_container};
    color: {p.on_secondary_container};
    border-color: {p.primary};
}}
"""
