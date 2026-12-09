#!/usr/bin/env python3
"""
Проверка импорта модулей HexArchive
"""

import sys
from pathlib import Path

# Добавляем текущую директорию в путь
sys.path.insert(0, str(Path(__file__).parent))

print("Проверка импорта модулей HexArchive...")
print("=" * 60)

modules = [
    "hexarchive",
    "hexarchive.geometry",
    "hexarchive.lut",
    "hexarchive.packet",
    "hexarchive.ecc",
    "hexarchive.scramble",
    "hexarchive.render",
    "hexarchive.read",
    "hexarchive.encoder",
    "hexarchive.decoder",
    "hexarchive.cli",
]

success_count = 0
fail_count = 0

for module in modules:
    try:
        __import__(module)
        print(f"✓ {module}")
        success_count += 1
    except Exception as e:
        print(f"❌ {module}: {e}")
        fail_count += 1

print("=" * 60)
print(f"Успешно: {success_count}/{len(modules)}")
print(f"Ошибок: {fail_count}/{len(modules)}")

if fail_count == 0:
    print("\n✅ Все модули импортированы успешно!")
    sys.exit(0)
else:
    print("\n❌ Есть ошибки импорта")
    sys.exit(1)
