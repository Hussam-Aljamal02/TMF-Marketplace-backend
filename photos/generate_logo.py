"""Generate TMF logo image"""
from PIL import Image, ImageDraw
import os

def generate_logo():
    """Generate the TMF logo: orange circle with incomplete square frame"""
    # Create a 200x200 image with transparent background
    size = 200
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Orange color: rgb(227, 103, 42)
    orange = (227, 103, 42, 255)
    # Dark blue/navy for bottom and right segments
    navy = (30, 58, 138, 255)
    
    center = size // 2
    circle_radius = 50
    frame_width = 15
    frame_length = 80  # Length of each L-shaped segment
    
    # Draw orange circle in center
    circle_bbox = (
        center - circle_radius,
        center - circle_radius,
        center + circle_radius,
        center + circle_radius
    )
    draw.ellipse(circle_bbox, fill=orange)
    
    # Draw incomplete square frame (L-shaped segments)
    # Top-left (orange): top and left segments
    # Top segment (horizontal)
    draw.rectangle(
        (center - frame_length, center - frame_length - frame_width,
         center + frame_length, center - frame_length),
        fill=orange
    )
    # Left segment (vertical)
    draw.rectangle(
        (center - frame_length - frame_width, center - frame_length,
         center - frame_length, center + frame_length),
        fill=orange
    )
    
    # Bottom-right (navy): bottom and right segments
    # Bottom segment (horizontal)
    draw.rectangle(
        (center - frame_length, center + frame_length,
         center + frame_length, center + frame_length + frame_width),
        fill=navy
    )
    # Right segment (vertical)
    draw.rectangle(
        (center + frame_length, center - frame_length,
         center + frame_length + frame_width, center + frame_length),
        fill=navy
    )
    
    # Round the corners slightly
    # This is a simplified version - for better rounded corners, use ImageOps
    
    return img

if __name__ == '__main__':
    # Generate logo
    logo = generate_logo()
    
    # Save to backend watermarks folder
    backend_path = os.path.join('static', 'watermarks', 'tmf_logo.png')
    os.makedirs(os.path.dirname(backend_path), exist_ok=True)
    logo.save(backend_path, 'PNG')
    print(f"Logo saved to {backend_path}")
    
    # Also save to frontend public/images folder
    frontend_path = os.path.join('..', '..', 'TMF-Marketplace-frontend', 'public', 'images', 'tmf_logo.png')
    os.makedirs(os.path.dirname(frontend_path), exist_ok=True)
    logo.save(frontend_path, 'PNG')
    print(f"Logo saved to {frontend_path}")

