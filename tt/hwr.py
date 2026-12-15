"""Nhận dạng chữ Hán viết tay bằng mạng CNN đã huấn luyện (xem dli/handwriting_cnn.ipynb).

Chạy bằng NumPy thuần trên máy chủ, không cần PyTorch hay GPU. Trọng số đã gộp BatchNorm vào tích chập.
Kiến trúc: [conv32, pool] [conv64, pool] [conv128, conv128, pool] [conv256, trung bình toàn cục] -> fc.
"""

from __future__ import annotations

import base64
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

SIZE, PAD = 32, 3
POOL_AFTER = {0, 1, 3}


def normalize(img: Image.Image) -> np.ndarray:
    """Giống hệt dli/hwdata.py: cắt sát nét chữ, đặt giữa khung vuông, thu về 32x32, nét = 1."""
    g = np.asarray(img.convert("L"), dtype=np.float32) / 255.0
    ink = 1.0 - g
    mask = ink > 0.25
    if not mask.any():
        return np.zeros((SIZE, SIZE), np.float32)
    ys, xs = np.where(mask)
    crop = ink[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = crop.shape
    side = max(h, w)
    sq = np.zeros((side, side), np.float32)
    sq[(side - h) // 2:(side - h) // 2 + h, (side - w) // 2:(side - w) // 2 + w] = crop
    inner = SIZE - 2 * PAD
    im = Image.fromarray((sq * 255).astype(np.uint8)).resize((inner, inner), Image.BILINEAR)
    out = np.zeros((SIZE, SIZE), np.float32)
    out[PAD:PAD + inner, PAD:PAD + inner] = np.asarray(im, dtype=np.float32) / 255.0
    return np.clip(out * 1.6, 0, 1)


def _conv3(x: np.ndarray, w: np.ndarray, b: np.ndarray) -> np.ndarray:
    """x (C,H,W), w (O,C,3,3) -> (O,H,W), đệm 1, dùng im2col."""
    c, h, wd = x.shape
    xp = np.pad(x, ((0, 0), (1, 1), (1, 1)))
    cols = np.empty((c, 9, h, wd), np.float32)
    k = 0
    for dy in range(3):
        for dx in range(3):
            cols[:, k] = xp[:, dy:dy + h, dx:dx + wd]
            k += 1
    out = w.reshape(w.shape[0], -1) @ cols.reshape(c * 9, h * wd)
    return (out + b[:, None]).reshape(w.shape[0], h, wd)


class HanziCNN:
    def __init__(self, weights: str | Path, labels: str | Path):
        z = np.load(weights)
        self.convs = [(z[f"w{i}"].astype(np.float32), z[f"b{i}"].astype(np.float32)) for i in range(5)]
        self.fw, self.fb = z["fw"].astype(np.float32), z["fb"].astype(np.float32)
        self.labels: list[str] = json.loads(Path(labels).read_text("utf-8"))

    def predict_array(self, a: np.ndarray, k: int = 5) -> list[tuple[str, float]]:
        x = a.astype(np.float32)[None]
        for i, (w, b) in enumerate(self.convs):
            x = np.maximum(_conv3(x, w, b), 0)
            if i in POOL_AFTER:
                c, h, wd = x.shape
                x = x.reshape(c, h // 2, 2, wd // 2, 2).max(axis=(2, 4))
        logits = self.fw @ x.mean(axis=(1, 2)) + self.fb
        p = np.exp(logits - logits.max())
        p /= p.sum()
        top = np.argsort(-p)[:k]
        return [(self.labels[i], float(p[i])) for i in top]

    def predict_image(self, img: Image.Image, k: int = 5) -> list[tuple[str, float]]:
        return self.predict_array(normalize(img), k)

    def array_from_data_url(self, url: str) -> np.ndarray:
        raw = base64.b64decode(url.split(",", 1)[1])
        img = Image.open(io.BytesIO(raw)).convert("RGBA")
        bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
        bg.alpha_composite(img)
        return normalize(bg.convert("RGB"))

    def predict_data_url(self, url: str, k: int = 5) -> list[tuple[str, float]]:
        return self.predict_array(self.array_from_data_url(url), k)


def to_png_b64(a: np.ndarray) -> str:
    """Ảnh 32x32 đã chuẩn hóa -> PNG base64 nhỏ (khoảng 0,5 KB) để lưu làm dữ liệu huấn luyện."""
    b = io.BytesIO()
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(b, "PNG")
    return base64.b64encode(b.getvalue()).decode()


_D = Path(__file__).parent / "data"
MODEL: HanziCNN | None = HanziCNN(_D / "hanzi_cnn.npz", _D / "hanzi_labels.json") if (_D / "hanzi_cnn.npz").exists() else None
