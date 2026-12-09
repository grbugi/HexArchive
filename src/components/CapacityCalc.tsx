import React, { useState, useMemo, useEffect } from 'react'

const PAPER_SIZES: Record<string, [number, number]> = {
  'A3': [297, 420],
  'A4': [210, 297],
  'A5': [148, 210],
  'Letter': [215.9, 279.4],
}

const SQRT3 = Math.sqrt(3)

function mmToPixels(mm: number, dpi: number): number {
  return Math.round(mm * dpi / 25.4)
}

function computeCapacity(params: {
  paper: string
  dpi: number
  margin: number
  cellSize: number
  eccPercent: number
}) {
  const [w_mm, h_mm] = PAPER_SIZES[params.paper] || PAPER_SIZES['A4']
  const pageW = mmToPixels(w_mm, params.dpi)
  const pageH = mmToPixels(h_mm, params.dpi)
  const marginPx = mmToPixels(params.margin, params.dpi)
  
  const size = params.cellSize / 2
  const printW = pageW - 2 * marginPx
  const printH = pageH - 2 * marginPx
  
  const hexWidth = SQRT3 * size
  const hexHeight = 2 * size
  
  const numCols = Math.floor(printW / hexWidth)
  const numRows = Math.max(1, Math.floor((printH - hexHeight) / (1.5 * size)) + 1)
  
  const totalGlyphs = numCols * numRows
  
  // Each 4 glyphs encode 42 bits
  const totalBits = Math.floor(totalGlyphs / 4) * 42
  
  // Header overhead (approximate)
  const headerBits = 80 * 8 // ~80 bytes header
  
  // ECC overhead
  const usableBits = totalBits - headerBits
  const dataBits = Math.floor(usableBits * 100 / (100 + params.eccPercent))
  const dataBytes = Math.floor(dataBits / 8)
  
  return {
    pageW,
    pageH,
    marginPx,
    numCols,
    numRows,
    totalGlyphs,
    totalBits,
    dataBytes,
    dataKiB: dataBytes / 1024,
    cellSizeMm: params.cellSize / params.dpi * 25.4,
  }
}

