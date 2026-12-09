"""
Lookup Table (LUT) generation for HexArchive glyph encoding.

Generates the deterministic mapping between glyph indices (0..1447)
and their visual representations (6 sector states + core polarity).
"""

import numpy as np
from typing import Tuple, List, Dict
from itertools import product


# Number of usable glyphs (out of 1458 total combinations)
NUM_GLYPHS = 1448
BITS_PER_BLOCK = 42
GLYPHS_PER_BLOCK = 4


def compute_optical_mass(sectors: Tuple[int, ...]) -> float:
    """
    Compute the optical mass (total toner area) of a glyph's sectors.
    
    States: 0 = White (0% toner), 1 = Gray 50% (50% toner), 2 = Black (100% toner)
    
    Returns:
        Total optical mass (sum of sector contributions)
    """
    mass = 0.0
    for s in sectors:
        if s == 0:
            mass += 0.0
        elif s == 1:
            mass += 0.5
        elif s == 2:
            mass += 1.0
    return mass


def generate_all_combinations() -> List[Tuple[Tuple[int, ...], int]]:
    """
    Generate all 1458 possible glyph combinations.
    
    Each glyph has:
    - 6 sectors, each with 3 states (0, 1, 2) → 3^6 = 729 combinations
    - 1 core with 2 states (0, 1) → × 2 = 1458 total
    
    Returns:
        List of (sectors_tuple, core_state) pairs
    """
    combinations = []
    for sectors in product(range(3), repeat=6):
        for core_state in range(2):
            combinations.append((sectors, core_state))
    return combinations


def sort_combinations(combinations: List[Tuple[Tuple[int, ...], int]]) -> List[Tuple[Tuple[int, ...], int]]:
    """
    Sort combinations by optical mass (ascending), then by clockwise order.
    
    Within equal optical mass, sort by the sector pattern interpreted as
    a base-3 number read clockwise from sector 0 (1:00 position).
    """
    def sort_key(item):
        sectors, core = item
        mass = compute_optical_mass(sectors)
        # Convert sectors to a single integer for tie-breaking (clockwise order)
        pattern_value = 0
        for i, s in enumerate(sectors):
            pattern_value = pattern_value * 3 + s
        return (mass, pattern_value, core)
    
    return sorted(combinations, key=sort_key)


def build_lut() -> Tuple[Dict[int, Tuple[Tuple[int, ...], int]], 
                         Dict[Tuple[Tuple[int, ...], int], int]]:
    """
    Build the complete lookup table for glyph encoding/decoding.
    
    Returns:
        - index_to_glyph: maps index (0..1447) to (sectors, core_state)
        - glyph_to_index: maps (sectors, core_state) to index (0..1447)
    """
    all_combos = generate_all_combinations()
    sorted_combos = sort_combinations(all_combos)
    
    # Take only the first 1448 (drop the 10 heaviest)
    usable_combos = sorted_combos[:NUM_GLYPHS]
    
    index_to_glyph = {}
    glyph_to_index = {}
    
    for idx, (sectors, core) in enumerate(usable_combos):
        index_to_glyph[idx] = (sectors, core)
        glyph_to_index[(sectors, core)] = idx
    
    return index_to_glyph, glyph_to_index


def get_core_polarity(num_black_sectors: int) -> str:
    """
    Determine core polarity based on number of black sectors.
    
    Rule:
    - 0-3 black sectors: direct polarity (black=0, gray=1)
    - 4-6 black sectors: inverted polarity (white=0, gray=1)
    
    Returns:
        'direct' or 'inverted'
    """
    if num_black_sectors <= 3:
        return 'direct'
    else:
        return 'inverted'


def encode_data_to_glyphs(data_bytes: bytes, index_to_glyph: Dict) -> List[Tuple[Tuple[int, ...], int]]:
    """
    Encode binary data into a sequence of glyphs.
    
    Packs data as 42-bit integers, each decomposed into 4 glyph indices (base 1448).
    
    Args:
        data_bytes: Binary data to encode
        index_to_glyph: LUT mapping indices to glyph definitions
    
    Returns:
        List of (sectors, core_state) tuples representing the glyph sequence
    """
    # Pad data to multiple of 42 bits (ceil to multiple of bytes that gives 42 bits)
    # 42 bits = 5.25 bytes, so we work with 42-bit blocks
    bit_string = ''.join(format(b, '08b') for b in data_bytes)
    
    # Pad to multiple of 42 bits
    remainder = len(bit_string) % BITS_PER_BLOCK
    if remainder != 0:
        bit_string += '0' * (BITS_PER_BLOCK - remainder)
    
    glyphs = []
    for i in range(0, len(bit_string), BITS_PER_BLOCK):
        block_bits = bit_string[i:i + BITS_PER_BLOCK]
        block_value = int(block_bits, 2)
        
        # Decompose into 4 glyph indices (base 1448)
        indices = []
        for _ in range(GLYPHS_PER_BLOCK):
            indices.append(block_value % NUM_GLYPHS)
            block_value //= NUM_GLYPHS
        
        # Convert indices to glyph definitions
        for idx in indices:
            glyphs.append(index_to_glyph[idx])
    
    return glyphs


def decode_glyphs_to_data(glyphs: List[Tuple[Tuple[int, ...], int]], 
                          glyph_to_index: Dict, 
                          original_bit_length: int) -> bytes:
    """
    Decode a sequence of glyphs back to binary data.
    
    Args:
        glyphs: List of (sectors, core_state) tuples
        glyph_to_index: LUT mapping glyph definitions to indices
        original_bit_length: Original data length in bits (for removing padding)
    
    Returns:
        Decoded binary data
    """
    bit_string = ''
    
    # Process glyphs in groups of 4
    for i in range(0, len(glyphs), GLYPHS_PER_BLOCK):
        block_glyphs = glyphs[i:i + GLYPHS_PER_BLOCK]
        if len(block_glyphs) < GLYPHS_PER_BLOCK:
            break
        
        # Get indices
        indices = []
        for sectors, core in block_glyphs:
            idx = glyph_to_index.get((sectors, core))
            if idx is None:
                # Error: unknown glyph, use 0 as fallback
                idx = 0
            indices.append(idx)
        
        # Reconstruct 42-bit value from base-1448 digits
        block_value = 0
        for j in range(GLYPHS_PER_BLOCK - 1, -1, -1):
            block_value = block_value * NUM_GLYPHS + indices[j]
        
        # Convert to 42-bit binary string
        bit_string += format(block_value, f'0{BITS_PER_BLOCK}b')
    
    # Trim to original bit length
    bit_string = bit_string[:original_bit_length]
    
    # Pad to multiple of 8 bits
    remainder = len(bit_string) % 8
    if remainder != 0:
        bit_string += '0' * (8 - remainder)
    
    # Convert to bytes
    result = bytearray()
    for i in range(0, len(bit_string), 8):
        byte_bits = bit_string[i:i + 8]
        result.append(int(byte_bits, 2))
    
    return bytes(result)


# Pre-built LUTs (lazy initialization)
_lut_cache = None

def get_lut():
    """Get cached LUT, building it on first access."""
    global _lut_cache
    if _lut_cache is None:
        _lut_cache = build_lut()
    return _lut_cache
