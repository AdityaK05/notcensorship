import { type RefObject, useEffect, useRef } from 'react'

const STRANDS = 7

/** Loose strands that drift when idle and swell with each token the model sends. */
export function Signal({ energy, className }: { energy: RefObject<number>; className: string }) {
  const canvas = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    const element = canvas.current!
    const context = element.getContext('2d')!
    const still = window.matchMedia('(prefers-reduced-motion: reduce)')
    let frame = 0
    let level = 0
    let phase = 0
    let pointer = 0.5
    let color = ''

    const resize = () => {
      const ratio = window.devicePixelRatio || 1
      element.width = element.clientWidth * ratio
      element.height = element.clientHeight * ratio
      context.setTransform(ratio, 0, 0, ratio, 0, 0)
      color = getComputedStyle(element).color
      draw()
    }

    function draw() {
      const width = element.clientWidth
      const height = element.clientHeight
      context.clearRect(0, 0, width, height)
      context.strokeStyle = color
      context.lineWidth = 1.25
      for (let strand = 0; strand < STRANDS; strand++) {
        const offset = strand / (STRANDS - 1)
        context.globalAlpha = 0.16 + 0.55 * (1 - Math.abs(offset - 0.5) * 2)
        context.beginPath()
        for (let x = 0; x <= width; x += 6) {
          const t = x / width
          // Tied at the left edge, free at the right.
          const reach = Math.pow(t, 1.4) * height * (0.2 + level * 0.28)
          const wave =
            Math.sin(t * (5 + strand * 0.7) - phase * (1 + offset) + strand) * 0.7 +
            Math.sin(t * 11 + phase * 0.6 + strand * 2 + pointer * 3) * 0.3
          const y = height / 2 + wave * reach + (offset - 0.5) * height * 0.5 * t * t
          if (x === 0) context.moveTo(x, y)
          else context.lineTo(x, y)
        }
        context.stroke()
      }
      context.globalAlpha = 1
    }

    const tick = () => {
      const target = energy.current
      level += (target - level) * 0.12
      energy.current = target * 0.93
      phase += 0.008 + level * 0.09
      draw()
      frame = requestAnimationFrame(tick)
    }

    const run = () => {
      cancelAnimationFrame(frame)
      if (still.matches) draw()
      else frame = requestAnimationFrame(tick)
    }
    const move = (event: PointerEvent) => {
      pointer = event.clientX / window.innerWidth
    }

    const observer = new ResizeObserver(resize)
    observer.observe(element)
    still.addEventListener('change', run)
    window.addEventListener('pointermove', move)
    resize()
    run()
    return () => {
      cancelAnimationFrame(frame)
      observer.disconnect()
      still.removeEventListener('change', run)
      window.removeEventListener('pointermove', move)
    }
  }, [energy])

  return <canvas ref={canvas} className={className} aria-hidden="true" />
}
