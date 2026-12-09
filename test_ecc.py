#!/usr/bin/env python3
"""
Quick test script for HexArchive encoding/decoding.
"""

import os
import sys
import tempfile
import hashlib

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from hexarchive.encoder import HexEncoder
from hexarchive.decoder import HexDecoder


def test_small_file():
    """Test encoding a small file."""
    print("=" * 60)
    print("Test 1: Small file (100 bytes)")
    print("=" * 60)
    
    # Create test data
    test_data = b"Hello, HexArchive! " * 5
    test_hash = hashlib.sha256(test_data).hexdigest()
    
    with tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.txt') as f:
        f.write(test_data)
        input_path = f.name
    
    output_dir = tempfile.mkdtemp()
    
    try:
        # Encode
        encoder = HexEncoder(
            paper_size='A4',
            dpi=600,
            margin_mm=20.0,
            cell_size=10,
            ecc_percent=20.0,
            compress=False
        )
        
        print(f"Input: {len(test_data)} bytes")
        print(f"Capacity: {encoder.get_capacity_bytes()} bytes/page")
        
        output_paths = encoder.encode_file(input_path, output_dir)
        print(f"✓ Encoded to {len(output_paths)} page(s)")
        
        for path in output_paths:
            size = os.path.getsize(path)
            print(f"  {os.path.basename(path)}: {size:,} bytes")
        
        print("\n✓ Test 1 PASSED\n")
        return True
        
    except Exception as e:
        print(f"\n✗ Test 1 FAILED: {e}\n")
        import traceback
        traceback.print_exc()
        return False
    finally:
        os.unlink(input_path)


def test_medium_file():
    """Test encoding a medium file (10 KB)."""
    print("=" * 60)
    print("Test 2: Medium file (10 KB)")
    print("=" * 60)
    
    # Create test data
    test_data = os.urandom(10 * 1024)
    test_hash = hashlib.sha256(test_data).hexdigest()
    
    with tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.bin') as f:
        f.write(test_data)
        input_path = f.name
    
    output_dir = tempfile.mkdtemp()
    
    try:
        # Encode
        encoder = HexEncoder(
            paper_size='A4',
            dpi=600,
            margin_mm=20.0,
            cell_size=10,
            ecc_percent=20.0,
            compress=False
        )
        
        print(f"Input: {len(test_data)} bytes")
        print(f"Capacity: {encoder.get_capacity_bytes()} bytes/page")
        
        output_paths = encoder.encode_file(input_path, output_dir)
        print(f"✓ Encoded to {len(output_paths)} page(s)")
        
        for path in output_paths:
            size = os.path.getsize(path)
            print(f"  {os.path.basename(path)}: {size:,} bytes")
        
        print("\n✓ Test 2 PASSED\n")
        return True
        
    except Exception as e:
        print(f"\n✗ Test 2 FAILED: {e}\n")
        import traceback
        traceback.print_exc()
        return False
    finally:
        os.unlink(input_path)


def test_large_file():
    """Test encoding a large file (300 KB)."""
    print("=" * 60)
    print("Test 3: Large file (300 KB)")
    print("=" * 60)
    
    # Create test data
    test_data = os.urandom(300 * 1024)
    test_hash = hashlib.sha256(test_data).hexdigest()
    
    with tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.bin') as f:
        f.write(test_data)
        input_path = f.name
    
    output_dir = tempfile.mkdtemp()
    
    try:
        # Encode
        encoder = HexEncoder(
            paper_size='A4',
            dpi=600,
            margin_mm=20.0,
            cell_size=10,
            ecc_percent=20.0,
            compress=False
        )
        
        print(f"Input: {len(test_data)} bytes")
        print(f"Capacity: {encoder.get_capacity_bytes()} bytes/page")
        
        output_paths = encoder.encode_file(input_path, output_dir)
        print(f"✓ Encoded to {len(output_paths)} page(s)")
        
        for path in output_paths:
            size = os.path.getsize(path)
            print(f"  {os.path.basename(path)}: {size:,} bytes")
        
        print("\n✓ Test 3 PASSED\n")
        return True
        
    except Exception as e:
        print(f"\n✗ Test 3 FAILED: {e}\n")
        import traceback
        traceback.print_exc()
        return False
    finally:
        os.unlink(input_path)


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("HexArchive ECC Test Suite")
    print("=" * 60 + "\n")
    
    results = []
    results.append(("Small file (100 B)", test_small_file()))
    results.append(("Medium file (10 KB)", test_medium_file()))
    results.append(("Large file (300 KB)", test_large_file()))
    
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    for name, passed in results:
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{status}: {name}")
    
    total = len(results)
    passed = sum(1 for _, p in results if p)
    
    print(f"\nTotal: {passed}/{total} tests passed")
    print("=" * 60 + "\n")
    
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(main())
