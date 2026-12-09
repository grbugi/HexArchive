import { useEffect, useRef } from 'react'

interface HexGridProps {
  cols?: number
  rows?: number
  size?: number
  animated?: boolean
}

export function HexGrid({ cols = 8, rows = 5, size = 20, animated = false }: HexGridProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const ctx = canvas.getContext('2d')
    if (!ctx) return

    const sqrt3 = Math.sqrt(3)
    const width = sqrt3 * size * cols + sqrt3 * size
    const height = size * 1.5 * rows + size * 2

    canvas.width = width
    canvas.height = height

    let frame = 0
    let animId: number

    function draw() {
      if (!ctx) return
      ctx.clearRect(0, 0, width, height)

      for (let row = 0; row < rows; row++) {
        for (let col = 0; col < cols; col++) {
          const x = sqrt3 * size * (col + 0.5 * (row & 1)) + sqrt3 * size / 2
          const y = size * 1.5 * row + size

          // Calculate opacity based on animation
          let alpha = 0.15
          if (animated) {
            const wave = Math.sin((frame * 0.02) + col * 0.3 + row * 0.5)
            alpha = 0.08 + 0.12 * (wave * 0.5 + 0.5)
          }

          // Draw hexagon
          ctx.beginPath()
          for (let i = 0; i < 6; i++) {
            const angle = (Math.PI / 3) * i - Math.PI / 2
            const vx = x + size * 0.9 * Math.cos(angle)
            const vy = y + size * 0.9 * Math.sin(angle)
            if (i === 0) ctx.moveTo(vx, vy)
            else ctx.lineTo(vx, vy)
          }
          ctx.closePath()

          // Fill with varying darkness
          const darkness = animated 
            ? Math.sin((frame * 0.015) + col * 0.5 - row * 0.3) * 0.5 + 0.5
            : (col + row) % 3 === 0 ? 0.3 : (col + row) % 3 === 1 ? 0.1 : 0.05

          ctx.fillStyle = `rgba(16, 185, 129, ${alpha + darkness * 0.1})`
          ctx.fill()
          ctx.strokeStyle = `rgba(16, 185, 129, ${alpha})`
          ctx.lineWidth = 0.5
          ctx.stroke()
        }
      }

      if (animated) {
        frame++
        animId = requestAnimationFrame(draw)
      }
    }

    draw()

    return () => {
      if (animId) cancelAnimationFrame(animId)
    }
  }, [cols, rows, size, animated])

  return (
    <canvas
      ref={canvasRef}
      className="w-full h-full"
      style={{ imageRendering: 'auto' }}
    />
  )
}
