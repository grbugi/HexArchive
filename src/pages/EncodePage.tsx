import { useState } from 'react';
import { FileUpload } from '../components/FileUpload';
import { ParamsForm, EncodeParams } from '../components/ParamsForm';
import { encodeFile, getDownloadUrl, EncodeResult } from '../lib/api';
import { Upload, Download, Loader2, CheckCircle, AlertCircle } from 'lucide-react';

export function EncodePage() {
  const [files, setFiles] = useState<File[]>([]);
  const [params, setParams] = useState<EncodeParams>({
    paper_size: 'A4',
    dpi: 600,
    margin_mm: 20.0,
    cell_size: 10,
    ecc_percent: 20.0,
    compress: true,
  });
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<EncodeResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleEncode = async () => {
    if (files.length === 0) {
      setError('Выберите файл для кодирования');
      return;
    }

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const res = await encodeFile(files[0], params);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Ошибка кодирования');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 p-6">
        <h3 className="text-lg font-bold text-white mb-2">Кодирование файла</h3>
        <p className="text-sm text-gray-400 mb-6">
          Загрузите файл для преобразования в гексагональные 2D-коды для печати
        </p>

        <FileUpload
          onFilesSelected={setFiles}
          label="Загрузите файл для кодирования"
          description="Поддерживаются любые форматы файлов"
        />
      </div>

      <ParamsForm mode="encode" params={params} onChange={setParams} />

      <button
        onClick={handleEncode}
        disabled={loading || files.length === 0}
        className={`
          w-full py-3 px-4 rounded-xl font-medium text-sm transition-all
          flex items-center justify-center gap-2
          ${
            loading || files.length === 0
              ? 'bg-gray-800 text-gray-500 cursor-not-allowed'
              : 'bg-emerald-500 hover:bg-emerald-600 text-white'
          }
        `}
      >
        {loading ? (
          <>
            <Loader2 size={18} className="animate-spin" />
            Кодирование...
          </>
        ) : (
          <>
            <Upload size={18} />
            Закодировать файл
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
              <p className="text-sm font-medium text-emerald-400">Кодирование завершено</p>
              <p className="text-xs text-gray-400 mt-1">
                Файл <span className="text-white font-medium">{result.filename}</span> успешно закодирован
              </p>
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">
            <div className="bg-gray-900/50 rounded-lg p-3">
              <div className="text-xs text-gray-500 mb-1">Страниц</div>
              <div className="text-lg font-bold text-white">{result.pages}</div>
            </div>
            <div className="bg-gray-900/50 rounded-lg p-3">
              <div className="text-xs text-gray-500 mb-1">Ёмкость</div>
              <div className="text-lg font-bold text-white">{result.capacity_per_page_kb} KiB</div>
            </div>
            <div className="bg-gray-900/50 rounded-lg p-3">
              <div className="text-xs text-gray-500 mb-1">Сетка</div>
              <div className="text-lg font-bold text-white">{result.grid}</div>
            </div>
            <div className="bg-gray-900/50 rounded-lg p-3">
              <div className="text-xs text-gray-500 mb-1">Формат</div>
              <div className="text-lg font-bold text-white">PNG</div>
            </div>
          </div>

          <a
            href={getDownloadUrl(result.download_url.split('/').pop() || '')}
            download
            className="w-full py-3 px-4 rounded-xl font-medium text-sm bg-cyan-500 hover:bg-cyan-600 text-white transition-all flex items-center justify-center gap-2"
          >
            <Download size={18} />
            Скачать ZIP-архив
          </a>
        </div>
      )}
    </div>
  );
}
