import { useState } from 'react';
import { Settings } from 'lucide-react';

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

interface ParamsFormProps {
  mode: 'encode' | 'decode';
  params: EncodeParams | DecodeParams;
  onChange: (params: any) => void;
}

export function ParamsForm({ mode, params, onChange }: ParamsFormProps) {
  const [expanded, setExpanded] = useState(false);

  const handleChange = (key: string, value: any) => {
    onChange({ ...params, [key]: value });
  };

  return (
    <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 overflow-hidden">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between p-4 hover:bg-gray-800/30 transition-colors"
      >
        <div className="flex items-center gap-2">
          <Settings size={18} className="text-emerald-400" />
          <span className="text-sm font-medium text-gray-300">Параметры</span>
        </div>
        <svg
          className={`w-4 h-4 text-gray-500 transition-transform ${expanded ? 'rotate-180' : ''}`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {expanded && (
        <div className="p-4 pt-0 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-gray-500 mb-1.5">Формат листа</label>
              <select
                value={params.paper_size}
                onChange={(e) => handleChange('paper_size', e.target.value)}
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
              >
                <option value="A4">A4 (210×297 мм)</option>
                <option value="A3">A3 (297×420 мм)</option>
                <option value="A5">A5 (148×210 мм)</option>
                <option value="Letter">Letter (216×279 мм)</option>
              </select>
            </div>

            <div>
              <label className="block text-xs text-gray-500 mb-1.5">Разрешение (DPI)</label>
              <input
                type="number"
                value={params.dpi}
                min={300}
                max={1200}
                step={100}
                onChange={(e) => handleChange('dpi', Number(e.target.value))}
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs text-gray-500 mb-1.5">Отступы (мм)</label>
              <input
                type="number"
                value={params.margin_mm}
                min={5}
                max={50}
                step={1}
                onChange={(e) => handleChange('margin_mm', Number(e.target.value))}
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs text-gray-500 mb-1.5">Размер ячейки (px)</label>
              <input
                type="number"
                value={params.cell_size}
                min={10}
                max={30}
                step={2}
                onChange={(e) => handleChange('cell_size', Number(e.target.value))}
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs text-gray-500 mb-1.5">ECC overhead (%)</label>
              <input
                type="number"
                value={params.ecc_percent}
                min={5}
                max={50}
                step={5}
                onChange={(e) => handleChange('ecc_percent', Number(e.target.value))}
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
              />
            </div>

            {mode === 'encode' && (
              <div className="flex items-center">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={(params as EncodeParams).compress}
                    onChange={(e) => handleChange('compress', e.target.checked)}
                    className="w-4 h-4 rounded border-gray-700 bg-gray-800 text-emerald-500 focus:ring-emerald-500"
                  />
                  <span className="text-sm text-gray-300">Сжатие Zstandard</span>
                </label>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
