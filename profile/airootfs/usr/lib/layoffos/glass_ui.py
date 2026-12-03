"""Shared macOS 27 (Golden Gate) Liquid Glass UI kit for Layoff OS PyQt6 apps."""
from __future__ import annotations

import configparser
import os
from pathlib import Path

from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, Qt
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


def _config_dir() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config"))


def read_theme_state() -> dict[str, object]:
    """Read Golden Gate Light/Dark mode, GlassOpacity (0-100), and ReduceTransparency."""
    kdeglobals = _config_dir() / "kdeglobals"
    cp = configparser.ConfigParser(interpolation=None)
    cp.optionxform = str
    dark = True
    opacity = 65
    reduce_trans = False
    if kdeglobals.is_file():
        try:
            cp.read(kdeglobals, encoding="utf-8")
            scheme = cp.get("General", "ColorScheme", fallback="MacTahoeLiquidKdeDark")
            dark = "dark" in scheme.lower()
            opacity = cp.getint("MacTahoeLiquidKde", "GlassOpacity", fallback=65)
            reduce_trans = cp.getboolean("MacTahoeLiquidKde", "ReduceTransparency", fallback=False)
        except (OSError, ValueError):
            pass
    return {
        "dark": dark,
        "opacity": max(0, min(100, opacity)),
        "reduce_transparency": reduce_trans,
    }


def palette_tokens(state: dict[str, object] | None = None) -> dict[str, str]:
    """Return RGBA/hex styling tokens calibrated to macOS 27 Golden Gate."""
    st = state or read_theme_state()
    dark = bool(st["dark"])
    reduce_t = bool(st["reduce_transparency"])
    op = int(st["opacity"])

    if reduce_t:
        bg_alpha = 252
        card_alpha = 255
    else:
        bg_alpha = int(165 + (op / 100.0) * 78)  # 165..243
        card_alpha = int(115 + (op / 100.0) * 95)

    if dark:
        return {
            "bg": f"rgba(24, 26, 33, {bg_alpha})",
            "bg_top": f"rgba(38, 41, 52, {bg_alpha})",
            "card": f"rgba(255, 255, 255, {max(14, int(card_alpha * 0.10))})",
            "card_border": "rgba(255, 255, 255, 42)",
            "rim": "rgba(255, 255, 255, 58)",
            "text": "#f5f5f7",
            "muted": "rgba(235, 235, 245, 165)",
            "accent": "#0a84ff",
            "accent_hover": "#409cff",
            "input_bg": "rgba(18, 20, 26, 175)",
            "btn_bg": "rgba(255, 255, 255, 24)",
            "btn_hover": "rgba(255, 255, 255, 38)",
        }
    return {
        "bg": f"rgba(244, 245, 249, {bg_alpha})",
        "bg_top": f"rgba(255, 255, 255, {bg_alpha})",
        "card": f"rgba(255, 255, 255, {min(245, int(card_alpha * 0.72))})",
        "card_border": "rgba(0, 0, 0, 26)",
        "rim": "rgba(255, 255, 255, 195)",
        "text": "#1d1d1f",
        "muted": "rgba(29, 29, 31, 165)",
        "accent": "#007aff",
        "accent_hover": "#288eff",
        "input_bg": "rgba(255, 255, 255, 200)",
        "btn_bg": "rgba(0, 0, 0, 14)",
        "btn_hover": "rgba(0, 0, 0, 24)",
    }


