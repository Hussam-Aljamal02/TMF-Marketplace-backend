from PIL import Image, ImageDraw, ImageFont, ImageOps
import io
import os
from django.core.files.uploadedfile import InMemoryUploadedFile


def compress_image(image, max_size=(1920, 1080), quality=85):
    img = Image.open(image)
    try:
        img = ImageOps.exif_transpose(img)
    except Exception:
        pass
    
    if img.mode in ('RGBA', 'LA', 'P'):
        bg = Image.new('RGB', img.size, (255, 255, 255))
        if img.mode == 'P':
            img = img.convert('RGBA')
        bg.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
        img = bg
    elif img.mode != 'RGB':
        img = img.convert('RGB')
    
    img.thumbnail(max_size, Image.Resampling.LANCZOS)
    output = io.BytesIO()
    img.save(output, format='JPEG', quality=quality, optimize=True)
    output.seek(0)
    return output


def add_watermark(image_bytes):
    if hasattr(image_bytes, 'seek'):
        image_bytes.seek(0)
    
    img = Image.open(image_bytes)
    try:
        img = ImageOps.exif_transpose(img)
    except Exception:
        pass
    
    if img.mode in ('RGBA', 'LA', 'P'):
        bg = Image.new('RGB', img.size, (255, 255, 255))
        if img.mode == 'P':
            img = img.convert('RGBA')
        bg.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
        img = bg
    elif img.mode != 'RGB':
        img = img.convert('RGB')
    
    logo_path = os.path.join(os.path.dirname(__file__), 'static', 'watermarks', 'tmf_logo.png')
    
    if not os.path.exists(logo_path):
        return _add_text_watermark(img)
    
    logo_img = Image.open(logo_path)
    logo_size = max(img.width, img.height) // 7
    logo_img = logo_img.resize((logo_size, logo_size), Image.Resampling.LANCZOS)
    
    position = ((img.width - logo_size) // 2, (img.height - logo_size) // 2)
    watermark_overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    
    if logo_img.mode == 'RGBA':
        watermark_overlay.paste(logo_img, position, logo_img)
    else:
        watermark_overlay.paste(logo_img, position)
    
    img_rgba = img.convert('RGBA')
    img = Image.alpha_composite(img_rgba, watermark_overlay).convert('RGB')
    
    output = io.BytesIO()
    img.save(output, format='JPEG', quality=85, optimize=True)
    output.seek(0)
    return output


def _add_text_watermark(img):
    watermark_overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(watermark_overlay)
    
    font_size = max(img.width, img.height) // 15
    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except:
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", font_size)
        except:
            font = ImageFont.load_default()
    
    text = "TMF"
    bbox = draw.textbbox((0, 0), text, font=font)
    position = ((img.width - (bbox[2] - bbox[0])) // 2, (img.height - (bbox[3] - bbox[1])) // 2)
    
    draw.text((position[0] + 3, position[1] + 3), text, font=font, fill=(0, 0, 0, 150))
    draw.text(position, text, font=font, fill=(255, 255, 255, 200))
    
    img = Image.alpha_composite(img.convert('RGBA'), watermark_overlay).convert('RGB')
    output = io.BytesIO()
    img.save(output, format='JPEG', quality=85, optimize=True)
    output.seek(0)
    return output


def create_in_memory_file(file_bytes, filename):
    current_pos = file_bytes.tell()
    file_bytes.seek(0, 2)
    file_size = file_bytes.tell()
    file_bytes.seek(current_pos)
    return InMemoryUploadedFile(file_bytes, None, filename, 'image/jpeg', file_size, None)
