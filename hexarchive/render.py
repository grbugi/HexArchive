"""
Rendering module for HexArchive.

Handles rendering of hexagonal glyphs, fiducial markers,
calibration strips, and micro-beacons onto a bitmap image.

OPTIMIZED: Uses numpy vectorized operations instead of per-glyph PIL drawing.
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


def _precompute_hex_mask(size: float) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Precompute sector masks for a single POINTY-TOP hexagon of given size.
    Returns masks for each of the 6 sectors and the core.
    
    For POINTY-TOP hexagon (vertex at top):
    - Vertex 0: top (-90° or 270°)
    - Vertex 1: upper-right (-30° or 330°)
    - Vertex 2: lower-right (30°)
    - Vertex 3: bottom (90°)
    - Vertex 4: lower-left (150°)
    - Vertex 5: upper-left (210°)
    
    Sector i is the triangular region from center to edge between vertex i and vertex (i+1)%6.
    """
    # Create a local coordinate system centered at (0,0)
    grid_size = int(size * 2.5) + 2
    half = grid_size // 2
    
    # Create coordinate grids
    y, x = np.mgrid[-half:half+1, -half:half+1]
    
    # Compute angle and distance from center for each pixel
    angles = np.arctan2(y, x)  # -pi to pi, in radians
    distances = np.sqrt(x*x + y*y)
    
    # Convert angles to degrees and normalize to 0-360
    angles_deg = np.degrees(angles)
    angles_deg = np.where(angles_deg < 0, angles_deg + 360, angles_deg)
    
    # For POINTY-TOP hexagon, compute boundary distance at each angle
    # Vertices are at: 270°, 330°, 30°, 90°, 150°, 210° (or -90°, -30°, 30°, 90°, 150°, 210°)
    # The boundary consists of 6 edges connecting these vertices
    
    # For pointy-top, the distance to boundary at angle θ:
    # We need to find which edge the angle falls on and compute distance to that edge
    
    # Simpler approach: use the fact that for pointy-top,
    # the "flat" sides are at angles 0°, 60°, 120°, 180°, 240°, 300°
    # and vertices are at 30°, 90°, 150°, 210°, 270°, 330°
    
    # Shift angles by 30° to align with flat-top formula, then use flat-top formula
    angles_shifted = (angles_deg + 30) % 360
    
    # Now use flat-top formula on shifted angles
    angle_mod = angles_shifted % 60
    hex_r = size * math.cos(math.radians(30)) / np.cos(np.radians(angle_mod - 30))
    
    # Hexagon mask: pixel is inside if distance <= hex_r
    hex_mask = distances <= hex_r
    
    # Sector masks: divide hexagon into 6 sectors
    # For pointy-top, sector i goes from vertex i to vertex (i+1)%6
    # Vertex angles (in 0-360 range): 270, 330, 30, 90, 150, 210
    vertex_angles = [270, 330, 30, 90, 150, 210]
    
    sector_masks = []
    for i in range(6):
        start_angle = vertex_angles[i]
        end_angle = vertex_angles[(i + 1) % 6]
        
        # Handle wrap-around
        if start_angle < end_angle:
            in_sector = (angles_deg >= start_angle) & (angles_deg < end_angle)
        else:
            # Sector wraps around 360/0
            in_sector = (angles_deg >= start_angle) | (angles_deg < end_angle)
        
        sector_masks.append(hex_mask & in_sector)
    
    # Core mask: circle in center (2.5x larger for better readability)
    core_r = size * 0.35
    core_mask = distances <= core_r
    
    return hex_mask, np.array(sector_masks), core_mask, half


