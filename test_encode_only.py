#!/usr/bin/env python3
"""
Простой тест кодирования для HexArchive
Проверяет только процесс кодирования без декодирования
"""

import os
import sys
from pathlib import Path

# Добавляем текущую директорию в путь
sys.path.insert(0, str(Path(__file__).parent))

def test_encode():
    """Тест только кодирования файла"""
    print("=" * 60)
    print("Тест: Кодирование файла testtext.txt")
    print("=" * 60)
    
    # Проверяем наличие тестового файла
    test_file = Path(__file__).parent / "testtext.txt"
    if not test_file.exists():
        print(f"❌ Тестовый файл не найден: {test_file}")
        return False
    
    print(f"✓ Тестовый файл найден: {test_file}")
    print(f"  Размер: {test_file.stat().st_size} байт")
    
    # Читаем содержимое
    with open(test_file, 'r', encoding='utf-8') as f:
        content = f.read()
    print(f"  Содержимое:")
    for line in content.split('\n'):
        print(f"    {line}")
    
    # Создаём выходную директорию
    output_dir = Path(__file__).parent / "test_pages"
    output_dir.mkdir(exist_ok=True)
    print(f"\n✓ Выходная директория: {output_dir}")
    
    # Импортируем и запускаем кодирование
    print("\n[1/2] Запуск кодирования...")
    try:
        from hexarchive.encoder import encode_file
        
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
        
        print(f"✓ Кодирование завершено успешно!")
        print(f"  Создано страниц: {len(page_files)}")
        
        for pf in page_files:
            path = Path(pf)
            size = path.stat().st_size
            print(f"    - {path.name}: {size:,} байт")
        
        # Проверяем, что файлы существуют
        print("\n[2/2] Проверка созданных файлов...")
        all_exist = True
        for pf in page_files:
            if not Path(pf).exists():
                print(f"  ❌ Файл не существует: {pf}")
                all_exist = False
            else:
                print(f"  ✓ {Path(pf).name}")
        
        if all_exist and len(page_files) > 0:
            print("\n" + "=" * 60)
            print("✅ ТЕСТ КОДИРОВАНИЯ ПРОЙДЕН УСПЕШНО")
            print("=" * 60)
            print(f"\nСозданные файлы находятся в: {output_dir}")
            print("Вы можете открыть PNG-файлы и увидеть гексагональные коды.")
            return True
        else:
            print("\n❌ Некоторые файлы не были созданы")
            return False
            
    except Exception as e:
        print(f"\n❌ Ошибка кодирования: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Главная функция"""
    print("\n" + "=" * 60)
    print("HexArchive - Тест кодирования")
    print("=" * 60 + "\n")
    
    success = test_encode()
    
    if success:
        print("\n🎉 Кодирование работает корректно!")
        return 0
    else:
        print("\n❌ Тест не пройден")
        return 1


if __name__ == "__main__":
    sys.exit(main())
