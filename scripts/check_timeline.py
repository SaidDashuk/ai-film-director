"""Check a single editorial timeline in decimal seconds or integer frames."""

import argparse
import csv
import re
import sys
from decimal import Decimal
from pathlib import Path


def read_boundary(value, unit, label):
    text = (value or "").strip()
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", text):
        raise ValueError(f"{label} — ожидается неотрицательное число, получено {text!r}.")
    number = Decimal(text)
    if unit == "frames" and number != number.to_integral_value():
        raise ValueError(f"{label} — в режиме frames нужны целые кадры.")
    return number


def check_timeline(source, unit, total):
    reader = csv.DictReader(source, strict=True)
    columns = reader.fieldnames or []
    if not {"shot", "start", "end"}.issubset(columns):
        raise ValueError("В заголовке CSV нужны поля shot,start,end.")
    if len(columns) != len(set(columns)):
        raise ValueError("Названия полей CSV должны быть уникальны.")

    shot_ids = set()
    previous_end = Decimal(0)
    for row in reader:
        location = f"Строка {reader.line_num}"
        if None in row:
            raise ValueError(f"{location} — значений больше, чем полей в заголовке.")
        shot = (row["shot"] or "").strip()
        if not shot:
            raise ValueError(f"{location} — пустой номер плана.")
        if shot in shot_ids:
            raise ValueError(f"{location} — номер плана {shot} повторяется.")
        start = read_boundary(row["start"], unit, f"{shot}, вход")
        end = read_boundary(row["end"], unit, f"{shot}, выход")
        if end <= start:
            raise ValueError(f"{shot} — выход {end} должен быть позже входа {start}.")
        if not shot_ids and start != 0:
            raise ValueError(f"{shot} — дорожка должна начинаться в 0, указан вход {start}.")
        if start != previous_end:
            issue = "разрыв" if start > previous_end else "наложение"
            raise ValueError(f"{shot} — {issue}. Предыдущий выход {previous_end}, вход {start}.")
        shot_ids.add(shot)
        previous_end = end

    if not shot_ids:
        raise ValueError("В ведомости нет планов.")
    if total is not None and previous_end != total:
        raise ValueError(f"Итог по ведомости {previous_end}, по заданию {total}.")
    return len(shot_ids), previous_end


def main():
    parser = argparse.ArgumentParser(description="Проверить непрерывную монтажную дорожку.")
    parser.add_argument("csv_file", type=Path, help="CSV UTF-8 с полями shot,start,end")
    parser.add_argument("--unit", choices=("seconds", "frames"), default="seconds",
                        help="единица измерения для всей ведомости")
    parser.add_argument("--total", help="хронометраж по заданию в той же единице")
    args = parser.parse_args()
    try:
        total = None
        if args.total is not None:
            total = read_boundary(args.total, args.unit, "Заданный итог")
        with args.csv_file.open(encoding="utf-8-sig", newline="") as source:
            count, end = check_timeline(source, args.unit, total)
    except (OSError, ValueError, csv.Error) as exc:
        print(exc, file=sys.stderr)
        return 1
    unit_name = "с" if args.unit == "seconds" else "кадр."
    print(f"Проверено планов {count}, общая длительность {end} {unit_name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
