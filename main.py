import sys
import json
import os
from datetime import date, datetime
from PyQt6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QLineEdit,
    QDateEdit,
    QScrollArea,
    QFrame,
    QSizeGrip,
    QCheckBox,
    QMessageBox,
    QMenu,
)
from PyQt6.QtCore import Qt, QDate, QPoint, QSize, QMimeData, pyqtSignal, QTimer
from PyQt6.QtGui import (
    QFont,
    QColor,
    QPalette,
    QCursor,
    QDrag,
    QPixmap,
    QPainter,
    QIcon,
)

DATA_FILE = os.path.join(os.path.expanduser("~"), ".sticky_tasks.json")


def load_tasks():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"tasks": [], "window": {}}


def save_tasks(tasks, window_geometry=None):
    data = {"tasks": tasks}
    if window_geometry:
        data["window"] = window_geometry
    else:
        # 保留现有的窗口设置
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    existing = json.load(f)
                    if isinstance(existing, dict) and "window" in existing:
                        data["window"] = existing["window"]
            except Exception:
                pass
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_window_geometry():
    """加载保存的窗口位置和大小"""
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and "window" in data:
                    return data["window"]
        except Exception:
            pass
    return {}


class TaskItem(QFrame):
    deleted = pyqtSignal(int)
    toggled = pyqtSignal(int, bool)
    edited = pyqtSignal(int, str, str)
    move_up = pyqtSignal(int)
    move_down = pyqtSignal(int)

    def __init__(self, task_id, text, task_date, done, parent=None):
        super().__init__(parent)
        self.task_id = task_id
        self.done = done
        self._drag_start = None
        self.setAcceptDrops(True)
        self._build_ui(text, task_date, done)
        self._apply_style()

    def _build_ui(self, text, task_date, done):
        self.setFixedHeight(62)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(6)

        # 拖拽手柄
        self.handle = QLabel("⠿")
        self.handle.setFixedWidth(14)
        self.handle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.handle.setCursor(QCursor(Qt.CursorShape.SizeVerCursor))
        self.handle.setStyleSheet("color: #a8a29e; font-size: 16px;")
        layout.addWidget(self.handle)

        # 复选框
        self.checkbox = QCheckBox()
        self.checkbox.setChecked(done)
        self.checkbox.setFixedSize(20, 20)
        self.checkbox.stateChanged.connect(self._on_toggle)
        self.checkbox.setStyleSheet("""
            QCheckBox::indicator { width: 18px; height: 18px; border-radius: 3px; border: 1.5px solid #d6d3d1; background: white; }
            QCheckBox::indicator:checked { background: #86efac; border-color: #22c55e; image: none; }
            QCheckBox::indicator:checked::after { content: '✓'; }
        """)
        layout.addWidget(self.checkbox)

        # 内容区
        content = QVBoxLayout()
        content.setSpacing(2)
        content.setContentsMargins(0, 0, 0, 0)

        # 日期行
        date_row = QHBoxLayout()
        date_row.setSpacing(4)
        date_row.setContentsMargins(0, 0, 0, 0)

        self.date_label = QLabel(self._fmt_date(task_date))
        self.date_label.setStyleSheet("color: #a8a29e; font-size: 10px;")
        self.date_label.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.date_label.mousePressEvent = lambda e: self._start_edit_date()

        self.date_edit = QDateEdit()
        d = QDate.fromString(task_date, "yyyy-MM-dd")
        self.date_edit.setDate(d if d.isValid() else QDate.currentDate())
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        self.date_edit.setFixedHeight(18)
        self.date_edit.setStyleSheet(
            "font-size: 10px; color: #292524; border: 1px solid #f59e0b; border-radius: 2px; background: transparent; padding: 0 2px;"
        )
        self.date_edit.hide()
        self.date_edit.editingFinished.connect(self._finish_edit_date)
        self.date_edit.dateChanged.connect(self._finish_edit_date)

        date_row.addWidget(self.date_label)
        date_row.addWidget(self.date_edit)
        date_row.addStretch()
        content.addLayout(date_row)

        # 任务文字
        self.text_label = QLabel(text)
        self.text_label.setWordWrap(False)
        self.text_label.setCursor(QCursor(Qt.CursorShape.IBeamCursor))
        self.text_label.mousePressEvent = lambda e: self._start_edit_text()
        self._update_text_style()

        self.text_input = QLineEdit(text)
        self.text_input.setStyleSheet(
            "font-size: 13px; color: #292524; border: 1px solid #f59e0b; border-radius: 2px; background: transparent; padding: 0 3px;"
        )
        self.text_input.setFixedHeight(22)
        self.text_input.hide()
        self.text_input.editingFinished.connect(self._finish_edit_text)
        self.text_input.returnPressed.connect(self._finish_edit_text)

        content.addWidget(self.text_label)
        content.addWidget(self.text_input)
        layout.addLayout(content)

        # 删除按钮
        self.del_btn = QPushButton("×")
        self.del_btn.setFixedSize(18, 18)
        self.del_btn.setStyleSheet("""
            QPushButton { background: #fee2e2; color: #dc2626; border: none; border-radius: 9px; font-size: 13px; font-weight: bold; }
            QPushButton:hover { background: #fca5a5; }
        """)
        self.del_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.del_btn.clicked.connect(lambda: self.deleted.emit(self.task_id))
        self.del_btn.hide()
        layout.addWidget(self.del_btn)

    def _fmt_date(self, d_str):
        try:
            d = datetime.strptime(d_str, "%Y-%m-%d").date()
            today = date.today()
            diff = (d - today).days
            if diff == 0:
                return "今天"
            if diff == 1:
                return "明天"
            if diff == -1:
                return "昨天"
            return d.strftime("%m/%d")
        except Exception:
            return d_str

    def _apply_style(self):
        if self.done:
            self.setStyleSheet(
                "QFrame { background: #f0fdf4; border-radius: 3px; border: 1px solid transparent; }"
            )
        else:
            self.setStyleSheet(
                "QFrame { background: transparent; border-radius: 3px; border: 1px solid transparent; } QFrame:hover { background: #fef08a; border-color: #fde68a; }"
            )

    def _update_text_style(self):
        if self.done:
            self.text_label.setStyleSheet(
                "font-size: 13px; color: #a8a29e; text-decoration: line-through;"
            )
        else:
            self.text_label.setStyleSheet("font-size: 13px; color: #292524;")

    def _on_toggle(self, state):
        self.done = state == Qt.CheckState.Checked.value
        self._update_text_style()
        self._apply_style()
        self.toggled.emit(self.task_id, self.done)

    def _start_edit_text(self):
        self.text_input.setText(self.text_label.text())
        self.text_label.hide()
        self.text_input.show()
        self.text_input.setFocus()
        self.text_input.selectAll()

    def _finish_edit_text(self):
        new_text = self.text_input.text().strip()
        if not new_text:
            new_text = self.text_label.text()
        self.text_label.setText(new_text)
        self.text_input.hide()
        self.text_label.show()
        self.edited.emit(
            self.task_id, new_text, self.date_edit.date().toString("yyyy-MM-dd")
        )

    def _start_edit_date(self):
        self.date_label.hide()
        self.date_edit.show()
        self.date_edit.setFocus()

    def _finish_edit_date(self):
        d_str = self.date_edit.date().toString("yyyy-MM-dd")
        self.date_label.setText(self._fmt_date(d_str))
        self.date_edit.hide()
        self.date_label.show()
        self.edited.emit(self.task_id, self.text_label.text(), d_str)

    def enterEvent(self, e):
        self.del_btn.show()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self.del_btn.hide()
        super().leaveEvent(e)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            if self.handle.underMouse():
                self._drag_start = e.pos()
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self._drag_start and (e.pos() - self._drag_start).manhattanLength() > 10:
            drag = QDrag(self)
            mime = QMimeData()
            mime.setText(str(self.task_id))
            drag.setMimeData(mime)
            drag.exec(Qt.DropAction.MoveAction)
            self._drag_start = None
        super().mouseMoveEvent(e)

    def dragEnterEvent(self, e):
        if e.mimeData().hasText():
            e.acceptProposedAction()

    def dropEvent(self, e):
        src_id = int(e.mimeData().text())
        if src_id != self.task_id:
            self.parent().parent().parent().reorder_task(src_id, self.task_id)
        e.acceptProposedAction()


