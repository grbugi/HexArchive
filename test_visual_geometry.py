#!/usr/bin/env python3
"""
Простой тест для визуальной проверки ориентации гексагонов
"""

import sys
import numpy as np
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))

def test_single_hex():
    """Рисуем один гексагон и проверяем ориентацию"""
    print("=" * 60)
    print("Тест 1: Один гексагон")
    print("=" * 60)
    
    from hexarchive.render import _precompute_hex_mask
    
    size = 50.0
    hex_mask, sector_masks, core_mask, half = _precompute_hex_mask(size)
    
    # Создаём изображение
    grid_size = int(size * 2.5) + 2
    img = np.full((grid_size, grid_size), 255, dtype=np.uint8)
    
    center = grid_size // 2
    
    # Рисуем гексагон с разными цветами секторов
    colors = [200, 150, 100, 50, 100, 150]
    
    for i in range(6):
        mask = sector_masks[i]
        y_offset = center - half
        x_offset = center - half
        
        for y in range(mask.shape[0]):
            for x in range(mask.shape[1]):
                if mask[y, x]:
                    img[y + y_offset, x + x_offset] = colors[i]
    
    # Рисуем ядро
    for y in range(core_mask.shape[0]):
        for x in range(core_mask.shape[1]):
            if core_mask[y, x]:
                img[y + (center - half), x + (center - half)] = 0
    
    # Сохраняем
    pil_img = Image.fromarray(img, mode='L')
    output_path = Path(__file__).parent / "test_single_hex.png"
    pil_img.save(output_path)
    
    print(f"✓ Один гексагон сохранён: {output_path}")
    print(f"  Проверьте: вершина должна быть СОВЕРХУ (pointy-top)")
    
    return True


def test_hex_grid():
    """Рисуем сетку 3x3 гексагонов"""
    print("\n" + "=" * 60)
    print("Тест 2: Сетка 3x3")
    print("=" * 60)
    
    from hexarchive.geometry import hex_to_pixel, SQRT3
    from hexarchive.render import _precompute_hex_mask, _draw_hex_fast
    
    size = 30.0
    num_cols = 3
    num_rows = 3
    
    # Рассчитываем размер изображения
    hex_width = SQRT3 * size
    hex_height = 2 * size
    
    img_width = int(hex_width * num_cols + hex_width * 2)
    img_height = int(hex_height * num_rows + hex_height)
    
    print(f"Размер гексагона: {size}")
    print(f"Ширина гексагона: {hex_width:.2f}")
    print(f"Высота гексагона: {hex_height:.2f}")
    print(f"Размер изображения: {img_width} x {img_height}")
    
    img = np.full((img_height, img_width), 255, dtype=np.uint8)
    
    # Precompute masks
    _, sector_masks, core_mask, half = _precompute_hex_mask(size)
    
    # Рисуем гексагоны
    offset_x = hex_width
    offset_y = size
    
    glyphs = []
    for row in range(num_rows):
        for col in range(num_cols):
            # Простой паттерн
            sectors = (0, 1, 2, 0, 1, 2)
            core_state = 0
            glyphs.append((sectors, core_state))
    
    glyph_idx = 0
    print(f"\nПозиции гексагонов:")
    for row in range(num_rows):
        for col in range(num_cols):
            x, y = hex_to_pixel(col, row, size)
            cx = int(x + offset_x)
            cy = int(y + offset_y)
            
            if col == 0:
                print(f"  Row {row}: ", end="")
            print(f"({cx},{cy}) ", end="")
            if col == num_cols - 1:
                print()
            
            sectors, core_state = glyphs[glyph_idx]
            _draw_hex_fast(img, cx, cy, size, sectors, core_state,
                          sector_masks, core_mask, half)
            glyph_idx += 1
    
    # Сохраняем
    pil_img = Image.fromarray(img, mode='L')
    output_path = Path(__file__).parent / "test_hex_grid.png"
    pil_img.save(output_path)
    
    print(f"\n✓ Сетка 3x3 сохранена: {output_path}")
    print(f"  Проверьте:")
    print(f"  1. Все гексагоны ориентированы вершиной ВВЕРХ")
    print(f"  2. Гексагоны НЕ наползают друг на друга")
    print(f"  3. Нечётные строки смещены вправо")
    
    return True


def test_spacing():
    """Проверяем spacing между гексагонами"""
    print("\n" + "=" * 60)
    print("Тест 3: Проверка spacing")
    print("=" * 60)
    
    from hexarchive.geometry import hex_to_pixel, SQRT3
    
    size = 10.0
    
    # Тестируем позиции
    positions = [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1)]
    
    print(f"\nРазмер гексагона (size): {size}")
    print(f"Ширина (√3 × size): {SQRT3 * size:.2f}")
    print(f"Высота (2 × size): {2 * size:.2f}")
    
    print(f"\nПозиции центров:")
    centers = []
    for col, row in positions:
        x, y = hex_to_pixel(col, row, size)
        centers.append((col, row, x, y))
        print(f"  ({col}, {row}): ({x:.2f}, {y:.2f})")
    
    # Проверяем расстояния
    print(f"\nРасстояния:")
    
    # Горизонтально (row=0)
    x0, y0 = centers[0][2], centers[0][3]
    x1, y1 = centers[1][2], centers[1][3]
    h_dist = x1 - x0
    print(f"  Горизонтально (0,0)→(1,0): {h_dist:.2f}")
    print(f"  Ожидалось (√3 × size): {SQRT3 * size:.2f}")
    
    # Вертикально (col=0)
    x2, y2 = centers[3][2], centers[3][3]
    v_dist = y2 - y0
    print(f"  Вертикально (0,0)→(0,1): {v_dist:.2f}")
    print(f"  Ожидалось (1.5 × size): {1.5 * size:.2f}")
    
    # Смещение нечётных строк
    x3, y3 = centers[4][2], centers[4][3]
    offset = x3 - x2
    print(f"  Смещение нечётной строки: {offset:.2f}")
    print(f"  Ожидалось (√3 × size / 2): {SQRT3 * size / 2:.2f}")
    
    # Проверяем перекрытие
    hex_width = SQRT3 * size
    hex_height = 2 * size
    
    print(f"\nПроверка перекрытия:")
    h_gap = h_dist - hex_width
    v_gap = v_dist - hex_height
    
    print(f"  Горизонтальный зазор: {h_gap:.2f}")
    print(f"  Вертикальный зазор: {v_gap:.2f}")
    
    if h_gap >= -0.1 and v_gap >= -0.1:
        print(f"  ✓ Перекрытия нет")
        return True
    else:
        print(f"  ✗ ОБНАРУЖЕНО ПЕРЕКРЫТИЕ!")
        return False


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("HexArchive - Визуальный тест геометрии")
    print("=" * 60)
    
    test_single_hex()
    test_hex_grid()
    spacing_ok = test_spacing()
    
    print("\n" + "=" * 60)
    if spacing_ok:
        print("✅ Все тесты завершены")
    else:
        print("❌ Обнаружены проблемы с spacing")
    print("=" * 60)
    print("\nОткройте созданные изображения:")
    print("  - test_single_hex.png - один гексагон")
    print("  - test_hex_grid.png - сетка 3x3")
    print("\nПроверьте:")
    print("  1. Гексагоны ориентированы ВЕРШИНОЙ ВВЕРХ (pointy-top)")
    print("  2. Гексагоны НЕ наползают друг на друга")
    print("=" * 60)