export function CapacityCalc() {
  const [paper, setPaper] = useState('A4')
  const [dpi, setDpi] = useState(600)
  const [margin, setMargin] = useState(20)
  const [cellSize, setCellSize] = useState(10)
  const [eccPercent, setEccPercent] = useState(20)

  // Debounced state for computation
  const [debouncedParams, setDebouncedParams] = useState({ paper, dpi, margin, cellSize, eccPercent })

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedParams({ paper, dpi, margin, cellSize, eccPercent })
    }, 150) // 150ms debounce
    return () => clearTimeout(timer)
  }, [paper, dpi, margin, cellSize, eccPercent])

  const result = useMemo(() => computeCapacity(debouncedParams), 
    [debouncedParams])

  return (
    <div className="space-y-6">
      {/* Calculator */}
      <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 p-6">
        <h3 className="text-lg font-bold text-white mb-4">Калькулятор вместимости</h3>
        
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <ParamInput
            label="Формат листа"
            value={paper}
            type="select"
            options={['A3', 'A4', 'A5', 'Letter']}
            onChange={v => setPaper(v)}
          />
          <ParamInput
            label="Разрешение (DPI)"
            value={dpi.toString()}
            type="number"
            min={300}
            max={1200}
            step={100}
            onChange={v => setDpi(Number(v))}
          />
          <ParamInput
            label="Отступы (мм)"
            value={margin.toString()}
            type="number"
            min={5}
            max={50}
            step={1}
            onChange={v => setMargin(Number(v))}
          />
          <ParamInput
            label="Размер ячейки (px)"
            value={cellSize.toString()}
            type="number"
            min={10}
            max={30}
            step={2}
            onChange={v => setCellSize(Number(v))}
          />
          <ParamInput
            label="ECC overhead (%)"
            value={eccPercent.toString()}
            type="number"
            min={5}
            max={50}
            step={5}
            onChange={v => setEccPercent(Number(v))}
          />
        </div>
      </div>

      {/* Results */}
      <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 p-6">
        <h3 className="text-lg font-bold text-white mb-4">Результаты</h3>
        
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4">
          <ResultCard
            label="Размер страницы"
            value={`${result.pageW} × ${result.pageH}`}
            unit="px"
            highlight
          />
          <ResultCard
            label="Сетка"
            value={`${result.numCols} × ${result.numRows}`}
            unit="глифов"
          />
          <ResultCard
            label="Всего глифов"
            value={result.totalGlyphs.toLocaleString()}
            unit="шт"
          />
          <ResultCard
            label="Размер ячейки"
            value={result.cellSizeMm.toFixed(3)}
            unit="мм"
          />
          <ResultCard
            label="Ёмкость (сырая)"
            value={Math.floor(result.totalBits / 8 / 1024).toString()}
            unit="КиБ"
          />
          <ResultCard
            label="Ёмкость (с ECC)"
            value={result.dataKiB.toFixed(1)}
            unit="КиБ"
            highlight
          />
          <ResultCard
            label="Бит/глиф"
            value={(42 / 4).toFixed(2)}
            unit="бит"
          />
          <ResultCard
            label="Отступ"
            value={result.marginPx.toString()}
            unit="px"
          />
        </div>
      </div>

      {/* Visual Preview */}
      <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 p-6">
        <h3 className="text-lg font-bold text-white mb-4">Визуализация сетки</h3>
        <div className="w-full" style={{ minHeight: '520px' }}>
          <GridPreview cols={result.numCols} rows={result.numRows} />
        </div>
        <p className="text-center text-xs text-gray-500 mt-3">
          {result.numCols} столбцов × {result.numRows} строк = {result.totalGlyphs.toLocaleString()} гексагонов
        </p>
      </div>

      {/* Comparison Table */}
      <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 p-6">
        <h3 className="text-lg font-bold text-white mb-4">Сравнение конфигураций (A4)</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-800/50">
                <th className="text-left py-2 px-3 text-gray-500 font-medium">Cell size</th>
                <th className="text-right py-2 px-3 text-gray-500 font-medium">Сетка</th>
                <th className="text-right py-2 px-3 text-gray-500 font-medium">Глифов</th>
                <th className="text-right py-2 px-3 text-gray-500 font-medium">Ёмкость (ECC 20%)</th>
              </tr>
            </thead>
            <tbody className="text-gray-400">
              {[10, 12, 14, 16, 20].map(cs => {
                const r = computeCapacity({ paper: 'A4', dpi: 600, margin: 20, cellSize: cs, eccPercent: 20 })
                return (
                  <tr key={cs} className={`border-b border-gray-800/30 ${cs === cellSize ? 'bg-emerald-500/5' : ''}`}>
                    <td className="py-2 px-3 font-mono text-xs text-emerald-400">{cs} px</td>
                    <td className="py-2 px-3 text-right">{r.numCols} × {r.numRows}</td>
                    <td className="py-2 px-3 text-right">{r.totalGlyphs.toLocaleString()}</td>
                    <td className="py-2 px-3 text-right font-medium text-white">{r.dataKiB.toFixed(1)} КиБ</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

function ParamInput({ label, value, type, options, min, max, step, onChange }: {
  label: string
  value: string
  type: string
  options?: string[]
  min?: number
  max?: number
  step?: number
  onChange: (v: string) => void
}) {
  return (
    <div>
      <label className="block text-xs text-gray-500 mb-1.5">{label}</label>
      {type === 'select' ? (
        <select
          value={value}
          onChange={e => onChange(e.target.value)}
          className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
        >
          {options?.map(opt => (
            <option key={opt} value={opt}>{opt}</option>
          ))}
        </select>
      ) : (
        <input
          type="number"
          value={value}
          min={min}
          max={max}
          step={step}
          onChange={e => onChange(e.target.value)}
          className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
        />
      )}
    </div>
  )
}

function ResultCard({ label, value, unit, highlight = false }: {
  label: string
  value: string
  unit: string
  highlight?: boolean
}) {
  return (
    <div className={`rounded-lg p-3 ${highlight ? 'bg-emerald-500/10 border border-emerald-500/20' : 'bg-gray-800/50'}`}>
      <div className="text-xs text-gray-500 mb-1">{label}</div>
      <div className="flex items-baseline gap-1">
        <span className={`text-xl font-bold ${highlight ? 'text-emerald-400' : 'text-white'}`}>{value}</span>
        <span className="text-xs text-gray-500">{unit}</span>
      </div>
    </div>
  )
}

function GridPreview({ cols, rows }: { cols: number; rows: number }) {
  // Fixed container size
  const containerW = 800
  const containerH = 500
  
  // Calculate hex size to fit in container
  const sqrt3 = Math.sqrt(3)
  const hexWidth = containerW / (cols * sqrt3)
  const hexHeight = containerH / (rows * 1.5)
  const size = Math.min(hexWidth, hexHeight) * 0.9
  
  // Memoize hexagons
  const hexagons = React.useMemo(() => {
    const result: React.ReactNode[] = []
    
    // Limit number of cells for performance
    const maxCells = 5000
    const totalCells = cols * rows
    const skipFactor = Math.max(1, Math.ceil(Math.sqrt(totalCells / maxCells)))
    
    for (let r = 0; r < rows; r += skipFactor) {
      for (let c = 0; c < cols; c += skipFactor) {
        // Pointy-top hexagon position
        const x = sqrt3 * size * (c + 0.5 * (r & 1)) + size
        const y = size * 1.5 * r + size
        
        // Generate hexagon path (pointy-top)
        const points = []
        for (let i = 0; i < 6; i++) {
          const angle = (Math.PI / 3) * i - Math.PI / 2
          const px = x + size * 0.9 * Math.cos(angle)
          const py = y + size * 0.9 * Math.sin(angle)
          points.push(`${px},${py}`)
        }
        
        // Pseudo-random fill based on position
        const hash = ((c * 7 + r * 13) % 5)
        const fill = hash === 0 ? '#1a1a1a' : hash === 1 ? '#555' : hash === 2 ? '#888' : hash === 3 ? '#bbb' : '#eee'
        
        result.push(
          <polygon
            key={`${c}-${r}`}
            points={points.join(' ')}
            fill={fill}
            stroke="#333"
            strokeWidth="0.5"
          />
        )
      }
    }
    return result
  }, [cols, rows, size])
  
  return (
    <div className="w-full flex justify-center">
      <svg 
        width={containerW} 
        height={containerH} 
        viewBox={`0 0 ${containerW} ${containerH}`}
        className="rounded border border-gray-800 bg-[#0d0d14]"
        style={{ maxWidth: '100%', height: 'auto' }}
      >
        <rect width="100%" height="100%" fill="#0d0d14" />
        {hexagons}
      </svg>
    </div>
  )
}
