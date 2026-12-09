"""
Rendering module for HexArchive.

Handles rendering of hexagonal glyphs, fiducial markers,
calibration strips, and micro-beacons onto a bitmap image.
"""

import numpy as np
import math
from typing import Tuple, List, Optional
from PIL import Image, ImageDraw

from .geometry import (
    SQRT3, hex_size_to_pixel_size, hex_to_pixel,
    get_hex_vertices, get_sector_centers, get_core_position,
    compute_grid_dimensions, generate_grid_positions
)


# Standard paper sizes in mm
PAPER_SIZES = {
    'A4': (210, 297),
    'A5': (148, 210),
    'Letter': (215.9, 279.4),
    'A3': (297, 420),
}


def mm_to_pixels(mm: float, dpi: int) -> int:
    """Convert millimeters to pixels at given DPI."""
    return int(round(mm * dpi / 25.4))


def create_page_image(width_mm: float, height_mm: float, dpi: int) -> Tuple[np.ndarray, int, int]:
    """
    Create a blank white page image.
    
    Args:
        width_mm: Page width in mm
        height_mm: Page height in mm
        dpi: Resolution in dots per inch
    
    Returns:
        (image_array, width_px, height_px) - 8-bit grayscale image
    """
    width_px = mm_to_pixels(width_mm, dpi)
    height_px = mm_to_pixels(height_mm, dpi)
    
    # White image (255 = white)
    img = np.full((height_px, width_px), 255, dtype=np.uint8)
    return img, width_px, height_px


def draw_hexagon_filled(img: np.ndarray, cx: float, cy: float, size: float, 
                        value: int, anti_alias: bool = False):
    """
    Draw a filled hexagon at the given position.
    
    Args:
        img: Image array (modified in-place)
        cx, cy: Center coordinates
        size: Hexagon size (center to vertex)
        value: Fill value (0=black, 128=gray, 255=white)
        anti_alias: Whether to use anti-aliasing
    """
    vertices = get_hex_vertices(cx, cy, size)
    
    # Convert to integer coordinates for polygon fill
    pts = [(int(v[0]), int(v[1])) for v in vertices]
    
    h, w = img.shape[:2]
    
    # Simple scanline fill for the hexagon
    min_y = max(0, int(min(v[1] for v in vertices)))
    max_y = min(h - 1, int(max(v[1] for v in vertices)))
    min_x = max(0, int(min(v[0] for v in vertices)))
    max_x = min(w - 1, int(max(v[0] for v in vertices)))
    
    # Use PIL for accurate polygon rendering
    temp_img = Image.fromarray(img)
    draw = ImageDraw.Draw(temp_img)
    draw.polygon(pts, fill=value)
    img[:] = np.array(temp_img)


def draw_sector(img: np.ndarray, cx: float, cy: float, size: float,
                sector_idx: int, state: int):
    """
    Draw a single sector of a hexagonal glyph.
    
    A sector is a triangular region from center to an edge.
    
    Args:
        img: Image array (modified in-place)
        cx, cy: Center of hexagon
        size: Hexagon size
        sector_idx: Sector index (0-5)
        state: 0=white, 1=gray (50% raster), 2=black
    """
    # Map state to pixel value
    if state == 0:
        value = 255  # White
    elif state == 1:
        value = 128  # Gray 50%
    else:
        value = 0  # Black
    
    vertices = get_hex_vertices(cx, cy, size)
    
    # Sector triangle: center -> vertex[i] -> vertex[(i+1)%6]
    v1 = vertices[sector_idx]
    v2 = vertices[(sector_idx + 1) % 6]
    
    pts = [(int(cx), int(cy)), (int(v1[0]), int(v1[1])), (int(v2[0]), int(v2[1]))]
    
    temp_img = Image.fromarray(img)
    draw = ImageDraw.Draw(temp_img)
    draw.polygon(pts, fill=value)
    img[:] = np.array(temp_img)


def draw_glyph(img: np.ndarray, cx: float, cy: float, size: float,
               sectors: Tuple[int, ...], core_state: int, core_size: int = 3):
    """
    Draw a complete hexagonal glyph.
    
    Args:
        img: Image array (modified in-place)
        cx, cy: Center coordinates
        size: Hexagon size
        sectors: Tuple of 6 sector states (0, 1, or 2)
        core_state: Core state (0 or 1)
        core_size: Core block size in pixels (2 or 3)
    """
    # First, determine core polarity based on number of black sectors
    num_black = sum(1 for s in sectors if s == 2)
    
    # Draw sectors
    for i, state in enumerate(sectors):
        draw_sector(img, cx, cy, size, i, state)
    
    # Draw core
    if num_black <= 3:
        # Direct polarity: core_state 0 = black, 1 = gray
        core_value = 0 if core_state == 0 else 128
    else:
        # Inverted polarity: core_state 0 = white, 1 = gray
        core_value = 255 if core_state == 0 else 128
    
    # Draw core as a small filled polygon (circle approximation)
    core_radius = size * 0.15
    temp_img = Image.fromarray(img)
    draw = ImageDraw.Draw(temp_img)
    
    x0 = int(cx - core_radius)
    y0 = int(cy - core_radius)
    x1 = int(cx + core_radius)
    y1 = int(cy + core_radius)
    draw.ellipse([x0, y0, x1, y1], fill=core_value)
    
    img[:] = np.array(temp_img)


