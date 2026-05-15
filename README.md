# JSON → YOLO Converter

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-macOS%20%7C%20Linux%20%7C%20Windows-lightgrey)
![License](https://img.shields.io/badge/License-MIT-green)
![Format](https://img.shields.io/badge/Format-Supervisely%20→%20YOLO-orange)

**Convert Supervisely JSON annotation files to YOLOv8/v11 format with a single click.**

</div>

---

## 📸 Screenshots

![Main Screen](docs/images/screenshot_main.png)
![Scan Screen](docs/images/screenshot_scan.png)
![Conversion Output](docs/images/screenshot_output.png)

---

## 🎯 Features

| Feature | Description |
|---------|-------------|
| 🖥️ **GUI Interface** | Dark-themed Tkinter GUI, fully macOS compatible |
| 🔍 **Class Filter** | Select or exclude specific classes before converting |
| 📊 **Dataset Preview** | Instantly view labeled / unlabeled image counts |
| ⚡ **Multi-Format Support** | Handles `.jpg`, `.jpeg`, `.png`, `.bmp`, `.webp` |
| 📄 **Auto Output Files** | `classes.txt` and `dataset.yaml` are generated automatically |
| 🧵 **Multithreaded** | Conversion runs in the background — UI stays responsive |
| 🖥️ **CLI Support** | Works without a GUI via `convert.py` |

---

## 📁 Project Structure

```
JSONtoYOLO/
├── converter/
│   ├── __init__.py       # Package definition
│   └── core.py           # Core conversion logic (GUI-independent)
├── docs/
│   └── images/           # README screenshots
├── gui_converter.py      # Tkinter GUI — main entry point
├── convert.py            # CLI entry point
├── requirements.txt      # Dependencies
└── README.md
```

---

## 🚀 Installation

```bash
# Clone the repository
git clone https://github.com/SerhanEnsar/JSONtoYOLO.git
cd JSONtoYOLO

# (Optional) Create a virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

> **Note:** Tkinter is included with most Python installations.  
> On macOS, if missing: `brew install python-tk`

---

## 🖥️ Usage

### GUI (Recommended)

```bash
python gui_converter.py
```

1. **Select source folder** → the folder containing `ann/` and `img/` subdirectories
2. **Select output folder** → where the converted dataset will be saved
3. **Scan Dataset** → view classes and image statistics
4. **Check / uncheck** the classes you want to include
5. **Start Conversion** → `yolo_dataset/` folder is created automatically

### CLI

```bash
python convert.py --path /path/to/dataset
```

---

## 📂 Expected Input Structure (Supervisely)

```
dataset/
├── ann/
│   ├── image1.jpg.json
│   ├── image2.jpg.json
│   └── ...
└── img/
    ├── image1.jpg
    ├── image2.jpg
    └── ...
```

---

## 📂 Generated Output Structure (YOLO)

```
yolo_dataset/
├── images/
│   ├── image1.jpg
│   └── ...
├── labels/
│   ├── image1.txt      # <class_id> <x_center> <y_center> <w> <h>
│   └── ...
├── classes.txt
└── dataset.yaml        # YOLOv8/v11 training configuration
```

---

## 🧪 YOLO Label Format

Each line in a `.txt` file represents one object:

```
<class_id> <x_center> <y_center> <width> <height>
```

All values are **normalized** to the `[0.0, 1.0]` range.

---

## ⚙️ Modular Architecture

```
gui_converter.py   ──imports──▶   converter/core.py
convert.py (CLI)   ──imports──▶   converter/core.py
```

`converter/core.py` is completely independent of any GUI framework and can be imported into your own projects:

```python
from converter.core import convert_supervisely_to_yolo

convert_supervisely_to_yolo(
    dataset_path="/path/to/dataset",
    output_path="/path/to/output",
    log_cb=print,
    included_classes=["cat", "dog"],  # None → include all classes
)
```

---

## 📋 Requirements

- Python 3.10+
- Standard library only (tkinter, json, shutil, pathlib, threading)

---

## 📜 License

This project is licensed under the [MIT License](LICENSE).
