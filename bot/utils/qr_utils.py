"""QR code utilities.

Provides a helper to generate PNG QR codes for a given code value.  This is mostly used by
the standalone ``generate_codes.py`` script, but is exposed here for completeness.
"""

from __future__ import annotations

import io
from typing import Optional

import qrcode
from PIL import Image

from ..config import settings


def make_qr_png(code: str, base_url: Optional[str] = None) -> bytes:
    """Generate a PNG QR code for the given code.

    Args:
        code: The unique alphanumeric code associated with a product.
        base_url: Optional base URL.  If not provided the value of
            ``settings.base_url`` is used.  The final URL will be
            ``{base_url}/u?code=<code>``.

    Returns:
        The PNG image bytes.
    """
    base = base_url or settings.base_url
    if not base:
        raise ValueError("No base URL configured for QR generation")
    url = f"{base.rstrip('/')}/u?code={code}"
    qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_Q)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()