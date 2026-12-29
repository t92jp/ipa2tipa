import csv
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNI2TIPA_DIR = os.path.join(BASE_DIR, "uni2tipa")
OUTPUT_PATH = os.path.join(BASE_DIR, "py", "ipa2tipa", "data.py")


def _read_tsv(name: str) -> dict[str, str]:
    path = os.path.join(UNI2TIPA_DIR, name)
    with open(path, encoding="utf-8") as f:
        reader = csv.reader(f, quoting=csv.QUOTE_NONE, delimiter="\t")
        return {row[0]: row[1] for row in reader if len(row) >= 2}


def load_tables() -> dict:
    """Load the mapping tables from uni2tipa/*.tsv."""
    return {
        "UNI2TIPA": [_read_tsv(f"uni2tipa{i}.tsv") for i in range(3)],
        "UNI2TIPA_TONE": _read_tsv("uni2tipa-tone.tsv"),
        "UNI2TIPA_RTONE": _read_tsv("uni2tipa-rtone.tsv"),
        "UNI2TIPA_SUPSUB": _read_tsv("uni2tipa-supsub.tsv"),
    }


def gen_data():
    data = load_tables()
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write("# Generated from uni2tipa/*.tsv. Do not edit manually.\n\n")
        f.write(f"UNI2TIPA = {repr(data['UNI2TIPA'])}\n\n")
        f.write(f"UNI2TIPA_TONE = {repr(data['UNI2TIPA_TONE'])}\n\n")
        f.write(f"UNI2TIPA_RTONE = {repr(data['UNI2TIPA_RTONE'])}\n\n")
        f.write(f"UNI2TIPA_SUPSUB = {repr(data['UNI2TIPA_SUPSUB'])}\n")

    print(f"Successfully generated {OUTPUT_PATH}")


if __name__ == "__main__":
    gen_data()
