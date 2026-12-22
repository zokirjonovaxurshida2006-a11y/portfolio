"""CSV input validation and export to a new, non-overwriting directory."""

import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory


def read_csv(path: Path):
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, [])
        if not header or any(not field.strip() for field in header):
            raise ValueError("CSV sarlavhasi yoki ustun nomi bo‘sh.")
        if len(set(header)) != len(header):
            raise ValueError("CSV sarlavhasida ustun nomi takrorlangan.")
        rows = []
        for values in reader:
            if not values:
                continue
            if len(values) != len(header):
                raise ValueError(f"{reader.line_num}-satrda ustunlar soni noto‘g‘ri.")
            rows.append(dict(zip(header, values)))
        return header, rows


def write_result(out: Path, header, parts, report):
    if out.exists() or out.is_symlink():
        raise FileExistsError(f"{out} mavjud. Yangi papka nomini tanlang.")
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent, prefix=".ajrat-") as tmp:
        stage = Path(tmp)
        for name, records in parts.items():
            with (stage / f"{name}.csv").open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=header)
                writer.writeheader()
                writer.writerows(records)
        (stage / "report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        # Reserve the destination exclusively, even if two runs finish together.
        out.mkdir()
        written = []
        try:
            for file in stage.iterdir():
                dest = out / file.name
                file.rename(dest)
                written.append(dest)
        except OSError:
            for file in written:
                file.unlink(missing_ok=True)
            out.rmdir()
            raise
