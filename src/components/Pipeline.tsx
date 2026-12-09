import { useState } from 'react'
import { ChevronRight, ArrowRight } from 'lucide-react'

interface Stage {
  id: string
  title: string
  description: string
  details: string[]
  color: string
}

const encoderStages: Stage[] = [
  {
    id: 'input',
    title: 'Входной файл',
    description: 'Произвольный бинарный файл любого формата',
    details: [
      'Чтение файла в память',
      'Вычисление SHA-256 хеша',
      'Определение имени и размера',
    ],
    color: 'emerald',
  },
  {
    id: 'compress',
    title: 'Сжатие Zstd',
    description: 'Опциональное сжатие алгоритмом Zstandard',
    details: [
      'Уровень сжатия: 3 (быстрый)',
      'Применяется если уменьшает размер',
      'Флаг сжатия в заголовке',
    ],
    color: 'cyan',
  },
  {
    id: 'packet',
    title: 'Формирование пакета',
    description: 'Добавление служебного заголовка страницы',
    details: [
      'Магические байты HEXARCH',
      'Версия протокола, флаги',
      'Имя файла, размер, SHA-256',
      'Номер страницы, маска скрембл.',
    ],
    color: 'violet',
  },
  {
    id: 'ecc',
    title: 'Reed-Solomon ECC',
    description: 'Помехоустойчивое кодирование с перемежением',
    details: [
      'Разбиение на RS-блоки',
      'Добавление контрольных символов',
      'Блочное перемежение (interleaving)',
      'Защита от burst-ошибок',
    ],
    color: 'rose',
  },
  {
    id: 'scramble',
    title: 'XOR-скремблирование',
    description: 'Оптимизация DC-баланса (распределение тонера)',
    details: [
      '8 детерминированных XOR-масок',
      'Выбор маски с лучшей равномерностью',
      'Оценка по стандартному отклонению',
      'Номер маски в заголовке',
    ],
    color: 'amber',
  },
  {
    id: 'encode',
    title: 'Упаковка в глифы',
    description: 'Преобразование битов в последовательность глифов',
    details: [
      '42 бита → 4 глифа (base-1448)',
      'Последовательное деление',
      'Поиск в LUT (sectors + core)',
      'Заполнение до размера сетки',
    ],
    color: 'blue',
  },
  {
    id: 'render',
    title: 'Рендеринг страницы',
    description: 'Отрисовка монохромного изображения',
    details: [
      '4 угловых реперных маркера',
      'Калибровочные шкалы (4 стороны)',
      'Сетка микромаяков',
      'Массив гексагонов (1-bit, без AA)',
    ],
    color: 'emerald',
  },
]

const decoderStages: Stage[] = [
  {
    id: 'load',
    title: 'Загрузка скана',
    description: 'Чтение изображения и предобработка',
    details: [
      'Конвертация в оттенки серого',
      'Медианный фильтр (шумоподавление)',
      'Сохранение резких границ',
    ],
    color: 'emerald',
  },
  {
    id: 'fiducials',
    title: 'Реперные маркеры',
    description: 'Поиск 4 угловых маркеров',
    details: [
      'Детекция контуров',
      'Классификация по позиции',
      'Определение ориентации 0°/90°/180°/270°',
    ],
    color: 'cyan',
  },
  {
    id: 'homography',
    title: 'Гомография',
    description: 'Устранение перспективных искажений',
    details: [
      'Вычисление матрицы 3×3',
      'RANSAC для устойчивости',
      'Warp perspective к канонической сетке',
    ],
    color: 'violet',
  },
  {
    id: 'calibrate',
    title: 'Калибровка яркости',
    description: 'Адаптивные пороги по эталонным плашкам',
    details: [
      'Считывание калибровочных полос',
      'T_white_gray: порог белый/серый',
      'T_gray_black: порог серый/чёрный',
      'Компенсация износа картриджа',
    ],
    color: 'rose',
  },
  {
    id: 'read',
    title: 'Чтение глифов',
    description: 'Считывание секторов и ядер',
    details: [
      'Привязка к микромаякам',
      '6 замеров яркости секторов',
      'Классификация 0/1/2',
      'Определение полярности ядра',
      'Поиск индекса в LUT',
    ],
    color: 'amber',
  },
  {
    id: 'decode',
    title: 'Восстановление данных',
    description: 'Обратные операции конвейера',
    details: [
      'Дескремблирование (XOR-маска)',
      'De-interleaving',
      'RS-декодирование (исправление ошибок)',
      'Сборка страниц по номерам',
    ],
    color: 'blue',
  },
  {
    id: 'verify',
    title: 'Верификация',
    description: 'Проверка целостности и сохранение',
    details: [
      'Распаковка Zstd',
      'Сверка SHA-256',
      'Сохранение файла на диск',
    ],
    color: 'emerald',
  },
]

