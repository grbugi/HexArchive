"""
Error Correction Coding (ECC) for HexArchive.

Implements Reed-Solomon encoding/decoding with interleaving
for protection against burst errors (physical damage to printed pages).

IMPORTANT: Reed-Solomon in GF(2^8) has a fundamental limit:
codeword length (data + parity) <= 255 bytes.
So we split data into small blocks of <= (255 - nsym) bytes each.
"""

from typing import List, Tuple
import reedsolo


# Default ECC parameters
DEFAULT_ECC_PERCENT = 20  # Default ECC overhead percentage
RS_MAX_CODEWORD = 255     # Max RS codeword length in GF(2^8)


def _pick_nsym(block_data_len: int, ecc_percent: float) -> int:
    """
    Pick number of ECC symbols for a given data block size.
    Constraint: block_data_len + nsym <= 255, nsym >= 2.
    """
    max_nsym = RS_MAX_CODEWORD - block_data_len
    if max_nsym < 2:
        # Block too large for any ECC — caller must split further
        return 0
    desired = max(2, int(block_data_len * ecc_percent / 100.0))
    return min(desired, max_nsym)


def _max_data_per_block(ecc_percent: float) -> int:
    """
    Compute the maximum data bytes per RS block for a given ECC overhead.
    We want nsym / (data + nsym) ≈ ecc_percent / 100
    => data + nsym <= 255
    => nsym <= 255 * ecc_percent / 100
    => data <= 255 - nsym
    """
    # Target: nsym = data * ecc_percent / 100
    # data + data*ecc/100 <= 255
    # data * (1 + ecc/100) <= 255
    # data <= 255 / (1 + ecc/100)
    max_data = int(RS_MAX_CODEWORD / (1.0 + ecc_percent / 100.0))
    # Ensure we can have at least 2 ECC symbols
    max_data = min(max_data, RS_MAX_CODEWORD - 2)
    return max(1, max_data)


def encode_rs(data: bytes, nsym: int) -> bytes:
    """Encode a single block with Reed-Solomon."""
    if nsym < 2 or nsym >= RS_MAX_CODEWORD:
        raise ValueError(f"nsym must be in [2, 254], got {nsym}")
    if len(data) + nsym > RS_MAX_CODEWORD:
        raise ValueError(
            f"RS block too large: data={len(data)} + nsym={nsym} = {len(data)+nsym} > 255"
        )
    codec = reedsolo.RSCodec(nsym)
    return bytes(codec.encode(data))


def decode_rs(data: bytes, nsym: int) -> Tuple[bytes, int]:
    """Decode a single RS-encoded block, returning (data, errors_corrected)."""
    codec = reedsolo.RSCodec(nsym)
    result = codec.decode(data)
    # reedsolo returns (bytes, list_of_correction_positions) or just bytes
    if isinstance(result, tuple):
        decoded, pos = result
        return bytes(decoded), len(pos) if pos else 0
    return bytes(result), 0


# ---------- Interleaving ----------

def interleave_blocks(blocks: List[bytes]) -> bytes:
    """
    Byte-level interleaving of equal-length blocks.
    [A0 A1 A2] [B0 B1 B2] → A0 B0 A1 B1 A2 B2
    """
    if not blocks:
        return b''
    n = len(blocks)
    length = len(blocks[0])
    out = bytearray(n * length)
    for i in range(length):
        for j in range(n):
            out[i * n + j] = blocks[j][i]
    return bytes(out)


def deinterleave_blocks(data: bytes, num_blocks: int) -> List[bytes]:
    """Reverse of interleave_blocks."""
    if num_blocks <= 0:
        return []
    block_len = len(data) // num_blocks
    blocks = [bytearray(block_len) for _ in range(num_blocks)]
    for i in range(block_len):
        for j in range(num_blocks):
            blocks[j][i] = data[i * num_blocks + j]
    return [bytes(b) for b in blocks]


# ---------- High-level API ----------

def encode_with_ecc(data: bytes, ecc_percent: float = DEFAULT_ECC_PERCENT,
                    num_interleave_blocks: int = 4) -> Tuple[bytes, int, int]:
    """
    Full ECC encoding pipeline.

    1. Split data into small RS blocks (each ≤ 255 - nsym bytes of data).
    2. RS-encode each block.
    3. Group RS-encoded blocks into interleave groups and interleave them.

    Returns:
        (encoded_bytes, nsym, data_bytes_per_rs_block)
    """
    data_len = len(data)
    if data_len == 0:
        return b'', 2, 1

    # Pick RS block parameters
    data_per_block = _max_data_per_block(ecc_percent)
    nsym = _pick_nsym(data_per_block, ecc_percent)
    if nsym < 2:
        # Fallback: tiny blocks
        data_per_block = 1
        nsym = 2

    encoded_block_len = data_per_block + nsym  # ≤ 255

    # 1. Split data into RS blocks and encode each
    rs_blocks: List[bytes] = []
    for offset in range(0, data_len, data_per_block):
        chunk = data[offset:offset + data_per_block]
        # Pad last chunk to full block size
        if len(chunk) < data_per_block:
            chunk = chunk + b'\x00' * (data_per_block - len(chunk))
        rs_blocks.append(encode_rs(chunk, nsym))

    # 2. Interleave in groups
    num_interleave_blocks = max(1, min(num_interleave_blocks, len(rs_blocks)))
    # Make sure number of RS blocks is divisible by num_interleave_blocks
    while len(rs_blocks) % num_interleave_blocks != 0 and num_interleave_blocks > 1:
        num_interleave_blocks -= 1

    # Pad with empty RS blocks if needed (all zeros + ECC)
    while len(rs_blocks) % num_interleave_blocks != 0:
        pad_chunk = b'\x00' * data_per_block
        rs_blocks.append(encode_rs(pad_chunk, nsym))

    # Group and interleave
    result_parts: List[bytes] = []
    for group_start in range(0, len(rs_blocks), num_interleave_blocks):
        group = rs_blocks[group_start:group_start + num_interleave_blocks]
        result_parts.append(interleave_blocks(group))

    return b''.join(result_parts), nsym, data_per_block


def decode_with_ecc(data: bytes, nsym: int, data_per_block: int,
                    num_interleave_blocks: int = 4,
                    original_data_length: int = None) -> Tuple[bytes, int]:
    """
    Full ECC decoding pipeline.

    Returns:
        (decoded_data, total_errors_corrected)
    """
    encoded_block_len = data_per_block + nsym
    if encoded_block_len == 0 or len(data) == 0:
        return b'', 0

    # Ensure interleaving alignment
    group_size = encoded_block_len * num_interleave_blocks
    if len(data) % group_size != 0:
        # Try to figure out actual num_interleave_blocks
        for n in range(num_interleave_blocks, 0, -1):
            gs = encoded_block_len * n
            if len(data) % gs == 0:
                num_interleave_blocks = n
                group_size = gs
                break

    # De-interleave and RS-decode each group
    decoded_blocks: List[bytes] = []
    total_errors = 0

    for group_start in range(0, len(data), group_size):
        group_data = data[group_start:group_start + group_size]
        interleaved_blocks = deinterleave_blocks(group_data, num_interleave_blocks)

        for ib in interleaved_blocks:
            if len(ib) != encoded_block_len:
                continue
            try:
                decoded, errs = decode_rs(ib, nsym)
                decoded_blocks.append(decoded)
                total_errors += errs
            except Exception:
                # Uncorrectable — take raw data portion
                decoded_blocks.append(ib[:data_per_block])

    result = b''.join(decoded_blocks)

    if original_data_length is not None:
        result = result[:original_data_length]

    return result, total_errors
