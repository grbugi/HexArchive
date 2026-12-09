import { useState } from 'react'
import { HexGrid } from './components/HexGrid'
import { GlyphExplorer } from './components/GlyphExplorer'
import { Pipeline } from './components/Pipeline'
import { CapacityCalc } from './components/CapacityCalc'
import { CodeBlock } from './components/CodeBlock'
import { EncodePage } from './pages/EncodePage'
import { DecodePage } from './pages/DecodePage'
import { 
  FileArchive, Cpu, Shield, Printer, ScanLine, 
  Hexagon, HardDrive, ChevronRight, Terminal,
  Layers, Zap, Eye, BookOpen, Upload, Download
} from 'lucide-react'

type Tab = 'encode' | 'decode' | 'overview' | 'glyphs' | 'pipeline' | 'calculator' | 'usage'

function App() {
  const [activeTab, setActiveTab] = useState<Tab>('overview')

  const tabs: { id: Tab; label: string; icon: React.ReactNode }[] = [
    { id: 'encode', label: 'Кодировать', icon: <Upload size={16} /> },
    { id: 'decode', label: 'Декодировать', icon: <Download size={16} /> },
    { id: 'overview', label: 'Обзор', icon: <Eye size={16} /> },
    { id: 'glyphs', label: 'Глифы', icon: <Hexagon size={16} /> },
    { id: 'pipeline', label: 'Конвейер', icon: <Layers size={16} /> },
    { id: 'calculator', label: 'Калькулятор', icon: <Cpu size={16} /> },
    { id: 'usage', label: 'CLI', icon: <Terminal size={16} /> },
  ]

  return (
    <div className="min-h-screen bg-[#0a0a0f] text-gray-100">
      {/* Header */}
      <header className="border-b border-gray-800/50 bg-[#0a0a0f]/80 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-emerald-500 to-cyan-600 flex items-center justify-center">
              <Hexagon size={22} className="text-white" strokeWidth={2.5} />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight text-white">HexArchive</h1>
              <p className="text-xs text-gray-500">Optical Data Storage System</p>
            </div>
          </div>
          <div className="hidden sm:flex items-center gap-2 text-xs text-gray-500">
            <span className="px-2 py-1 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">v1.0.0</span>
            <span className="px-2 py-1 rounded bg-gray-800 text-gray-400">Python 3.11+</span>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-b from-emerald-500/5 via-transparent to-transparent" />
        <div className="absolute top-20 left-1/2 -translate-x-1/2 w-[800px] h-[400px] opacity-20">
          <HexGrid cols={12} rows={6} size={28} animated />
        </div>
        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 pt-16 pb-12">
          <div className="text-center max-w-3xl mx-auto">
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-sm mb-6">
              <HardDrive size={14} />
              Холодное резервное копирование на бумаге
            </div>
            <h2 className="text-4xl sm:text-5xl font-bold tracking-tight text-white mb-4">
              Оптическое хранение данных
              <br />
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-emerald-400 to-cyan-400">
                в гексагональных кодах
              </span>
            </h2>
            <p className="text-lg text-gray-400 mb-8 max-w-2xl mx-auto">
              Преобразование цифровых файлов в высокоплотный 2D-код для печати на офисных 
              лазерных принтерах (600 dpi) с восстановлением со сканеров от 300 dpi.
            </p>
            <div className="flex flex-wrap justify-center gap-4 text-sm">
              <Stat label="Плотность" value="~280 КиБ/лист А4" />
              <Stat label="Алфавит" value="1448 глифов" />
              <Stat label="ECC" value="Reed-Solomon" />
              <Stat label="Сжатие" value="Zstandard" />
            </div>
          </div>
        </div>
      </section>

      {/* Tabs */}
      <nav className="border-b border-gray-800/50 bg-[#0d0d14]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="flex gap-1 overflow-x-auto py-2">
            {tabs.map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-2 px-4 py-2.5 rounded-lg text-sm font-medium transition-all whitespace-nowrap ${
                  activeTab === tab.id
                    ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                    : 'text-gray-500 hover:text-gray-300 hover:bg-gray-800/50'
                }`}
              >
                {tab.icon}
                {tab.label}
              </button>
            ))}
          </div>
        </div>
      </nav>

      {/* Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
        {activeTab === 'encode' && <EncodePage />}
        {activeTab === 'decode' && <DecodePage />}
        {activeTab === 'overview' && <OverviewTab />}
        {activeTab === 'glyphs' && <GlyphExplorer />}
        {activeTab === 'pipeline' && <Pipeline />}
        {activeTab === 'calculator' && <CapacityCalc />}
        {activeTab === 'usage' && <UsageTab />}
      </main>

      {/* Footer */}
      <footer className="border-t border-gray-800/50 py-8 mt-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 text-center text-sm text-gray-600">
          <p>HexArchive — система оптического хранения данных • MIT License</p>
          <p className="mt-1">Python 3.11+ • NumPy • OpenCV • Pillow • reedsolo • zstandard</p>
        </div>
      </footer>
    </div>
  )
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="px-4 py-2.5 rounded-lg bg-gray-900/50 border border-gray-800/50">
      <div className="text-xs text-gray-500 mb-0.5">{label}</div>
      <div className="text-sm font-semibold text-white">{value}</div>
    </div>
  )
}

function OverviewTab() {
  return (
    <div className="space-y-8">
      {/* Features Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        <FeatureCard
          icon={<Printer className="text-emerald-400" size={20} />}
          title="Печать на офисном принтере"
          description="Монохромный вывод 600 dpi на обычную бумагу. Не требует специализированного оборудования."
        />
        <FeatureCard
          icon={<ScanLine className="text-cyan-400" size={20} />}
          title="Считывание сканером"
          description="Восстановление с планшетного сканера от 300 dpi. Автоматическая калибровка яркости."
        />
        <FeatureCard
          icon={<Shield className="text-violet-400" size={20} />}
          title="Reed-Solomon ECC"
          description="Помехоустойчивое кодирование с перемежением. Защита от царапин, пятен и сгибов."
        />
        <FeatureCard
          icon={<Hexagon className="text-amber-400" size={20} />}
          title="1448 глифов"
          description="Плотная упаковка: 42 бита данных в 4 гексагональных ячейки. Алфавит 3⁶×2 комбинаций."
        />
        <FeatureCard
          icon={<Zap className="text-rose-400" size={20} />}
          title="DC-баланс"
          description="8 XOR-масок скремблирования для равномерного распределения тонера по листу."
        />
        <FeatureCard
          icon={<FileArchive className="text-blue-400" size={20} />}
          title="Zstandard сжатие"
          description="Опциональное сжатие данных. SHA-256 верификация целостности."
        />
      </div>

      {/* Architecture */}
      <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 p-6">
        <h3 className="text-lg font-bold text-white mb-4 flex items-center gap-2">
          <BookOpen size={18} className="text-emerald-400" />
          Архитектура глифа
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="flex justify-center">
            <GlyphDiagram />
          </div>
          <div className="space-y-3 text-sm text-gray-400">
            <p>
              <span className="text-white font-medium">Форма:</span> правильный шестиугольник 
              (pointy-top), плотная сотовая укладка без зазоров.
            </p>
            <p>
              <span className="text-white font-medium">6 секторов:</span> каждый принимает 
              3 состояния — Белый (0), Серый растр 50% (1), Чёрный (2).
            </p>
            <p>
              <span className="text-white font-medium">Ядро:</span> центральная точка, 
              2 состояния. Полярность адаптируется к числу чёрных секторов.
            </p>
            <p>
              <span className="text-white font-medium">Алфавит:</span> 3⁶ × 2 = 1458 комбинаций, 
              используются 1448 (10 тяжелейших отброшены).
            </p>
            <div className="pt-2 border-t border-gray-800/50">
              <p className="text-xs text-gray-500">
                Правило инверсии ядра: 0–3 чёрных секторов → прямая полярность, 
                4–6 чёрных → инвертированная (для сохранения контраста).
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Page Layout */}
      <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 p-6">
        <h3 className="text-lg font-bold text-white mb-4 flex items-center gap-2">
          <Layers size={18} className="text-cyan-400" />
          Структура страницы
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <PageElement
            color="emerald"
            title="Реперные маркеры"
            desc="4 угловых асимметричных маркера для определения ориентации (0°/90°/180°/270°) и коррекции перспективы"
          />
          <PageElement
            color="cyan"
            title="Калибровочные шкалы"
            desc="Эталонные плашки по периметру: 100% белый, 50% серый, 100% чёрный — для адаптации порогов"
          />
          <PageElement
            color="violet"
            title="Микромаяки"
            desc="Внутренняя сетка синхронизации для компенсации нелинейных деформаций бумаги"
          />
          <PageElement
            color="amber"
            title="Массив данных"
            desc="Сотовая решётка гексагонов с полезной информацией + служебный заголовок страницы"
          />
        </div>
      </div>
    </div>
  )
}

function FeatureCard({ icon, title, description }: { icon: React.ReactNode; title: string; description: string }) {
  return (
    <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 p-5 hover:border-gray-700/50 transition-colors">
      <div className="mb-3">{icon}</div>
      <h3 className="text-sm font-semibold text-white mb-1.5">{title}</h3>
      <p className="text-xs text-gray-500 leading-relaxed">{description}</p>
    </div>
  )
}

function PageElement({ color, title, desc }: { color: string; title: string; desc: string }) {
  const colorClasses: Record<string, string> = {
    emerald: 'bg-emerald-500/10 border-emerald-500/20 text-emerald-400',
    cyan: 'bg-cyan-500/10 border-cyan-500/20 text-cyan-400',
    violet: 'bg-violet-500/10 border-violet-500/20 text-violet-400',
    amber: 'bg-amber-500/10 border-amber-500/20 text-amber-400',
  }
  
  return (
    <div className={`rounded-lg border p-3 ${colorClasses[color]}`}>
      <h4 className="text-xs font-semibold mb-1">{title}</h4>
      <p className="text-[11px] text-gray-500 leading-relaxed">{desc}</p>
    </div>
  )
}

function GlyphDiagram() {
  const size = 80
  const cx = size
  const cy = size
  
  // Generate hex vertices (pointy-top)
  const vertices = Array.from({ length: 6 }, (_, i) => {
    const angle = (Math.PI / 3) * i - Math.PI / 2
    return {
      x: cx + size * 0.85 * Math.cos(angle),
      y: cy + size * 0.85 * Math.sin(angle),
    }
  })
  
  const pathData = vertices.map((v, i) => `${i === 0 ? 'M' : 'L'} ${v.x} ${v.y}`).join(' ') + ' Z'
  
  // Sector colors (example: 0=white, 1=gray, 2=black)
  const sectorColors = ['#ffffff', '#888888', '#222222', '#ffffff', '#888888', '#222222']
  
  // Generate sector paths (triangles from center to edges)
  const sectorPaths = Array.from({ length: 6 }, (_, i) => {
    const v1 = vertices[i]
    const v2 = vertices[(i + 1) % 6]
    return `M ${cx} ${cy} L ${v1.x} ${v1.y} L ${v2.x} ${v2.y} Z`
  })

  return (
    <svg width={size * 2} height={size * 2} viewBox={`0 0 ${size * 2} ${size * 2}`}>
      {/* Sectors */}
      {sectorPaths.map((d, i) => {
        return <path key={i} d={d} fill={sectorColors[i]} stroke="#333" strokeWidth={0.5} />
      })}
      
      {/* Core */}
      <circle cx={cx} cy={cy} r={size * 0.12} fill="#111" stroke="#555" strokeWidth={1} />
      
      {/* Hex outline */}
      <path d={pathData} fill="none" stroke="#4ade80" strokeWidth={1.5} />
      
      {/* Sector labels */}
      {Array.from({ length: 6 }, (_, i) => {
        const midAngle = (Math.PI / 3) * i - Math.PI / 2 + Math.PI / 6
        const lx = cx + size * 0.55 * Math.cos(midAngle)
        const ly = cy + size * 0.55 * Math.sin(midAngle)
        return (
          <text key={i} x={lx} y={ly} textAnchor="middle" dominantBaseline="middle" 
                fontSize={10} fill={i === 2 || i === 5 ? '#fff' : '#333'} fontWeight="bold">
            {i === 0 || i === 3 ? '0' : i === 1 || i === 4 ? '1' : '2'}
          </text>
        )
      })}
    </svg>
  )
}

function UsageTab() {
  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 p-6">
        <h3 className="text-lg font-bold text-white mb-2">Установка</h3>
        <p className="text-sm text-gray-400 mb-4">
          Установите зависимости и пакет:
        </p>
        <CodeBlock code={`pip install -r requirements.txt
# или
pip install -e .`} />
      </div>

      <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 p-6">
        <h3 className="text-lg font-bold text-white mb-2 flex items-center gap-2">
          <Printer size={18} className="text-emerald-400" />
          Кодирование файла
        </h3>
        <p className="text-sm text-gray-400 mb-4">
          Преобразование файла в набор изображений для печати:
        </p>
        <CodeBlock code={`# Базовое кодирование (A4, 600 dpi, cell_size=10)
python -m hexarchive encode myfile.pdf -o ./pages/

# С настройками
python -m hexarchive encode important.docx \\
    --paper A4 \\
    --dpi 600 \\
    --margin 20 \\
    --cell-size 12 \\
    --ecc 25 \\
    -o ./backup_pages/

# Без сжатия
python -m hexarchive encode data.bin --no-compress -o ./pages/`} />
      </div>

      <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 p-6">
        <h3 className="text-lg font-bold text-white mb-2 flex items-center gap-2">
          <ScanLine size={18} className="text-cyan-400" />
          Декодирование (восстановление)
        </h3>
        <p className="text-sm text-gray-400 mb-4">
          Восстановление файла из сканов:
        </p>
        <CodeBlock code={`# Из одного скана
python -m hexarchive decode scan_page1.png -o ./restored/

# Из нескольких сканов (многостраничный файл)
python -m hexarchive decode scan_*.png -o ./restored/`} />
      </div>

      <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 p-6">
        <h3 className="text-lg font-bold text-white mb-2 flex items-center gap-2">
          <Cpu size={18} className="text-violet-400" />
          Информация о вместимости
        </h3>
        <CodeBlock code={`python -m hexarchive info --paper A4 --dpi 600 --cell-size 10

# Вывод:
# HexArchive Capacity Information
# ========================================
# Paper size:    210 × 297 mm
# DPI:           600
# Cell size:     10 px (0.423 mm)
# Margin:        20 mm
# ECC overhead:  20%
# 
# Grid size:     43 × 62 = 2666 hexagons
# Glyph alphabet: 1448 symbols (log₂ ≈ 10.5 bits each)
# 
# Data capacity: ~282,451 bytes (~275.8 KiB) per page`} />
      </div>

      <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 p-6">
        <h3 className="text-lg font-bold text-white mb-4">Параметры CLI</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-800/50">
                <th className="text-left py-2 px-3 text-gray-500 font-medium">Параметр</th>
                <th className="text-left py-2 px-3 text-gray-500 font-medium">По умолчанию</th>
                <th className="text-left py-2 px-3 text-gray-500 font-medium">Описание</th>
              </tr>
            </thead>
            <tbody className="text-gray-400">
              <tr className="border-b border-gray-800/30">
                <td className="py-2 px-3 font-mono text-xs text-emerald-400">--paper</td>
                <td className="py-2 px-3">A4</td>
                <td className="py-2 px-3">Формат (A3, A4, A5, Letter)</td>
              </tr>
              <tr className="border-b border-gray-800/30">
                <td className="py-2 px-3 font-mono text-xs text-emerald-400">--dpi</td>
                <td className="py-2 px-3">600</td>
                <td className="py-2 px-3">Разрешение печати</td>
              </tr>
              <tr className="border-b border-gray-800/30">
                <td className="py-2 px-3 font-mono text-xs text-emerald-400">--margin</td>
                <td className="py-2 px-3">20 мм</td>
                <td className="py-2 px-3">Отступы от краёв</td>
              </tr>
              <tr className="border-b border-gray-800/30">
                <td className="py-2 px-3 font-mono text-xs text-emerald-400">--cell-size</td>
                <td className="py-2 px-3">10 px</td>
                <td className="py-2 px-3">Размер ячейки (мин. 10)</td>
              </tr>
              <tr className="border-b border-gray-800/30">
                <td className="py-2 px-3 font-mono text-xs text-emerald-400">--ecc</td>
                <td className="py-2 px-3">20%</td>
                <td className="py-2 px-3">Избыточность ECC</td>
              </tr>
              <tr>
                <td className="py-2 px-3 font-mono text-xs text-emerald-400">--no-compress</td>
                <td className="py-2 px-3">off</td>
                <td className="py-2 px-3">Отключить zstd</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

export default App