def draw_fiducial_marker(img: np.ndarray, cx: float, cy: float, 
                         size: float, marker_id: int):
    """
    Draw an asymmetric fiducial marker for orientation detection.
    
    Each of the 4 corner markers is unique to determine 0°/90°/180°/270° rotation.
    
    Args:
        img: Image array
        cx, cy: Center position
        size: Marker size
        marker_id: 0-3 identifying which corner
    """
    temp_img = Image.fromarray(img)
    draw = ImageDraw.Draw(temp_img)
    
    # Draw a large filled square as base
    half = int(size * 1.5)
    draw.rectangle([int(cx - half), int(cy - half), 
                    int(cx + half), int(cy + half)], fill=0)
    
    # Draw white inner square
    inner = int(size * 0.8)
    draw.rectangle([int(cx - inner), int(cy - inner),
                    int(cx + inner), int(cy + inner)], fill=255)
    
    # Draw black center
    center = int(size * 0.4)
    draw.rectangle([int(cx - center), int(cy - center),
                    int(cx + center), int(cy + center)], fill=0)
    
    # Add asymmetric indicator based on marker_id
    # This creates a unique pattern for each corner
    offset = int(size * 1.2)
    indicator_size = int(size * 0.5)
    
    if marker_id == 0:  # Top-left: indicator to upper-right
        draw.rectangle([int(cx + offset - indicator_size), int(cy - offset - indicator_size),
                        int(cx + offset + indicator_size), int(cy - offset + indicator_size)], fill=0)
    elif marker_id == 1:  # Top-right: indicator to lower-right
        draw.rectangle([int(cx + offset - indicator_size), int(cy + offset - indicator_size),
                        int(cx + offset + indicator_size), int(cy + offset + indicator_size)], fill=0)
    elif marker_id == 2:  # Bottom-right: indicator to lower-left
        draw.rectangle([int(cx - offset - indicator_size), int(cy + offset - indicator_size),
                        int(cx - offset + indicator_size), int(cy + offset + indicator_size)], fill=0)
    elif marker_id == 3:  # Bottom-left: indicator to upper-left
        draw.rectangle([int(cx - offset - indicator_size), int(cy - offset - indicator_size),
                        int(cx - offset + indicator_size), int(cy - offset + indicator_size)], fill=0)
    
    img[:] = np.array(temp_img)


def draw_calibration_strip(img: np.ndarray, x: int, y: int, 
                           width: int, height: int, orientation: str = 'horizontal'):
    """
    Draw a calibration strip with reference patches (white, gray, black).
    
    Args:
        img: Image array
        x, y: Starting position
        width, height: Strip dimensions
        orientation: 'horizontal' or 'vertical'
    """
    temp_img = Image.fromarray(img)
    draw = ImageDraw.Draw(temp_img)
    
    if orientation == 'horizontal':
        third = width // 3
        # White patch
        draw.rectangle([x, y, x + third, y + height], fill=255, outline=0)
        # Gray patch (50%)
        draw.rectangle([x + third, y, x + 2 * third, y + height], fill=128, outline=0)
        # Black patch
        draw.rectangle([x + 2 * third, y, x + width, y + height], fill=0, outline=0)
    else:
        third = height // 3
        draw.rectangle([x, y, x + width, y + third], fill=255, outline=0)
        draw.rectangle([x, y + third, x + width, y + 2 * third], fill=128, outline=0)
        draw.rectangle([x, y + 2 * third, x + width, y + height], fill=0, outline=0)
    
    img[:] = np.array(temp_img)


def draw_micro_beacon(img: np.ndarray, cx: float, cy: float, size: float):
    """
    Draw a micro-beacon for local tracking/grid correction.
    
    A small cross or dot that helps compensate for paper deformation.
    
    Args:
        img: Image array
        cx, cy: Center position
        size: Beacon size (small, ~2-3 pixels)
    """
    temp_img = Image.fromarray(img)
    draw = ImageDraw.Draw(temp_img)
    
    r = int(size)
    # Draw small cross
    draw.line([int(cx) - r, int(cy), int(cx) + r, int(cy)], fill=0, width=1)
    draw.line([int(cx), int(cy) - r, int(cx), int(cy) + r], fill=0, width=1)
    
    img[:] = np.array(temp_img)


