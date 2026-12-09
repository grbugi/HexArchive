#!/usr/bin/env python3
"""
Диагностика ориентации гексагонов
"""

import sys
import numpy as np
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))

def diagnose_hex_orientation():
    """Диагностика ориентации одного гексагона"""
    print("=" * 60)
    print("Диагностика ориентации гексагона")
    print("=" * 60)
    
    from hexarchive.geometry import get_hex_vertices
    
    size = 50.0
    cx, cy = 100, 100
    
    vertices = get_hex_vertices(cx, cy, size)
    
    print(f"\nРазмер гексагона: {size}")
    print(f"Центр: ({cx}, {cy})")
    print(f"\nВершины:")
    
    for i, (x, y) in enumerate(vertices):
        angle = np.degrees(np.arctan2(y - cy, x - cx))
        print(f"  V{i}: ({x:.1f}, {y:.1f}) - угол: {angle:.1f}°")
    
    # Определяем ориентацию
    top_vertex = vertices[0]
    bottom_vertex = vertices[3]
    
    print(f"\nВерхняя вершина (V0): Y = {top_vertex[1]:.1f}")
    print(f"Нижняя вершина (V3): Y = {bottom_vertex[1]:.1f}")
    
    # Для pointy-top: V0 должна быть сверху (минимальный Y)
    is_pointy_top = top_vertex[1] < bottom_vertex[1]
    
    print(f"\nОриентация: {'POINTY-TOP (вершина вверх)' if is_pointy_top else 'FLAT-TOP (грань вверх)'}")
    
    # Рисуем гексагон
    img_size = 200
    img = np.full((img_size, img_size), 255, dtype=np.uint8)
    
    # Рисуем вершины
    for i, (x, y) in enumerate(vertices):
        x_int, y_int = int(x), int(y)
        if 0 <= x_int < img_size and 0 <= y_int < img_size:
            img[y_int-2:y_int+3, x_int-2:x_int+3] = 0  # Чёрный квадрат
    
    # Рисуем линии между вершинами
    for i in range(6):
        x1, y1 = int(vertices[i][0]), int(vertices[i][1])
        x2, y2 = int(vertices[(i+1)%6][0]), int(vertices[(i+1)%6][1])
        
        # Простая линия Брезенхэма
        dx = abs(x2 - x1)
        dy = abs(y2 - y1)
        sx = 1 if x1 < x2 else -1
        sy = 1 if y1 < y2 else -1
        err = dx - dy
        
        while True:
            if 0 <= x1 < img_size and 0 <= y1 < img_size:
                img[y1, x1] = 0
            if x1 == x2 and y1 == y2:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x1 += sx
            if e2 < dx:
                err += dx
                y1 += sy
    
    # Сохраняем
    pil_img = Image.fromarray(img, mode='L')
    output_path = Path(__file__).parent / "hex_orientation_diagnostic.png"
    pil_img.save(output_path)
    
    print(f"\n✓ Диагностическое изображение сохранено: {output_path}")
    print(f"  Откройте файл и проверьте ориентацию")
    
    return is_pointy_top


def diagnose_spacing():
    """Диагностика spacing между гексагонами"""
    print("\n" + "=" * 60)
    print("Диагностика spacing между гексагонами")
    print("=" * 60)
    
    from hexarchive.geometry import hex_to_pixel, SQRT3
    
    size = 10.0
    
    print(f"\nРазмер гексагона (size): {size}")
    print(f"Ширина гексагона (√3 × size): {SQRT3 * size:.2f}")
    print(f"Высота гексагона (2 × size): {2 * size:.2f}")
    
    # Тестируем позиции
    positions = [(0, 0), (1, 0), (0, 1), (1, 1)]
    
    print(f"\nПозиции центров:")
    centers = []
    for col, row in positions:
        x, y = hex_to_pixel(col, row, size)
        centers.append((col, row, x, y))
        print(f"  ({col}, {row}): ({x:.2f}, {y:.2f})")
    
    # Проверяем расстояния
    print(f"\nРасстояния между центрами:")
    
    # Горизонтально
    x0, y0 = centers[0][2], centers[0][3]
    x1, y1 = centers[1][2], centers[1][3]
    h_dist = np.sqrt((x1 - x0)**2 + (y1 - y0)**2)
    print(f"  (0,0) → (1,0): {h_dist:.2f} px")
    print(f"  Ожидалось для pointy-top: {SQRT3 * size:.2f} px")
    
    # Вертикально
    x2, y2 = centers[2][2], centers[2][3]
    v_dist = np.sqrt((x2 - x0)**2 + (y2 - y0)**2)
    print(f"  (0,0) → (0,1): {v_dist:.2f} px")
    print(f"  Ожидалось для pointy-top: {1.5 * size:.2f} px")
    
    # Проверяем перекрытие
    hex_width = SQRT3 * size
    hex_height = 2 * size
    
    print(f"\nПроверка перекрытия:")
    print(f"  Горизонтальное расстояние: {h_dist:.2f} px")
    print(f"  Ширина гексагона: {hex_width:.2f} px")
    print(f"  Зазор: {h_dist - hex_width:.2f} px")
    
    print(f"  Вертикальное расстояние: {v_dist:.2f} px")
    print(f"  Высота гексагона: {hex_height:.2f} px")
    print(f"  Зазор: {v_dist - hex_height:.2f} px")
    
    if h_dist < hex_width or v_dist < hex_height:
        print(f"\n  ❌ ОБНАРУЖЕНО ПЕРЕКРЫТИЕ!")
        return False
    else:
        print(f"\n  ✓ Перекрытия нет")
        return True


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("HexArchive - Диагностика геометрии")
    print("=" * 60)
    
    is_pointy = diagnose_hex_orientation()
    no_overlap = diagnose_spacing()
    
    print("\n" + "=" * 60)
    print("Результаты диагностики:")
    print("=" * 60)
    print(f"Ориентация: {'✓ POINTY-TOP' if is_pointy else '✗ FLAT-TOP'}")
    print(f"Перекрытие: {'✓ Нет' if no_overlap else '✗ Есть'}")
    print("=" * 60)