def _draw_hex_fast(img: np.ndarray, cx: int, cy: int, size: float,
                   sectors: Tuple[int, ...], core_state: int,
                   sector_masks: np.ndarray, core_mask: np.ndarray,
                   half: int):
    """
    Draw a single hex glyph using precomputed masks.
    Much faster than PIL polygon drawing.
    
    Core polarity rules (NEW):
    - 0-3 black sectors → core is gray (128) or black (0)
    - 4-6 black sectors → core is white (255) or gray (128)
    - 2-6 gray sectors → core is white (255) or black (0)
    - 2-6 white sectors → core is white (255) or gray (128)
    
    Key rule: Core must contrast with dominant sector color.
    Never have all sectors gray AND core gray.
    """
    h, w = img.shape
    
    # State to pixel value mapping
    state_values = [255, 128, 0]  # white, gray, black
    
    # Count sectors by type
    num_black = sum(1 for s in sectors if s == 2)
    num_gray = sum(1 for s in sectors if s == 1)
    num_white = sum(1 for s in sectors if s == 0)
    
    # Determine core color based on NEW rules
    # Priority order: black count, then gray count, then white count
    
    if num_black <= 3:
        # Rule 1: 0-3 black sectors → core is gray or black
        core_value = 128 if core_state == 0 else 0
    elif num_black >= 4:
        # Rule 2: 4-6 black sectors → core is white or gray
        core_value = 255 if core_state == 0 else 128
    elif num_gray >= 2:
        # Rule 3: 2-6 gray sectors (and < 4 black) → core is white or black
        core_value = 255 if core_state == 0 else 0
    elif num_white >= 2:
        # Rule 4: 2-6 white sectors (and < 4 black, < 2 gray) → core is white or gray
        core_value = 255 if core_state == 0 else 128
    else:
        # Fallback (should not happen with valid glyphs)
        core_value = 128 if core_state == 0 else 0
    
    # Compute bounding box in image
    y0 = max(0, cy - half)
    y1 = min(h, cy + half + 1)
    x0 = max(0, cx - half)
    x1 = min(w, cx + half + 1)
    
    if y1 <= y0 or x1 <= x0:
        return
    
    # Compute corresponding region in mask
    my0 = y0 - (cy - half)
    my1 = y1 - (cy - half)
    mx0 = x0 - (cx - half)
    mx1 = x1 - (cx - half)
    
    # Clip mask indices
    my0 = max(0, my0)
    my1 = min(sector_masks.shape[1], my1)
    mx0 = max(0, mx0)
    mx1 = min(sector_masks.shape[2], mx1)
    
    # Adjust image region if mask was clipped
    iy0 = y0 + (my0 - (y0 - (cy - half)))
    iy1 = y0 + (my1 - (y0 - (cy - half)))
    ix0 = x0 + (mx0 - (x0 - (cx - half)))
    ix1 = x0 + (mx1 - (x0 - (cx - half)))
    
    # Ensure bounds are valid
    if iy0 < 0: iy0 = 0
    if ix0 < 0: ix0 = 0
    if iy1 > h: iy1 = h
    if ix1 > w: ix1 = w
    
    actual_h = min(my1 - my0, iy1 - iy0)
    actual_w = min(mx1 - mx0, ix1 - ix0)
    
    if actual_h <= 0 or actual_w <= 0:
        return
    
    # Draw sectors
    for i, state in enumerate(sectors):
        if state == 0:
            continue  # White = background, skip
        mask_region = sector_masks[i, my0:my0+actual_h, mx0:mx0+actual_w]
        img_region = img[iy0:iy0+actual_h, ix0:ix0+actual_w]
        img_region[mask_region] = state_values[state]
    
    # Draw core (always black or white, never gray)
    core_region = core_mask[my0:my0+actual_h, mx0:mx0+actual_w]
    img_region = img[iy0:iy0+actual_h, ix0:ix0+actual_w]
    img_region[core_region] = core_value


def draw_fiducial_marker_fast(img: np.ndarray, cx: int, cy: int, 
                               size: float, marker_id: int):
    """Draw fiducial marker using numpy operations."""
    h, w = img.shape
    half = int(size * 1.5)
    inner = int(size * 0.8)
    center = int(size * 0.4)
    
    # Outer black square
    y0 = max(0, cy - half)
    y1 = min(h, cy + half + 1)
    x0 = max(0, cx - half)
    x1 = min(w, cx + half + 1)
    if y1 > y0 and x1 > x0:
        img[y0:y1, x0:x1] = 0
    
    # Inner white square
    y0 = max(0, cy - inner)
    y1 = min(h, cy + inner + 1)
    x0 = max(0, cx - inner)
    x1 = min(w, cx + inner + 1)
    if y1 > y0 and x1 > x0:
        img[y0:y1, x0:x1] = 255
    
    # Center black square
    y0 = max(0, cy - center)
    y1 = min(h, cy + center + 1)
    x0 = max(0, cx - center)
    x1 = min(w, cx + center + 1)
    if y1 > y0 and x1 > x0:
        img[y0:y1, x0:x1] = 0
    
    # Asymmetric indicator
    offset = int(size * 1.2)
    ind = int(size * 0.5)
    
    if marker_id == 0:
        ix, iy = cx + offset, cy - offset
    elif marker_id == 1:
        ix, iy = cx + offset, cy + offset
    elif marker_id == 2:
        ix, iy = cx - offset, cy + offset
    else:
        ix, iy = cx - offset, cy - offset
    
    y0 = max(0, iy - ind)
    y1 = min(h, iy + ind + 1)
    x0 = max(0, ix - ind)
    x1 = min(w, ix + ind + 1)
    if y1 > y0 and x1 > x0:
        img[y0:y1, x0:x1] = 0


