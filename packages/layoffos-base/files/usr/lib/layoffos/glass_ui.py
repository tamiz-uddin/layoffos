"""Shared Golden Gate Pure Liquid Glass UI kit for Layoff OS PyQt6 apps."""
from __future__ import annotations

import os
from pathlib import Path

from PyQt6.QtCore import QFileSystemWatcher, QPoint, QTimer, Qt
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from kconfig_io import read_ini


def set_desktop_name(app, desktop_id: str) -> None:
    """Associate a PyQt6 app with its .desktop ID for Wayland dock/taskbar icons."""
    try:
        app.setDesktopFileName(desktop_id)
    except Exception:
        pass


def _config_dir() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config"))


def read_theme_state() -> dict[str, object]:
    """Read Golden Gate Light/Dark mode, GlassOpacity (0-100), ReduceTransparency, and corner radius."""
    cfg = _config_dir()
    kdeglobals = cfg / "kdeglobals"
    kwinrc = cfg / "kwinrc"
    dark = True
    opacity = 65
    reduce_trans = False
    corner_radius = 18

    if kdeglobals.is_file():
        cp = read_ini(kdeglobals)
        try:
            opacity = cp.getint("MacTahoeLiquidKde", "GlassOpacity", fallback=65)
            reduce_trans = cp.getboolean("MacTahoeLiquidKde", "ReduceTransparency", fallback=False)
        except (OSError, ValueError):
            pass

    if kwinrc.is_file():
        kw = read_ini(kwinrc)
        try:
            corner_radius = kw.getint("Round-Corners", "Size", fallback=22)
        except (OSError, ValueError):
            pass

    return {
        "dark": dark,
        "opacity": max(0, min(100, opacity)),
        "reduce_transparency": reduce_trans,
        "corner_radius": max(8, min(32, corner_radius)),
    }


def palette_tokens(state: dict[str, object] | None = None) -> dict[str, str]:
    """Return RGBA/hex styling tokens calibrated to Golden Gate Liquid Glass."""
    st = state or read_theme_state()
    dark = bool(st["dark"])
    reduce_t = bool(st["reduce_transparency"])
    op = int(st["opacity"]) / 100.0

    if dark:
        card_alpha = 235 if reduce_t else int(14 + op * 14)       # subtle glass card, never murky
        input_alpha = 235 if reduce_t else int(65 + op * 55)
        btn_alpha = 42 if reduce_t else int(20 + op * 16)
        btn_hover_alpha = 62 if reduce_t else int(34 + op * 20)
        return {
            "card": f"rgba(36, 39, 49, {card_alpha})" if reduce_t else f"rgba(255, 255, 255, {card_alpha})",
            "card_border": "rgba(255, 255, 255, 34)",
            "rim": "rgba(255, 255, 255, 48)",
            "text": "#f5f5f7",
            "muted": "rgba(235, 235, 245, 175)",
            "accent": "#0a84ff",
            "accent_hover": "#409cff",
            "accent_disabled": "rgba(10, 132, 255, 95)",
            "input_bg": f"rgba(16, 18, 24, {input_alpha})",
            "btn_bg": f"rgba(255, 255, 255, {btn_alpha})",
            "btn_hover": f"rgba(255, 255, 255, {btn_hover_alpha})",
            "btn_disabled_text": "rgba(235, 235, 245, 90)",
            "selection": "rgba(10, 132, 255, 90)",
        }

    card_alpha = 248 if reduce_t else int(92 + op * 68)
    input_alpha = 245 if reduce_t else int(125 + op * 65)
    btn_alpha = 28 if reduce_t else int(14 + op * 12)
    btn_hover_alpha = 44 if reduce_t else int(26 + op * 16)
    return {
        "card": f"rgba(255, 255, 255, {card_alpha})",
        "card_border": "rgba(0, 0, 0, 24)",
        "rim": "rgba(255, 255, 255, 190)",
        "text": "#1d1d1f",
        "muted": "rgba(29, 29, 31, 160)",
        "accent": "#007aff",
        "accent_hover": "#288eff",
        "accent_disabled": "rgba(0, 122, 255, 95)",
        "input_bg": f"rgba(255, 255, 255, {input_alpha})",
        "btn_bg": f"rgba(0, 0, 0, {btn_alpha})",
        "btn_hover": f"rgba(0, 0, 0, {btn_hover_alpha})",
        "btn_disabled_text": "rgba(29, 29, 31, 90)",
        "selection": "rgba(0, 122, 255, 65)",
    }


