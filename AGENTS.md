# AGENTS.md - 任务便签 (Task Sticky Notes)

Guidelines for AI agents working on this Python/PyQt6 desktop application.

## Project Overview
- **Type**: Python desktop GUI application
- **Framework**: PyQt6
- **Architecture**: Single-file application (`main.py`)
- **Language**: Chinese UI (任务便签 = Task Sticky Notes)

## Build/Run Commands

### Development
```bash
# Install dependencies
pip install -r requirements.txt

# Run the application
python main.py
```

### Build Executable
```bash
# Build single-file executable (Windows)
pyinstaller --onefile --windowed --name "任务便签" main.py

# Build with custom icon
pyinstaller --onefile --windowed --icon=icon.ico --name "任务便签" main.py

# Output: dist/任务便签.exe
```

### Clean Build
```bash
# Remove build artifacts
rm -rf build/ dist/ __pycache__/
```

## Code Style Guidelines

### Imports
- Standard library first: `sys`, `json`, `os`, `datetime`
- Third-party (PyQt6) second with explicit component imports
- Group imports: Widgets, Core, Gui separately
```python
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QDateEdit,
)
from PyQt6.QtCore import Qt, QDate, QPoint, pyqtSignal
from PyQt6.QtGui import QFont, QColor, QCursor
```

### Naming Conventions
- **Classes**: PascalCase (e.g., `TaskItem`, `StickyWindow`)
- **Functions/Methods**: snake_case (e.g., `_build_ui`, `_refresh_list`)
- **Private methods**: Prefix with underscore (e.g., `_apply_style`)
- **Constants**: UPPER_SNAKE_CASE (e.g., `DATA_FILE`)
- **Signals**: snake_case ending with verb (e.g., `deleted`, `toggled`, `edited`)
- **UI elements**: Use descriptive names (e.g., `pin_btn`, `scroll`, `footer_label`)

### Type Hints
- Minimal type hints used (project style: pragmatic, not strict)
- Use `-> None` for methods that don't return
- Optional: Add types for complex function signatures

### Formatting
- Indent: 4 spaces
- Max line length: ~100 characters (pragmatic, not enforced)
- Blank lines: 2 between top-level classes/functions, 1 between methods
- String quotes: Double quotes preferred

### Error Handling
- Use try/except for file I/O operations (JSON load/save)
- Fail silently with sensible defaults (e.g., return `[]` on load failure)
- Minimal error propagation - this is a desktop GUI app
```python
def load_tasks():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []
```

## Architecture Patterns

### Widget Structure
- Main window extends `QWidget`
- Custom widgets extend `QFrame` (not QWidget) for border styling
- Use `pyqtSignal` for widget-to-parent communication

### Data Flow
- Data persistence: JSON file in user's home directory (`~/.sticky_tasks.json`)
- Auto-save on every mutation (delete, toggle, edit, reorder)
- In-memory state: `self._tasks` list on main window

### UI Patterns
- Frameless window with custom title bar
- Inline editing: Label → Input → Label pattern
- Hover interactions for delete buttons
- Drag-drop for reordering (drag handle on left)

### Styling
- Inline stylesheets (not external CSS files)
- Color scheme: Yellow sticky note theme (#fef9c3 background)
- Style format: Multi-line strings with specific selectors
```python
self.setStyleSheet("""
    QFrame { background: transparent; border-radius: 3px; }
    QFrame:hover { background: #fef08a; }
""")
```

## Testing
- No formal test framework configured
- Manual testing via running the application
- Test checklist:
  - Add/edit/delete tasks
  - Toggle completion status
  - Drag to reorder
  - Pin/unpin window
  - Window resize via grip
  - Data persistence (restart app)

## Data Format
```json
[
  {"id": 1, "text": "任务内容", "date": "2026-03-16", "done": false}
]
```

## Common Tasks

### Adding a New Feature
1. Identify which class to modify (TaskItem for per-task, StickyWindow for global)
2. Add signal if widget needs to communicate with parent
3. Connect signal in `_add_item_widget` method
4. Update `_refresh_list` if display logic changes

### Modifying Styles
- Locate the `_apply_style` method in relevant class
- Update stylesheet string (test colors match existing palette)
- Yellow theme: #fef9c3 (light), #fbbf24 (header), #f59e0b (accent)

### Adding New Widget Type
1. Create class extending `QFrame`
2. Define signals for parent communication
3. Implement `_build_ui` and `_apply_style` methods
4. Add to main layout in `_refresh_list` or similar
