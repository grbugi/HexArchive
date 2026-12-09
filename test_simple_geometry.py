#!/usr/bin/env python3
"""
Простой тест для визуальной проверки геометрии гексагонов
"""

import sys
import numpy as np
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))

def test_simple_grid():
    """Рисуем простую сетку 3x3 гексагонов"""
    print("=" * 60)
    print("Тест: Простая сетка 3x3")
    print("=" * 60)
    
    from hexarchive.geometry import hex_to_pixel, SQRT3
    from hexarchive.render import _precompute_hex_mask, _draw_hex_fast
    
    cell_size = 20  # pixels
    size = cell_size / 2.0  # = 10.0
    
    print(f"Cell size: {cell_size} px")
    print(f"Hex size (center to vertex): {size:.1f} px")
    print(f"Hex width (√3 × size): {SQRT3 * size:.2f} px")
    print(f"Hex height (2 × size): {2 * size:.2f} px")
    
    # Создаём изображение
    num_cols = 3
    num_rows = 3
    
    # Рассчитываем размер изображения
    hex_width = SQRT3 * size
    hex_height = 2 * size
    
    img_width = int(hex_width * num_cols + hex_width)
    img_height = int(hex_height * num_rows + hex_height)
    
    print(f"\nImage size: {img_width} x {img_height} px")
    
    img = np.full((img_height, img_width), 255, dtype=np.uint8)
    
    # Precompute masks
    _, sector_masks, core_mask, half = _precompute_hex_mask(size)
    
    print(f"Mask grid size: {sector_masks.shape[1]} x {sector_masks.shape[2]}")
    print(f"Mask half: {half}")
    
    # Рисуем гексагоны
    offset_x = hex_width / 2
    offset_y = size
    
    glyphs = []
    for row in range(num_rows):
        for col in range(num_cols):
            # Простой паттерн секторов
            sectors = (0, 1, 2, 0, 1, 2)
            core_state = 0
            glyphs.append((sectors, core_state))
    
    glyph_idx = 0
    for row in range(num_rows):
        for col in range(num_cols):
            x, y = hex_to_pixel(col, row, size)
            cx = int(x + offset_x)
            cy = int(y + offset_y)
            
            print(f"\nRow {row}, Col {col}:")
            print(f"  hex_to_pixel: ({x:.2f}, {y:.2f})")
            print(f"  Center: ({cx}, {cy})")
            
            sectors, core_state = glyphs[glyph_idx]
            _draw_hex_fast(img, cx, cy, size, sectors, core_state,
                          sector_masks, core_mask, half)
            glyph_idx += 1
    
    # Сохраняем
    pil_img = Image.fromarray(img, mode='L')
    output_path = Path(__file__).parent / "test_simple_grid.png"
    pil_img.save(output_path)
    
    print(f"\n✓ Изображение сохранено: {output_path}")
    print(f"\nПроверьте:")
    print(f"  1. Гексагоны ориентированы вершиной вверх")
    print(f"  2. Гексагоны НЕ наползают друг на друга")
    print(f"  3. Между гексагонами есть зазоры")
    
    return True


def test_spacing_calculation():
    """Проверяем расчёт spacing"""
    print("\n" + "=" * 60)
    print("Тест: Расчёт spacing")
    print("=" * 60)
    
    from hexarchive.geometry import hex_to_pixel, SQRT3
    
    size = 10.0
    
    # Тестируем несколько позиций
    positions = [
        (0, 0), (1, 0), (2, 0),  # Row 0
        (0, 1), (1, 1), (2, 1),  # Row 1
    ]
    
    print("\nПозиции центров гексагонов:")
    for col, row in positions:
        x, y = hex_to_pixel(col, row, size)
        print(f"  ({col}, {row}): ({x:.2f}, {y:.2f})")
    
    # Проверяем расстояния
    print("\nРасстояния между центрами:")
    
    # Горизонтально (row=0)
    x0, _ = hex_to_pixel(0, 0, size)
    x1, _ = hex_to_pixel(1, 0, size)
    h_dist = x1 - x0
    print(f"  Горизонтально (0,0)→(1,0): {h_dist:.2f} px")
    print(f"  Ожидалось (√3 × size): {SQRT3 * size:.2f} px")
    
    # Вертикально (col=0)
    _, y0 = hex_to_pixel(0, 0, size)
    _, y1 = hex_to_pixel(0, 1, size)
    v_dist = y1 - y0
    print(f"  Вертикально (0,0)→(0,1): {v_dist:.2f} px")
    print(f"  Ожидалось (1.5 × size): {1.5 * size:.2f} px")
    
    # Проверяем что гексагоны не перекрываются
    hex_width = SQRT3 * size
    hex_height = 2 * size
    
    print(f"\nРазмеры гексагона:")
    print(f"  Ширина: {hex_width:.2f} px")
    print(f"  Высота: {hex_height:.2f} px")
    
    print(f"\nЗазоры:")
    print(f"  Горизонтальный: {h_dist - hex_width:.2f} px")
    print(f"  Вертикальный: {v_dist - hex_height:.2f} px")
    
    # Для pointy-top гексагонов в сотовой структуре зазоры должны быть = 0
    # (гексагоны касаются друг друга)
    
    return True


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("HexArchive - Тест геометрии (простой)")
    print("=" * 60 + "\n")
    
    test_simple_grid()
    test_spacing_calculation()
    
    print("\n" + "=" * 60)
    print("✅ Тесты завершены")
    print("=" * 60 + "\n")
