"""
Decoder module for HexArchive.

Main decoding pipeline: scan image → geometric correction → read glyphs → 
decode data → ECC correction → decompress → verify → save file.
"""

import os
import numpy as np
import cv2
from typing import Tuple, List, Optional, Dict
from PIL import Image
from collections import defaultdict

try:
    import zstandard as zstd
    HAS_ZSTD = True
except ImportError:
    HAS_ZSTD = False

from .geometry import (
    compute_grid_dimensions, hex_size_to_pixel_size, hex_to_pixel
)
from .lut import get_lut, decode_glyphs_to_data, NUM_GLYPHS
from .packet import parse_header, verify_file_hash, MAGIC
from .ecc import decode_with_ecc
from .scramble import apply_mask
from .read import (
    load_scan_image, apply_median_filter, find_fiducial_markers,
    compute_homography, correct_perspective, calibrate_thresholds,
    read_all_glyphs
)
from .render import mm_to_pixels, PAPER_SIZES


class HexDecoder:
    """
    HexArchive decoder: restores files from hexagonal 2D code scan images.
    """
    
    def __init__(self,
                 paper_size: str = 'A4',
                 dpi: int = 600,
                 margin_mm: float = 20.0,
                 cell_size: int = 10,
                 ecc_percent: float = 20.0,
                 custom_size_mm: Optional[Tuple[float, float]] = None):
        """
        Initialize the decoder.
        
        Args:
            paper_size: Expected paper size
            dpi: Expected scan DPI
            margin_mm: Expected margin in mm
            cell_size: Expected cell size in pixels
            ecc_percent: ECC overhead percentage
            custom_size_mm: Custom paper size
        """
        if custom_size_mm:
            self.paper_width_mm = custom_size_mm[0]
            self.paper_height_mm = custom_size_mm[1]
        elif paper_size in PAPER_SIZES:
            self.paper_width_mm, self.paper_height_mm = PAPER_SIZES[paper_size]
        else:
            raise ValueError(f"Unknown paper size: {paper_size}")
        
        self.dpi = dpi
        self.margin_mm = margin_mm
        self.cell_size = max(10, cell_size)
        self.ecc_percent = ecc_percent
        
        # Compute dimensions
        self.page_width_px = mm_to_pixels(self.paper_width_mm, dpi)
        self.page_height_px = mm_to_pixels(self.paper_height_mm, dpi)
        self.margin_px = mm_to_pixels(margin_mm, dpi)
        
        self.num_cols, self.num_rows = compute_grid_dimensions(
            self.page_width_px, self.page_height_px,
            self.margin_px, self.cell_size
        )
        
        self.glyphs_per_page = self.num_cols * self.num_rows
        
        # Get LUT
        self.index_to_glyph, self.glyph_to_index = get_lut()
    
    def decode_page(self, scan_path: str) -> Tuple[dict, bytes]:
        """
        Decode a single page scan.
        
        Args:
            scan_path: Path to scan image
        
        Returns:
            (header_dict, page_data) tuple
        """
        # Load and preprocess
        img = load_scan_image(scan_path)
        img = apply_median_filter(img, kernel_size=3)
        
        # Find fiducial markers
        markers = find_fiducial_markers(img)
        
        if len(markers) < 4:
            print(f"  Warning: Found only {len(markers)} fiducial markers (need 4)")
            # Try to proceed with what we have
            if len(markers) < 3:
                raise ValueError("Cannot find enough fiducial markers for perspective correction")
        
        # Compute and apply perspective correction
        H = compute_homography(markers, self.page_width_px, self.page_height_px)
        corrected = correct_perspective(img, H, (self.page_width_px, self.page_height_px))
        
        # Calibrate thresholds
        T_white_gray, T_gray_black = calibrate_thresholds(corrected)
        
        # Compute grid offset
        size = hex_size_to_pixel_size(self.cell_size)
        from .geometry import SQRT3
        
        print_w = self.page_width_px - 2 * self.margin_px
        print_h = self.page_height_px - 2 * self.margin_px
        
        grid_width = SQRT3 * size * self.num_cols
        grid_height = size * 1.5 * (self.num_rows - 1) + 2 * size if self.num_rows > 1 else 2 * size
        
        offset_x = self.margin_px + (print_w - grid_width) / 2 + SQRT3 * size / 2
        offset_y = self.margin_px + (print_h - grid_height) / 2 + size
        
        # Read all glyphs
        glyphs = read_all_glyphs(
            corrected, self.num_cols, self.num_rows,
            size, offset_x, offset_y,
            T_white_gray, T_gray_black
        )
        
        # Decode glyphs to binary data
        # First, try to find the header
        # We need enough glyphs to cover the header
        all_glyphs_data = glyphs[:self.glyphs_per_page]
        
        # Decode all data
        total_bits = self.glyphs_per_page * 42 // 4 * 8
        raw_data = decode_glyphs_to_data(all_glyphs_data, self.glyph_to_index, total_bits)
        
        # Parse header
        try:
            header, header_size = parse_header(raw_data)
        except ValueError as e:
            raise ValueError(f"Failed to parse page header: {e}")
        
        # Extract page data
        data_length = header['data_length']
        page_data = raw_data[header_size:header_size + data_length]
        
        return header, page_data
    
    def decode_pages(self, scan_paths: List[str], output_dir: str) -> List[str]:
        """
        Decode multiple page scans and reconstruct the original file.
        
        Args:
            scan_paths: List of paths to scan images
            output_dir: Output directory for restored files
        
        Returns:
            List of restored file paths
        """
        os.makedirs(output_dir, exist_ok=True)
        
        # Group pages by filename/hash
        pages_by_file = defaultdict(dict)
        
        for scan_path in scan_paths:
            print(f"  Processing: {scan_path}")
            
            try:
                header, page_data = self.decode_page(scan_path)
                
                file_key = header['file_hash'].hex()
                pages_by_file[file_key][header['page_num']] = {
                    'header': header,
                    'data': page_data,
                }
                
                print(f"    Page {header['page_num'] + 1}/{header['total_pages']} decoded")
                
            except Exception as e:
                print(f"    Error: {e}")
                continue
        
        # Reconstruct files
        output_paths = []
        
        for file_key, pages in pages_by_file.items():
            # Sort pages by number
            sorted_pages = sorted(pages.items())
            
            if not sorted_pages:
                continue
            
            # Get metadata from first page
            first_header = sorted_pages[0][1]['header']
            filename = first_header['filename']
            expected_hash = first_header['file_hash']
            total_pages = first_header['total_pages']
            compressed = first_header['compressed']
            scramble_mask = first_header['scramble_mask']
            
            # Concatenate page data
            all_data = b''
            for page_num, page_info in sorted_pages:
                all_data += page_info['data']
            
            # Descramble
            all_data = apply_mask(all_data, scramble_mask)
            
            # ECC decode
            # Try to determine ECC parameters from data size
            data_len = len(all_data)
            
            # Estimate block_size and nsym
            # Try different configurations to find one that works
            decoded_data = None
            errors = 0
            
            for num_blocks in [4, 2, 1]:
                if data_len < num_blocks * 3:  # Need at least 3 bytes per block
                    continue
                    
                block_size = data_len // num_blocks
                encoded_block_size = block_size // (num_blocks if num_blocks > 1 else 1)
                
                # Estimate nsym
                nsym = max(2, min(int(block_size * self.ecc_percent / 100), block_size - 1))
                
                try:
                    decoded_data, errors = decode_with_ecc(
                        all_data, nsym, max(1, block_size),
                        num_interleave_blocks=num_blocks,
                        original_data_length=data_len
                    )
                    if decoded_data:
                        break
                except Exception as e:
                    continue
            
            if decoded_data is None:
                print(f"    ECC decode warning: could not decode, using raw data")
                decoded_data = all_data
            else:
                print(f"    ECC corrected {errors} errors")
            
            # Decompress if needed
            if compressed and HAS_ZSTD:
                try:
                    dctx = zstd.ZstdDecompressor()
                    decoded_data = dctx.decompress(decoded_data, max_output_size=100 * 1024 * 1024)
                except Exception as e:
                    print(f"    Decompression warning: {e}")
            
            # Trim to original file size
            decoded_data = decoded_data[:first_header['file_size']]
            
            # Verify hash
            if verify_file_hash(decoded_data, expected_hash):
                print(f"    ✓ Hash verification passed (SHA-256)")
            else:
                print(f"    ✗ Hash verification FAILED!")
            
            # Save file
            output_path = os.path.join(output_dir, filename)
            
            # Handle filename conflicts
            counter = 1
            base, ext = os.path.splitext(output_path)
            while os.path.exists(output_path):
                output_path = f"{base}_restored{counter}{ext}"
                counter += 1
            
            with open(output_path, 'wb') as f:
                f.write(decoded_data)
            
            output_paths.append(output_path)
            print(f"    Saved: {output_path}")
        
        return output_paths


def decode_files(scan_paths: List[str], output_dir: str, **kwargs) -> List[str]:
    """
    Convenience function to decode scan files.
    
    Args:
        scan_paths: List of scan image paths
        output_dir: Output directory
        **kwargs: Additional arguments for HexDecoder
    
    Returns:
        List of restored file paths
    """
    os.makedirs(output_dir, exist_ok=True)
    decoder = HexDecoder(**kwargs)
    
    print(f"HexArchive Decoder")
    print(f"  Input scans: {len(scan_paths)} files")
    print(f"  Output: {output_dir}")
    print(f"  Paper: {decoder.paper_width_mm}x{decoder.paper_height_mm} mm")
    print(f"  DPI: {decoder.dpi}")
    print(f"  Cell size: {decoder.cell_size} px")
    print()
    
    return decoder.decode_pages(scan_paths, output_dir)
