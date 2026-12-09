#!/usr/bin/env python3
"""
Тест для проверки геометрии гексагонов
"""

import sys
import numpy as np
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

def test_hex_geometry():
    """Проверка геометрии pointy-top гексагона"""
    print("=" * 60)
    print("Тест геометрии гексагона")
    print("=" * 60)
    
    from hexarchive.geometry import get_hex_vertices, hex_to_pixel
    from hexarchive.geometry import SQRT3
    
    size = 10.0
    
    # Тест 1: Проверка вершин
    print("\n1. Проверка вершин (size=10):")
    vertices = get_hex_vertices(0, 0, size)
    
    print("Вершины:")
    for i, (x, y) in enumerate(vertices):
        print(f"  V{i}: ({x:6.2f}, {y:6.2f})")
    
    # Для pointy-top первая вершина должна быть сверху (минимальный Y)
    top_vertex_y = vertices[0][1]
    is_top = all(top_vertex_y <= v[1] for v in vertices)
    
    print(f"\nВершина 0 сверху (минимальный Y): {is_top}")
    print(f"Y вершины 0: {top_vertex_y:.2f}")
    
    # Проверка углов
    print("\nОжидаемые углы для pointy-top:")
    expected_angles = [-90, -30, 30, 90, 150, 210]
    for i, (x, y) in enumerate(vertices):
        angle = np.degrees(np.arctan2(y, x))
        print(f"  V{i}: угол = {angle:6.2f}° (ожидалось {expected_angles[i]:6.2f}°)")
    
    # Тест 2: Проверка spacing
    print("\n2. Проверка spacing между гексагонами:")
    
    # Горизонтальный шаг (соседние гексагоны в одной строке)
    x0, y0 = hex_to_pixel(0, 0, size)
    x1, y1 = hex_to_pixel(1, 0, size)
    h_spacing = x1 - x0
    
    expected_h_spacing = SQRT3 * size
    print(f"Горизонтальный шаг: {h_spacing:.2f} (ожидалось {expected_h_spacing:.2f})")
    
    # Вертикальный шаг (соседние строки)
    x2, y2 = hex_to_pixel(0, 1, size)
    v_spacing = y2 - y0
    
    expected_v_spacing = 1.5 * size
    print(f"Вертикальный шаг: {v_spacing:.2f} (ожидалось {expected_v_spacing:.2f})")
    
    # Тест 3: Размеры гексагона
    print("\n3. Размеры гексагона:")
    width = SQRT3 * size
    height = 2 * size
    print(f"Ширина (√3 × size): {width:.2f}")
    print(f"Высота (2 × size): {height:.2f}")
    
    # Проверка что гексагоны не перекрываются
    print("\n4. Проверка перекрытия:")
    
    # Расстояние между центрами соседних гексагонов
    # Горизонтально: должно быть >= width
    # Вертикально: должно быть >= height
    
    h_gap = h_spacing - width
    v_gap = v_spacing - height
    
    print(f"Горизонтальный зазор: {h_gap:.2f} (должен быть >= 0)")
    print(f"Вертикальный зазор: {v_gap:.2f} (должен быть >= 0)")
    
    # Для pointy-top гексагонов в сотовой структуре:
    # Горизонтальный шаг = √3 × size (гексагоны касаются)
    # Вертикальный шаг = 1.5 × size (гексагоны касаются)
    
    # Проверка что вершина одного гексагона входит в впадину другого
    print("\n5. Проверка сотовой структуры:")
    
    # Для row=0, col=0 и row=1, col=0
    # Второй гексагон должен быть смещён вправо на половину ширины
    x_r1c0, y_r1c0 = hex_to_pixel(0, 1, size)
    x_r1c1, y_r1c1 = hex_to_pixel(1, 1, size)
    
    print(f"Row 0, Col 0: ({x0:.2f}, {y0:.2f})")
    print(f"Row 1, Col 0: ({x_r1c0:.2f}, {y_r1c0:.2f})")
    print(f"Row 1, Col 1: ({x_r1c1:.2f}, {y_r1c1:.2f})")
    
    # Смещение нечётных строк
    offset = x_r1c0 - x0
    expected_offset = (SQRT3 * size) / 2
    
    print(f"\nСмещение нечётных строк: {offset:.2f} (ожидалось {expected_offset:.2f})")
    
    # Итоговая проверка
    print("\n" + "=" * 60)
    print("Результаты:")
    print("=" * 60)
    
    checks = [
        ("Вершина 0 сверху", is_top),
        ("Горизонтальный шаг корректен", abs(h_spacing - expected_h_spacing) < 0.01),
        ("Вертикальный шаг корректен", abs(v_spacing - expected_v_spacing) < 0.01),
        ("Смещение нечётных строк корректно", abs(offset - expected_offset) < 0.01),
    ]
    
    all_passed = True
    for name, passed in checks:
        status = "✓" if passed else "✗"
        print(f"{status} {name}")
        if not passed:
            all_passed = False
    
    return all_passed


def test_visual_hex():
    """Визуальный тест - рисуем один гексагон"""
    print("\n" + "=" * 60)
    print("Визуальный тест гексагона")
    print("=" * 60)
    
    from hexarchive.render import _precompute_hex_mask
    from PIL import Image
    
    size = 20.0
    hex_mask, sector_masks, core_mask, half = _precompute_hex_mask(size)
    
    # Создаём изображение
    grid_size = int(size * 2.5) + 2
    img = np.full((grid_size, grid_size), 255, dtype=np.uint8)
    
    # Рисуем гексагон
    center = grid_size // 2
    
    # Рисуем секторы разными цветами
    colors = [200, 150, 100, 50, 100, 150]  # Разные оттенки серого
    
    for i in range(6):
        mask = sector_masks[i]
        y_offset = center - half
        x_offset = center - half
        
        for y in range(mask.shape[0]):
            for x in range(mask.shape[1]):
                if mask[y, x]:
                    img[y + y_offset, x + x_offset] = colors[i]
    
    # Рисуем ядро
    core_y_offset = center - half
    core_x_offset = center - half
    for y in range(core_mask.shape[0]):
        for x in range(core_mask.shape[1]):
            if core_mask[y, x]:
                img[y + core_y_offset, x + core_x_offset] = 0  # Чёрное ядро
    
    # Сохраняем
    pil_img = Image.fromarray(img, mode='L')
    output_path = Path(__file__).parent / "test_hex_visual.png"
    pil_img.save(output_path)
    
    print(f"✓ Визуальный тест сохранён: {output_path}")
    print(f"  Откройте файл и проверьте:")
    print(f"  - Гексагон ориентирован вершиной вверх")
    print(f"  - 6 секторов разделены правильно")
    print(f"  - Ядро в центре")
    
    return True


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("HexArchive - Тест геометрии")
    print("=" * 60 + "\n")
    
    geometry_ok = test_hex_geometry()
    visual_ok = test_visual_hex()
    
    print("\n" + "=" * 60)
    if geometry_ok and visual_ok:
        print("✅ Все тесты пройдены!")
    else:
        print("❌ Некоторые тесты не пройдены")
    print("=" * 60 + "\n")
    
    sys.exit(0 if geometry_ok and visual_ok else 1)
