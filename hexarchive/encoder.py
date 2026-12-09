"""
Encoder module for HexArchive.

Main encoding pipeline: file → compress → ECC → scramble → encode glyphs → render page.
"""

import os
import numpy as np
from typing import Tuple, List, Optional
from PIL import Image

try:
    import zstandard as zstd
    HAS_ZSTD = True
except ImportError:
    HAS_ZSTD = False

from .geometry import (
    compute_grid_dimensions, generate_grid_positions,
    hex_size_to_pixel_size
)
from .lut import get_lut, encode_data_to_glyphs, NUM_GLYPHS
from .packet import (
    build_page_payload, compute_file_hash, parse_header,
    MAGIC, HEADER_FIXED_SIZE
)
from .ecc import encode_with_ecc
from .scramble import find_best_mask, apply_mask
from .render import render_page, mm_to_pixels, PAPER_SIZES


class HexEncoder:
    """
    HexArchive encoder: converts files to hexagonal 2D code images.
    """
    
    def __init__(self, 
                 paper_size: str = 'A4',
                 dpi: int = 600,
                 margin_mm: float = 20.0,
                 cell_size: int = 10,
                 ecc_percent: float = 20.0,
                 compress: bool = True,
                 custom_size_mm: Optional[Tuple[float, float]] = None):
        """
        Initialize the encoder.
        
        Args:
            paper_size: Paper size name ('A4', 'A5', 'Letter', 'A3')
            dpi: Printer resolution in DPI
            margin_mm: Margin from edges in mm
            cell_size: Hexagon cell size in pixels (minimum 10)
            ecc_percent: ECC overhead percentage
            compress: Whether to use zstd compression
            custom_size_mm: Custom paper size (width_mm, height_mm)
        """
        if custom_size_mm:
            self.paper_width_mm = custom_size_mm[0]
            self.paper_height_mm = custom_size_mm[1]
        elif paper_size in PAPER_SIZES:
            self.paper_width_mm, self.paper_height_mm = PAPER_SIZES[paper_size]
        else:
            raise ValueError(f"Unknown paper size: {paper_size}. Use one of {list(PAPER_SIZES.keys())}")
        
        self.dpi = dpi
        self.margin_mm = margin_mm
        self.cell_size = max(10, cell_size)
        self.ecc_percent = ecc_percent
        self.compress = compress and HAS_ZSTD
        
        # Compute pixel dimensions
        self.page_width_px = mm_to_pixels(self.paper_width_mm, dpi)
        self.page_height_px = mm_to_pixels(self.paper_height_mm, dpi)
        self.margin_px = mm_to_pixels(margin_mm, dpi)
        
        # Compute grid dimensions
        self.num_cols, self.num_rows = compute_grid_dimensions(
            self.page_width_px, self.page_height_px,
            self.margin_px, self.cell_size
        )
        
        # Total glyphs per page
        self.glyphs_per_page = self.num_cols * self.num_rows
        
        # Get LUT
        self.index_to_glyph, self.glyph_to_index = get_lut()
    
    def get_capacity_bytes(self) -> int:
        """
        Calculate the data capacity of a single page in bytes.
        
        Returns:
            Maximum data bytes per page (before ECC overhead)
        """
        # Each glyph encodes log2(1448) ≈ 10.5 bits
        # Total bits per page
        total_bits = self.glyphs_per_page * 42 // 4  # 4 glyphs per 42-bit block
        
        # Account for header overhead (approximate)
        header_bits = (HEADER_FIXED_SIZE + 50) * 8  # Header + filename
        
        # Account for ECC overhead
        usable_bits = total_bits - header_bits
        usable_bits = int(usable_bits * 100 / (100 + self.ecc_percent))
        
        return usable_bits // 8
    
    def encode_file(self, input_path: str, output_dir: str) -> List[str]:
        """
        Encode a file into one or more page images.
        
        Args:
            input_path: Path to input file
            output_dir: Directory for output images
        
        Returns:
            List of output file paths
        """
        import time
        start_time = time.time()
        
        print(f"  [DEBUG] Reading input file...")
        # Read input file
        with open(input_path, 'rb') as f:
            original_data = f.read()
        
        print(f"  [DEBUG] File read: {len(original_data)} bytes in {time.time() - start_time:.2f}s")
        
        filename = os.path.basename(input_path)
        file_hash = compute_file_hash(original_data)
        
        # Compress if beneficial
        data_to_encode = original_data
        compressed = False
        
        print(f"  [DEBUG] Compression enabled: {self.compress}")
        if self.compress and HAS_ZSTD:
            print(f"  [DEBUG] Compressing with Zstandard...")
            cctx = zstd.ZstdCompressor(level=3)
            compressed_data = cctx.compress(original_data)
            if len(compressed_data) < len(original_data):
                data_to_encode = compressed_data
                compressed = True
                print(f"  [DEBUG] Compressed: {len(original_data)} -> {len(compressed_data)} bytes")
            else:
                print(f"  [DEBUG] Compression skipped (no benefit)")
        
        # Calculate pages needed
        capacity = self.get_capacity_bytes()
        total_pages = max(1, (len(data_to_encode) + capacity - 1) // capacity)
        
        print(f"  [DEBUG] Total pages needed: {total_pages}")
        
        output_paths = []
        
        for page_num in range(total_pages):
            page_start = time.time()
            print(f"  [DEBUG] Processing page {page_num + 1}/{total_pages}...")
            # Extract page data
            start = page_num * capacity
            end = min(start + capacity, len(data_to_encode))
            page_data = data_to_encode[start:end]
            
            print(f"  [DEBUG] Page data size: {len(page_data)} bytes")
            
            # Pad to capacity if needed
            if len(page_data) < capacity:
                page_data = page_data + b'\x00' * (capacity - len(page_data))
            
            # Apply ECC
            print(f"  [DEBUG] Applying ECC encoding...")
            ecc_start = time.time()
            ecc_data, nsym, data_per_block = encode_with_ecc(
                page_data, self.ecc_percent, num_interleave_blocks=4
            )
            print(f"  [DEBUG] ECC done in {time.time() - ecc_start:.2f}s (nsym={nsym}, block_size={data_per_block})")
            
            # Find best scramble mask
            print(f"  [DEBUG] Finding best scramble mask...")
            scramble_start = time.time()
            mask_idx, scrambled_data = find_best_mask(ecc_data)
            print(f"  [DEBUG] Scramble done in {time.time() - scramble_start:.2f}s (mask={mask_idx})")
            
            # Build page payload (header + data)
            print(f"  [DEBUG] Building page payload...")
            payload = build_page_payload(
                filename=filename,
                original_data=original_data,
                page_num=page_num,
                total_pages=total_pages,
                compressed=compressed,
                scramble_mask=mask_idx,
                page_data=scrambled_data
            )
            print(f"  [DEBUG] Payload size: {len(payload)} bytes")
            
            # Encode to glyphs
            print(f"  [DEBUG] Encoding to glyphs...")
            glyph_start = time.time()
            glyphs = encode_data_to_glyphs(payload, self.index_to_glyph)
            print(f"  [DEBUG] Glyph encoding done in {time.time() - glyph_start:.2f}s ({len(glyphs)} glyphs)")
            
            # Trim or pad to exact grid size
            if len(glyphs) > self.glyphs_per_page:
                glyphs = glyphs[:self.glyphs_per_page]
            elif len(glyphs) < self.glyphs_per_page:
                # Pad with "empty" glyphs (all white sectors, core state 0)
                empty_glyph = ((0, 0, 0, 0, 0, 0), 0)
                glyphs.extend([empty_glyph] * (self.glyphs_per_page - len(glyphs)))
            
            # Render page
            print(f"  [DEBUG] Rendering page ({self.num_cols}x{self.num_rows} = {self.glyphs_per_page} glyphs)...")
            render_start = time.time()
            page_img = render_page(
                glyphs_data=glyphs,
                num_cols=self.num_cols,
                num_rows=self.num_rows,
                page_width_px=self.page_width_px,
                page_height_px=self.page_height_px,
                margin_px=self.margin_px,
                cell_size=self.cell_size,
                dpi=self.dpi
            )
            print(f"  [DEBUG] Render done in {time.time() - render_start:.2f}s")
            
            # Save as PNG
            print(f"  [DEBUG] Saving PNG...")
            save_start = time.time()
            output_path = os.path.join(output_dir, f"{filename}_page{page_num + 1:03d}.png")
            pil_img = Image.fromarray(page_img, mode='L')
            
            # Set DPI metadata
            pil_img.save(output_path, dpi=(self.dpi, self.dpi))
            print(f"  [DEBUG] Save done in {time.time() - save_start:.2f}s")
            
            output_paths.append(output_path)
            
            page_time = time.time() - page_start
            print(f"  Page {page_num + 1}/{total_pages}: {output_path} ({page_time:.1f}s)")
        
        total_time = time.time() - start_time
        print(f"  [DEBUG] Total encoding time: {total_time:.1f}s")
        
        return output_paths


def encode_file(input_path: str, output_dir: str, **kwargs) -> List[str]:
    """
    Convenience function to encode a file.
    
    Args:
        input_path: Path to input file
        output_dir: Output directory
        **kwargs: Additional arguments for HexEncoder
    
    Returns:
        List of output file paths
    """
    os.makedirs(output_dir, exist_ok=True)
    encoder = HexEncoder(**kwargs)
    
    print(f"HexArchive Encoder")
    print(f"  Input: {input_path}")
    print(f"  Paper: {encoder.paper_width_mm}x{encoder.paper_height_mm} mm")
    print(f"  DPI: {encoder.dpi}")
    print(f"  Cell size: {encoder.cell_size} px")
    print(f"  Grid: {encoder.num_cols} x {encoder.num_rows} = {encoder.glyphs_per_page} glyphs")
    print(f"  Capacity: ~{encoder.get_capacity_bytes() // 1024} KiB per page")
    print(f"  ECC: {encoder.ecc_percent}%")
    print()
    
    return encoder.encode_file(input_path, output_dir)
