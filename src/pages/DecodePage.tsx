import { useState } from 'react';
import { FileUpload } from '../components/FileUpload';
import { ParamsForm, DecodeParams } from '../components/ParamsForm';
import { decodeFiles } from '../lib/api';
import { Download, Loader2, CheckCircle, AlertCircle } from 'lucide-react';

export function DecodePage() {
  const [files, setFiles] = useState<File[]>([]);
  const [params, setParams] = useState<DecodeParams>({
    paper_size: 'A4',
    dpi: 600,
    margin_mm: 20.0,
    cell_size: 10,
    ecc_percent: 20.0,
  });
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<{ blob: Blob; filename: string } | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleDecode = async () => {
    if (files.length === 0) {
      setError('Загрузите хотя бы один файл скана');
      return;
    }

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const blob = await decodeFiles(files, params);
      
      // Determine filename from content-type or use default
      const contentType = blob.type;
      let filename = 'restored_file';
      
      if (contentType.includes('zip')) {
        filename = 'restored_files.zip';
      } else {
        // For single file, we don't know the original name from blob
        // In production, backend should return filename in headers
        filename = 'restored_file';
      }
      
      setResult({ blob, filename });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Ошибка декодирования');
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = () => {
    if (!result) return;
    
    const url = URL.createObjectURL(result.blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = result.filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 p-6">
        <h3 className="text-lg font-bold text-white mb-2">Декодирование файлов</h3>
        <p className="text-sm text-gray-400 mb-6">
          Загрузите сканы гексагональных кодов для восстановления исходных файлов
        </p>

        <FileUpload
          onFilesSelected={setFiles}
          accept="image/*"
          multiple={true}
          label="Загрузите сканы"
          description="Поддерживаются JPEG, PNG, TIFF, BMP. Можно загрузить несколько страниц"
        />
      </div>

      <ParamsForm mode="decode" params={params} onChange={setParams} />

      <button
        onClick={handleDecode}
        disabled={loading || files.length === 0}
        className={`
          w-full py-3 px-4 rounded-xl font-medium text-sm transition-all
          flex items-center justify-center gap-2
          ${
            loading || files.length === 0
              ? 'bg-gray-800 text-gray-500 cursor-not-allowed'
              : 'bg-cyan-500 hover:bg-cyan-600 text-white'
          }
        `}
      >
        {loading ? (
          <>
            <Loader2 size={18} className="animate-spin" />
            Декодирование...
          </>
        ) : (
          <>
            <Download size={18} />
            Декодировать {files.length > 1 ? `${files.length} страниц` : 'файл'}
          </>
        )}
      </button>

      {error && (
        <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4">
          <div className="flex items-start gap-3">
            <AlertCircle size={20} className="text-red-400 flex-shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-medium text-red-400">Ошибка</p>
              <p className="text-xs text-red-300 mt-1">{error}</p>
            </div>
          </div>
        </div>
      )}

      {result && (
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-6">
          <div className="flex items-start gap-3 mb-4">
            <CheckCircle size={24} className="text-emerald-400 flex-shrink-0" />
            <div className="flex-1">
              <p className="text-sm font-medium text-emerald-400">Декодирование завершено</p>
              <p className="text-xs text-gray-400 mt-1">
                Файл успешно восстановлен из {files.length} {files.length === 1 ? 'скана' : 'сканов'}
              </p>
            </div>
          </div>

          <div className="bg-gray-900/50 rounded-lg p-3 mb-4">
            <div className="text-xs text-gray-500 mb-1">Размер</div>
            <div className="text-lg font-bold text-white">
              {(result.blob.size / 1024).toFixed(1)} KiB
            </div>
          </div>

          <button
            onClick={handleDownload}
            className="w-full py-3 px-4 rounded-xl font-medium text-sm bg-emerald-500 hover:bg-emerald-600 text-white transition-all flex items-center justify-center gap-2"
          >
            <Download size={18} />
            Скачать файл
          </button>
        </div>
      )}
    </div>
  );
}
