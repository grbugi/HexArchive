"""
Scrambling module for HexArchive.

Implements XOR-based DC balance optimization to ensure uniform
toner distribution across the printed page.
"""

import numpy as np
from typing import Tuple


NUM_MASKS = 8


def generate_masks(length: int) -> list:
    """
    Generate 8 deterministic XOR masks.
    
    Each mask is designed to produce different toner distribution patterns.
    Masks are deterministic and depend only on position.
    
    Args:
        length: Length of masks to generate
    
    Returns:
        List of 8 mask bytearrays
    """
    masks = []
    
    for mask_idx in range(NUM_MASKS):
        mask = bytearray(length)
        for i in range(length):
            if mask_idx == 0:
                # Mask 0: alternating 0xFF/0x00
                mask[i] = 0xFF if (i % 2 == 0) else 0x00
            elif mask_idx == 1:
                # Mask 1: checkerboard pattern
                mask[i] = 0xAA if ((i // 8) % 2 == 0) else 0x55
            elif mask_idx == 2:
                # Mask 2: gradient-like pattern
                mask[i] = (i * 37 + 17) & 0xFF
            elif mask_idx == 3:
                # Mask 3: bit-reversal pattern
                val = i & 0xFF
                val = ((val & 0xF0) >> 4) | ((val & 0x0F) << 4)
                val = ((val & 0xCC) >> 2) | ((val & 0x33) << 2)
                val = ((val & 0xAA) >> 1) | ((val & 0x55) << 1)
                mask[i] = val
            elif mask_idx == 4:
                # Mask 4: Fibonacci-based
                a, b = 1, 1
                for _ in range(i % 256):
                    a, b = b, (a + b) & 0xFF
                mask[i] = a
            elif mask_idx == 5:
                # Mask 5: prime multiplication
                mask[i] = (i * 131 + 7) & 0xFF
            elif mask_idx == 6:
                # Mask 6: XOR shift
                val = i ^ (i >> 3) ^ (i >> 5)
                mask[i] = val & 0xFF
            elif mask_idx == 7:
                # Mask 7: combined pattern
                mask[i] = ((i * 73) ^ (i >> 2) ^ 0xA5) & 0xFF
        
        masks.append(mask)
    
    return masks


def apply_mask(data: bytes, mask_idx: int) -> bytes:
    """
    Apply XOR mask to data.
    
    Args:
        data: Input data bytes
        mask_idx: Mask index (0-7)
    
    Returns:
        Masked data bytes
    """
    masks = generate_masks(len(data))
    mask = masks[mask_idx]
    
    result = bytearray(len(data))
    for i in range(len(data)):
        result[i] = data[i] ^ mask[i]
    
    return bytes(result)


def compute_toner_balance(data: bytes) -> float:
    """
    Compute a measure of toner distribution uniformity.
    
    Lower values indicate more uniform distribution.
    Computed as the standard deviation of local density in blocks.
    
    Args:
        data: Data bytes (after glyph encoding)
    
    Returns:
        Balance score (lower is better)
    """
    if len(data) == 0:
        return 0.0
    
    # Compute bit density in blocks
    block_size = max(1, len(data) // 64)
    densities = []
    
    for i in range(0, len(data), block_size):
        block = data[i:i + block_size]
        if len(block) == 0:
            continue
        # Count set bits
        bit_count = sum(bin(b).count('1') for b in block)
        total_bits = len(block) * 8
        densities.append(bit_count / total_bits)
    
    if len(densities) < 2:
        return 0.0
    
    # Return standard deviation
    mean = sum(densities) / len(densities)
    variance = sum((d - mean) ** 2 for d in densities) / len(densities)
    return variance ** 0.5


def find_best_mask(data: bytes) -> Tuple[int, bytes]:
    """
    Find the XOR mask that produces the most uniform toner distribution.
    
    Args:
        data: Input data bytes
    
    Returns:
        (best_mask_idx, masked_data) tuple
    """
    best_idx = 0
    best_score = float('inf')
    best_data = data
    
    for mask_idx in range(NUM_MASKS):
        masked = apply_mask(data, mask_idx)
        score = compute_toner_balance(masked)
        if score < best_score:
            best_score = score
            best_idx = mask_idx
            best_data = masked
    
    return best_idx, best_data
