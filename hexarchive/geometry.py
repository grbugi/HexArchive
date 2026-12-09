"""
Hexagonal geometry utilities for HexArchive.

Handles pointy-top hexagonal grid calculations, sector positions,
and coordinate transformations.
"""

import numpy as np
from typing import Tuple, List
import math


# Pointy-top hexagon geometry constants
# For a pointy-top hexagon with "size" s (center to vertex):
# - Width = sqrt(3) * s
# - Height = 2 * s
# - Horizontal spacing (col to col) = sqrt(3) * s
# - Vertical spacing (row to row) = 1.5 * s (for odd-r offset)

SQRT3 = math.sqrt(3)


def hex_size_to_pixel_size(cell_size: int) -> float:
    """
    Convert cell_size parameter to hexagon size (center to vertex).
    cell_size represents the bounding box dimension in pixels.
    For pointy-top: height = 2 * size, so size = cell_size / 2
    """
    return cell_size / 2.0


def hex_to_pixel(col: int, row: int, size: float) -> Tuple[float, float]:
    """
    Convert hex grid coordinates (offset coordinates, odd-r) to pixel coordinates.
    Pointy-top orientation.
    
    For pointy-top hexagons:
    - Width = sqrt(3) * size
    - Height = 2 * size
    - Horizontal spacing = sqrt(3) * size
    - Vertical spacing = 1.5 * size
    
    Args:
        col: Column index
        row: Row index
        size: Hexagon size (center to vertex distance)
    
    Returns:
        (x, y) pixel coordinates of hex center
    """
    # Pointy-top, odd-r offset layout
    # Odd rows are shifted right by half a hex width
    x = size * SQRT3 * (col + 0.5 * (row & 1))
    y = size * 1.5 * row
    return (x, y)


def pixel_to_hex(x: float, y: float, size: float) -> Tuple[int, int]:
    """
    Convert pixel coordinates to hex grid coordinates (odd-r offset).
    Pointy-top orientation.
    """
    # Convert to axial coordinates first
    q = (x * SQRT3 / 3.0 - y / 3.0) / size
    r = y * 2.0 / 3.0 / size
    
    # Round to nearest hex
    return axial_round(q, r)


def axial_round(q: float, r: float) -> Tuple[int, int]:
    """Round fractional axial coordinates to nearest hex."""
    s = -q - r
    rq = round(q)
    rr = round(r)
    rs = round(s)
    
    q_diff = abs(rq - q)
    r_diff = abs(rr - r)
    s_diff = abs(rs - s)
    
    if q_diff > r_diff and q_diff > s_diff:
        rq = -rr - rs
    elif r_diff > s_diff:
        rr = -rq - rs
    
    # Convert axial to odd-r offset
    col = rq + (rr - (rr & 1)) // 2
    row = rr
    return (int(col), int(row))


def get_hex_vertices(cx: float, cy: float, size: float) -> np.ndarray:
    """
    Get the 6 vertices of a pointy-top hexagon centered at (cx, cy).
    Pointy-top: vertex at top (12 o'clock position).
    Vertices are ordered clockwise starting from top.
    
    Returns:
        Array of shape (6, 2) with vertex coordinates
    """
    vertices = np.zeros((6, 2))
    for i in range(6):
        # Pointy-top: first vertex at top (-90 degrees)
        angle = math.radians(60 * i - 90)
        vertices[i, 0] = cx + size * math.cos(angle)
        vertices[i, 1] = cy + size * math.sin(angle)
    return vertices