def apply_glass_stylesheet(widget: QWidget, state: dict[str, object] | None = None) -> dict[str, str]:
    t = palette_tokens(state)
    widget.setStyleSheet(
        f"""
        QWidget {{
            color: {t['text']};
            font-family: "Inter", sans-serif;
            font-size: 13px;
        }}
        QWidget#HeaderBox, QLabel, QCheckBox {{
            background: transparent;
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
        QPushButton:disabled {{
            color: {t['btn_disabled_text']};
        }}
        QPushButton#PrimaryButton {{
            background: {t['accent']};
            color: #ffffff;
            border: 1px solid rgba(255, 255, 255, 35);
            font-weight: 600;
        }}
        QPushButton#PrimaryButton:hover {{
            background: {t['accent_hover']};
        }}
        QPushButton#PrimaryButton:disabled {{
            background: {t['accent_disabled']};
            color: rgba(255, 255, 255, 175);
        }}
        QLineEdit, QPlainTextEdit, QListWidget {{
            background: {t['input_bg']};
            color: {t['text']};
            border: 1px solid {t['card_border']};
            border-radius: 12px;
            padding: 8px 10px;
            selection-background-color: {t['selection']};
        }}
        QLineEdit:focus, QPlainTextEdit:focus, QListWidget:focus {{
            border: 1px solid {t['accent']};
        }}
        QListWidget::item {{
            padding: 6px 8px;
            border-radius: 8px;
        }}
        QListWidget::item:selected {{
            background: {t['selection']};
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
        QScrollBar:vertical {{
            background: transparent;
            width: 8px;
            margin: 4px 2px 4px 2px;
        }}
        QScrollBar::handle:vertical {{
            background: {t['card_border']};
            border-radius: 4px;
            min-height: 24px;
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0px;
        }}
        QScrollBar:horizontal {{
            background: transparent;
            height: 8px;
            margin: 2px 4px 2px 4px;
        }}
        QScrollBar::handle:horizontal {{
            background: {t['card_border']};
            border-radius: 4px;
            min-width: 24px;
        }}
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
            width: 0px;
        }}
        QMenu {{
            background: rgba(24, 27, 36, 238);
            color: {t['text']};
            border: 1px solid rgba(255, 255, 255, 42);
            border-radius: 12px;
            padding: 6px;
        }}
        QMenu::item {{
            padding: 6px 14px;
            border-radius: 7px;
        }}
        QMenu::item:selected {{
            background: rgba(216, 149, 95, 85);
        }}
        QToolTip {{
            background: rgba(22, 24, 33, 240);
            color: {t['text']};
            border: 1px solid rgba(242, 196, 141, 70);
            border-radius: 8px;
            padding: 5px 8px;
        }}
        QTabWidget::pane {{
            border: 1px solid {t['card_border']};
            border-radius: 14px;
            background: {t['card']};
            top: -1px;
        }}
        QTabBar::tab {{
            background: transparent;
            color: {t['muted']};
            padding: 8px 16px;
            margin-right: 4px;
            border-top-left-radius: 10px;
            border-top-right-radius: 10px;
            font-weight: 500;
        }}
        QTabBar::tab:hover {{
            color: {t['text']};
            background: rgba(255, 255, 255, 16);
        }}
        QTabBar::tab:selected {{
            color: #f2c48d;
            background: rgba(216, 149, 95, 38);
            border: 1px solid rgba(242, 196, 141, 72);
            border-bottom: none;
            font-weight: 600;
        }}
        QComboBox {{
            background: {t['input_bg']};
            color: {t['text']};
            border: 1px solid {t['card_border']};
            border-radius: 10px;
            padding: 6px 10px;
        }}
        QComboBox:focus {{
            border: 1px solid {t['accent']};
        }}
        QProgressBar {{
            background: rgba(255, 255, 255, 20);
            border: none;
            border-radius: 4px;
            height: 6px;
            text-align: center;
        }}
        QProgressBar::chunk {{
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #d8955f, stop:1 #f2c48d);
            border-radius: 4px;
        }}
        QPushButton#CopperButton {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #f2c48d, stop:1 #d8955f);
            color: #1a0f07;
            border: 1px solid rgba(255, 255, 255, 70);
            font-weight: 700;
        }}
        QPushButton#CopperButton:hover {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #f8d4a7, stop:1 #e1a16d);
        }}
        QLabel#CopperPill {{
            background: rgba(216, 149, 95, 42);
            color: #f2c48d;
            border: 1px solid rgba(242, 196, 141, 88);
            border-radius: 11px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: 700;
        }}
        """
    )
    return t


