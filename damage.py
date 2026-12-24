"""Stress test: make a clean page look like the copies people really have. The same page always gets the same damage."""
import zlib
import cv2
import numpy as np
from PIL import Image

def _rng(number, page, kind): return np.random.default_rng(zlib.crc32(f"{number}|{page}|{kind}".encode()))
def _noise(a, rng, spread):
    cv2.setRNGSeed(int(rng.integers(1 << 30))); return cv2.add(a, cv2.randn(np.zeros(a.shape, np.int16), 0, spread), dtype=cv2.CV_8U)

def phone_photo(img, number, page):
    """Photographed at an angle, with a shadow, slight blur and strong JPEG compression."""
    r = _rng(number, page, "photo"); a = np.asarray(img.convert("RGB")); h, w = a.shape[:2]
    corner = r.uniform(0.01, 0.055, (4, 2)) * [w, h]; sign = np.array([[1, 1], [-1, 1], [-1, -1], [1, -1]])
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]]); m = cv2.getPerspectiveTransform(src, np.float32(src + corner * sign))
    a = cv2.warpPerspective(a, m, (w, h), flags=cv2.INTER_AREA, borderValue=(92, 84, 76))
    small = cv2.resize(r.uniform(0.45, 1.0, (3, 3)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC).clip(0.4, 1)
    a = (a * small[..., None] * np.float32([1.0, 0.97, 0.9])).clip(0, 255).astype(np.uint8)
    a = _noise(cv2.GaussianBlur(a, (0, 0), 1.15), r, 7)
    return Image.fromarray(cv2.cvtColor(cv2.imdecode(cv2.imencode(".jpg", cv2.cvtColor(a, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 38])[1], 1), cv2.COLOR_BGR2RGB))

def old_fax(img, number, page):
    """Copied many times: low resolution, crooked, only black and white, with specks."""
    r = _rng(number, page, "fax"); a = np.asarray(img.convert("L")); h, w = a.shape; k = 0.56
    m = cv2.getRotationMatrix2D((w / 2, h / 2), float(r.uniform(0.6, 1.8) * r.choice([-1, 1])), 1)
    a = cv2.warpAffine(a, m, (w, h), flags=cv2.INTER_LINEAR, borderValue=255)
    a = cv2.resize(a, (int(w * k), int(h * k)), interpolation=cv2.INTER_AREA); a = np.where(a > r.integers(158, 176), 255, 0).astype(np.uint8)
    specks = r.random(a.shape); a[specks < 0.0035] = 0; a[specks > 0.985] = 255
    return Image.fromarray(cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR)).convert("RGB")

def office_stamp(img, number, page):
    """A round office stamp and a pen line across the top of page 1; later pages get a pen mark."""
    r = _rng(number, page, "stamp"); a = np.asarray(img.convert("RGB")).copy(); h, w = a.shape[:2]; ink = np.full_like(a, 255); blue, red = (58, 52, 150), (170, 40, 48)
    if page == 1:
        c = (int(w * r.uniform(0.24, 0.40)), int(h * r.uniform(0.15, 0.24))); s = int(w * 0.105)
        for q, t in ((s, 5), (int(s * 0.72), 3)): cv2.circle(ink, c, q, blue, t, cv2.LINE_AA)
        for i, word in enumerate(("RECEIVED", "INWARD DESK")):
            size = 0.95 if i == 0 else 0.62; tw = cv2.getTextSize(word, cv2.FONT_HERSHEY_DUPLEX, size, 2)[0][0]
            cv2.putText(ink, word, (c[0] - tw // 2, c[1] + 4 + i * 30), cv2.FONT_HERSHEY_DUPLEX, size, blue, 2, cv2.LINE_AA)
        ink = cv2.warpAffine(ink, cv2.getRotationMatrix2D(c, float(r.uniform(-24, 24)), 1), (w, h), borderValue=(255, 255, 255))
    y = int(h * (r.uniform(0.14, 0.24) if page == 1 else r.uniform(0.3, 0.7))); x = np.linspace(w * 0.55, w * 0.93, 60)
    pts = np.stack([x, y + 13 * np.sin(np.linspace(0, r.uniform(5, 9), 60))], 1).astype(np.int32)
    cv2.polylines(ink, [pts], False, red, 4, cv2.LINE_AA)
    return Image.fromarray(np.minimum(a, cv2.addWeighted(ink, 0.9, np.full_like(ink, 255), 0.1, 0)))

DAMAGE = {"photo": phone_photo, "fax": old_fax, "stamp": office_stamp}
