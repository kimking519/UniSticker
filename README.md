# 任务便签 - 桌面软件

## 功能
- 任务增删改，点击文字/日期直接编辑
- 完成标记，已完成任务自动沉底，未完成始终在上
- 拖拽调整任务顺序（拖拽左侧 ⠿ 手柄）
- 📌 置顶按钮，窗口常驻最前
- 无边框窗口，标题栏拖动移动位置
- 右下角拖动缩放窗口大小
- 数据自动保存到本地（~/.sticky_tasks.json）

---

## 安装运行

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 运行
```bash
python main.py
```

---

## 打包成 exe（单文件）

### 安装 PyInstaller
```bash
pip install pyinstaller
```

### 打包命令
```bash
pyinstaller --onefile --windowed --name "任务便签" main.py
```

打包完成后，`dist/` 目录下会生成 `任务便签.exe`，双击即可运行，无需安装 Python。

### 可选：添加图标
准备一个 `.ico` 文件，然后：
```bash
pyinstaller --onefile --windowed --icon=icon.ico --name "任务便签" main.py
```

---

## 文件结构
```
sticky_tasks/
├── main.py           # 主程序
├── requirements.txt  # 依赖
└── README.md         # 说明文档
```

## 数据存储
任务数据保存在用户目录下的 `.sticky_tasks.json`，格式如下：
```json
[
  {"id": 1, "text": "任务内容", "date": "2026-03-16", "done": false}
]
```