export function Pipeline() {
  const [mode, setMode] = useState<'encode' | 'decode'>('encode')
  const [activeStage, setActiveStage] = useState<string | null>(null)
  
  const stages = mode === 'encode' ? encoderStages : decoderStages

  const colorMap: Record<string, { bg: string; border: string; text: string; dot: string }> = {
    emerald: { bg: 'bg-emerald-500/10', border: 'border-emerald-500/30', text: 'text-emerald-400', dot: 'bg-emerald-500' },
    cyan: { bg: 'bg-cyan-500/10', border: 'border-cyan-500/30', text: 'text-cyan-400', dot: 'bg-cyan-500' },
    violet: { bg: 'bg-violet-500/10', border: 'border-violet-500/30', text: 'text-violet-400', dot: 'bg-violet-500' },
    rose: { bg: 'bg-rose-500/10', border: 'border-rose-500/30', text: 'text-rose-400', dot: 'bg-rose-500' },
    amber: { bg: 'bg-amber-500/10', border: 'border-amber-500/30', text: 'text-amber-400', dot: 'bg-amber-500' },
    blue: { bg: 'bg-blue-500/10', border: 'border-blue-500/30', text: 'text-blue-400', dot: 'bg-blue-500' },
  }

  return (
    <div className="space-y-6">
      {/* Mode Toggle */}
      <div className="flex items-center gap-2">
        <button
          onClick={() => { setMode('encode'); setActiveStage(null) }}
          className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
            mode === 'encode'
              ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
              : 'text-gray-500 hover:text-gray-300 bg-gray-900/50'
          }`}
        >
          Кодировщик (encode)
        </button>
        <button
          onClick={() => { setMode('decode'); setActiveStage(null) }}
          className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
            mode === 'decode'
              ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/20'
              : 'text-gray-500 hover:text-gray-300 bg-gray-900/50'
          }`}
        >
          Декодировщик (decode)
        </button>
      </div>

      {/* Pipeline Visualization */}
      <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 p-6">
        <h3 className="text-lg font-bold text-white mb-6">
          {mode === 'encode' ? 'Конвейер кодирования' : 'Конвейер декодирования'}
        </h3>
        
        <div className="space-y-2">
          {stages.map((stage, idx) => {
            const colors = colorMap[stage.color]
            const isActive = activeStage === stage.id
            
            return (
              <div key={stage.id}>
                <button
                  onClick={() => setActiveStage(isActive ? null : stage.id)}
                  className={`w-full text-left rounded-lg border p-4 transition-all ${
                    isActive
                      ? `${colors.bg} ${colors.border}`
                      : 'border-gray-800/50 bg-gray-900/20 hover:bg-gray-800/30 hover:border-gray-700/50'
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <div className={`w-8 h-8 rounded-full ${colors.bg} border ${colors.border} flex items-center justify-center flex-shrink-0`}>
                      <span className={`text-xs font-bold ${colors.text}`}>{idx + 1}</span>
                    </div>
                    <div className="flex-1 min-w-0">
                      <h4 className="text-sm font-semibold text-white">{stage.title}</h4>
                      <p className="text-xs text-gray-500 truncate">{stage.description}</p>
                    </div>
                    <ChevronRight size={16} className={`text-gray-600 transition-transform ${isActive ? 'rotate-90' : ''}`} />
                  </div>
                  
                  {isActive && (
                    <div className="mt-3 pl-11">
                      <ul className="space-y-1.5">
                        {stage.details.map((detail, i) => (
                          <li key={i} className="flex items-start gap-2 text-xs text-gray-400">
                            <span className={`w-1 h-1 rounded-full ${colors.dot} mt-1.5 flex-shrink-0`} />
                            {detail}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </button>
                
                {idx < stages.length - 1 && (
                  <div className="flex justify-center py-1">
                    <ArrowRight size={14} className="text-gray-700 rotate-90" />
                  </div>
                )}
              </div>
            )
          })}
        </div>
      </div>

      {/* Data Flow Summary */}
      <div className="rounded-xl border border-gray-800/50 bg-gray-900/30 p-6">
        <h3 className="text-sm font-bold text-white mb-3">Сводка по конвейеру</h3>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-center">
          <div className="rounded-lg bg-gray-800/50 p-3">
            <div className="text-xs text-gray-500 mb-1">Этапов</div>
            <div className="text-lg font-bold text-white">{stages.length}</div>
          </div>
          <div className="rounded-lg bg-gray-800/50 p-3">
            <div className="text-xs text-gray-500 mb-1">Вход</div>
            <div className="text-lg font-bold text-emerald-400">
              {mode === 'encode' ? 'Файл' : 'Скан'}
            </div>
          </div>
          <div className="rounded-lg bg-gray-800/50 p-3">
            <div className="text-xs text-gray-500 mb-1">Выход</div>
            <div className="text-lg font-bold text-cyan-400">
              {mode === 'encode' ? 'PNG/TIFF' : 'Файл'}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
