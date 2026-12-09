"""
Command-line interface for HexArchive.

Provides two main commands:
  - hex-encode: Convert files to hexagonal 2D code images
  - hex-decode: Restore files from scanned hexagonal code images
"""

import argparse
import sys
import os
from typing import List

from .encoder import encode_file, HexEncoder
from .decoder import decode_files, HexDecoder


def create_parser() -> argparse.ArgumentParser:
    """Create the main argument parser."""
    parser = argparse.ArgumentParser(
        prog='hexarchive',
        description='HexArchive - Optical Data Storage using Hexagonal 2D Codes',
        epilog='Example: hexarchive encode myfile.pdf --output ./pages/'
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Encode command
    encode_parser = subparsers.add_parser(
        'encode',
        aliases=['enc'],
        help='Encode a file into hexagonal 2D code page images'
    )
    encode_parser.add_argument(
        'input',
        help='Path to the input file to encode'
    )
    encode_parser.add_argument(
        '-o', '--output',
        default='./hex_output',
        help='Output directory for page images (default: ./hex_output)'
    )
    encode_parser.add_argument(
        '--paper',
        choices=['A4', 'A5', 'A3', 'Letter'],
        default='A4',
        help='Paper size (default: A4)'
    )
    encode_parser.add_argument(
        '--dpi',
        type=int,
        default=600,
        help='Printer resolution in DPI (default: 600)'
    )
    encode_parser.add_argument(
        '--margin',
        type=float,
        default=20.0,
        help='Margin from page edges in mm (default: 20)'
    )
    encode_parser.add_argument(
        '--cell-size',
        type=int,
        default=10,
        help='Hexagon cell size in pixels, minimum 10 (default: 10)'
    )
    encode_parser.add_argument(
        '--ecc',
        type=float,
        default=20.0,
        help='ECC overhead percentage (default: 20)'
    )
    encode_parser.add_argument(
        '--no-compress',
        action='store_true',
        help='Disable zstd compression'
    )
    encode_parser.add_argument(
        '--custom-size',
        nargs=2,
        type=float,
        metavar=('WIDTH_MM', 'HEIGHT_MM'),
        help='Custom paper size in mm (width height)'
    )
    
    # Decode command
    decode_parser = subparsers.add_parser(
        'decode',
        aliases=['dec'],
        help='Decode scanned hexagonal code images back to files'
    )
    decode_parser.add_argument(
        'inputs',
        nargs='+',
        help='Path(s) to scanned page image(s)'
    )
    decode_parser.add_argument(
        '-o', '--output',
        default='./hex_restored',
        help='Output directory for restored files (default: ./hex_restored)'
    )
    decode_parser.add_argument(
        '--paper',
        choices=['A4', 'A5', 'A3', 'Letter'],
        default='A4',
        help='Expected paper size (default: A4)'
    )
    decode_parser.add_argument(
        '--dpi',
        type=int,
        default=600,
        help='Expected print DPI (default: 600)'
    )
    decode_parser.add_argument(
        '--margin',
        type=float,
        default=20.0,
        help='Expected margin in mm (default: 20)'
    )
    decode_parser.add_argument(
        '--cell-size',
        type=int,
        default=10,
        help='Expected cell size in pixels (default: 10)'
    )
    decode_parser.add_argument(
        '--ecc',
        type=float,
        default=20.0,
        help='ECC overhead percentage (default: 20)'
    )
    decode_parser.add_argument(
        '--custom-size',
        nargs=2,
        type=float,
        metavar=('WIDTH_MM', 'HEIGHT_MM'),
        help='Custom paper size in mm (width height)'
    )
    
    # Info command
    info_parser = subparsers.add_parser(
        'info',
        help='Show capacity information for given parameters'
    )
    info_parser.add_argument(
        '--paper',
        choices=['A4', 'A5', 'A3', 'Letter'],
        default='A4',
        help='Paper size (default: A4)'
    )
    info_parser.add_argument(
        '--dpi',
        type=int,
        default=600,
        help='DPI (default: 600)'
    )
    info_parser.add_argument(
        '--margin',
        type=float,
        default=20.0,
        help='Margin in mm (default: 20)'
    )
    info_parser.add_argument(
        '--cell-size',
        type=int,
        default=10,
        help='Cell size in pixels (default: 10)'
    )
    info_parser.add_argument(
        '--ecc',
        type=float,
        default=20.0,
        help='ECC overhead percentage (default: 20)'
    )
    
    return parser


def cmd_encode(args):
    """Handle the encode command."""
    if not os.path.isfile(args.input):
        print(f"Error: Input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)
    
    custom_size = tuple(args.custom_size) if args.custom_size else None
    
    try:
        paths = encode_file(
            input_path=args.input,
            output_dir=args.output,
            paper_size=args.paper,
            dpi=args.dpi,
            margin_mm=args.margin,
            cell_size=args.cell_size,
            ecc_percent=args.ecc,
            compress=not args.no_compress,
            custom_size_mm=custom_size,
        )
        print(f"\nDone! Generated {len(paths)} page(s).")
    except Exception as e:
        print(f"Error during encoding: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_decode(args):
    """Handle the decode command."""
    # Validate input files
    for path in args.inputs:
        if not os.path.isfile(path):
            print(f"Error: Input file not found: {path}", file=sys.stderr)
            sys.exit(1)
    
    custom_size = tuple(args.custom_size) if args.custom_size else None
    
    try:
        paths = decode_files(
            scan_paths=args.inputs,
            output_dir=args.output,
            paper_size=args.paper,
            dpi=args.dpi,
            margin_mm=args.margin,
            cell_size=args.cell_size,
            ecc_percent=args.ecc,
            custom_size_mm=custom_size,
        )
        if paths:
            print(f"\nDone! Restored {len(paths)} file(s).")
        else:
            print("\nWarning: No files were restored.")
    except Exception as e:
        print(f"Error during decoding: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_info(args):
    """Handle the info command."""
    custom_size = None
    encoder = HexEncoder(
        paper_size=args.paper,
        dpi=args.dpi,
        margin_mm=args.margin,
        cell_size=args.cell_size,
        ecc_percent=args.ecc,
        custom_size_mm=custom_size,
    )
    
    print(f"HexArchive Capacity Information")
    print(f"{'=' * 40}")
    print(f"Paper size:    {encoder.paper_width_mm} × {encoder.paper_height_mm} mm")
    print(f"DPI:           {encoder.dpi}")
    print(f"Cell size:     {encoder.cell_size} px ({encoder.cell_size / encoder.dpi * 25.4:.3f} mm)")
    print(f"Margin:        {encoder.margin_mm} mm")
    print(f"ECC overhead:  {encoder.ecc_percent}%")
    print(f"")
    print(f"Grid size:     {encoder.num_cols} × {encoder.num_rows} = {encoder.glyphs_per_page} hexagons")
    print(f"Glyph alphabet: 1448 symbols (log₂ ≈ 10.5 bits each)")
    print(f"")
    capacity = encoder.get_capacity_bytes()
    print(f"Data capacity: ~{capacity:,} bytes (~{capacity / 1024:.1f} KiB) per page")
    print(f"")
    print(f"Page dimensions: {encoder.page_width_px} × {encoder.page_height_px} pixels")


def main():
    """Main entry point."""
    parser = create_parser()
    args = parser.parse_args()
    
    if args.command is None:
        parser.print_help()
        sys.exit(0)
    
    if args.command in ('encode', 'enc'):
        cmd_encode(args)
    elif args.command in ('decode', 'dec'):
        cmd_decode(args)
    elif args.command == 'info':
        cmd_info(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == '__main__':
    main()