def get_sector_centers(cx: float, cy: float, size: float, 
                       inner_ratio: float = 0.3, outer_ratio: float = 0.6) -> np.ndarray:
    """
    Get the center positions of the 6 radial sectors within a hexagon.
    
    For pointy-top hexagon with vertices at top:
    - Vertex 0: top (12 o'clock)
    - Vertex 1: upper-right (2 o'clock)
    - Vertex 2: lower-right (4 o'clock)
    - Vertex 3: bottom (6 o'clock)
    - Vertex 4: lower-left (8 o'clock)
    - Vertex 5: upper-left (10 o'clock)
    
    Sectors (clock positions):
    - Sector 0 (1:00): between vertex 0 and 1
    - Sector 1 (3:00): between vertex 1 and 2
    - Sector 2 (5:00): between vertex 2 and 3
    - Sector 3 (7:00): between vertex 3 and 4
    - Sector 4 (9:00): between vertex 4 and 5
    - Sector 5 (11:00): between vertex 5 and 0
    
    Args:
        cx, cy: Center of hexagon
        size: Hexagon size (center to vertex)
        inner_ratio: Not used for center calculation
        outer_ratio: Fraction of size at which sector center is placed
    
    Returns:
        Array of shape (6, 2) with sector center coordinates
    """
    centers = np.zeros((6, 2))
    for i in range(6):
        # Sector i is between vertex i and vertex (i+1)%6
        # Vertex i is at angle (60*i - 90)° from horizontal
        # Edge midpoint direction is at angle (60*i - 90 + 30)° = (60*i - 60)°
        angle = math.radians(60 * i - 60)
        
        # Distance to edge midpoint from center
        # For a regular hexagon, the distance from center to edge midpoint is size * cos(30°)
        dist = size * outer_ratio * (SQRT3 / 2.0)
        
        centers[i, 0] = cx + dist * math.cos(angle)
        centers[i, 1] = cy + dist * math.sin(angle)
    
    return centers


def get_core_position(cx: float, cy: float, core_size: int) -> Tuple[int, int, int, int]:
    """
    Get the bounding box of the central core block.
    
    Args:
        cx, cy: Center of hexagon (pixel coordinates)
        core_size: Size of core block (2 or 3 pixels)
    
    Returns:
        (x0, y0, x1, y1) bounding box
    """
    half = core_size // 2
    x0 = int(cx) - half
    y0 = int(cy) - half
    x1 = x0 + core_size
    y1 = y0 + core_size
    return (x0, y0, x1, y1)


def compute_grid_dimensions(page_width_px: int, page_height_px: int, 
                            margin_px: int, cell_size: int) -> Tuple[int, int]:
    """
    Compute the number of hexagons that fit in the printable area.
    
    Args:
        page_width_px: Page width in pixels
        page_height_px: Page height in pixels
        margin_px: Margin in pixels (all sides equal)
        cell_size: Cell size parameter
    
    Returns:
        (num_cols, num_rows) - number of hexagons in each direction
    """
    size = hex_size_to_pixel_size(cell_size)
    
    # Printable area
    print_w = page_width_px - 2 * margin_px
    print_h = page_height_px - 2 * margin_px
    
    # Hex dimensions
    hex_width = SQRT3 * size
    hex_height = 2 * size
    
    # Number of columns
    num_cols = int(print_w / hex_width)
    
    # Number of rows (vertical spacing is 1.5 * size)
    num_rows = int((print_h - hex_height) / (1.5 * size)) + 1
    
    return (num_cols, num_rows)


def generate_grid_positions(num_cols: int, num_rows: int, size: float, 
                           offset_x: float, offset_y: float) -> np.ndarray:
    """
    Generate pixel positions for all hexagons in the grid.
    
    Args:
        num_cols: Number of columns
        num_rows: Number of rows
        size: Hexagon size
        offset_x: X offset to printable area start
        offset_y: Y offset to printable area start
    
    Returns:
        Array of shape (num_rows, num_cols, 2) with (x, y) centers
    """
    positions = np.zeros((num_rows, num_cols, 2))
    for row in range(num_rows):
        for col in range(num_cols):
            x, y = hex_to_pixel(col, row, size)
            positions[row, col, 0] = x + offset_x
            positions[row, col, 1] = y + offset_y
    return positions
