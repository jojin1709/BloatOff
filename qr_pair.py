"""Decode QR codes from images (screenshot file) or a live webcam feed."""
import os
import time


def _reader():
    try:
        import zxingcpp
    except ImportError as e:
        raise RuntimeError(
            "QR scanner libraries not installed. Run: pip install zxing-cpp Pillow opencv-python-headless"
        ) from e
    fn = getattr(zxingcpp, "read_barcodes", None) or getattr(zxingcpp, "read_barcode", None)
    if fn is None:
        raise RuntimeError("zxing-cpp installed but has no barcode reader function.")
    return fn


def decode_pil_image(img, try_rotations=True):
    """Try to decode a QR from a PIL image. Returns payload text or None."""
    read_fn = _reader()
    candidates = [img]
    try:
        from PIL import ImageOps
        candidates.append(ImageOps.invert(img.convert("RGB")))
    except Exception:
        pass
    if try_rotations:
        for angle in (90, 180, 270):
            candidates.append(img.rotate(angle, expand=True))
    for cand in candidates:
        try:
            results = read_fn(cand)
        except Exception:
            continue
        if not results:
            continue
        items = results if isinstance(results, (list, tuple)) else [results]
        for r in items:
            text = getattr(r, "text", None)
            if text:
                return text
    return None


def payload_to_png(payload):
    """Render a QR payload string to PNG bytes (black on white, scannable)."""
    try:
        import qrcode
    except ImportError as e:
        raise RuntimeError("QR generator not installed. Run: pip install qrcode") from e
    import io
    img = qrcode.make(payload)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def decode_qr_image(path):
    try:
        from PIL import Image
    except ImportError as e:
        raise RuntimeError(
            "QR scanner libraries not installed. Run: pip install zxing-cpp Pillow opencv-python-headless"
        ) from e
    if not os.path.isfile(path):
        raise RuntimeError(f"Image not found: {path}")
    img = Image.open(path)
    text = decode_pil_image(img, try_rotations=True)
    if text:
        return text
    raise RuntimeError(
        "No QR code found in that image. Screenshot the QR on your phone clearly "
        "(full screen, no glare/crop) and try again."
    )


def scan_webcam(on_frame=None, should_cancel=lambda: False, camera_index=0, timeout_s=120):
    """Blocking webcam scan loop (call from a worker thread). on_frame(PIL.Image) per frame."""
    try:
        import cv2
        from PIL import Image
    except ImportError as e:
        raise RuntimeError(
            "Webcam support not installed. Run: pip install opencv-python-headless zxing-cpp Pillow"
        ) from e
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        raise RuntimeError("No webcam found (or camera is busy/in use by another app).")
    start = time.time()
    try:
        while time.time() - start < timeout_s and not should_cancel():
            ok, frame = cap.read()
            if not ok:
                time.sleep(0.05)
                continue
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil = Image.fromarray(rgb)
            if on_frame:
                on_frame(pil)
            text = decode_pil_image(pil, try_rotations=False)
            if text:
                return text
    finally:
        cap.release()
    raise RuntimeError(
        "QR not detected in time. Hold the phone steady, QR fully inside the frame, good light, then try again."
    )
