# ============================================================
# Screenshot Module
# Captures the screen at regular intervals
# ============================================================

import io
import time
import os
import base64
import PIL.ImageGrab as ImageGrab
import PIL.Image


def capture_screen():
    """Captures the current screen and returns the image"""
    return ImageGrab.grab()


def save_screenshot(image, folder="screenshots"):
    """Saves the screenshot to a folder with a timestamp"""
    os.makedirs(folder, exist_ok=True)
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    filepath = os.path.join(folder, f"screenshot_{timestamp}.png")
    image.save(filepath)
    return filepath


def compress_screenshot_jpeg(image, max_width=1280, quality=60):
    """
    Resizes and compresses the image in JPEG format
    max_width : maximum width in pixels
    quality   : compression quality (1-100)
    """
    image = image.convert("RGB")
    if image.width > max_width:
        ratio = max_width / image.width
        new_height = int(image.height * ratio)
        image = image.resize((max_width, new_height))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=quality)
    buffer.seek(0)
    return image, buffer


def image_to_base64(buffer):
    """
    Converts image buffer to base64 string
    Required format for Ollama vision API
    """
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


def get_screen_as_base64(max_width=1280, quality=60):
    """
    Captures the screen, compresses it and returns base64 string
    Ready to be sent directly to Ollama
    """
    image = capture_screen()
    image, buffer = compress_screenshot_jpeg(image, max_width, quality)
    img_base64 = image_to_base64(buffer)
    return img_base64, buffer