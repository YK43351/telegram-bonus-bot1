#!/usr/bin/env python
"""Generate unique bonus codes and corresponding QR codes.

This script creates a specified number of codes, inserts them into the database,
exports an Excel file listing the codes and their values, and saves QR codes as PNG
images.  The QR codes encode the URL ``{BASE_URL}/u?code=<CODE>``.  Base URL and
database connection information are taken from environment variables (see
``.env.example``).

Usage example:

.. code-block:: bash

    python generate_codes.py --count 100 --value 20 --output-dir ./qr_codes

This will create 100 codes worth 20 points each, insert them into the database, write
``codes.xlsx`` into the current directory and save 100 PNG images into ``./qr_codes``.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import random
import string
from datetime import datetime
from pathlib import Path

import openpyxl

from bot.config import settings
from bot.db import get_session
from bot.models import Code
from bot.utils.qr_utils import make_qr_png


def generate_random_code(length: int = 8) -> str:
    """Generate a random alphanumeric code of the given length."""
    alphabet = string.ascii_uppercase + string.digits
    return ''.join(random.choices(alphabet, k=length))


async def insert_codes(count: int, value: int) -> list[str]:
    """Generate and insert codes into the database.

    Args:
        count: Number of codes to generate.
        value: Points value for each code.

    Returns:
        List of generated codes.
    """
    codes: list[str] = []
    async with get_session() as session:
        for _ in range(count):
            code_str = generate_random_code()
            # Avoid duplicates within this batch
            while code_str in codes:
                code_str = generate_random_code()
            codes.append(code_str)
            code_obj = Code(code=code_str, value=value)
            session.add(code_obj)
        # Commit occurs when context manager exits
    return codes


def export_excel(codes: list[str], value: int, output_path: Path) -> None:
    """Export codes to an Excel file with columns (code, value, created_at)."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "codes"
    ws.append(["code", "value", "created_at"])
    now = datetime.utcnow().isoformat()
    for code in codes:
        ws.append([code, value, now])
    wb.save(output_path)


def save_qr_images(codes: list[str], output_dir: Path) -> None:
    """Save PNG images of QR codes for each code to the given directory."""
    output_dir.mkdir(parents=True, exist_ok=True)
    for code in codes:
        png_bytes = make_qr_png(code)
        file_path = output_dir / f"{code}.png"
        with open(file_path, "wb") as f:
            f.write(png_bytes)


async def main() -> None:
    parser = argparse.ArgumentParser(description="Generate bonus codes and QR images")
    parser.add_argument("--count", type=int, default=10, help="Number of codes to generate")
    parser.add_argument("--value", type=int, default=10, help="Points value per code")
    parser.add_argument(
        "--output-dir", type=str, default="./qr_codes", help="Directory to save QR images"
    )
    parser.add_argument(
        "--excel", type=str, default="codes.xlsx", help="Filename for the Excel export"
    )
    args = parser.parse_args()
    if not settings.base_url:
        raise RuntimeError("BASE_URL must be set in the environment to generate QR codes")
    codes = await insert_codes(args.count, args.value)
    # export excel
    excel_path = Path(args.excel)
    export_excel(codes, args.value, excel_path)
    # save QR images
    output_path = Path(args.output_dir)
    save_qr_images(codes, output_path)
    print(f"Generated {len(codes)} codes. Excel saved to {excel_path}. QR images in {output_path}.")


if __name__ == "__main__":
    asyncio.run(main())