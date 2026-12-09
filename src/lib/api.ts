/**
 * API client for HexArchive backend
 */

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export interface EncodeParams {
  paper_size: string;
  dpi: number;
  margin_mm: number;
  cell_size: number;
  ecc_percent: number;
  compress: boolean;
}

export interface DecodeParams {
  paper_size: string;
  dpi: number;
  margin_mm: number;
  cell_size: number;
  ecc_percent: number;
}

export interface EncodeResult {
  success: boolean;
  filename: string;
  pages: number;
  capacity_per_page_kb: number;
  grid: string;
  download_url: string;
}

export interface InfoResult {
  paper_size: string;
  paper_dimensions_mm: [number, number];
  dpi: number;
  cell_size_px: number;
  cell_size_mm: number;
  margin_mm: number;
  ecc_percent: number;
  grid: {
    cols: number;
    rows: number;
    total: number;
  };
  capacity: {
    bytes: number;
    kib: number;
  };
  page_dimensions_px: {
    width: number;
    height: number;
  };
}

export async function encodeFile(
  file: File,
  params: EncodeParams,
  onProgress?: (progress: number) => void
): Promise<EncodeResult> {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('paper_size', params.paper_size);
  formData.append('dpi', params.dpi.toString());
  formData.append('margin_mm', params.margin_mm.toString());
  formData.append('cell_size', params.cell_size.toString());
  formData.append('ecc_percent', params.ecc_percent.toString());
  formData.append('compress', params.compress.toString());

  const response = await fetch(`${API_BASE}/api/encode`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Encoding failed');
  }

  return response.json();
}

export async function decodeFiles(
  files: File[],
  params: DecodeParams,
  onProgress?: (progress: number) => void
): Promise<Blob> {
  const formData = new FormData();
  files.forEach((file) => {
    formData.append('files', file);
  });
  formData.append('paper_size', params.paper_size);
  formData.append('dpi', params.dpi.toString());
  formData.append('margin_mm', params.margin_mm.toString());
  formData.append('cell_size', params.cell_size.toString());
  formData.append('ecc_percent', params.ecc_percent.toString());

  const response = await fetch(`${API_BASE}/api/decode`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Decoding failed');
  }

  return response.blob();
}

export async function getInfo(params: DecodeParams): Promise<InfoResult> {
  const searchParams = new URLSearchParams({
    paper_size: params.paper_size,
    dpi: params.dpi.toString(),
    margin_mm: params.margin_mm.toString(),
    cell_size: params.cell_size.toString(),
    ecc_percent: params.ecc_percent.toString(),
  });

  const response = await fetch(`${API_BASE}/api/info?${searchParams}`);

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to get info');
  }

  return response.json();
}

export function getDownloadUrl(filename: string): string {
  return `${API_BASE}/api/download/${filename}`;
}
