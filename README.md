# JSON → YOLO Dönüştürücü

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-macOS%20%7C%20Linux%20%7C%20Windows-lightgrey)
![License](https://img.shields.io/badge/License-MIT-green)
![Format](https://img.shields.io/badge/Format-Supervisely%20→%20YOLO-orange)

**Supervisely JSON formatındaki annotation dosyalarını tek tıkla YOLOv8/v11 formatına dönüştürün.**

</div>

---

## 📸 Ekran Görüntüleri

> Görselleri `docs/images/` klasörüne ekledikten sonra aşağıdaki satırların yorumunu kaldırın.

<!-- 
![Ana Ekran](docs/images/screenshot_main.png)
![Tarama Ekranı](docs/images/screenshot_scan.png)
![Dönüştürme Çıktısı](docs/images/screenshot_output.png)
-->

---

## 🎯 Özellikler

| Özellik | Açıklama |
|---------|----------|
| 🖥️ **GUI Arayüz** | Tkinter tabanlı, macOS uyumlu koyu tema |
| 🔍 **Sınıf Filtresi** | İstediğiniz sınıfları seçip dışarıda bırakın |
| 📊 **Veri Seti Önizleme** | Etiketli / etiketsiz görüntü sayısını anında görün |
| ⚡ **Çoklu Format** | `.jpg`, `.jpeg`, `.png`, `.bmp`, `.webp` desteği |
| 📄 **Otomatik Çıktı** | `classes.txt` ve `dataset.yaml` otomatik oluşturulur |
| 🧵 **Çok İş Parçacığı** | Dönüştürme arka planda çalışır, arayüz donmaz |
| 🖥️ **CLI Desteği** | GUI olmadan da çalışır (`convert.py`) |

---

## 📁 Proje Yapısı

```
JSONtoYOLO/
├── converter/
│   ├── __init__.py       # Paket tanımı
│   └── core.py           # Çekirdek dönüştürme mantığı
├── docs/
│   └── images/           # README görselleri (buraya ekleyin)
├── gui_converter.py      # Tkinter GUI — ana giriş noktası
├── convert.py            # CLI arayüzü
├── requirements.txt      # Bağımlılıklar
└── README.md
```

---

## 🚀 Kurulum

```bash
# Repoyu klonla
git clone https://github.com/KULLANICI_ADINIZ/JSONtoYOLO.git
cd JSONtoYOLO

# (Opsiyonel) Sanal ortam oluştur
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# Bağımlılıkları yükle
pip install -r requirements.txt
```

> **Not:** Tkinter çoğu Python kurulumunda varsayılan olarak gelir.  
> macOS'ta eksikse: `brew install python-tk`

---

## 🖥️ Kullanım

### GUI ile (Önerilen)

```bash
python gui_converter.py
```

1. **Kaynak klasör** seç → `ann/` ve `img/` alt dizinlerini içeren klasör
2. **Hedef klasör** seç → çıktının kaydedileceği yer
3. **Veri Setini Tara** → sınıfları ve görüntü istatistiklerini gör
4. İstediğin sınıfları **işaretle / işareti kaldır**
5. **Dönüştürmeyi Başlat** → `yolo_dataset/` klasörü oluşturulur

### CLI ile

```bash
python convert.py --path /veri/seti/dizini
```

---

## 📂 Beklenen Girdi Yapısı (Supervisely)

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

## 📂 Üretilen Çıktı Yapısı (YOLO)

```
yolo_dataset/
├── images/
│   ├── image1.jpg
│   └── ...
├── labels/
│   ├── image1.txt      # <class_id> <x_center> <y_center> <w> <h>
│   └── ...
├── classes.txt
└── dataset.yaml        # YOLOv8/v11 eğitim konfigürasyonu
```

---

## 🧪 YOLO Label Formatı

Her `.txt` dosyasındaki her satır bir nesneyi temsil eder:

```
<class_id> <x_center> <y_center> <width> <height>
```

Tüm değerler `[0.0, 1.0]` aralığında **normalize** edilmiştir.

---

## ⚙️ Modüler Mimari

```
gui_converter.py   ──imports──▶   converter/core.py
convert.py (CLI)   ──imports──▶   converter/core.py
```

`converter/core.py` modülü GUI bağımlılığından tamamen arındırılmıştır;  
kendi projelerinizde import ederek kullanabilirsiniz:

```python
from converter.core import convert_supervisely_to_yolo

convert_supervisely_to_yolo(
    dataset_path="/veri/seti",
    output_path="/cikti",
    log_cb=print,
    included_classes=["kedi", "kopek"],   # None → tümünü dahil et
)
```

---

## 📋 Gereksinimler

- Python 3.10+
- Yalnızca standart kütüphane (tkinter, json, shutil, pathlib, threading)

---

## 📜 Lisans

Bu proje [MIT Lisansı](LICENSE) ile lisanslanmıştır.
