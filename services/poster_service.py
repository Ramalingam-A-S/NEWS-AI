import os
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from utils.helpers import wrap_headline, clean_description, format_content
from services.image_service import get_best_image

OUTPUT_DIR = "posters"
POSTER_W, POSTER_H = 1080, 1080

COLORS = {
    "white":           (255, 255, 255),
    "light_gray":      (200, 200, 200),
    "badge_high":      (74, 222, 128),   # Soft green
    "badge_mid":       (250, 204, 21),   # Soft amber
    "badge_low":       (248, 113, 113),  # Soft red
}

def _load_serif(size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        "timesbd.ttf", "times.ttf", "Georgia.ttf", "georgiab.ttf",
        "DejaVuSerif-Bold.ttf", "DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", "arialbd.ttf"
    ]
    for name in candidates:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()

def _load_sans(size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        "arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf", 
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    ]
    for name in candidates:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()

def add_gradient_overlay(img: Image.Image, width: int, height: int) -> None:
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    start_y = int(height * 0.3)
    for y in range(start_y, height):
        progress = (y - start_y) / (height - start_y)
        opacity = int(245 * (progress ** 1.3))
        draw.line([(0, y), (width, y)], fill=(0, 0, 0, opacity))
        
    img.paste(overlay, (0, 0), overlay)

def generate_poster(
    headline: str,
    description: str,
    content: str,
    date: str,
    article_url: str = "",
    output_dir: str = OUTPUT_DIR,
) -> str:
    """
    Generate a highly visual 1080x1080 Instagram-ready cinematic news poster.
    """
    os.makedirs(output_dir, exist_ok=True)

    bg_img, img_attribution = get_best_image(headline, article_url)
    
    if bg_img is None:
        raise ValueError("Could not download any background image from API.")
        
    img = bg_img
    img = img.filter(ImageFilter.GaussianBlur(5))
    
    add_gradient_overlay(img, POSTER_W, int(POSTER_H * 1.1))
            
    draw = ImageDraw.Draw(img)

    font_brand    = _load_sans(26)
    font_badge    = _load_sans(18)
    
    font_headline = _load_serif(80)   # BIG
    font_desc     = _load_sans(38)    # medium
    font_content  = _load_sans(30)    # smaller
    font_date     = _load_sans(24)    # minimal

    MARGIN = 70

    draw.text((MARGIN, MARGIN), "✦ NewsBot", font=font_brand, fill=COLORS["white"])
    
    bbox_bing = draw.textbbox((0, 0), img_attribution, font=font_badge)
    w_bing = bbox_bing[2] - bbox_bing[0]
    draw.text((POSTER_W - MARGIN - w_bing, MARGIN - -5), img_attribution, font=font_badge, fill=(200, 200, 200, 200))

    headline_str = f'"{headline}"'
    wrapped_headline = wrap_headline(headline_str)
    
    desc_str = clean_description(description)
    wrapped_content = format_content(content)

    headline_y = int(POSTER_H * 0.43)
    
    draw.multiline_text((POSTER_W // 2 + 4, headline_y + 4), wrapped_headline, font=font_headline, fill=(0, 0, 0, 200), anchor="mm", align="center", spacing=10)
    draw.multiline_text((POSTER_W // 2, headline_y), wrapped_headline, font=font_headline, fill="white", anchor="mm", align="center", spacing=10)

    desc_y = int(POSTER_H * 0.58)
    draw.text((POSTER_W // 2 + 2, desc_y + 2), desc_str, font=font_desc, fill=(0, 0, 0, 200), anchor="ma")
    draw.text((POSTER_W // 2, desc_y), desc_str, font=font_desc, fill="#dddddd", anchor="ma")

    content_y = desc_y + 60
    draw.multiline_text((POSTER_W // 2 + 2, content_y + 2), wrapped_content, font=font_content, fill=(0, 0, 0, 200), anchor="ma", align="center", spacing=10)
    draw.multiline_text((POSTER_W // 2, content_y), wrapped_content, font=font_content, fill="#bbbbbb", anchor="ma", align="center", spacing=10)

    draw.text((POSTER_W // 2, POSTER_H - 60), date, font=font_date, fill="#aaaaaa", anchor="mm")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath  = os.path.join(output_dir, f"poster_{timestamp}.png")
    img.save(filepath, format="PNG")

    return os.path.abspath(filepath)
