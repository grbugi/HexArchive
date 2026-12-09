#!/usr/bin/env python3
"""
Быстрый тест кодирования для проверки исправлений
"""

import sys
import time
from pathlib import Path

# Добавляем текущую директорию в путь
sys.path.insert(0, str(Path(__file__).parent))

def test_import():
    """Тест импорта модулей"""
    print("=" * 60)
    print("Тест 1: Импорт модулей")
    print("=" * 60)
    
    try:
        from hexarchive.encoder import HexEncoder
        print("✓ hexarchive.encoder импортирован успешно")
        return True
    except Exception as e:
        print(f"✗ Ошибка импорта: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_small_encode():
    """Тест кодирования маленького файла"""
    print("\n" + "=" * 60)
    print("Тест 2: Кодирование testtext.txt")
    print("=" * 60)
    
    test_file = Path(__file__).parent / "testtext.txt"
    if not test_file.exists():
        print(f"✗ Тестовый файл не найден: {test_file}")
        return False
    
    print(f"✓ Тестовый файл найден: {test_file}")
    print(f"  Размер: {test_file.stat().st_size} байт")
    
    output_dir = Path(__file__).parent / "test_output"
    output_dir.mkdir(exist_ok=True)
    
    try:
        from hexarchive.encoder import encode_file
        
        start_time = time.time()
        print("\n[1/3] Запуск кодирования...")
        
        page_files = encode_file(
            input_path=str(test_file),
            output_dir=str(output_dir),
            paper_size="A4",
            dpi=600,
            margin_mm=20.0,
            cell_size=10,
            ecc_percent=20.0,
            compress=True
        )
        
        elapsed = time.time() - start_time
        print(f"\n✓ Кодирование завершено за {elapsed:.1f} секунд")
        print(f"  Создано страниц: {len(page_files)}")
        
        for pf in page_files:
            path = Path(pf)
            if path.exists():
                size = path.stat().st_size
                print(f"    ✓ {path.name}: {size:,} байт")
            else:
                print(f"    ✗ {path.name}: файл не существует")
                return False
        
        print("\n" + "=" * 60)
        print("✅ ВСЕ ТЕСТЫ ПРОЙДЕНЫ УСПЕШНО")
        print("=" * 60)
        return True
        
    except Exception as e:
        print(f"\n✗ Ошибка кодирования: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Главная функция"""
    print("\n" + "=" * 60)
    print("HexArchive - Быстрый тест")
    print("=" * 60 + "\n")
    
    if not test_import():
        return 1
    
    if not test_small_encode():
        return 1
    
    print("\n🎉 Кодирование работает корректно!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
