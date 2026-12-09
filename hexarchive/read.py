"""
Reading module for HexArchive.

Handles reading/decoding hexagonal glyphs from scanned images,
including geometric correction, brightness calibration, and glyph recognition.
"""

import numpy as np
import cv2
import math
from typing import Tuple, List, Optional, Dict
from PIL import Image

from .geometry import (
    SQRT3, hex_size_to_pixel_size, hex_to_pixel,
    get_hex_vertices, get_sector_centers
)


def load_scan_image(path: str) -> np.ndarray:
    """
    Load a scanned image and convert to grayscale.
    
    Args:
        path: Path to image file
    
    Returns:
        Grayscale image as numpy array
    """
    img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise ValueError(f"Could not load image: {path}")
    return img


def apply_median_filter(img: np.ndarray, kernel_size: int = 3) -> np.ndarray:
    """
    Apply median filter for noise reduction without blurring edges.
    
    Args:
        img: Input grayscale image
        kernel_size: Filter kernel size (must be odd)
    
    Returns:
        Filtered image
    """
    return cv2.medianBlur(img, kernel_size)


def find_fiducial_markers(img: np.ndarray) -> List[Tuple[float, float, int]]:
    """
    Find the 4 corner fiducial markers in the image.
    
    Uses contour detection and shape analysis to locate the
    asymmetric square markers.
    
    Args:
        img: Grayscale input image
    
    Returns:
        List of (x, y, marker_id) for each found marker
    """
    # Threshold to binary
    _, binary = cv2.threshold(img, 128, 255, cv2.THRESH_BINARY)
    
    # Find contours
    contours, hierarchy = cv2.findContours(binary, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    
    # Look for square-like contours with nested structure
    candidates = []
    
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < 100:  # Too small
            continue
        
        # Approximate to polygon
        peri = cv2.contourPerimeter(cnt)
        approx = cv2.approxPolyDP(cnt, 0.04 * peri, True)
        
        if len(approx) == 4:  # Square-like
            # Check if it has nested children (our markers have inner squares)
            x, y, w, h = cv2.boundingRect(cnt)
            aspect = max(w, h) / max(1, min(w, h))
            if 0.5 < aspect < 2.0:  # Roughly square
                cx = x + w / 2
                cy = y + h / 2
                candidates.append((cx, cy, area))
    
    if len(candidates) < 4:
        # Fallback: use corner-based detection
        return find_fiducials_corner_based(img)
    
    # Sort candidates by position to identify corners
    # Sort by y first, then by x
    candidates.sort(key=lambda c: (c[1], c[0]))
    
    # Top two are markers 0 (left) and 1 (right)
    # Bottom two are markers 3 (left) and 2 (right)
    markers = []
    
    # Separate into top and bottom pairs
    mid_y = (candidates[0][1] + candidates[-1][1]) / 2
    top = [c for c in candidates if c[1] < mid_y]
    bottom = [c for c in candidates if c[1] >= mid_y]
    
    if len(top) >= 2 and len(bottom) >= 2:
        top.sort(key=lambda c: c[0])
        bottom.sort(key=lambda c: c[0])
        markers = [
            (top[0][0], top[0][1], 0),    # Top-left
            (top[1][0], top[1][1], 1),    # Top-right
            (bottom[1][0], bottom[1][1], 2),  # Bottom-right
            (bottom[0][0], bottom[0][1], 3),  # Bottom-left
        ]
    
    return markers


def find_fiducials_corner_based(img: np.ndarray) -> List[Tuple[float, float, int]]:
    """
    Fallback fiducial detection using Harris corner detection.
    """
    h, w = img.shape
    
    # Use simple corner detection
    gray = img.astype(np.float32)
    
    # Find dark regions (markers are mostly black)
    _, binary = cv2.threshold(img, 80, 255, cv2.THRESH_BINARY_INV)
    
    # Find large connected components near corners
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    corner_regions = [
        (0, 0, w // 3, h // 3),           # Top-left
        (2 * w // 3, 0, w // 3, h // 3),  # Top-right
        (2 * w // 3, 2 * h // 3, w // 3, h // 3),  # Bottom-right
        (0, 2 * h // 3, w // 3, h // 3),  # Bottom-left
    ]
    
    markers = []
    for corner_idx, (rx, ry, rw, rh) in enumerate(corner_regions):
        best_cnt = None
        best_area = 0
        
        for cnt in contours:
            x, y, cw, ch = cv2.boundingRect(cnt)
            # Check if contour is in this corner region
            if rx <= x < rx + rw and ry <= y < ry + rh:
                area = cv2.contourArea(cnt)
                if area > best_area and area > 200:
                    best_area = area
                    best_cnt = cnt
        
        if best_cnt is not None:
            M = cv2.moments(best_cnt)
            if M['m00'] > 0:
                cx = M['m10'] / M['m00']
                cy = M['m01'] / M['m00']
                markers.append((cx, cy, corner_idx))
    
    return markers


def compute_homography(markers: List[Tuple[float, float, int]],
                       target_width: int, target_height: int) -> np.ndarray:
    """
    Compute homography matrix to correct perspective distortion.
    
    Args:
        markers: List of (x, y, id) for 4 fiducial markers
        target_width: Target image width
        target_height: Target image height
    
    Returns:
        3x3 homography matrix
    """
    # Sort markers by ID
    markers_by_id = {m[2]: (m[0], m[1]) for m in markers}
    
    # Source points (detected positions)
    src_pts = np.float32([
        markers_by_id.get(0, (0, 0)),
        markers_by_id.get(1, (target_width, 0)),
        markers_by_id.get(2, (target_width, target_height)),
        markers_by_id.get(3, (0, target_height)),
    ])
    
    # Destination points (ideal positions)
    margin = min(target_width, target_height) // 20
    dst_pts = np.float32([
        [margin, margin],
        [target_width - margin, margin],
        [target_width - margin, target_height - margin],
        [margin, target_height - margin],
    ])
    
    # Compute homography
    H, _ = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)
    
    return H


def correct_perspective(img: np.ndarray, H: np.ndarray,
                        output_size: Tuple[int, int]) -> np.ndarray:
    """
    Apply perspective correction using homography matrix.
    
    Args:
        img: Input image
        H: Homography matrix
        output_size: (width, height) of output image
    
    Returns:
        Corrected image
    """
    corrected = cv2.warpPerspective(img, H, output_size, 
                                     flags=cv2.INTER_LINEAR,
                                     borderMode=cv2.BORDER_CONSTANT,
                                     borderValue=255)
    return corrected


def calibrate_thresholds(img: np.ndarray, margin: int = 50) -> Tuple[int, int]:
    """
    Calibrate brightness thresholds using reference patches.
    
    Reads the calibration strips at the edges of the page to determine
    adaptive thresholds for white/gray and gray/black classification.
    
    Args:
        img: Corrected grayscale image
        margin: Margin to search for calibration strips
    
    Returns:
        (T_white_gray, T_gray_black) threshold values
    """
    h, w = img.shape
    
    # Sample regions from calibration strips
    # Top strip (horizontal)
    top_strip = img[margin:margin + 20, margin:w - margin]
    
    if top_strip.size == 0:
        # Fallback to fixed thresholds
        return (192, 64)
    
    # Find the three peaks (white, gray, black) in the histogram
    # Sample from left third (white), middle third (gray), right third (black)
    third = top_strip.shape[1] // 3
    
    white_region = top_strip[:, :third].flatten()
    gray_region = top_strip[:, third:2*third].flatten()
    black_region = top_strip[:, 2*third:].flatten()
    
    # Compute mean values
    white_val = np.mean(white_region) if len(white_region) > 0 else 240
    gray_val = np.mean(gray_region) if len(gray_region) > 0 else 128
    black_val = np.mean(black_region) if len(black_region) > 0 else 30
    
    # Thresholds are midpoints between reference values
    T_white_gray = int((white_val + gray_val) / 2)
    T_gray_black = int((gray_val + black_val) / 2)
    
    return (T_white_gray, T_gray_black)


def classify_sector_value(mean_brightness: int, 
                          T_white_gray: int, T_gray_black: int) -> int:
    """
    Classify a sector's brightness into one of 3 states.
    
    Args:
        mean_brightness: Mean pixel brightness (0-255)
        T_white_gray: Threshold between white and gray
        T_gray_black: Threshold between gray and black
    
    Returns:
        0 (white), 1 (gray), or 2 (black)
    """
    if mean_brightness > T_white_gray:
        return 0  # White
    elif mean_brightness > T_gray_black:
        return 1  # Gray
    else:
        return 2  # Black


def read_glyph_from_image(img: np.ndarray, cx: float, cy: float, 
                          size: float, T_white_gray: int, T_gray_black: int) -> Tuple[Tuple[int, ...], int]:
    """
    Read a single glyph from the image at the given position.
    
    Args:
        img: Grayscale image
        cx, cy: Center of hexagon
        size: Hexagon size
        T_white_gray: White/gray threshold
        T_gray_black: Gray/black threshold
    
    Returns:
        (sectors, core_state) tuple
    """
    h, w = img.shape
    
    # Read 6 sectors
    sectors = []
    sector_centers = get_sector_centers(cx, cy, size, outer_ratio=0.65)
    
    # Sampling radius for each sector (avoid edges)
    sample_radius = max(2, int(size * 0.2))
    
    for i in range(6):
        sx, sy = sector_centers[i]
        
        # Sample a small region around the sector center
        x0 = max(0, int(sx - sample_radius))
        y0 = max(0, int(sy - sample_radius))
        x1 = min(w, int(sx + sample_radius + 1))
        y1 = min(h, int(sy + sample_radius + 1))
        
        if x1 <= x0 or y1 <= y0:
            sectors.append(0)  # Default to white if out of bounds
            continue
        
        region = img[y0:y1, x0:x1]
        mean_val = np.mean(region)
        
        state = classify_sector_value(int(mean_val), T_white_gray, T_gray_black)
        sectors.append(state)
    
    # Read core (increased radius to match rendering)
    core_radius = max(3, int(size * 0.35))
    cx_int, cy_int = int(cx), int(cy)
    x0 = max(0, cx_int - core_radius)
    y0 = max(0, cy_int - core_radius)
    x1 = min(w, cx_int + core_radius + 1)
    y1 = min(h, cy_int + core_radius + 1)
    
    if x1 > x0 and y1 > y0:
        core_region = img[y0:y1, x0:x1]
        core_brightness = np.mean(core_region)
    else:
        core_brightness = 128
    
    # Determine core state based on NEW polarity rules
    # Count sectors by type
    num_black = sum(1 for s in sectors if s == 2)
    num_gray = sum(1 for s in sectors if s == 1)
    num_white = sum(1 for s in sectors if s == 0)
    
    # Thresholds for classification
    core_threshold = (T_white_gray + T_gray_black) / 2
    
    # Determine if core is dark, gray, or light
    if core_brightness < T_gray_black:
        core_is = 'black'
    elif core_brightness > T_white_gray:
        core_is = 'white'
    else:
        core_is = 'gray'
    
    # Apply NEW rules to determine core_state
    if num_black <= 3:
        # Rule 1: core is gray (state 0) or black (state 1)
        if core_is == 'black':
            core_state = 1
        else:  # gray or white
            core_state = 0
    elif num_black >= 4:
        # Rule 2: core is white (state 0) or gray (state 1)
        if core_is == 'white':
            core_state = 0
        else:  # gray or black
            core_state = 1
    elif num_gray >= 2:
        # Rule 3: core is white (state 0) or black (state 1)
        if core_is == 'white':
            core_state = 0
        else:  # gray or black
            core_state = 1 if core_is == 'black' else 0
    elif num_white >= 2:
        # Rule 4: core is white (state 0) or gray (state 1)
        if core_is == 'white':
            core_state = 0
        else:  # gray or black
            core_state = 1 if core_is == 'gray' else 0
    else:
        # Fallback
        core_state = 0 if core_is in ['white', 'gray'] else 1
    
    return (tuple(sectors), core_state)


def read_all_glyphs(img: np.ndarray, num_cols: int, num_rows: int,
                    size: float, offset_x: float, offset_y: float,
                    T_white_gray: int, T_gray_black: int) -> List[Tuple[Tuple[int, ...], int]]:
    """
    Read all glyphs from the corrected image.
    
    Args:
        img: Perspective-corrected grayscale image
        num_cols: Number of hex columns
        num_rows: Number of hex rows
        size: Hexagon size
        offset_x, offset_y: Grid offset
        T_white_gray: White/gray threshold
        T_gray_black: Gray/black threshold
    
    Returns:
        List of (sectors, core_state) tuples
    """
    glyphs = []
    
    for row in range(num_rows):
        for col in range(num_cols):
            x, y = hex_to_pixel(col, row, size)
            cx = x + offset_x
            cy = y + offset_y
            
            glyph = read_glyph_from_image(img, cx, cy, size, T_white_gray, T_gray_black)
            glyphs.append(glyph)
    
    return glyphs
