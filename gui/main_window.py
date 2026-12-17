"""Графический интерфейс SupportBot AI на PyQt6 (вкладки: Диалог, Настройки, Аналитика)."""
import json
import os
import sys
from pathlib import Path

from core.bot_core import SupportBotCore

try:
    from PyQt6.QtCore import QTimer
    from PyQt6.QtWidgets import (
        QApplication,
        QComboBox,
        QDoubleSpinBox,
        QFormLayout,
        QFrame,
        QGridLayout,
        QGroupBox,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QMainWindow,
        QPushButton,
        QPlainTextEdit,
        QTabWidget,
        QTextEdit,
        QVBoxLayout,
        QWidget,
    )
    HAS_PYQT6 = True
except ImportError:
    HAS_PYQT6 = False


_APP_STYLESHEET = """
QMainWindow, QWidget#BackdropRoot {
    background: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 1,
        stop: 0 #0c1324,
        stop: 0.55 #121d33,
        stop: 1 #17192e
    );
    color: #f1f5f9;
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", sans-serif;
    font-size: 13px;
}
QWidget {
    background-color: transparent;
    color: #f1f5f9;
}
QTabWidget::pane {
    background-color: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 14px;
    margin-top: 6px;
}
QTabBar::tab {
    background-color: rgba(255, 255, 255, 0.04);
    color: rgba(226, 232, 240, 0.72);
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-radius: 10px;
    padding: 8px 16px;
    margin-right: 6px;
    font-weight: 600;
}
QTabBar::tab:selected {
    background-color: rgba(255, 255, 255, 0.16);
    color: #ffffff;
    border: 1px solid rgba(255, 255, 255, 0.28);
}
QTabBar::tab:hover:!selected {
    background-color: rgba(255, 255, 255, 0.09);
    color: #ffffff;
}
QFrame#TopBar, QFrame#KpiCard {
    background-color: rgba(255, 255, 255, 0.07);
    border: 1px solid rgba(255, 255, 255, 0.15);
    border-radius: 14px;
}
QFrame#ToastBanner {
    background-color: rgba(15, 23, 42, 0.92);
    border: 1px solid rgba(147, 197, 253, 0.42);
    border-radius: 12px;
}
QLabel#ToastText {
    color: #f8fafc;
    font-size: 13px;
    font-weight: 600;
}
QLabel#AppTitle {
    font-size: 17px;
    font-weight: 700;
    color: #ffffff;
}
QLabel#StatusBadge {
    background-color: rgba(255, 255, 255, 0.08);
    color: #e2e8f0;
    border: 1px solid rgba(255, 255, 255, 0.16);
    border-radius: 10px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 500;
}
QLabel#KpiValue {
    font-size: 18px;
    font-weight: 700;
    color: #93c5fd;
}
QLabel#KpiTitle {
    font-size: 11px;
    color: rgba(226, 232, 240, 0.68);
}
QTextEdit, QPlainTextEdit {
    background-color: rgba(9, 13, 24, 0.50);
    color: #f8fafc;
    border: 1px solid rgba(255, 255, 255, 0.13);
    border-radius: 12px;
    padding: 10px;
    selection-background-color: rgba(59, 130, 246, 0.45);
}
QLineEdit, QComboBox, QDoubleSpinBox {
    background-color: rgba(10, 15, 28, 0.58);
    color: #ffffff;
    border: 1px solid rgba(255, 255, 255, 0.16);
    border-radius: 10px;
    padding: 7px 11px;
    min-height: 20px;
}
QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border: 1px solid rgba(147, 197, 253, 0.65);
}
QPushButton {
    background-color: rgba(255, 255, 255, 0.09);
    color: #f8fafc;
    border: 1px solid rgba(255, 255, 255, 0.16);
    border-radius: 10px;
    padding: 7px 14px;
    font-weight: 600;
}
QPushButton:hover {
    background-color: rgba(255, 255, 255, 0.15);
    border: 1px solid rgba(255, 255, 255, 0.26);
}
QPushButton#PrimaryBtn {
    background-color: rgba(59, 130, 246, 0.65);
    color: #ffffff;
    border: 1px solid rgba(147, 197, 253, 0.45);
}
QPushButton#PrimaryBtn:hover {
    background-color: rgba(59, 130, 246, 0.80);
}
QPushButton#PositiveBtn {
    background-color: rgba(34, 197, 94, 0.18);
    color: #dcfce7;
    border: 1px solid rgba(74, 222, 128, 0.35);
}
QPushButton#PositiveBtn:hover {
    background-color: rgba(34, 197, 94, 0.28);
}
QPushButton#NegativeBtn {
    background-color: rgba(239, 68, 68, 0.18);
    color: #fee2e2;
    border: 1px solid rgba(248, 113, 113, 0.35);
}
QPushButton#NegativeBtn:hover {
    background-color: rgba(239, 68, 68, 0.28);
}
QGroupBox {
    background-color: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 12px;
    margin-top: 12px;
    padding: 14px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 6px;
    color: #e2e8f0;
}
"""


