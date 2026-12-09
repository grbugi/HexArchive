"""
Packet format for HexArchive data encoding.

Defines the binary packet structure including headers, metadata,
and multi-page support.
"""

import struct
import hashlib
from typing import Tuple, Optional
import io


# Magic bytes identifying HexArchive format
MAGIC = b'HEXARCH\x00'

# Protocol version
PROTOCOL_VERSION = 1

# Header structure:
# - Magic: 8 bytes
# - Version: 1 byte
# - Flags: 1 byte (bit 0: compressed, bit 1: multi-page)
# - Original filename length: 2 bytes (uint16)
# - Original filename: variable (UTF-8)
# - Original file size: 8 bytes (uint64)
# - SHA-256 hash: 32 bytes
# - Page number: 2 bytes (uint16)
# - Total pages: 2 bytes (uint16)
# - Scramble mask index: 1 byte (0-7)
# - Data length: 4 bytes (uint32)
# - Data: variable

HEADER_FIXED_SIZE = 8 + 1 + 1 + 2 + 8 + 32 + 2 + 2 + 1 + 4  # = 61 bytes + filename


FLAG_COMPRESSED = 0x01
FLAG_MULTI_PAGE = 0x02


def build_header(filename: str, file_size: int, file_hash: bytes,
                 page_num: int, total_pages: int, 
                 compressed: bool, scramble_mask: int,
                 data_length: int) -> bytes:
    """
    Build a packet header.
    
    Args:
        filename: Original filename (UTF-8)
        file_size: Original file size in bytes
        file_hash: SHA-256 hash of original file
        page_num: Current page number (0-indexed)
        total_pages: Total number of pages
        compressed: Whether data is zstd-compressed
        scramble_mask: XOR mask index (0-7)
        data_length: Length of data payload
    
    Returns:
        Header bytes
    """
    filename_bytes = filename.encode('utf-8')
    
    flags = 0
    if compressed:
        flags |= FLAG_COMPRESSED
    if total_pages > 1:
        flags |= FLAG_MULTI_PAGE
    
    header = bytearray()
    header.extend(MAGIC)                           # 8 bytes
    header.append(PROTOCOL_VERSION)                # 1 byte
    header.append(flags)                           # 1 byte
    header.extend(struct.pack('>H', len(filename_bytes)))  # 2 bytes
    header.extend(filename_bytes)                  # variable
    header.extend(struct.pack('>Q', file_size))    # 8 bytes
    header.extend(file_hash)                       # 32 bytes
    header.extend(struct.pack('>H', page_num))     # 2 bytes
    header.extend(struct.pack('>H', total_pages))  # 2 bytes
    header.append(scramble_mask)                   # 1 byte
    header.extend(struct.pack('>I', data_length))  # 4 bytes
    
    return bytes(header)


def parse_header(data: bytes) -> Tuple[dict, int]:
    """
    Parse a packet header from binary data.
    
    Args:
        data: Binary data starting with header
    
    Returns:
        (header_dict, header_size) tuple
    """
    offset = 0
    
    magic = data[offset:offset + 8]
    if magic != MAGIC:
        raise ValueError(f"Invalid magic bytes: {magic}")
    offset += 8
    
    version = data[offset]
    offset += 1
    
    flags = data[offset]
    offset += 1
    
    filename_len = struct.unpack('>H', data[offset:offset + 2])[0]
    offset += 2
    
    filename = data[offset:offset + filename_len].decode('utf-8')
    offset += filename_len
    
    file_size = struct.unpack('>Q', data[offset:offset + 8])[0]
    offset += 8
    
    file_hash = data[offset:offset + 32]
    offset += 32
    
    page_num = struct.unpack('>H', data[offset:offset + 2])[0]
    offset += 2
    
    total_pages = struct.unpack('>H', data[offset:offset + 2])[0]
    offset += 2
    
    scramble_mask = data[offset]
    offset += 1
    
    data_length = struct.unpack('>I', data[offset:offset + 4])[0]
    offset += 4
    
    header = {
        'version': version,
        'flags': flags,
        'compressed': bool(flags & FLAG_COMPRESSED),
        'multi_page': bool(flags & FLAG_MULTI_PAGE),
        'filename': filename,
        'file_size': file_size,
        'file_hash': file_hash,
        'page_num': page_num,
        'total_pages': total_pages,
        'scramble_mask': scramble_mask,
        'data_length': data_length,
    }
    
    return header, offset


def compute_file_hash(data: bytes) -> bytes:
    """Compute SHA-256 hash of data."""
    return hashlib.sha256(data).digest()


def verify_file_hash(data: bytes, expected_hash: bytes) -> bool:
    """Verify SHA-256 hash of data."""
    return hashlib.sha256(data).digest() == expected_hash


def build_page_payload(filename: str, original_data: bytes, 
                       page_num: int, total_pages: int,
                       compressed: bool, scramble_mask: int,
                       page_data: bytes) -> bytes:
    """
    Build a complete page payload (header + data).
    
    Args:
        filename: Original filename
        original_data: Original file data (for hash computation)
        page_num: Current page number
        total_pages: Total pages
        compressed: Whether page_data is compressed
        scramble_mask: Scramble mask index
        page_data: The encoded data for this page
    
    Returns:
        Complete page payload bytes
    """
    file_hash = compute_file_hash(original_data)
    header = build_header(
        filename=filename,
        file_size=len(original_data),
        file_hash=file_hash,
        page_num=page_num,
        total_pages=total_pages,
        compressed=compressed,
        scramble_mask=scramble_mask,
        data_length=len(page_data)
    )
    return header + page_data
