"""Chuẩn hóa ảnh chữ viết tay cho mô hình: cắt sát nét chữ, đưa vào giữa khung vuông, thu về 32x32.
Dùng chung cho lúc huấn luyện (ảnh trong bộ dữ liệu) và lúc chạy trong app (nét vẽ trên bảng viết tay),
để hai nguồn ảnh có cùng dạng."""

from __future__ import annotations

import numpy as np
from PIL import Image

SIZE = 32  # kích thước đầu vào của mạng
PAD = 3    # lề quanh chữ sau khi chuẩn hóa


def normalize(img: Image.Image) -> np.ndarray:
    """Ảnh bất kỳ (nét tối trên nền sáng) -> mảng float32 SIZE x SIZE, nét = 1, nền = 0."""
    g = np.asarray(img.convert("L"), dtype=np.float32) / 255.0
    ink = 1.0 - g
    mask = ink > 0.25
    if not mask.any():
        return np.zeros((SIZE, SIZE), np.float32)
    ys, xs = np.where(mask)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    crop = ink[y0:y1, x0:x1]
    h, w = crop.shape
    side = max(h, w)
    sq = np.zeros((side, side), np.float32)
    sq[(side - h) // 2:(side - h) // 2 + h, (side - w) // 2:(side - w) // 2 + w] = crop
    inner = SIZE - 2 * PAD
    im = Image.fromarray((sq * 255).astype(np.uint8)).resize((inner, inner), Image.BILINEAR)
    out = np.zeros((SIZE, SIZE), np.float32)
    out[PAD:PAD + inner, PAD:PAD + inner] = np.asarray(im, dtype=np.float32) / 255.0
    return np.clip(out * 1.6, 0, 1)  # làm nét đậm hơn một chút cho đồng đều