def _configure_qt_plugin_path_if_needed() -> None:
    """Подставляет путь к плагинам PyQt6 на macOS/Linux, если переменная ещё не задана."""
    if os.environ.get("QT_QPA_PLATFORM_PLUGIN_PATH"):
        return
    try:
        import PyQt6
        base = Path(PyQt6.__file__).resolve().parent
        candidates = [
            base / "Qt6" / "plugins" / "platforms",
            base / "Qt" / "plugins" / "platforms",
        ]
        for c in candidates:
            if c.is_dir():
                os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = str(c)
                break
    except Exception:
        pass


if HAS_PYQT6:

    class ToastNotification(QFrame):
        """Неблокирующее уведомление внутри окна, которое само скрывается."""

        def __init__(self, parent: QWidget) -> None:
            super().__init__(parent)
            self.setObjectName("ToastBanner")
            lay = QHBoxLayout(self)
            lay.setContentsMargins(14, 10, 14, 10)
            self.lbl = QLabel("")
            self.lbl.setObjectName("ToastText")
            lay.addWidget(self.lbl)

            self._timer = QTimer(self)
            self._timer.setSingleShot(True)
            self._timer.timeout.connect(self.hide)
            self.hide()

        def show_toast(self, text: str, duration_ms: int = 2400) -> None:
            self.lbl.setText(text)
            self.adjustSize()
            self._reposition()
            self.show()
            self.raise_()
            self._timer.start(duration_ms)

        def _reposition(self) -> None:
            if not self.parentWidget():
                return
            pw = self.parentWidget().width()
            ph = self.parentWidget().height()
            x = max(16, pw - self.width() - 24)
            y = max(16, ph - self.height() - 24)
            self.move(x, y)

    class SupportBotWindow(QMainWindow):
        def __init__(self, core: SupportBotCore) -> None:
            super().__init__()
            self.core = core
            self.setWindowTitle("SupportBot AI")
            self.resize(980, 660)
            self.setStyleSheet(_APP_STYLESHEET)
            self._build_ui()
            self.toast = ToastNotification(self.centralWidget())
            self._refresh_analytics()

        def resizeEvent(self, event) -> None:
            super().resizeEvent(event)
            if hasattr(self, "toast") and self.toast.isVisible():
                self.toast._reposition()

        def _make_kpi_card(self, title: str, initial_val: str) -> tuple[QFrame, QLabel]:
            card = QFrame()
            card.setObjectName("KpiCard")
            lay = QVBoxLayout(card)
            lay.setContentsMargins(14, 10, 14, 10)
            lay.setSpacing(3)
            lbl_t = QLabel(title)
            lbl_t.setObjectName("KpiTitle")
            lbl_v = QLabel(initial_val)
            lbl_v.setObjectName("KpiValue")
            lay.addWidget(lbl_t)
            lay.addWidget(lbl_v)
            return card, lbl_v

        def _build_ui(self) -> None:
            root = QWidget()
            root.setObjectName("BackdropRoot")
            self.setCentralWidget(root)
            main_lay = QVBoxLayout(root)
            main_lay.setContentsMargins(16, 16, 16, 16)
            main_lay.setSpacing(12)

            top_bar = QFrame()
            top_bar.setObjectName("TopBar")
            h_lay = QHBoxLayout(top_bar)
            h_lay.setContentsMargins(16, 12, 16, 12)

            title_lbl = QLabel("SupportBot AI")
            title_lbl.setObjectName("AppTitle")
            h_lay.addWidget(title_lbl)
            h_lay.addStretch()

            self.lbl_status = QLabel("Готов • 0.0000 с")
            self.lbl_status.setObjectName("StatusBadge")
            h_lay.addWidget(self.lbl_status)
            main_lay.addWidget(top_bar)

            tabs = QTabWidget()
            main_lay.addWidget(tabs)

            # Вкладка 1: Диалог
            tab_chat = QWidget()
            chat_layout = QVBoxLayout(tab_chat)
            chat_layout.setContentsMargins(14, 14, 14, 14)
            chat_layout.setSpacing(10)

            self.chat_log = QTextEdit()
            self.chat_log.setReadOnly(True)
            self.chat_log.append(
                "<div style='margin-bottom:6px;'><span style='color:#93c5fd;font-weight:700;'>SupportBot AI:</span> "
                "Здравствуйте! Напишите ваш вопрос.</div>"
            )
            chat_layout.addWidget(self.chat_log)

            in_row = QHBoxLayout()
            in_row.setSpacing(8)
            self.txt_query = QLineEdit()
            self.txt_query.setPlaceholderText("Введите вопрос...")
            self.txt_query.returnPressed.connect(self._on_send)
            btn_send = QPushButton("Отправить")
            btn_send.setObjectName("PrimaryBtn")
            btn_send.clicked.connect(self._on_send)
            in_row.addWidget(self.txt_query)
            in_row.addWidget(btn_send)
            chat_layout.addLayout(in_row)

            fb_row = QHBoxLayout()
            fb_row.setSpacing(8)
            self.cmb_faq = QComboBox()
            self.cmb_faq.setMinimumWidth(340)
            self._reload_faq_combo()
            btn_up = QPushButton("👍 Полезно")
            btn_up.setObjectName("PositiveBtn")
            btn_up.clicked.connect(lambda: self._on_feedback("up"))
            btn_down = QPushButton("👎 Не помогло")
            btn_down.setObjectName("NegativeBtn")
            btn_down.clicked.connect(lambda: self._on_feedback("down"))
            fb_row.addWidget(QLabel("Статья:"))
            fb_row.addWidget(self.cmb_faq)
            fb_row.addWidget(btn_up)
            fb_row.addWidget(btn_down)
            fb_row.addStretch()
            chat_layout.addLayout(fb_row)

            # Вкладка 2: Настройки
            tab_cfg = QWidget()
            cfg_layout = QVBoxLayout(tab_cfg)
            cfg_layout.setContentsMargins(14, 14, 14, 14)
            cfg_layout.setSpacing(12)

            grp = QGroupBox("Параметры поиска")
            form = QFormLayout(grp)
            form.setHorizontalSpacing(18)
            form.setVerticalSpacing(12)

            self.spn_high = QDoubleSpinBox()
            self.spn_high.setRange(0.10, 0.99)
            self.spn_high.setSingleStep(0.05)
            self.spn_high.setValue(self.core.config.tau_high)

            self.spn_low = QDoubleSpinBox()
            self.spn_low.setRange(0.01, 0.90)
            self.spn_low.setSingleStep(0.02)
            self.spn_low.setValue(self.core.config.tau_low)

            self.spn_alpha = QDoubleSpinBox()
            self.spn_alpha.setRange(0.005, 0.25)
            self.spn_alpha.setSingleStep(0.01)
            self.spn_alpha.setDecimals(3)
            self.spn_alpha.setValue(self.core.config.alpha_fb)

            form.addRow("Порог уверенного ответа:", self.spn_high)
            form.addRow("Нижний порог уточнения:", self.spn_low)
            form.addRow("Шаг корректировки веса:", self.spn_alpha)
            cfg_layout.addWidget(grp)

            btn_row = QHBoxLayout()
            btn_row.setSpacing(10)
            btn_apply = QPushButton("Сохранить")
            btn_apply.setObjectName("PrimaryBtn")
            btn_apply.clicked.connect(self._on_apply_cfg)
            btn_rebuild = QPushButton("Пересчитать индекс")
            btn_rebuild.clicked.connect(self._on_rebuild)
            btn_reset_cfg = QPushButton("По умолчанию")
            btn_reset_cfg.clicked.connect(self._on_reset_cfg)
            btn_reset_all = QPushButton("Сбросить всё")
            btn_reset_all.setObjectName("NegativeBtn")
            btn_reset_all.clicked.connect(self._on_reset_all)
            btn_row.addWidget(btn_apply)
            btn_row.addWidget(btn_rebuild)
            btn_row.addWidget(btn_reset_cfg)
            btn_row.addWidget(btn_reset_all)
            btn_row.addStretch()
            cfg_layout.addLayout(btn_row)
            cfg_layout.addStretch()

            # Вкладка 3: Аналитика
            tab_ana = QWidget()
            ana_layout = QVBoxLayout(tab_ana)
            ana_layout.setContentsMargins(14, 14, 14, 14)
            ana_layout.setSpacing(12)

            kpi_grid = QGridLayout()
            kpi_grid.setSpacing(10)
            c1, self.lbl_kpi_p1 = self._make_kpi_card("Точность", "0.84")
            c2, self.lbl_kpi_auto = self._make_kpi_card("Автоответы", "0.68")
            c3, self.lbl_kpi_fb = self._make_kpi_card("Отклик оценки", "0.12")
            c4, self.lbl_kpi_lat = self._make_kpi_card("Время ответа", "0.35 с")
            kpi_grid.addWidget(c1, 0, 0)
            kpi_grid.addWidget(c2, 0, 1)
            kpi_grid.addWidget(c3, 0, 2)
            kpi_grid.addWidget(c4, 0, 3)
            ana_layout.addLayout(kpi_grid)

            self.txt_analytics = QPlainTextEdit()
            self.txt_analytics.setReadOnly(True)
            ana_layout.addWidget(self.txt_analytics)

            ana_btn_row = QHBoxLayout()
            btn_refresh = QPushButton("Обновить")
            btn_refresh.setObjectName("PrimaryBtn")
            btn_refresh.clicked.connect(self._refresh_analytics)
            ana_btn_row.addWidget(btn_refresh)
            ana_btn_row.addStretch()
            ana_layout.addLayout(ana_btn_row)

            tabs.addTab(tab_chat, "Диалог")
            tabs.addTab(tab_cfg, "Настройки")
            tabs.addTab(tab_ana, "Аналитика")

        def _reload_faq_combo(self) -> None:
            self.cmb_faq.clear()
            for it in self.core.faq_items:
                w = self.core.state.w_faq.get(it["id"], it.get("weight", 1.0))
                self.cmb_faq.addItem(f"{it['question'][:54]} ({w:.2f})", it["id"])

        def _on_send(self) -> None:
            q = self.txt_query.text().strip()
            if not q:
                return
            self.txt_query.clear()
            self.chat_log.append(
                f"<div style='margin-top:6px;'><span style='color:#93c5fd;font-weight:700;'>Вы:</span> {q}</div>"
            )
            res = self.core.step(query_text=q)
            accent = {
                "S3": "#4ade80",
                "S4": "#facc15",
                "S5": "#f87171",
                "S6": "#fb923c",
            }.get(res["state"], "#93c5fd")
            self.chat_log.append(
                f"<div style='margin-bottom:6px;'>"
                f"<span style='color:{accent};font-weight:700;'>SupportBot AI:</span> "
                f"{res['message']}</div>"
            )
            self.lbl_status.setText(f"Уверенность: {res['confidence']:.2f} • {res['latency_sec']:.4f} с")
            if res.get("top_candidates"):
                top_id = res["top_candidates"][0]["id"]
                idx = self.cmb_faq.findData(top_id)
                if idx >= 0:
                    self.cmb_faq.setCurrentIndex(idx)
            self._refresh_analytics()

        def _on_feedback(self, polarity: str) -> None:
            faq_id = self.cmb_faq.currentData()
            self.core.step(feedback=polarity, target_faq_id=faq_id)
            label = "Полезно" if polarity == "up" else "Не помогло"
            self.toast.show_toast(f"Оценка сохранена: {label}")
            self._reload_faq_combo()
            self._refresh_analytics()

        def _on_apply_cfg(self) -> None:
            cfg = self.core.apply_controls(
                tau_high=self.spn_high.value(),
                tau_low=self.spn_low.value(),
                alpha_fb=self.spn_alpha.value(),
            )
            self.spn_high.setValue(cfg.tau_high)
            self.spn_low.setValue(cfg.tau_low)
            self.spn_alpha.setValue(cfg.alpha_fb)
            self.toast.show_toast("Параметры сохранены")
            self._refresh_analytics()

        def _on_reset_all(self) -> None:
            self.core.reset_to_defaults()
            self.spn_high.setValue(self.core.config.tau_high)
            self.spn_low.setValue(self.core.config.tau_low)
            self.spn_alpha.setValue(self.core.config.alpha_fb)
            self.lbl_status.setText("Готов • 0.0000 с")
            self._reload_faq_combo()
            self._refresh_analytics()
            self.toast.show_toast("Восстановлены базовые значения (веса, пороги и база FAQ)")

        def _on_reset_cfg(self) -> None:
            cfg = self.core.apply_controls(tau_high=0.45, tau_low=0.18, alpha_fb=0.08)
            self.spn_high.setValue(cfg.tau_high)
            self.spn_low.setValue(cfg.tau_low)
            self.spn_alpha.setValue(cfg.alpha_fb)
            self.toast.show_toast("Восстановлены параметры по умолчанию")
            self._refresh_analytics()

        def _on_rebuild(self) -> None:
            info = self.core.rebuild_index()
            self._reload_faq_combo()
            self.toast.show_toast(
                f"Индекс обновлён: статей {info['faq_count']}, слов {info['vocab_size']} ({info['elapsed_sec']} с)"
            )
            self._refresh_analytics()

        def _refresh_analytics(self) -> None:
            kpi = self.core.state.m_kpi
            self.lbl_kpi_p1.setText(f"{kpi.get('precision_at_1', 0.84):.2f}")
            self.lbl_kpi_auto.setText(f"{kpi.get('auto_resolve_rate', 0.68):.2f}")
            self.lbl_kpi_fb.setText(f"{kpi.get('feedback_gain', 0.12):.2f}")
            self.lbl_kpi_lat.setText(f"{kpi.get('avg_latency_sec', 0.35):.4f} с")

            lines = [
                f"Запросов обработано: {self.core.state.step_count}",
                f"Статей в базе: {len(self.core.faq_items)} | Словарь: {len(self.core.state.vocab)}",
                f"Пороги: верхний {self.core.config.tau_high:.2f}, нижний {self.core.config.tau_low:.2f}, шаг {self.core.config.alpha_fb:.3f}",
                "",
                "Приоритеты статей:",
            ]
            for it in self.core.faq_items:
                fid = it["id"]
                lines.append(f"  - {it['question']}: {self.core.state.w_faq.get(fid, 1.0):.4f}")
            self.txt_analytics.setPlainText("\n".join(lines))


def run_gui(data_dir: str = "data") -> None:
    if not HAS_PYQT6:
        raise RuntimeError(
            "Библиотека PyQt6 не установлена.\n"
            "Установите зависимости: pip install -r requirements.txt\n"
            "Либо запустите консольный режим: python3 main.py --demo"
        )
    _configure_qt_plugin_path_if_needed()
    try:
        app = QApplication(sys.argv)
        core = SupportBotCore(data_dir=data_dir)
        win = SupportBotWindow(core)
        win.show()
        sys.exit(app.exec())
    except Exception as exc:
        raise RuntimeError(
            f"Не удалось запустить графический интерфейс PyQt6: {exc}\n"
            "Для запуска всей логики без GUI используйте: python3 main.py --demo"
        ) from exc