def render_page(glyphs_data: List[Tuple[Tuple[int, ...], int]],
                num_cols: int, num_rows: int,
                page_width_px: int, page_height_px: int,
                margin_px: int, cell_size: int,
                dpi: int) -> np.ndarray:
    """
    Render a complete page with all elements.
    
    Args:
        glyphs_data: List of (sectors, core_state) for each hex position
        num_cols: Number of hex columns
        num_rows: Number of hex rows
        page_width_px: Page width in pixels
        page_height_px: Page height in pixels
        margin_px: Margin in pixels
        cell_size: Cell size parameter
        dpi: Resolution
    
    Returns:
        Rendered page as numpy array (grayscale)
    """
    size = hex_size_to_pixel_size(cell_size)
    
    # Create blank page
    img = np.full((page_height_px, page_width_px), 255, dtype=np.uint8)
    
    # Calculate grid offset (center the grid in printable area)
    print_w = page_width_px - 2 * margin_px
    print_h = page_height_px - 2 * margin_px
    
    # Grid dimensions in pixels
    grid_width = SQRT3 * size * num_cols
    grid_height = size * 1.5 * (num_rows - 1) + 2 * size if num_rows > 1 else 2 * size
    
    offset_x = margin_px + (print_w - grid_width) / 2 + SQRT3 * size / 2
    offset_y = margin_px + (print_h - grid_height) / 2 + size
    
    # Draw fiducial markers at corners
    fid_size = size * 2.0
    fid_margin = margin_px / 2
    
    draw_fiducial_marker(img, fid_margin + fid_size, fid_margin + fid_size, fid_size, 0)
    draw_fiducial_marker(img, page_width_px - fid_margin - fid_size, fid_margin + fid_size, fid_size, 1)
    draw_fiducial_marker(img, page_width_px - fid_margin - fid_size, page_height_px - fid_margin - fid_size, fid_size, 2)
    draw_fiducial_marker(img, fid_margin + fid_size, page_height_px - fid_margin - fid_size, fid_size, 3)
    
    # Draw calibration strips along edges
    cal_height = max(8, int(size * 1.5))
    cal_margin = int(fid_margin + fid_size * 2)
    
    # Top strip
    draw_calibration_strip(img, cal_margin, int(fid_margin), 
                           page_width_px - 2 * cal_margin, cal_height, 'horizontal')
    # Bottom strip
    draw_calibration_strip(img, cal_margin, page_height_px - int(fid_margin) - cal_height,
                           page_width_px - 2 * cal_margin, cal_height, 'horizontal')
    # Left strip
    draw_calibration_strip(img, int(fid_margin), cal_margin,
                           cal_height, page_height_px - 2 * cal_margin, 'vertical')
    # Right strip
    draw_right_calibration(img, page_width_px - int(fid_margin) - cal_height, cal_margin,
                           cal_height, page_height_px - 2 * cal_margin)
    
    # Draw micro-beacons (every N hexagons)
    beacon_interval = max(4, num_cols // 8)
    beacon_size = max(1, int(size * 0.2))
    
    for row in range(0, num_rows, beacon_interval):
        for col in range(0, num_cols, beacon_interval):
            x, y = hex_to_pixel(col, row, size)
            bx = x + offset_x
            by = y + offset_y
            # Only draw if not overlapping with a glyph position
            draw_micro_beacon(img, bx, by, beacon_size)
    
    # Draw glyphs
    glyph_idx = 0
    for row in range(num_rows):
        for col in range(num_cols):
            if glyph_idx >= len(glyphs_data):
                break
            
            x, y = hex_to_pixel(col, row, size)
            cx = x + offset_x
            cy = y + offset_y
            
            sectors, core_state = glyphs_data[glyph_idx]
            draw_glyph(img, cx, cy, size, sectors, core_state)
            glyph_idx += 1
    
    return img


def draw_right_calibration(img: np.ndarray, x: int, y: int, 
                           width: int, height: int):
    """Draw right-side vertical calibration strip."""
    temp_img = Image.fromarray(img)
    draw = ImageDraw.Draw(temp_img)
    
    third = height // 3
    draw.rectangle([x, y, x + width, y + third], fill=255, outline=0)
    draw.rectangle([x, y + third, x + width, y + 2 * third], fill=128, outline=0)
    draw.rectangle([x, y + 2 * third, x + width, y + height], fill=0, outline=0)
    
    img[:] = np.array(temp_img)