def apply_glass_stylesheet(widget: QWidget, state: dict[str, object] | None = None) -> dict[str, str]:
    t = palette_tokens(state)
    widget.setStyleSheet(
        f"""
        QWidget {{
            color: {t['text']};
            font-family: "SF Pro Text", "Inter", sans-serif;
        }}
        QLabel#TitleLabel {{
            font-size: 18px;
            font-weight: 700;
            color: {t['text']};
        }}
        QLabel#SubtitleLabel {{
            font-size: 12px;
            color: {t['muted']};
        }}
        QFrame#GlassCard {{
            background: {t['card']};
            border: 1px solid {t['card_border']};
            border-radius: 14px;
        }}
        QPushButton {{
            background: {t['btn_bg']};
            color: {t['text']};
            border: 1px solid {t['card_border']};
            border-radius: 10px;
            padding: 8px 14px;
            font-weight: 500;
        }}
        QPushButton:hover {{
            background: {t['btn_hover']};
        }}
        QPushButton#PrimaryButton {{
            background: {t['accent']};
            color: #ffffff;
            border: none;
            font-weight: 600;
        }}
        QPushButton#PrimaryButton:hover {{
            background: {t['accent_hover']};
        }}
        QLineEdit, QPlainTextEdit, QListWidget {{
            background: {t['input_bg']};
            color: {t['text']};
            border: 1px solid {t['card_border']};
            border-radius: 12px;
            padding: 8px 10px;
        }}
        QCheckBox {{
            spacing: 8px;
            color: {t['text']};
        }}
        QSlider::groove:horizontal {{
            height: 6px;
            border-radius: 3px;
            background: {t['card_border']};
        }}
        QSlider::sub-page:horizontal {{
            height: 6px;
            border-radius: 3px;
            background: {t['accent']};
        }}
        QSlider::handle:horizontal {{
            width: 18px;
            height: 18px;
            margin: -6px 0;
            border-radius: 9px;
            background: #ffffff;
            border: 1px solid rgba(0, 0, 0, 45);
        }}
        """
    )
    return t


class GlassWindow(QWidget):
    """Frameless/rounded Golden Gate frosted-glass window with specular rim and smooth fade-in."""

    def __init__(self, title: str = "Layoff OS", width: int = 480, height: int = 360, *, frameless: bool = False) -> None:
        super().__init__()
        self.setWindowTitle(title)
        if frameless:
            self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(width, height)
        self._state = read_theme_state()
        self._tokens = apply_glass_stylesheet(self, self._state)
        self._corner_radius = 18

        self._fade = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade.setDuration(180)
        self._fade.setStartValue(0.0)
        self._fade.setEndValue(1.0)
        self._fade.setEasingCurve(QEasingCurve.Type.OutCubic)

    def refresh_glass(self) -> None:
        self._state = read_theme_state()
        self._tokens = apply_glass_stylesheet(self, self._state)
        self.update()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._fade.start()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect.x(), rect.y(), rect.width(), rect.height(), self._corner_radius, self._corner_radius)

        dark = bool(self._state["dark"])
        reduce_t = bool(self._state["reduce_transparency"])
        op = int(self._state["opacity"])
        alpha = 252 if reduce_t else int(125 + (op / 100.0) * 70)

        grad = QLinearGradient(0, rect.top(), 0, rect.bottom())
        if dark:
            grad.setColorAt(0.0, QColor(36, 39, 49, alpha))
            grad.setColorAt(1.0, QColor(22, 24, 31, alpha))
            rim = QColor(255, 255, 255, 52)
        else:
            grad.setColorAt(0.0, QColor(255, 255, 255, alpha))
            grad.setColorAt(1.0, QColor(240, 242, 247, alpha))
            rim = QColor(255, 255, 255, 200)

        painter.fillPath(path, grad)
        painter.setPen(QPen(rim, 1.0))
        painter.drawPath(path)


def make_header(title_text: str, subtitle_text: str = "") -> QWidget:
    box = QWidget()
    v = QVBoxLayout(box)
    v.setContentsMargins(0, 0, 0, 0)
    v.setSpacing(2)
    title = QLabel(title_text)
    title.setObjectName("TitleLabel")
    title.setFont(QFont("SF Pro Display", 16, QFont.Weight.Bold))
    v.addWidget(title)
    if subtitle_text:
        sub = QLabel(subtitle_text)
        sub.setObjectName("SubtitleLabel")
        v.addWidget(sub)
    return box


def make_glass_card() -> tuple[QFrame, QVBoxLayout]:
    card = QFrame()
    card.setObjectName("GlassCard")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(14, 12, 14, 12)
    layout.setSpacing(8)
    return card, layout


def make_pill_row(buttons: list[tuple[str, object, bool]]) -> QHBoxLayout:
    row = QHBoxLayout()
    row.setSpacing(8)
    for label, cb, primary in buttons:
        btn = QPushButton(label)
        if primary:
            btn.setObjectName("PrimaryButton")
        btn.clicked.connect(cb)
        row.addWidget(btn)
    return row
