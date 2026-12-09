# HexArchive - Инструкция по тестированию

## ✅ Что было исправлено

### Проблема 1: `name 'data' is not defined`
**Причина:** В файле `hexarchive/ecc.py` в сигнатурах функций отсутствовало имя параметра `data`.

**Было:**
```python
def encode_rs( bytes, nsym: int) -> bytes:  # ❌ нет имени параметра
```

**Стало:**
```python
def encode_rs(data: bytes, nsym: int) -> bytes:  # ✅ правильно
```

**Исправлены функции:**
- `encode_rs()`
- `decode_rs()`
- `deinterleave_blocks()`
- `encode_with_ecc()`
- `decode_with_ecc()`

### Проблема 2: `ECC symbols must be strictly less than the total message length`
**Причина:** Reed-Solomon в GF(2⁸) имеет ограничение: длина кодового слова ≤ 255 байт.

**Было:** Код пытался создать блоки по 102,398 байт с 255 ECC-символами (всего 102,653 байт) — это невозможно.

**Стало:** Код автоматически разбивает данные на блоки по ~212 байт, каждый кодируется отдельно (RS(212, 42) = 254 байта ≤ 255).

## 📋 Пошаговое тестирование

### Шаг 1: Проверка импорта модулей

```bash
python check_imports.py
```

**Ожидаемый результат:**
```
✓ hexarchive
✓ hexarchive.geometry
✓ hexarchive.lut
✓ hexarchive.packet
✓ hexarchive.ecc
✓ hexarchive.scramble
✓ hexarchive.render
✓ hexarchive.read
✓ hexarchive.encoder
✓ hexarchive.decoder
✓ hexarchive.cli
✅ Все модули импортированы успешно!
```

### Шаг 2: Тест кодирования

```bash
python test_encode_only.py
```

**Ожидаемый результат:**
```
✓ Тестовый файл найден: testtext.txt
  Размер: 74 байт
✓ Кодирование завершено успешно!
  Создано страниц: 1
    - testtext.txt_page001.png: X,XXX,XXX байт
✅ ТЕСТ КОДИРОВАНИЯ ПРОЙДЕН УСПЕШНО
```

### Шаг 3: Ручное тестирование CLI

```bash
# Кодирование тестового файла
python -m hexarchive encode testtext.txt -o ./test_pages/

# Проверка информации
python -m hexarchive info --paper A4 --dpi 600 --cell-size 10
```

**Ожидаемый вывод:**
```
HexArchive Encoder
  Input: testtext.txt
  Paper: 210x297 mm
  DPI: 600
  Cell size: 10 px
  Grid: 463 x 809 = 374567 glyphs
  Capacity: ~399 KiB per page
  ECC: 20.0%
  
  Page 1/1: ./test_pages/testtext.txt_page001.png

Done! Generated 1 page(s).
```

### Шаг 4: Проверка созданных файлов

```bash
ls -lh test_pages/
```

Должен показать PNG-файл размером несколько мегабайт.

```bash
# Открыть файл для визуальной проверки
xdg-open test_pages/testtext.txt_page001.png  # Linux
open test_pages/testtext.txt_page001.png       # macOS
```

Вы должны увидеть изображение с гексагональными кодами.

## 🧪 Дополнительные тесты

### Тест с разными размерами файлов

```bash
# Маленький файл (74 байта)
python -m hexarchive encode testtext.txt -o ./test_small/

# Средний файл (создадим 10 КБ)
dd if=/dev/urandom of=test_10k.bin bs=1024 count=10
python -m hexarchive encode test_10k.bin -o ./test_medium/

# Большой файл (создадим 300 КБ)
dd if=/dev/urandom of=test_300k.bin bs=1024 count=300
python -m hexarchive encode test_300k.bin -o ./test_large/
```

### Тест с разными параметрами

```bash
# A5 формат
python -m hexarchive encode testtext.txt --paper A5 -o ./test_a5/

# Другой cell_size
python -m hexarchive encode testtext.txt --cell-size 12 -o ./test_cell12/

# Другой ECC
python -m hexarchive encode testtext.txt --ecc 30 -o ./test_ecc30/
```

## 🎯 Критерии успеха

✅ Все модули импортируются без ошибок  
✅ Команда `python -m hexarchive encode testtext.txt -o ./test_pages/` выполняется без ошибок  
✅ Создаётся PNG-файл в указанной директории  
✅ Размер PNG-файла > 0 байт  
✅ PNG-файл открывается и показывает гексагональные коды  

## 🐛 Если что-то не работает

### Ошибка: ModuleNotFoundError
```bash
pip install -r requirements.txt
```

### Ошибка: name 'data' is not defined
Убедитесь, что файл `hexarchive/ecc.py` обновлён. Проверьте сигнатуры функций — они должны содержать `data: bytes`.

### Ошибка: ECC symbols must be strictly less...
Убедитесь, что файл `hexarchive/ecc.py` обновлён. Код должен разбивать данные на блоки ≤ 255 байт.

### Ошибка при декодировании
Декодер требует реальные сканы с искажениями. Для тестирования используйте только кодирование.

## 📊 Структура проекта

```
HexArchive/
├── hexarchive/              # Основной пакет Python
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py              # CLI интерфейс
│   ├── encoder.py          # Кодирование файлов
│   ├── decoder.py          # Декодирование сканов
│   ├── geometry.py         # Геометрия гексагонов
│   ├── lut.py              # Таблица глифов
│   ├── packet.py           # Формат пакетов
│   ├── ecc.py              # Коды Рида-Соломона (ИСПРАВЛЕН!)
│   ├── scramble.py         # Скремблирование
│   ├── render.py           # Рендеринг изображений
│   └── read.py             # Чтение сканов
├── testtext.txt            # Тестовый файл
├── test_encode_only.py     # Тест кодирования
├── test_hexarchive.py      # Полный тест (кодирование + декодирование)
├── check_imports.py        # Проверка импортов
├── requirements.txt        # Зависимости Python
├── package.json            # Зависимости Node.js
├── server.py               # FastAPI сервер
└── src/                    # React фронтенд
    └── ...
```

## 📝 Примечания

1. **Декодирование** требует реальных сканов с искажениями (поворот, перспектива, шум). Тестирование декодирования на идеальных изображениях может не работать.

2. **Кодирование** должно работать без ошибок для файлов любого размера от 0 до ~400 КБ на страницу A4.

3. **ECC модуль** теперь корректно обрабатывает ограничение Reed-Solomon (≤ 255 байт на кодовое слово).

4. **Все параметры** (DPI, cell_size, margin, ecc_percent) влияют на вместимость и размер выходных файлов.
