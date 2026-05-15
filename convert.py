"""
convert.py
----------
Komut satırı arayüzü (CLI).
Örnek kullanım:
    python convert.py --path /veri/seti/dizini
"""

import argparse
from converter.core import convert_supervisely_to_yolo


def main():
    parser = argparse.ArgumentParser(
        description="Supervisely JSON veri setini YOLO formatına çevirir."
    )
    parser.add_argument(
        "--path",
        type=str,
        required=True,
        help="'ann' ve 'img' klasörlerini içeren dizin yolu",
    )
    args = parser.parse_args()
    convert_supervisely_to_yolo(args.path, args.path)


if __name__ == "__main__":
    main()