class StickyWindow(QWidget):
    # 边缘调整大小的边距
    RESIZE_MARGIN = 8

    def __init__(self):
        super().__init__()
        self._pinned = False
        self._drag_pos = None
        # 边缘调整大小相关
        self._resizing = False
        self._resize_start_pos = None
        self._resize_start_geometry = None
        self._resize_edge = None  # 'left', 'right', 'top', 'bottom', 'topleft', 'topright', 'bottomleft', 'bottomright'
        # 加载数据和窗口设置
        data = load_tasks()
        if isinstance(data, dict):
            self._tasks = data.get("tasks", [])
            self._window_geometry = data.get("window", {})
        else:
            # 兼容旧格式（纯列表）
            self._tasks = data if isinstance(data, list) else []
            self._window_geometry = {}
        self._next_id = max((t["id"] for t in self._tasks), default=0) + 1
        self._build_ui()
        self._refresh_list()

    def _build_ui(self):
        self.setWindowTitle("任务便签")
        self.setMinimumSize(280, 200)

        # 恢复窗口大小和位置
        if self._window_geometry:
            width = self._window_geometry.get("width", 340)
            height = self._window_geometry.get("height", 420)
            x = self._window_geometry.get("x")
            y = self._window_geometry.get("y")
            self.resize(width, height)
            if x is not None and y is not None:
                self.move(x, y)
        else:
            self.resize(340, 420)

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.setStyleSheet("QWidget#main { background: #fef9c3; }")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.main_frame = QFrame(self)
        self.main_frame.setObjectName("main")
        self.main_frame.setStyleSheet("background: #fef9c3;")
        outer.addWidget(self.main_frame)

        layout = QVBoxLayout(self.main_frame)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 标题栏
        self.header = QFrame()
        self.header.setFixedHeight(42)
        self.header.setStyleSheet(
            "background: #fbbf24; border-bottom: 1.5px solid #f59e0b;"
        )
        header_layout = QHBoxLayout(self.header)
        header_layout.setContentsMargins(10, 0, 10, 0)
        header_layout.setSpacing(6)

        self.pin_btn = QPushButton("📌")
        self.pin_btn.setFixedSize(24, 24)
        self.pin_btn.setToolTip("置顶窗口")
        self.pin_btn.setStyleSheet("""
            QPushButton { background: #dc2626; color: white; border: 2px solid #991b1b; border-radius: 12px; font-size: 11px; }
            QPushButton:hover { background: #b91c1c; }
            QPushButton:checked { background: #7f1d1d; border-color: #450a0a; }
        """)
        self.pin_btn.setCheckable(True)
        self.pin_btn.clicked.connect(self._toggle_pin)
        header_layout.addWidget(self.pin_btn)

        title = QLabel("📝 任务便签")
        title.setStyleSheet(
            "color: #78350f; font-size: 13px; font-weight: 500; letter-spacing: 1px;"
        )
        header_layout.addWidget(title)
        header_layout.addStretch()

        add_btn = QPushButton("+")
        add_btn.setFixedSize(24, 24)
        add_btn.setToolTip("添加任务")
        add_btn.setStyleSheet("""
            QPushButton { background: #f59e0b; color: #78350f; border: 1.5px solid #d97706; border-radius: 12px; font-size: 16px; font-weight: bold; }
            QPushButton:hover { background: #d97706; color: white; }
        """)
        add_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        add_btn.clicked.connect(self._add_task)
        header_layout.addWidget(add_btn)

        min_btn = QPushButton("─")
        min_btn.setFixedSize(20, 20)
        min_btn.setStyleSheet("""
            QPushButton { background: #fde68a; color: #78350f; border: 1px solid #f59e0b; border-radius: 10px; font-size: 11px; }
            QPushButton:hover { background: #f59e0b; }
        """)
        min_btn.clicked.connect(self.showMinimized)
        header_layout.addWidget(min_btn)

        close_btn = QPushButton("✕")
        close_btn.setFixedSize(20, 20)
        close_btn.setStyleSheet("""
            QPushButton { background: #fca5a5; color: #7f1d1d; border: 1px solid #f87171; border-radius: 10px; font-size: 10px; }
            QPushButton:hover { background: #f87171; color: white; }
        """)
        close_btn.clicked.connect(self.close)
        header_layout.addWidget(close_btn)

        layout.addWidget(self.header)

        # 滚动区
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet("background: #fef9c3; border: none;")

        self.list_widget = QWidget()
        self.list_widget.setStyleSheet("background: #fef9c3;")
        self.list_layout = QVBoxLayout(self.list_widget)
        self.list_layout.setContentsMargins(4, 4, 4, 8)
        self.list_layout.setSpacing(2)
        self.list_layout.addStretch()
        self.scroll.setWidget(self.list_widget)
        layout.addWidget(self.scroll)

        # 底部状态栏 + 缩放手柄
        bottom = QHBoxLayout()
        bottom.setContentsMargins(8, 2, 4, 4)
        self.footer_label = QLabel("")
        self.footer_label.setStyleSheet("color: #a8a29e; font-size: 10px;")
        bottom.addWidget(self.footer_label)
        bottom.addStretch()
        grip = QSizeGrip(self)
        grip.setFixedSize(16, 16)
        bottom.addWidget(grip)
        layout.addLayout(bottom)

        self.header.mousePressEvent = self._header_mouse_press
        self.header.mouseMoveEvent = self._header_mouse_move

        # 安装事件过滤器以捕获边缘调整大小
        self.setMouseTracking(True)
        self.installEventFilter(self)

    def _toggle_pin(self, checked):
        self._pinned = checked
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window
        if checked:
            flags |= Qt.WindowType.WindowStaysOnTopHint
            self.main_frame.setStyleSheet(
                "background: #fef9c3; border: 2px solid #f59e0b;"
            )
        else:
            self.main_frame.setStyleSheet("background: #fef9c3; border: none;")
        self.setWindowFlags(flags)
        self.show()

    def _header_mouse_press(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = (
                e.globalPosition().toPoint() - self.frameGeometry().topLeft()
            )

    def _header_mouse_move(self, e):
        if e.buttons() == Qt.MouseButton.LeftButton and self._drag_pos:
            self.move(e.globalPosition().toPoint() - self._drag_pos)

    def _add_task(self):
        today_str = date.today().strftime("%Y-%m-%d")
        new_task = {
            "id": self._next_id,
            "text": "新任务",
            "date": today_str,
            "done": False,
        }
        self._next_id += 1
        self._tasks.insert(0, new_task)
        save_tasks(self._tasks)
        self._refresh_list()
        # 自动进入编辑第一个
        QTimer.singleShot(50, lambda: self._edit_first())

    def _edit_first(self):
        item = self.list_layout.itemAt(0)
        if item and item.widget():
            item.widget()._start_edit_text()

    def _refresh_list(self):
        # 清空
        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        pending = [t for t in self._tasks if not t["done"]]
        done = [t for t in self._tasks if t["done"]]

        for t in pending:
            self._add_item_widget(t)

        if done:
            div = QLabel(f"──── 已完成 {len(done)} ────")
            div.setAlignment(Qt.AlignmentFlag.AlignCenter)
            div.setStyleSheet("color: #a8a29e; font-size: 10px; padding: 4px 0;")
            self.list_layout.insertWidget(self.list_layout.count() - 1, div)
            for t in done:
                self._add_item_widget(t)

        total = len(self._tasks)
        done_count = len(done)
        self.footer_label.setText(f"{done_count}/{total} 已完成")

    def _add_item_widget(self, task):
        item = TaskItem(task["id"], task["text"], task["date"], task["done"])
        item.deleted.connect(self._delete_task)
        item.toggled.connect(self._toggle_task)
        item.edited.connect(self._edit_task)
        self.list_layout.insertWidget(self.list_layout.count() - 1, item)

    def _delete_task(self, task_id):
        self._tasks = [t for t in self._tasks if t["id"] != task_id]
        save_tasks(self._tasks)
        self._refresh_list()

    def _toggle_task(self, task_id, done):
        for t in self._tasks:
            if t["id"] == task_id:
                t["done"] = done
        save_tasks(self._tasks)
        QTimer.singleShot(300, self._refresh_list)

    def _edit_task(self, task_id, text, task_date):
        for t in self._tasks:
            if t["id"] == task_id:
                t["text"] = text
                t["date"] = task_date
        save_tasks(self._tasks)

    def reorder_task(self, src_id, target_id):
        src_idx = next(
            (i for i, t in enumerate(self._tasks) if t["id"] == src_id), None
        )
        tgt_idx = next(
            (i for i, t in enumerate(self._tasks) if t["id"] == target_id), None
        )
        if src_idx is None or tgt_idx is None:
            return
        task = self._tasks.pop(src_idx)
        self._tasks.insert(tgt_idx, task)
        save_tasks(self._tasks)
        self._refresh_list()

    def _get_resize_edge(self, pos):
        """检测鼠标位置对应的调整边缘"""
        x, y = pos.x(), pos.y()
        width, height = self.width(), self.height()
        margin = self.RESIZE_MARGIN

        left = x < margin
        right = x > width - margin
        top = y < margin
        bottom = y > height - margin

        if top and left:
            return "topleft"
        elif top and right:
            return "topright"
        elif bottom and left:
            return "bottomleft"
        elif bottom and right:
            return "bottomright"
        elif left:
            return "left"
        elif right:
            return "right"
        elif top:
            return "top"
        elif bottom:
            return "bottom"
        return None

    def _get_cursor_for_edge(self, edge):
        """根据边缘返回对应的光标形状"""
        cursors = {
            "left": Qt.CursorShape.SizeHorCursor,
            "right": Qt.CursorShape.SizeHorCursor,
            "top": Qt.CursorShape.SizeVerCursor,
            "bottom": Qt.CursorShape.SizeVerCursor,
            "topleft": Qt.CursorShape.SizeFDiagCursor,
            "bottomright": Qt.CursorShape.SizeFDiagCursor,
            "topright": Qt.CursorShape.SizeBDiagCursor,
            "bottomleft": Qt.CursorShape.SizeBDiagCursor,
        }
        return cursors.get(edge, Qt.CursorShape.ArrowCursor)

    def eventFilter(self, obj, event):
        """事件过滤器，用于处理鼠标移动"""
        if obj == self and event.type() == event.Type.MouseMove:
            self._handle_mouse_move(event)
        return super().eventFilter(obj, event)

    def _handle_mouse_move(self, e):
        """处理鼠标移动，包括调整大小和光标变化"""
        if self._resizing:
            # 正在进行调整大小
            self._do_resize(e.globalPosition().toPoint())
        else:
            # 检测是否在边缘，改变光标
            edge = self._get_resize_edge(e.pos())
            if edge:
                self.setCursor(self._get_cursor_for_edge(edge))
            else:
                self.unsetCursor()

    def _do_resize(self, global_pos):
        """执行窗口调整大小"""
        if not self._resize_start_pos or not self._resize_start_geometry:
            return

        delta = global_pos - self._resize_start_pos
        x, y, width, height = (
            self._resize_start_geometry.x(),
            self._resize_start_geometry.y(),
            self._resize_start_geometry.width(),
            self._resize_start_geometry.height(),
        )

        edge = self._resize_edge
        min_width, min_height = self.minimumSize().width(), self.minimumSize().height()

        if "right" in edge:
            width = max(min_width, self._resize_start_geometry.width() + delta.x())
        if "bottom" in edge:
            height = max(min_height, self._resize_start_geometry.height() + delta.y())
        if "left" in edge:
            new_width = max(min_width, self._resize_start_geometry.width() - delta.x())
            if new_width != width:
                x = self._resize_start_geometry.x() + (
                    self._resize_start_geometry.width() - new_width
                )
                width = new_width
        if "top" in edge:
            new_height = max(
                min_height, self._resize_start_geometry.height() - delta.y()
            )
            if new_height != height:
                y = self._resize_start_geometry.y() + (
                    self._resize_start_geometry.height() - new_height
                )
                height = new_height

        self.setGeometry(x, y, width, height)

    def mousePressEvent(self, e):
        """鼠标按下事件"""
        if e.button() == Qt.MouseButton.LeftButton:
            edge = self._get_resize_edge(e.pos())
            if edge:
                # 开始调整大小
                self._resizing = True
                self._resize_edge = edge
                self._resize_start_pos = e.globalPosition().toPoint()
                self._resize_start_geometry = self.geometry()
                e.accept()
                return
        super().mousePressEvent(e)

    def mouseReleaseEvent(self, e):
        """鼠标释放事件"""
        if e.button() == Qt.MouseButton.LeftButton and self._resizing:
            self._resizing = False
            self._resize_edge = None
            self._resize_start_pos = None
            self._resize_start_geometry = None
            e.accept()
            return
        super().mouseReleaseEvent(e)

    def closeEvent(self, e):
        # 保存窗口大小和位置
        geometry = {
            "width": self.width(),
            "height": self.height(),
            "x": self.x(),
            "y": self.y(),
        }
        save_tasks(self._tasks, geometry)
        super().closeEvent(e)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("任务便签")
    window = StickyWindow()
    window.show()
    sys.exit(app.exec())
