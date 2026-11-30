"""Dynamic image generator for Samsung TV notifications with customizable font size."""

import io
import os
import textwrap
from typing import Optional
from PIL import Image, ImageDraw, ImageFont

try:
    from .const import DEFAULT_FONT_SIZE
except ImportError:
    DEFAULT_FONT_SIZE = 40

FONTS_DIR = os.path.join(os.path.dirname(__file__), "fonts")
BUNDLED_BOLD = os.path.join(FONTS_DIR, "DejaVuSans-Bold.ttf")
BUNDLED_REGULAR = os.path.join(FONTS_DIR, "DejaVuSans.ttf")

SYSTEM_CANDIDATES_BOLD = [
    BUNDLED_BOLD,
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
]

SYSTEM_CANDIDATES_REGULAR = [
    BUNDLED_REGULAR,
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
]


def _get_font(candidates: list[str], size: int) -> ImageFont.ImageFont:
    """Return the first available TrueType font, or fall back to sized default."""
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()
    except Exception:
        return None


def generate_notification_image(
    message: str,
    title: Optional[str] = None,
    image_data: Optional[bytes] = None,
    style: str = "dark",
    font_size: int = DEFAULT_FONT_SIZE,
    footer_text: str = "Notification Home Assistant • Appuyez sur Retour pour fermer",
) -> bytes:
    """
    Generate a 1920x1080 JPEG image for the Samsung TV notification.
    Accepts custom font_size (default: 40).
    """
    width, height = 1920, 1080
    badge_title = (title or "NOTIFICATION").upper()
    font_size = max(24, min(font_size, 120))

    # Proportional sizes for badge and subtext
    badge_size = max(22, min(int(font_size * 0.55), 44))
    footer_size = max(18, min(int(font_size * 0.4), 30))

    # Style colors
    if style == "alert":
        bg_top, bg_bottom = (40, 15, 15), (20, 5, 5)
        card_bg = (55, 20, 20)
        border_color = (239, 68, 68)
        badge_bg = (239, 68, 68)
    elif style == "doorbell":
        bg_top, bg_bottom = (15, 30, 45), (10, 20, 30)
        card_bg = (20, 35, 55)
        border_color = (14, 165, 233)
        badge_bg = (14, 165, 233)
    elif style == "light":
        bg_top, bg_bottom = (240, 244, 248), (220, 228, 236)
        card_bg = (255, 255, 255)
        border_color = (99, 102, 241)
        badge_bg = (99, 102, 241)
    else:  # default 'dark'
        bg_top, bg_bottom = (15, 23, 42), (20, 25, 55)
        card_bg = (30, 41, 59)
        border_color = (99, 102, 241)
        badge_bg = (99, 102, 241)

    img = Image.new("RGB", (width, height), color=bg_top)
    draw = ImageDraw.Draw(img)

    # Background gradient
    for y in range(height):
        ratio = y / height
        r = int(bg_top[0] * (1 - ratio) + bg_bottom[0] * ratio)
        g = int(bg_top[1] * (1 - ratio) + bg_bottom[1] * ratio)
        b = int(bg_top[2] * (1 - ratio) + bg_bottom[2] * ratio)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Check for embedded photo
    has_photo = False
    embedded_photo = None
    if image_data:
        try:
            embedded_photo = Image.open(io.BytesIO(image_data))
            has_photo = True
        except Exception:
            has_photo = False

    font_badge = _get_font(SYSTEM_CANDIDATES_BOLD, badge_size)
    font_sub = _get_font(SYSTEM_CANDIDATES_REGULAR, footer_size)

    if has_photo and embedded_photo:
        # Layout with photo (Doorbell camera / snapshot + text)
        card_w, card_h = 1650, 850
        card_x = (width - card_w) // 2
        card_y = (height - card_h) // 2

        # Card shadow
        draw.rounded_rectangle(
            [(card_x + 14, card_y + 18), (card_x + card_w + 14, card_y + card_h + 18)],
            radius=34,
            fill=(5, 8, 15),
        )
        # Card body
        draw.rounded_rectangle(
            [(card_x, card_y), (card_x + card_w, card_y + card_h)],
            radius=34,
            fill=card_bg,
            outline=border_color,
            width=5,
        )

        # Left side: Photo box
        photo_box_w, photo_box_h = 880, 720
        photo_x = card_x + 60
        photo_y = card_y + 65

        embedded_photo.thumbnail((photo_box_w, photo_box_h), Image.Resampling.LANCZOS)
        px_offset = photo_x + (photo_box_w - embedded_photo.width) // 2
        py_offset = photo_y + (photo_box_h - embedded_photo.height) // 2
        img.paste(embedded_photo, (px_offset, py_offset))

        draw.rounded_rectangle(
            [(px_offset - 3, py_offset - 3), (px_offset + embedded_photo.width + 3, py_offset + embedded_photo.height + 3)],
            radius=14,
            outline=(100, 116, 139),
            width=3,
        )

        # Right side: Text details
        text_x = card_x + 990
        available_text_w = card_w - 990 - 60

        # Badge
        b_bbox = font_badge.getbbox(badge_title) if font_badge else (0, 0, 160, badge_size)
        bw = b_bbox[2] - b_bbox[0]
        bh = b_bbox[3] - b_bbox[1]
        draw.rounded_rectangle(
            [(text_x, photo_y), (text_x + bw + 44, photo_y + bh + 20)],
            radius=14,
            fill=badge_bg,
        )
        draw.text((text_x + 22, photo_y + 8), badge_title, font=font_badge, fill=(255, 255, 255))

        # Message
        current_msg_size = min(font_size, 64)
        font_msg = _get_font(SYSTEM_CANDIDATES_BOLD, current_msg_size)
        char_wrap = max(14, int(available_text_w / (current_msg_size * 0.58)))
        wrapped_lines = textwrap.wrap(message, width=char_wrap)

        line_h = int(current_msg_size * 1.3)
        my = photo_y + 115
        for line in wrapped_lines[:6]:
            draw.text((text_x, my), line, font=font_msg, fill=(255, 255, 255))
            my += line_h

        # Footer inside card
        draw.text((text_x, card_y + card_h - 70), footer_text, font=font_sub, fill=(148, 163, 184))

    else:
        # Layout text-only (Configurable font size)
        card_w, card_h = 1450, 580
        card_x = (width - card_w) // 2
        card_y = (height - card_h) // 2

        # Card shadow
        draw.rounded_rectangle(
            [(card_x + 12, card_y + 16), (card_x + card_w + 12, card_y + card_h + 16)],
            radius=34,
            fill=(5, 8, 15),
        )
        # Card body
        draw.rounded_rectangle(
            [(card_x, card_y), (card_x + card_w, card_y + card_h)],
            radius=34,
            fill=card_bg,
            outline=border_color,
            width=5,
        )

        # Badge
        b_bbox = font_badge.getbbox(badge_title) if font_badge else (0, 0, 160, badge_size)
        bw = b_bbox[2] - b_bbox[0]
        bh = b_bbox[3] - b_bbox[1]
        bx0 = (width - (bw + 50)) // 2
        by0 = card_y + 55
        draw.rounded_rectangle(
            [(bx0, by0), (bx0 + bw + 50, by0 + bh + 22)],
            radius=14,
            fill=badge_bg,
        )
        draw.text((bx0 + 25, by0 + 9), badge_title, font=font_badge, fill=(255, 255, 255))

        # Message with user-defined font size
        font_msg = _get_font(SYSTEM_CANDIDATES_BOLD, font_size)
        char_wrap = max(18, int((card_w - 180) / (font_size * 0.58)))
        wrapped = textwrap.wrap(message, width=char_wrap)

        line_height = int(font_size * 1.35)
        total_text_h = len(wrapped) * line_height
        msg_y = card_y + 175 + (190 - total_text_h) // 2

        for line in wrapped:
            l_bbox = font_msg.getbbox(line) if font_msg else (0, 0, 300, font_size)
            lw = l_bbox[2] - l_bbox[0]
            lx = (width - lw) // 2
            draw.text((lx, msg_y), line, font=font_msg, fill=(255, 255, 255))
            msg_y += line_height

        # Divider
        draw.line(
            [(card_x + 100, card_y + 435), (card_x + card_w - 100, card_y + 435)],
            fill=(51, 65, 85),
            width=2,
        )

        # Footer
        sub_bbox = font_sub.getbbox(footer_text) if font_sub else (0, 0, 400, footer_size)
        sub_w = sub_bbox[2] - sub_bbox[0]
        sub_x = (width - sub_w) // 2
        sub_y = card_y + 480
        draw.text((sub_x, sub_y), footer_text, font=font_sub, fill=(148, 163, 184))

    out = io.BytesIO()
    img.save(out, format="JPEG", quality=95)
    return out.getvalue()
