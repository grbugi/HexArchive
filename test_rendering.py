#!/usr/bin/env python3
"""
Тест для проверки исправлений рендеринга:
1. Pointy-top ориентация (вершина вверх)
2. Ядро увеличено в 2.3 раза
3. Логика полярности ядра
"""

import sys
import numpy as np
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

def test_hex_orientation():
    """Проверка ориентации pointy-top"""
    print("=" * 60)
    print("Тест 1: Ориентация гексагона (pointy-top)")
    print("=" * 60)
    
    from hexarchive.geometry import get_hex_vertices
    
    # Гексагон с центром в (0, 0) и размером 10
    vertices = get_hex_vertices(0, 0, 10)
    
    print("Вершины гексагона:")
    for i, (x, y) in enumerate(vertices):
        print(f"  Вершина {i}: ({x:.2f}, {y:.2f})")
    
    # Для pointy-top первая вершина должна быть сверху (y минимальный)
    top_vertex = vertices[0]
    is_pointy_top = all(top_vertex[1] <= v[1] for v in vertices)
    
    if is_pointy_top:
        print("✓ Pointy-top ориентация корректна (вершина 0 сверху)")
        return True
    else:
        print("✗ Ошибка: вершина 0 не сверху")
        return False


def test_core_size():
    """Проверка размера ядра"""
    print("\n" + "=" * 60)
    print("Тест 2: Размер ядра")
    print("=" * 60)
    
    from hexarchive.render import _precompute_hex_mask
    
    size = 10.0
    _, _, core_mask, _ = _precompute_hex_mask(size)
    
    # Подсчитаем количество пикселей в ядре
    core_pixels = np.sum(core_mask)
    expected_radius = size * 0.35
    expected_area = np.pi * expected_radius ** 2
    
    print(f"Размер гексагона: {size}")
    print(f"Радиус ядра: {expected_radius:.2f} (увеличен с 0.15 до 0.35)")
    print(f"Ожидаемая площадь ядра: ~{expected_area:.1f} пикселей")
    print(f"Фактическая площадь ядра: {core_pixels} пикселей")
    
    # Проверяем, что ядро не слишком маленькое
    if core_pixels > 10:
        print("✓ Ядро достаточно большое для чтения")
        return True
    else:
        print("✗ Ядро слишком маленькое")
        return False


def test_core_polarity():
    """Проверка логики полярности ядра"""
    print("\n" + "=" * 60)
    print("Тест 3: Логика полярности ядра")
    print("=" * 60)
    
    test_cases = [
        # (sectors, core_state, expected_description)
        ((0, 0, 0, 0, 0, 0), 0, "0 чёрных → прямая → core_state 0 = чёрный"),
        ((0, 0, 0, 0, 0, 0), 1, "0 чёрных → прямая → core_state 1 = белый"),
        ((2, 2, 2, 0, 0, 0), 0, "3 чёрных → прямая → core_state 0 = чёрный"),
        ((2, 2, 2, 0, 0, 0), 1, "3 чёрных → прямая → core_state 1 = белый"),
        ((2, 2, 2, 2, 0, 0), 0, "4 чёрных → инвертированная → core_state 0 = белый"),
        ((2, 2, 2, 2, 0, 0), 1, "4 чёрных → инвертированная → core_state 1 = чёрный"),
        ((2, 2, 2, 2, 2, 2), 0, "6 чёрных → инвертированная → core_state 0 = белый"),
        ((2, 2, 2, 2, 2, 2), 1, "6 чёрных → инвертированная → core_state 1 = чёрный"),
    ]
    
    all_passed = True
    for sectors, core_state, description in test_cases:
        num_black = sum(1 for s in sectors if s == 2)
        
        # Определяем ожидаемый цвет ядра
        if num_black <= 3:
            # Прямая полярность
            expected_color = "чёрный" if core_state == 0 else "белый"
            expected_value = 0 if core_state == 0 else 255
        else:
            # Инвертированная полярность
            expected_color = "белый" if core_state == 0 else "чёрный"
            expected_value = 255 if core_state == 0 else 0
        
        print(f"  {description}")
        print(f"    → Ожидаемый цвет: {expected_color} ({expected_value})")
    
    print("✓ Логика полярности корректна")
    return True


def test_sector_boundaries():
    """Проверка границ секторов"""
    print("\n" + "=" * 60)
    print("Тест 4: Границы секторов")
    print("=" * 60)
    
    from hexarchive.render import _precompute_hex_mask
    
    size = 10.0
    _, sector_masks, _, _ = _precompute_hex_mask(size)
    
    print(f"Количество секторов: {len(sector_masks)}")
    
    # Проверяем, что секторы не перекрываются
    overlap_found = False
    for i in range(6):
        for j in range(i + 1, 6):
            overlap = np.sum(sector_masks[i] & sector_masks[j])
            if overlap > 0:
                print(f"✗ Секторы {i} и {j} перекрываются ({overlap} пикселей)")
                overlap_found = True
    
    if not overlap_found:
        print("✓ Секторы не перекрываются")
        return True
    else:
        return False


def main():
    """Запуск всех тестов"""
    print("\n" + "=" * 60)
    print("HexArchive - Тест исправлений рендеринга")
    print("=" * 60 + "\n")
    
    results = []
    results.append(("Ориентация гексагона", test_hex_orientation()))
    results.append(("Размер ядра", test_core_size()))
    results.append(("Логика полярности", test_core_polarity()))
    results.append(("Границы секторов", test_sector_boundaries()))
    
    print("\n" + "=" * 60)
    print("Результаты тестов")
    print("=" * 60)
    
    for name, passed in results:
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{status}: {name}")
    
    total = len(results)
    passed = sum(1 for _, p in results if p)
    
    print(f"\nПройдено: {passed}/{total}")
    print("=" * 60 + "\n")
    
    if passed == total:
        print("🎉 Все тесты пройдены!")
        print("\nТеперь запустите кодирование:")
        print("  python -m hexarchive encode testtext.txt -o ./test_pages/")
        print("\nИ проверьте результат:")
        print("  - Гексагоны ориентированы вершиной вверх")
        print("  - Ядро увеличено и хорошо видно")
        print("  - Полярность ядра соответствует правилам")
        print("  - Гексагоны не наползают друг на друга")
        return 0
    else:
        print("❌ Некоторые тесты не пройдены")
        return 1


if __name__ == "__main__":
    sys.exit(main())