def draw_calibration_strip_fast(img: np.ndarray, x: int, y: int,
                                 width: int, height: int, orientation: str = 'horizontal'):
    """Draw calibration strip using numpy."""
    h, w_img = img.shape
    
    if orientation == 'horizontal':
        third = width // 3
        # White
        img[y:y+height, x:x+third] = 255
        # Gray
        img[y:y+height, x+third:x+2*third] = 128
        # Black
        img[y:y+height, x+2*third:x+width] = 0
    else:
        third = height // 3
        img[y:y+third, x:x+width] = 255
        img[y+third:y+2*third, x:x+width] = 128
        img[y+2*third:y+height, x:x+width] = 0


def render_page(glyphs_data: List[Tuple[Tuple[int, ...], int]],
                num_cols: int, num_rows: int,
                page_width_px: int, page_height_px: int,
                margin_px: int, cell_size: int,
                dpi: int) -> np.ndarray:
    """
    Render a complete page with all elements.
    OPTIMIZED: Uses precomputed masks and numpy operations.
    """
    size = hex_size_to_pixel_size(cell_size)
    
    # Create blank page
    img = np.full((page_height_px, page_width_px), 255, dtype=np.uint8)
    
    # Precompute hex masks for this cell size
    _, sector_masks, core_mask, half = _precompute_hex_mask(size)
    
    # Calculate grid offset (center the grid in printable area)
    print_w = page_width_px - 2 * margin_px
    print_h = page_height_px - 2 * margin_px
    
    # For POINTY-TOP hexagons:
    # - Width of one hex = sqrt(3) * size
    # - Height of one hex = 2 * size
    # - Horizontal spacing between centers = sqrt(3) * size
    # - Vertical spacing between centers = 1.5 * size
    # - Odd rows are shifted right by sqrt(3) * size / 2
    
    hex_width = SQRT3 * size
    hex_height = 2 * size
    h_spacing = SQRT3 * size
    v_spacing = 1.5 * size
    
    # Calculate actual grid dimensions
    # Width: from left edge of first hex to right edge of last hex
    # For num_cols hexagons with spacing h_spacing:
    # Total width = hex_width + (num_cols - 1) * h_spacing + h_spacing/2 (for odd row offset)
    if num_cols > 0:
        grid_width = hex_width + (num_cols - 1) * h_spacing + h_spacing / 2
    else:
        grid_width = 0
    
    # Height: from top vertex of first row to bottom vertex of last row
    if num_rows > 0:
        grid_height = hex_height + (num_rows - 1) * v_spacing
    else:
        grid_height = 0
    
    # Center the grid in printable area
    # offset_x/y is the position where hex_to_pixel(0, 0) should be placed
    offset_x = margin_px + (print_w - grid_width) / 2 + hex_width / 2
    offset_y = margin_px + (print_h - grid_height) / 2 + size  # +size for top vertex
    
    # Draw fiducial markers at corners
    fid_size = size * 2.0
    fid_margin = margin_px / 2
    
    draw_fiducial_marker_fast(img, int(fid_margin + fid_size), int(fid_margin + fid_size), fid_size, 0)
    draw_fiducial_marker_fast(img, int(page_width_px - fid_margin - fid_size), int(fid_margin + fid_size), fid_size, 1)
    draw_fiducial_marker_fast(img, int(page_width_px - fid_margin - fid_size), int(page_height_px - fid_margin - fid_size), fid_size, 2)
    draw_fiducial_marker_fast(img, int(fid_margin + fid_size), int(page_height_px - fid_margin - fid_size), fid_size, 3)
    
    # Draw calibration strips
    cal_height = max(8, int(size * 1.5))
    cal_margin = int(fid_margin + fid_size * 2)
    
    draw_calibration_strip_fast(img, cal_margin, int(fid_margin),
                                 page_width_px - 2 * cal_margin, cal_height, 'horizontal')
    draw_calibration_strip_fast(img, cal_margin, page_height_px - int(fid_margin) - cal_height,
                                 page_width_px - 2 * cal_margin, cal_height, 'horizontal')
    draw_calibration_strip_fast(img, int(fid_margin), cal_margin,
                                 cal_height, page_height_px - 2 * cal_margin, 'vertical')
    draw_calibration_strip_fast(img, page_width_px - int(fid_margin) - cal_height, cal_margin,
                                 cal_height, page_height_px - 2 * cal_margin, 'vertical')
    
    # Draw glyphs using fast method
    total = len(glyphs_data)
    glyph_idx = 0
    for row in range(num_rows):
        for col in range(num_cols):
            if glyph_idx >= total:
                break
            
            x, y = hex_to_pixel(col, row, size)
            cx = int(x + offset_x)
            cy = int(y + offset_y)
            
            sectors, core_state = glyphs_data[glyph_idx]
            _draw_hex_fast(img, cx, cy, size, sectors, core_state,
                          sector_masks, core_mask, half)
            glyph_idx += 1
        
        # Progress indicator every 100 rows
        if row % 100 == 0 and row > 0:
            pct = (row * num_cols) / total * 100
            print(f"    [RENDER] Row {row}/{num_rows} ({pct:.0f}%)")
    
    return img
