"""
converter/core.py
-----------------
Supervisely JSON formatını YOLO formatına dönüştüren çekirdek mantık.
GUI bağımlılığı yoktur; CLI veya başka araçlardan import edilebilir.
"""

import os
import json
import shutil
from pathlib import Path


def scan_dataset(ann_dir: Path) -> tuple[dict, list]:
    """
    ann klasöründeki tüm JSON annotation dosyalarını tarar.

    Returns:
        class_map  : {class_name: [ann_file_path, ...]}
        unlabeled  : annotation'ı olmayan (rectangle nesne içermeyen) dosyalar
    """
    ann_dir = Path(ann_dir)
    class_map: dict[str, list] = {}
    unlabeled: list[Path] = []

    for ann_file in sorted(ann_dir.glob("*.json")):
        try:
            with open(ann_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            objects = [
                o for o in data.get("objects", [])
                if o.get("geometryType") == "rectangle"
            ]
            if not objects:
                unlabeled.append(ann_file)
            else:
                for obj in objects:
                    cls = obj.get("classTitle", "unknown")
                    class_map.setdefault(cls, [])
                    if ann_file not in class_map[cls]:
                        class_map[cls].append(ann_file)
        except Exception:
            unlabeled.append(ann_file)

    return class_map, unlabeled


def convert_supervisely_to_yolo(
    dataset_path: str | Path,
    output_path: str | Path,
    log_cb=print,
    included_classes: list[str] | None = None,
) -> bool:
    """
    Supervisely formatındaki veri setini YOLO formatına dönüştürür.

    Args:
        dataset_path     : 'ann/' ve 'img/' alt klasörlerini içeren ana dizin.
        output_path      : Çıktının yazılacağı dizin. 'yolo_dataset/' altında oluşturulur.
        log_cb           : İlerleme mesajlarını alan callable (varsayılan: print).
        included_classes : Dönüştürülecek sınıf listesi; None ise tümü dahil edilir.

    Returns:
        True  → dönüşüm başarılı
        False → kritik hata oluştu
    """
    dataset_path = Path(dataset_path)
    output_path = Path(output_path)
    ann_dir = dataset_path / "ann"
    img_dir = dataset_path / "img"

    if not ann_dir.exists() or not img_dir.exists():
        log_cb("HATA: 'ann' veya 'img' klasörü bulunamadı.\n")
        return False

    yolo_dir = output_path / "yolo_dataset"
    labels_dir = yolo_dir / "labels"
    images_dir = yolo_dir / "images"
    os.makedirs(labels_dir, exist_ok=True)
    os.makedirs(images_dir, exist_ok=True)

    log_cb("Sınıflar taranıyor...\n")
    class_map, _ = scan_dataset(ann_dir)
    all_classes = sorted(class_map.keys())

    if included_classes is None:
        included_classes = all_classes
    else:
        included_classes = sorted(included_classes)

    class_to_id = {c: i for i, c in enumerate(included_classes)}
    log_cb(f"Aktif sınıflar: {included_classes}\n")

    # classes.txt
    with open(yolo_dir / "classes.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(included_classes) + "\n")

    # dataset.yaml
    yaml = f"path: {yolo_dir.absolute()}\ntrain: images\nval: images\n\nnames:\n"
    for i, c in enumerate(included_classes):
        yaml += f"  {i}: {c}\n"
    with open(yolo_dir / "dataset.yaml", "w", encoding="utf-8") as f:
        f.write(yaml)

    log_cb("Dönüştürme başlıyor...\n")
    json_files = list(ann_dir.glob("*.json"))
    converted = skipped = 0

    for ann_file in json_files:
        try:
            with open(ann_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            w = data["size"]["width"]
            h = data["size"]["height"]
            base = ann_file.stem

            # Eşleşen görüntüyü bul
            img_path = None
            for ext in [".jpg", ".jpeg", ".png", ".bmp", ".webp"]:
                cand = img_dir / (base + ext)
                if cand.exists():
                    img_path = cand
                    break
            if img_path is None and (img_dir / base).exists():
                img_path = img_dir / base
            if img_path is None:
                log_cb(f"Resim bulunamadı: {ann_file.name}\n")
                skipped += 1
                continue

            lines = []
            for obj in data.get("objects", []):
                if obj.get("geometryType") != "rectangle":
                    continue
                cls = obj.get("classTitle", "")
                if cls not in included_classes:
                    continue
                pts = obj["points"]["exterior"]
                x1 = min(pts[0][0], pts[1][0])
                y1 = min(pts[0][1], pts[1][1])
                x2 = max(pts[0][0], pts[1][0])
                y2 = max(pts[0][1], pts[1][1])
                xc = max(0.0, min(1.0, (x1 + x2) / 2 / w))
                yc = max(0.0, min(1.0, (y1 + y2) / 2 / h))
                bw = max(0.0, min(1.0, (x2 - x1) / w))
                bh = max(0.0, min(1.0, (y2 - y1) / h))
                lines.append(f"{class_to_id[cls]} {xc:.6f} {yc:.6f} {bw:.6f} {bh:.6f}")

            txt_path = labels_dir / (img_path.stem + ".txt")
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + ("\n" if lines else ""))

            dest = images_dir / img_path.name
            if not dest.exists():
                shutil.copy(img_path, dest)
            converted += 1

        except Exception as e:
            log_cb(f"Hata {ann_file.name}: {e}\n")
            skipped += 1

    log_cb(f"\nBaşarılı: {converted} dosya dönüştürüldü, {skipped} atlandı.\n")
    log_cb(f"Çıktı: {yolo_dir}\n")
    return True
