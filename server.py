"""
FastAPI server for HexArchive web interface.

Provides REST API for encoding/decoding files through the web interface.
"""

import os
import tempfile
import shutil
from typing import List, Optional
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import zipfile

from hexarchive.encoder import HexEncoder
from hexarchive.decoder import HexDecoder


app = FastAPI(title="HexArchive API", version="1.0.0")

# CORS for frontend - allow all origins for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,  # Must be False when allow_origins=["*"]
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["*"],
)


class EncodeRequest(BaseModel):
    paper_size: str = "A4"
    dpi: int = 600
    margin_mm: float = 20.0
    cell_size: int = 10
    ecc_percent: float = 20.0
    compress: bool = True


class DecodeRequest(BaseModel):
    paper_size: str = "A4"
    dpi: int = 600
    margin_mm: float = 20.0
    cell_size: int = 10
    ecc_percent: float = 20.0


@app.get("/")
async def root():
    return {"message": "HexArchive API", "version": "1.0.0"}


@app.post("/api/encode")
async def encode_file(
    file: UploadFile = File(...),
    paper_size: str = Form("A4"),
    dpi: int = Form(600),
    margin_mm: float = Form(20.0),
    cell_size: int = Form(10),
    ecc_percent: float = Form(20.0),
    compress: bool = Form(True),
):
    """
    Encode a file into hexagonal 2D code images.
    
    Returns a ZIP archive containing PNG images for printing.
    """
    # Create temporary directories
    temp_dir = tempfile.mkdtemp()
    input_path = os.path.join(temp_dir, file.filename)
    output_dir = os.path.join(temp_dir, "output")
    os.makedirs(output_dir, exist_ok=True)
    
    try:
        # Save uploaded file
        with open(input_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Encode
        encoder = HexEncoder(
            paper_size=paper_size,
            dpi=dpi,
            margin_mm=margin_mm,
            cell_size=cell_size,
            ecc_percent=ecc_percent,
            compress=compress,
        )
        
        output_paths = encoder.encode_file(input_path, output_dir)
        
        if not output_paths:
            raise HTTPException(status_code=500, detail="Encoding failed: no output generated")
        
        # Create ZIP archive
        zip_path = os.path.join(temp_dir, f"{file.filename}_hex.zip")
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            for path in output_paths:
                arcname = os.path.basename(path)
                zipf.write(path, arcname)
        
        # Return info + file
        return JSONResponse({
            "success": True,
            "filename": file.filename,
            "pages": len(output_paths),
            "capacity_per_page_kb": round(encoder.get_capacity_bytes() / 1024, 1),
            "grid": f"{encoder.num_cols}x{encoder.num_rows}",
            "download_url": f"/api/download/{os.path.basename(zip_path)}"
        })
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # Cleanup temp files (but keep ZIP for download)
        if os.path.exists(input_path):
            os.remove(input_path)
        if os.path.exists(output_dir):
            shutil.rmtree(output_dir)


@app.get("/api/download/{filename}")
async def download_file(filename: str):
    """Download generated ZIP file."""
    # Find the file in temp directories
    # In production, you'd use a proper storage system
    temp_dir = tempfile.gettempdir()
    file_path = None
    
    for root, dirs, files in os.walk(temp_dir):
        if filename in files:
            file_path = os.path.join(root, filename)
            break
    
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        file_path,
        media_type="application/zip",
        filename=filename,
    )


@app.post("/api/decode")
async def decode_files(
    files: List[UploadFile] = File(...),
    paper_size: str = Form("A4"),
    dpi: int = Form(600),
    margin_mm: float = Form(20.0),
    cell_size: int = Form(10),
    ecc_percent: float = Form(20.0),
):
    """
    Decode scanned hexagonal code images back to files.
    
    Accepts multiple scan images and returns restored files.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")
    
    # Create temporary directories
    temp_dir = tempfile.mkdtemp()
    scans_dir = os.path.join(temp_dir, "scans")
    output_dir = os.path.join(temp_dir, "output")
    os.makedirs(scans_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)
    
    try:
        # Save uploaded scan files
        scan_paths = []
        for file in files:
            scan_path = os.path.join(scans_dir, file.filename)
            with open(scan_path, "wb") as f:
                content = await file.read()
                f.write(content)
            scan_paths.append(scan_path)
        
        # Decode
        decoder = HexDecoder(
            paper_size=paper_size,
            dpi=dpi,
            margin_mm=margin_mm,
            cell_size=cell_size,
            ecc_percent=ecc_percent,
        )
        
        output_paths = decoder.decode_pages(scan_paths, output_dir)
        
        if not output_paths:
            raise HTTPException(status_code=500, detail="Decoding failed: no files restored")
        
        # If single file, return directly
        if len(output_paths) == 1:
            restored_file = output_paths[0]
            return FileResponse(
                restored_file,
                media_type="application/octet-stream",
                filename=os.path.basename(restored_file),
            )
        
        # Multiple files: create ZIP
        zip_path = os.path.join(temp_dir, "restored_files.zip")
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            for path in output_paths:
                arcname = os.path.basename(path)
                zipf.write(path, arcname)
        
        return FileResponse(
            zip_path,
            media_type="application/zip",
            filename="restored_files.zip",
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # Cleanup
        if os.path.exists(scans_dir):
            shutil.rmtree(scans_dir)


@app.get("/api/info")
async def get_info(
    paper_size: str = "A4",
    dpi: int = 600,
    margin_mm: float = 20.0,
    cell_size: int = 10,
    ecc_percent: float = 20.0,
):
    """Get capacity information for given parameters."""
    try:
        encoder = HexEncoder(
            paper_size=paper_size,
            dpi=dpi,
            margin_mm=margin_mm,
            cell_size=cell_size,
            ecc_percent=ecc_percent,
        )
        
        return {
            "paper_size": paper_size,
            "paper_dimensions_mm": [encoder.paper_width_mm, encoder.paper_height_mm],
            "dpi": dpi,
            "cell_size_px": cell_size,
            "cell_size_mm": round(cell_size / dpi * 25.4, 3),
            "margin_mm": margin_mm,
            "ecc_percent": ecc_percent,
            "grid": {
                "cols": encoder.num_cols,
                "rows": encoder.num_rows,
                "total": encoder.glyphs_per_page,
            },
            "capacity": {
                "bytes": encoder.get_capacity_bytes(),
                "kib": round(encoder.get_capacity_bytes() / 1024, 1),
            },
            "page_dimensions_px": {
                "width": encoder.page_width_px,
                "height": encoder.page_height_px,
            },
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
