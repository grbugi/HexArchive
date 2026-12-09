import { useState, useMemo } from 'react'

// Generate glyph combinations
function generateGlyphs() {
  const glyphs: { sectors: number[]; core: number; mass: number }[] = []
  
  // Generate all 3^6 combinations for sectors
  for (let i = 0; i < 729; i++) {
    const sectors: number[] = []
    let temp = i
    for (let j = 0; j < 6; j++) {
      sectors.push(temp % 3)
      temp = Math.floor(temp / 3)
    }
    
    // Calculate optical mass
    const mass = sectors.reduce((sum, s) => sum + (s === 0 ? 0 : s === 1 ? 0.5 : 1), 0)
    
    // Two core states
    for (let core = 0; core < 2; core++) {
      glyphs.push({ sectors, core, mass })
    }
  }
  
  // Sort by mass, then by pattern
  glyphs.sort((a, b) => {
    if (a.mass !== b.mass) return a.mass - b.mass
    const pa = a.sectors.reduce((v, s) => v * 3 + s, 0)
    const pb = b.sectors.reduce((v, s) => v * 3 + s, 0)
    return pa - pb
  })
  
  // Take first 1448
  return glyphs.slice(0, 1448)
}

export function GlyphExplorer() {
  const [selectedIdx, setSelectedIdx] = useState(0)
  const [showRange, setShowRange] = useState<[number, number]>([0, 48])
  
  const glyphs = useMemo(() => generateGlyphs(), [])
  
  const selected = glyphs[selectedIdx]
  
  return (
    <div className="space-y-6">
      {/* Info */}
      <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 p-6">
        <h3 className="text-lg font-bold text-white mb-2">Таблица глифов (LUT)</h3>
        <p className="text-sm text-gray-400 mb-4">
          Алфавит из 1448 уникальных глифов. Каждый глиф кодирует ~10.5 бит информации 
          (log₂1448). Данные упаковываются блоками по 42 бита в 4 гексагона.
        </p>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
          <div className="rounded-lg bg-gray-800/50 p-3">
            <div className="text-2xl font-bold text-emerald-400">1448</div>
            <div className="text-xs text-gray-500">глифов</div>
          </div>
          <div className="rounded-lg bg-gray-800/50 p-3">
            <div className="text-2xl font-bold text-cyan-400">10.5</div>
            <div className="text-xs text-gray-500">бит/глиф</div>
          </div>
          <div className="rounded-lg bg-gray-800/50 p-3">
            <div className="text-2xl font-bold text-violet-400">42</div>
            <div className="text-xs text-gray-500">бит/блок</div>
          </div>
          <div className="rounded-lg bg-gray-800/50 p-3">
            <div className="text-2xl font-bold text-amber-400">4</div>
            <div className="text-xs text-gray-500">глифа/блок</div>
          </div>
        </div>
      </div>

      {/* Glyph Gallery */}
      <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-bold text-white">Галерея глифов</h3>
          <div className="flex items-center gap-2 text-sm">
            <span className="text-gray-500">Диапазон:</span>
            <select
              className="bg-gray-800 border border-gray-700 rounded px-2 py-1 text-gray-300 text-xs"
              value={`${showRange[0]}-${showRange[1]}`}
              onChange={e => {
                const [a, b] = e.target.value.split('-').map(Number)
                setShowRange([a, b])
              }}
            >
              <option value="0-48">0–48 (лёгкие)</option>
              <option value="480-528">480–528 (средние)</option>
              <option value="720-768">720–768 (средне-тяжёлые)</option>
              <option value="1400-1448">1400–1448 (тяжёлые)</option>
            </select>
          </div>
        </div>
        
        <div className="grid grid-cols-6 sm:grid-cols-8 md:grid-cols-12 gap-1.5">
          {glyphs.slice(showRange[0], showRange[1]).map((glyph, i) => {
            const idx = showRange[0] + i
            return (
              <button
                key={idx}
                onClick={() => setSelectedIdx(idx)}
                className={`aspect-square rounded-lg border transition-all hover:scale-110 ${
                  idx === selectedIdx
                    ? 'border-emerald-500 bg-emerald-500/10 ring-1 ring-emerald-500/50'
                    : 'border-gray-800 bg-gray-900/50 hover:border-gray-600'
                }`}
                title={`Глиф #${idx} (масса: ${glyph.mass.toFixed(1)})`}
              >
                <GlyphSVG sectors={glyph.sectors} core={glyph.core} size={36} />
              </button>
            )
          })}
        </div>
      </div>

      {/* Selected Glyph Detail */}
      <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 p-6">
        <h3 className="text-lg font-bold text-white mb-4">
          Глиф #{selectedIdx} 
          <span className="text-sm font-normal text-gray-500 ml-2">
            (оптическая масса: {selected.mass.toFixed(1)})
          </span>
        </h3>
        <div className="flex flex-col sm:flex-row items-center gap-6">
          <div className="flex-shrink-0">
            <GlyphSVG sectors={selected.sectors} core={selected.core} size={120} showLabels />
          </div>
          <div className="space-y-3 text-sm flex-1">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <span className="text-gray-500">Секторы:</span>
                <div className="flex gap-1 mt-1">
                  {selected.sectors.map((s, i) => (
                    <span key={i} className={`px-2 py-0.5 rounded text-xs font-mono ${
                      s === 0 ? 'bg-white/10 text-white' :
                      s === 1 ? 'bg-gray-500/20 text-gray-300' :
                      'bg-black/50 text-gray-100 border border-gray-700'
                    }`}>
                      {s}
                    </span>
                  ))}
                </div>
              </div>
              <div>
                <span className="text-gray-500">Ядро:</span>
                <div className="mt-1">
                  <span className={`px-2 py-0.5 rounded text-xs font-mono ${
                    selected.core === 0 ? 'bg-black/50 text-white border border-gray-700' :
                    'bg-gray-500/20 text-gray-300'
                  }`}>
                    {selected.core}
                  </span>
                </div>
              </div>
            </div>
            <div className="pt-2 border-t border-gray-800/50">
              <span className="text-gray-500">Чёрных секторов: </span>
              <span className="text-white font-medium">
                {selected.sectors.filter(s => s === 2).length}
              </span>
              <span className="text-gray-500 ml-2">→ Полярность ядра: </span>
              <span className={`font-medium ${
                selected.sectors.filter(s => s === 2).length <= 3 ? 'text-emerald-400' : 'text-amber-400'
              }`}>
                {selected.sectors.filter(s => s === 2).length <= 3 ? 'прямая' : 'инвертированная'}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

function GlyphSVG({ sectors, core, size, showLabels = false }: {
  sectors: number[]
  core: number
  size: number
  showLabels?: boolean
}) {
  const cx = size / 2
  const cy = size / 2
  const r = size * 0.42
  
  // Determine core polarity
  const numBlack = sectors.filter(s => s === 2).length
  const inverted = numBlack > 3
  
  // Core color
  let coreColor: string
  if (inverted) {
    coreColor = core === 0 ? '#e0e0e0' : '#888888'
  } else {
    coreColor = core === 0 ? '#222222' : '#888888'
  }
  
  // Sector colors
  const stateColors = ['#e8e8e8', '#888888', '#1a1a1a']
  
  // Generate vertices (pointy-top)
  const vertices = Array.from({ length: 6 }, (_, i) => {
    const angle = (Math.PI / 3) * i - Math.PI / 2
    return {
      x: cx + r * Math.cos(angle),
      y: cy + r * Math.sin(angle),
    }
  })
  
  // Hex outline path
  const hexPath = vertices.map((v, i) => `${i === 0 ? 'M' : 'L'}${v.x.toFixed(2)},${v.y.toFixed(2)}`).join(' ') + ' Z'

  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
      {/* Sectors */}
      {sectors.map((s, i) => {
        const v1 = vertices[i]
        const v2 = vertices[(i + 1) % 6]
        const d = `M${cx},${cy} L${v1.x.toFixed(2)},${v1.y.toFixed(2)} L${v2.x.toFixed(2)},${v2.y.toFixed(2)} Z`
        return <path key={i} d={d} fill={stateColors[s]} stroke="#444" strokeWidth={0.3} />
      })}
      
      {/* Core */}
      <circle cx={cx} cy={cy} r={r * 0.18} fill={coreColor} stroke="#555" strokeWidth={0.3} />
      
      {/* Outline */}
      <path d={hexPath} fill="none" stroke="#4ade80" strokeWidth={0.6} opacity={0.5} />
      
      {/* Labels */}
      {showLabels && sectors.map((s, i) => {
        const midAngle = (Math.PI / 3) * i - Math.PI / 2 + Math.PI / 6
        const lx = cx + r * 0.6 * Math.cos(midAngle)
        const ly = cy + r * 0.6 * Math.sin(midAngle)
        const textColor = s === 2 ? '#fff' : s === 1 ? '#ddd' : '#333'
        return (
          <text key={i} x={lx} y={ly} textAnchor="middle" dominantBaseline="middle"
                fontSize={size * 0.1} fill={textColor} fontWeight="bold">
            {s}
          </text>
        )
      })}
    </svg>
  )
}
