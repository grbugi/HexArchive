#!/usr/bin/env python3
"""
Тестовый скрипт для проверки работы HexArchive
"""

import os
import sys
import tempfile
import shutil
from pathlib import Path

# Добавляем текущую директорию в путь
sys.path.insert(0, str(Path(__file__).parent))

from hexarchive.encoder import encode_file
from hexarchive.decoder import decode_files


def test_encode_decode():
    """Тест кодирования и декодирования файла"""
    print("=" * 60)
    print("Тест: Кодирование и декодирование файла")
    print("=" * 60)
    
    # Создаём временную директорию
    temp_dir = tempfile.mkdtemp(prefix="hexarchive_test_")
    print(f"Временная директория: {temp_dir}")
    
    try:
        # Путь к тестовому файлу
        test_file = Path(__file__).parent / "testtext.txt"
        if not test_file.exists():
            print(f"❌ Тестовый файл не найден: {test_file}")
            return False
        
        print(f"✓ Тестовый файл найден: {test_file}")
        print(f"  Размер: {test_file.stat().st_size} байт")
        
        # Директория для закодированных страниц
        pages_dir = Path(temp_dir) / "pages"
        pages_dir.mkdir()
        
        # Кодируем файл
        print("\n[1/3] Кодирование файла...")
        try:
            page_files = encode_file(
                input_path=str(test_file),
                output_dir=str(pages_dir),
                paper_size="A4",
                dpi=600,
                margin_mm=20.0,
                cell_size=10,
                ecc_percent=20.0,
                compress=True
            )
            print(f"✓ Файл закодирован")
            print(f"  Создано страниц: {len(page_files)}")
            for pf in page_files:
                size = Path(pf).stat().st_size
                print(f"    - {Path(pf).name}: {size:,} байт")
        except Exception as e:
            print(f"❌ Ошибка кодирования: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        # Декодируем файл
        print("\n[2/3] Декодирование файла...")
        restored_dir = Path(temp_dir) / "restored"
        restored_dir.mkdir()
        
        try:
            restored_files = decode_files(
                scan_paths=page_files,
                output_dir=str(restored_dir),
                dpi=600,
                margin_mm=20.0,
                cell_size=10
            )
            print(f"✓ Файл декодирован")
            print(f"  Восстановлено файлов: {len(restored_files)}")
            for rf in restored_files:
                size = Path(rf).stat().st_size
                print(f"    - {Path(rf).name}: {size:,} байт")
        except Exception as e:
            print(f"❌ Ошибка декодирования: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        # Проверяем содержимое
        print("\n[3/3] Проверка содержимого...")
        if len(restored_files) == 0:
            print("❌ Не восстановлено ни одного файла")
            return False
        
        restored_file = restored_files[0]
        
        # Читаем оригинал
        with open(test_file, 'rb') as f:
            original_data = f.read()
        
        # Читаем восстановленный файл
        with open(restored_file, 'rb') as f:
            restored_data = f.read()
        
        print(f"  Оригинальный размер: {len(original_data)} байт")
        print(f"  Восстановленный размер: {len(restored_data)} байт")
        
        if original_data == restored_data:
            print("✓ Содержимое идентично!")
            print("\n" + "=" * 60)
            print("✅ ТЕСТ ПРОЙДЕН УСПЕШНО")
            print("=" * 60)
            return True
        else:
            print("❌ Содержимое различается!")
            print(f"  Первые 100 байт оригинала: {original_data[:100]}")
            print(f"  Первые 100 байт восстановленного: {restored_data[:100]}")
            return False
            
    finally:
        # Удаляем временную директорию
        print(f"\nОчистка временной директории...")
        shutil.rmtree(temp_dir, ignore_errors=True)
        print("✓ Очистка завершена")


def main():
    """Главная функция"""
    print("\n" + "=" * 60)
    print("HexArchive - Тестовый скрипт")
    print("=" * 60 + "\n")
    
    success = test_encode_decode()
    
    if success:
        print("\n🎉 Все тесты пройдены успешно!")
        return 0
    else:
        print("\n❌ Тесты не пройдены")
        return 1


if __name__ == "__main__":
    sys.exit(main())