class GlassWindow(QWidget):
    """Pure single-layer Golden Gate Liquid Glass window with live theme sync.

    - Decorated windows (`frameless=False`) let KWin's `Effect-liquidglass`, Aurorae v2,
      and `KDE-Rounded-Corners` own the outer geometry and backdrop blur, filling the
      client rect edge-to-edge with a pure translucent tint so there is NEVER a double-glass
      or inner-rounded-box artifact.
    - Frameless overlays (`frameless=True`) match KWin's corner radius cleanly with a
      single specular rim and optional mouse dragging.
    """

    def __init__(
        self,
        title: str = "Layoff OS",
        width: int = 480,
        height: int = 360,
        *,
        frameless: bool = False,
        accent_rim: bool = False,
        draggable: bool = False,
    ) -> None:
        super().__init__()
        self._frameless = frameless
        self._accent_rim = accent_rim
        self._draggable = draggable or frameless
        self._drag_offset: QPoint | None = None
        self._cached_path_key: tuple[int, int, int] | None = None
        self._cached_path: QPainterPath | None = None

        self.setWindowTitle(title)
        if frameless:
            self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.resize(width, height)

        self._state = read_theme_state()
        self._corner_radius = int(self._state["corner_radius"])
        self._tokens = apply_glass_stylesheet(self, self._state)

        # Live theme & opacity watcher (handles atomic KConfig renames via directory watch)
        self._sync_timer = QTimer(self)
        self._sync_timer.setSingleShot(True)
        self._sync_timer.setInterval(120)
        self._sync_timer.timeout.connect(self.refresh_glass)

        self._watcher = QFileSystemWatcher(self)
        self._watch_config_files()
        self._watcher.fileChanged.connect(self._on_config_changed)
        self._watcher.directoryChanged.connect(self._on_config_changed)

    def _watch_config_files(self) -> None:
        cfg = _config_dir()
        if cfg.is_dir() and str(cfg) not in self._watcher.directories():
            self._watcher.addPath(str(cfg))
        for name in ("kdeglobals", "kwinrc"):
            p = cfg / name
            if p.is_file() and str(p) not in self._watcher.files():
                self._watcher.addPath(str(p))

    def _on_config_changed(self, _path: str) -> None:
        self._watch_config_files()
        self._sync_timer.start()

    def refresh_glass(self) -> None:
        new_state = read_theme_state()
        if new_state == self._state:
            return
        self._state = new_state
        self._corner_radius = int(self._state["corner_radius"])
        self._tokens = apply_glass_stylesheet(self, self._state)
        self.on_theme_changed(self._state)
        self.update()

    def on_theme_changed(self, state: dict[str, object]) -> None:
        """Hook for subclasses to react when Light/Dark, opacity, or corner radius changes."""

    def closeEvent(self, event) -> None:
        self._sync_timer.stop()
        super().closeEvent(event)

    def mousePressEvent(self, event) -> None:
        if self._draggable and event.button() == Qt.MouseButton.LeftButton:
            handle = self.windowHandle()
            if handle is not None and handle.startSystemMove():
                event.accept()
                return
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._draggable and self._drag_offset is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if self._drag_offset is not None:
            self._drag_offset = None
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def _rounded_path(self, width: int, height: int, radius: int) -> QPainterPath:
        key = (width, height, radius)
        if self._cached_path is None or self._cached_path_key != key:
            path = QPainterPath()
            path.addRoundedRect(1.0, 1.0, float(max(0, width - 2)), float(max(0, height - 2)), float(radius), float(radius))
            self._cached_path = path
            self._cached_path_key = key
        return self._cached_path

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        dark = bool(self._state["dark"])
        reduce_t = bool(self._state["reduce_transparency"])
        op = int(self._state["opacity"]) / 100.0

        if self._frameless:
            # Frameless overlay: single clean rounded glass sheet matching KWin's corner radius
            rect = self.rect()
            path = self._rounded_path(rect.width(), rect.height(), self._corner_radius)
            if reduce_t:
                alpha = 248
            else:
                alpha = int(118 + op * 68) if dark else int(152 + op * 64)

            grad = QLinearGradient(0, rect.top(), 0, rect.bottom())
            if dark:
                grad.setColorAt(0.0, QColor(34, 37, 46, alpha))
                grad.setColorAt(1.0, QColor(20, 22, 29, alpha))
            else:
                grad.setColorAt(0.0, QColor(255, 255, 255, alpha))
                grad.setColorAt(1.0, QColor(242, 244, 248, alpha))

            painter.fillPath(path, grad)

            if self._accent_rim:
                edge = QLinearGradient(rect.left(), rect.top(), rect.right(), rect.bottom())
                edge.setColorAt(0.0, QColor(242, 196, 141, 155))
                edge.setColorAt(0.45, QColor(216, 149, 95, 115))
                edge.setColorAt(1.0, QColor(10, 132, 255, 145))
                painter.setPen(QPen(edge, 1.4))
            else:
                rim = QColor(255, 255, 255, 52) if dark else QColor(255, 255, 255, 195)
                painter.setPen(QPen(rim, 1.0))
            painter.drawPath(path)
            return

        # Decorated window: edge-to-edge pure glass tint (KWin owns corners, blur & rim)
        rect = self.rect()
        if reduce_t:
            alpha = 248
        else:
            alpha = int(38 + op * 78) if dark else int(58 + op * 96)

        grad = QLinearGradient(0, rect.top(), 0, rect.bottom())
        if dark:
            grad.setColorAt(0.0, QColor(30, 33, 42, alpha))
            grad.setColorAt(1.0, QColor(20, 22, 29, alpha))
        else:
            grad.setColorAt(0.0, QColor(252, 253, 255, alpha))
            grad.setColorAt(1.0, QColor(240, 242, 247, alpha))

        painter.fillRect(rect, grad)
        if dark and not reduce_t:
            painter.setPen(QPen(QColor(255, 255, 255, 24), 1.0))
            painter.drawLine(rect.left() + 16, rect.top() + 1, rect.right() - 16, rect.top() + 1)


def make_header(title_text: str, subtitle_text: str = "") -> QWidget:
    box = QWidget()
    box.setObjectName("HeaderBox")
    v = QVBoxLayout(box)
    v.setContentsMargins(0, 0, 0, 0)
    v.setSpacing(2)
    title = QLabel(title_text)
    title.setObjectName("TitleLabel")
    title.setFont(QFont("Inter Display", 16, QFont.Weight.Bold))
    v.addWidget(title)
    if subtitle_text:
        sub = QLabel(subtitle_text)
        sub.setObjectName("SubtitleLabel")
        sub.setWordWrap(True)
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
