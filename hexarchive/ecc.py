"""
Error Correction Coding (ECC) for HexArchive.

Implements Reed-Solomon encoding/decoding with interleaving
for protection against burst errors (physical damage to printed pages).
"""

import numpy as np
from typing import List, Tuple, Optional
import reedsolo


# Default ECC parameters
DEFAULT_ECC_SYMBOLS = 32  # Number of ECC symbols per RS block
DEFAULT_ECC_PERCENT = 20  # Default ECC overhead percentage


def create_rs_codec(nsym: int = DEFAULT_ECC_SYMBOLS) -> reedsolo.RSCodec:
    """Create a Reed-Solomon codec with specified number of ECC symbols."""
    return reedsolo.RSCodec(nsym)


def compute_ecc_symbols(data_length: int, ecc_percent: float) -> int:
    """
    Compute number of ECC symbols based on data length and desired overhead.
    
    Args:
        data_length: Length of data in bytes
        ecc_percent: ECC overhead as percentage (e.g., 20 for 20%)
    
    Returns:
        Number of ECC symbols (at least 2, max 255)
    """
    nsym = max(2, int(data_length * ecc_percent / 100.0))
    return min(nsym, 255)


def encode_rs(data: bytes, nsym: int = DEFAULT_ECC_SYMBOLS) -> bytes:
    """
    Encode data with Reed-Solomon error correction.
    
    Args:
        data: Input data bytes
        nsym: Number of ECC symbols
    
    Returns:
        Encoded data (original + ECC parity)
    """
    # Safety check: nsym must be strictly less than data length
    if nsym >= len(data):
        print(f"  WARNING in encode_rs: nsym ({nsym}) >= data length ({len(data)}), adjusting...")
        nsym = max(2, len(data) - 1)
    
    codec = create_rs_codec(nsym)
    return bytes(codec.encode(data))


def decode_rs(data: bytes, nsym: int = DEFAULT_ECC_SYMBOLS) -> Tuple[bytes, int]:
    """
    Decode Reed-Solomon encoded data, correcting errors.
    
    Args:
        data: Encoded data (original + ECC parity)
        nsym: Number of ECC symbols used during encoding
    
    Returns:
        (decoded_data, num_errors_corrected) tuple
    """
    codec = create_rs_codec(nsym)
    decoded, corrections = codec.decode(data)
    return bytes(decoded), len(corrections) if corrections else 0


def interleave_data(data: bytes, num_blocks: int) -> bytes:
    """
    Interleave data across multiple RS blocks for burst error protection.
    
    Distributes bytes from different logical blocks across the physical
    layout, so that local damage affects only a few bytes from each block.
    
    Args:
        data: Input data bytes
        num_blocks: Number of interleaving blocks
    
    Returns:
        Interleaved data
    """
    if num_blocks <= 1:
        return data
    
    data_len = len(data)
    # Pad to multiple of num_blocks
    padded_len = ((data_len + num_blocks - 1) // num_blocks) * num_blocks
    padded = data + b'\x00' * (padded_len - data_len)
    
    # Interleave: take byte i from each block in round-robin
    block_size = padded_len // num_blocks
    result = bytearray(padded_len)
    
    for i in range(block_size):
        for j in range(num_blocks):
            result[i * num_blocks + j] = padded[j * block_size + i]
    
    return bytes(result)


def deinterleave_data(data: bytes, num_blocks: int, original_length: int) -> bytes:
    """
    De-interleave data back to original block order.
    
    Args:
        data: Interleaved data
        num_blocks: Number of interleaving blocks
        original_length: Original data length before padding
    
    Returns:
        De-interleaved data
    """
    if num_blocks <= 1:
        return data[:original_length]
    
    data_len = len(data)
    block_size = data_len // num_blocks
    
    result = bytearray(data_len)
    
    for i in range(block_size):
        for j in range(num_blocks):
            result[j * block_size + i] = data[i * num_blocks + j]
    
    return bytes(result[:original_length])


def encode_with_ecc(data: bytes, ecc_percent: float = DEFAULT_ECC_PERCENT,
                    num_interleave_blocks: int = 4) -> Tuple[bytes, int, int]:
    """
    Full ECC encoding pipeline: RS encode each block, then interleave.
    
    Args:
        data: Input data bytes
        ecc_percent: ECC overhead percentage
        num_interleave_blocks: Number of interleaving blocks
    
    Returns:
        (encoded_data, nsym, original_block_size) tuple
    """
    data_len = len(data)
    
    # Handle very small data: no interleaving, minimal ECC
    if data_len < 8:
        # For tiny data, use single block with minimal ECC
        num_interleave_blocks = 1
        block_size = max(data_len, 2)
        # Pad data
        data = data + b'\x00' * (block_size - data_len)
    else:
        # Reduce interleaving blocks if data is small
        while num_interleave_blocks > 1 and data_len // num_interleave_blocks < 8:
            num_interleave_blocks //= 2
        
        # Split data into blocks
        block_size = (data_len + num_interleave_blocks - 1) // num_interleave_blocks
    
    blocks = []
    for i in range(num_interleave_blocks):
        start = i * block_size
        end = min(start + block_size, data_len)
        block = data[start:end]
        if len(block) < block_size:
            block = block + b'\x00' * (block_size - len(block))
        blocks.append(block)
    
    # Compute ECC symbols per block
    # Constraint: nsym must be < block_size and >= 2
    nsym = compute_ecc_symbols(block_size, ecc_percent)
    
    print(f"  Debug encode_with_ecc: data_len={data_len}, num_blocks={num_interleave_blocks}, block_size={block_size}, raw_nsym={nsym}")
    
    # Ensure nsym is valid: must be at least 2 and strictly less than block_size
    nsym = max(2, min(nsym, block_size - 1))
    
    print(f"  Debug encode_with_ecc: final nsym={nsym}")
    
    # RS encode each block
    encoded_blocks = []
    for block in blocks:
        encoded = encode_rs(block, nsym)
        encoded_blocks.append(encoded)
    
    # Concatenate and interleave
    concatenated = b''.join(encoded_blocks)
    interleaved = interleave_data(concatenated, num_interleave_blocks)
    
    return interleaved, nsym, block_size


def decode_with_ecc(data: bytes, nsym: int, block_size: int,
                    num_interleave_blocks: int = 4,
                    original_data_length: int = None) -> Tuple[bytes, int]:
    """
    Full ECC decoding pipeline: de-interleave, then RS decode each block.
    
    Args:
        data: ECC-encoded, interleaved data
        nsym: Number of ECC symbols per block
        block_size: Size of each data block (before ECC)
        num_interleave_blocks: Number of interleaving blocks
        original_data_length: Original data length (for final trimming)
    
    Returns:
        (decoded_data, total_errors_corrected) tuple
    """
    # De-interleave
    encoded_block_size = block_size + nsym
    deinterleaved = deinterleave_data(data, num_interleave_blocks, 
                                       num_interleave_blocks * encoded_block_size)
    
    # RS decode each block
    decoded_blocks = []
    total_errors = 0
    
    for i in range(num_interleave_blocks):
        start = i * encoded_block_size
        end = start + encoded_block_size
        block = deinterleaved[start:end]
        
        try:
            decoded, errors = decode_rs(block, nsym)
            decoded_blocks.append(decoded)
            total_errors += errors
        except Exception as e:
            # If RS decoding fails, use raw data (best effort)
            decoded_blocks.append(block[:block_size])
    
    # Concatenate blocks
    result = b''.join(decoded_blocks)
    
    # Trim to original length if specified
    if original_data_length is not None:
        result = result[:original_data_length]
    
    return result, total_errors
