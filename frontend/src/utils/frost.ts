export type FrostMode = 'full' | 'frame' | 'off'
export type UiTheme = 'claude' | 'parchment' | 'graphite' | 'ocean'

interface FrostPalette {
  hazeRgb: string
  hazeAlpha0: number
  hazeAlpha1: number
  speckRgb: string
  speckAlphaScale: number
  fernRgb: string
  fernAlphaScale: number
  rimRgb: string
  rimAlpha: number
}

const FROST_PALETTES: Record<UiTheme, FrostPalette> = {
  claude: {
    hazeRgb: '245,230,216',
    hazeAlpha0: 0.12,
    hazeAlpha1: 0.045,
    speckRgb: '252,245,237',
    speckAlphaScale: 1,
    fernRgb: '247,237,226',
    fernAlphaScale: 1,
    rimRgb: '238,184,156',
    rimAlpha: 0.4,
  },
  parchment: {
    hazeRgb: '110,136,168',
    hazeAlpha0: 0.13,
    hazeAlpha1: 0.05,
    speckRgb: '78,104,138',
    speckAlphaScale: 0.85,
    fernRgb: '68,94,128',
    fernAlphaScale: 1,
    rimRgb: '140,118,96',
    rimAlpha: 0.36,
  },
  graphite: {
    hazeRgb: '192,232,218',
    hazeAlpha0: 0.11,
    hazeAlpha1: 0.04,
    speckRgb: '226,245,238',
    speckAlphaScale: 1,
    fernRgb: '214,240,228',
    fernAlphaScale: 1,
    rimRgb: '161,222,192',
    rimAlpha: 0.38,
  },
  ocean: {
    hazeRgb: '196,224,255',
    hazeAlpha0: 0.13,
    hazeAlpha1: 0.05,
    speckRgb: '230,242,255',
    speckAlphaScale: 1,
    fernRgb: '226,240,255',
    fernAlphaScale: 1,
    rimRgb: '235,246,255',
    rimAlpha: 0.42,
  },
}

interface SpeckPoint {
  x: number
  y: number
  d: number
  baseAlpha: number
  size: number
}

interface FernStem {
  seed: number
  x: number
  y: number
  a: number
  len: number
  near: number
  baseAlpha: number
}

interface FrostEntry {
  kind: 'viewport' | 'osc-card' | 'card'
  wrap: HTMLDivElement
  cv: HTMLCanvasElement
  ctx: CanvasRenderingContext2D | null
  w: number
  h: number
  radii: [number, number, number, number]
  alphaMul: number
  drawRim: boolean
  grow: number
  lastSig: string
}

export interface AmpScopeFrostController {
  setMode: (mode: FrostMode) => void
  setTheme: (theme: UiTheme) => void
  sync: (immediate?: boolean) => void
  destroy: () => void
}

const MAX_CACHE = 24
const MAX_HOST_COUNT = 36
const VIEWPORT_LAYER_ID = 'ampscope-viewport-frost'
const LAYER_CLASS = 'ampscope-frost-layer'

const speckCache = new Map<string, SpeckPoint[]>()
const fernCache = new Map<string, FernStem[]>()

function clamp01(v: number): number {
  return Math.max(0, Math.min(1, Number.isFinite(v) ? v : 0))
}

function mulberry32(seed: number): () => number {
  let a = seed | 0
  return () => {
    a = (a + 1831565813) | 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t ^= t + Math.imul(t ^ (t >>> 7), 61 | t)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

function lruGet<T>(map: Map<string, T>, key: string): T | undefined {
  const val = map.get(key)
  if (val !== undefined) {
    map.delete(key)
    map.set(key, val)
  }
  return val
}

function lruSet<T>(map: Map<string, T>, key: string, val: T): void {
  if (map.size >= MAX_CACHE) {
    const oldest = map.keys().next().value
    if (oldest !== undefined) {
      map.delete(oldest)
    }
  }
  map.set(key, val)
}

function getCornerGeometry(
  seed: number,
  scale: number,
  cornerR: number,
): { specks: SpeckPoint[]; ferns: FernStem[] } {
  const baseKey = `${seed}:${scale.toFixed(3)}`
  let specks = lruGet(speckCache, baseKey)
  if (!specks) {
    const reach = 175 * scale
    const rnd = mulberry32(seed)
    const count = Math.round(1300 * scale)
    specks = []
    for (let i = 0; i < count; i += 1) {
      const m = Math.pow(rnd(), 1.7) * reach
      const ang = (rnd() * Math.PI) / 2
      const p = rnd()
      const big = rnd() < 0.08
      specks.push({
        x: Math.cos(ang) * m,
        y: Math.sin(ang) * m,
        d: m,
        baseAlpha: 0.05 + p * 0.3,
        size: big ? 1.4 : 0.8,
      })
    }
    lruSet(speckCache, baseKey, specks)
  }

  const fernKey = `${baseKey}:${cornerR.toFixed(1)}`
  let ferns = lruGet(fernCache, fernKey)
  if (!ferns) {
    const rnd = mulberry32(seed + 99)
    const rawStems: Array<{ x: number; y: number; a: number; d: number }> = []
    const maxX = 150 * scale
    const maxY = 84 * scale + 12
    for (let x = cornerR - 2; x < maxX; x += 9 + rnd() * 7) {
      rawStems.push({ x, y: 0, a: Math.PI / 2 + (rnd() - 0.5) * 0.9, d: x })
    }
    for (let y = cornerR - 2; y < maxY; y += 9 + rnd() * 7) {
      rawStems.push({ x: 0, y, a: (rnd() - 0.5) * 0.9, d: y * 1.7 })
    }
    for (let k = 0; k < 2; k += 1) {
      const ang = Math.PI + ((k + 0.5) / 2) * (Math.PI / 2)
      rawStems.push({
        x: cornerR + Math.cos(ang) * cornerR,
        y: cornerR + Math.sin(ang) * cornerR,
        a: ang + Math.PI + (rnd() - 0.5) * 0.4,
        d: 30 * scale,
      })
    }
    ferns = rawStems.map((st, idx) => {
      const near = 1 - clamp01(st.d / maxX)
      const len =
        (5 + 24 * Math.pow(near, 1.3)) * Math.pow(scale, 0.5) * (0.6 + rnd() * 0.7)
      return {
        seed: seed * 13 + idx * 101,
        x: st.x,
        y: st.y,
        a: st.a,
        len,
        near,
        baseAlpha: 0.1 + 0.3 * near,
      }
    })
    lruSet(fernCache, fernKey, ferns)
  }

  return { specks, ferns }
}

function drawFern(
  ctx: CanvasRenderingContext2D,
  seed: number,
  x: number,
  y: number,
  angle: number,
  len: number,
  depth: number,
  alpha: number,
  progress: number,
): void {
  if (progress <= 0 || len < 2.5) return
  const rnd = mulberry32(seed)
  const steps = Math.max(3, Math.round(len / 4.5))
  const stepLen = len / steps
  let curX = x
  let curY = y
  let curA = angle

  for (let s = 1; s <= steps; s += 1) {
    curA += (rnd() - 0.5) * 0.16
    const t = s / steps
    const tPrev = (s - 1) / steps
    const r1 = rnd()
    const r2 = rnd()
    const nextX = curX + Math.cos(curA) * stepLen
    const nextY = curY + Math.sin(curA) * stepLen

    if (tPrev < progress) {
      const segP = clamp01((progress - tPrev) * steps)
      ctx.globalAlpha = clamp01(alpha * (1 - t * 0.7))
      ctx.lineWidth = Math.max(0.45, (1.05 - depth * 0.28) * (1 - t * 0.45))
      ctx.beginPath()
      ctx.moveTo(curX, curY)
      ctx.lineTo(curX + (nextX - curX) * segP, curY + (nextY - curY) * segP)
      ctx.stroke()

      if ((depth < 1 || (depth < 2 && len > 13)) && s < steps && segP >= 1) {
        const subLen = len * 0.36 * (1 - t * 0.8) * (0.7 + r1 * 0.6)
        const subProg = clamp01(((progress - t) / (1 - t + 0.001)) * 1.15)
        const subSeed = (seed * 31 + s * 7) % 2147483000
        drawFern(
          ctx,
          subSeed + 1,
          nextX,
          nextY,
          curA + 0.95,
          subLen,
          depth + 1,
          alpha * 0.8,
          subProg,
        )
        drawFern(
          ctx,
          subSeed + 2,
          nextX,
          nextY,
          curA - 0.95,
          subLen * (0.6 + r2 * 0.6),
          depth + 1,
          alpha * 0.8,
          subProg,
        )
      }
    }
    curX = nextX
    curY = nextY
  }
}

function drawCornerFrost(
  ctx: CanvasRenderingContext2D,
  originX: number,
  originY: number,
  sx: number,
  sy: number,
  scale: number,
  seed: number,
  grow: number,
  cornerRadius: number,
  palette: FrostPalette,
  alphaMul = 1,
  drawRim = true,
): void {
  const reach = 175 * scale * (0.25 + 0.75 * grow)
  if (reach <= 1 || alphaMul <= 0.002) return
  const cr = Math.max(1, Math.min(cornerRadius, reach))
  const geom = getCornerGeometry(seed, scale, cr)

  ctx.save()
  ctx.translate(originX, originY)
  ctx.scale(sx, sy)

  // 1. Soft radial frost haze
  const haze = ctx.createRadialGradient(0, 0, 0, 0, 0, reach)
  haze.addColorStop(0, `rgba(${palette.hazeRgb},${(palette.hazeAlpha0 * grow * alphaMul).toFixed(4)})`)
  haze.addColorStop(
    0.45,
    `rgba(${palette.hazeRgb},${(palette.hazeAlpha1 * grow * alphaMul).toFixed(4)})`,
  )
  haze.addColorStop(1, `rgba(${palette.hazeRgb},0)`)
  ctx.fillStyle = haze
  ctx.fillRect(0, 0, reach, reach)

  // 2. 8-bucket quantized ice specks
  const speckMaxA = 0.35 * palette.speckAlphaScale * grow * alphaMul
  if (speckMaxA > 0.002) {
    const buckets: SpeckPoint[][] = [[], [], [], [], [], [], [], []]
    for (let i = 0; i < geom.specks.length; i += 1) {
      const sp = geom.specks[i]
      if (!sp || sp.d > reach) continue
      const norm = ((1 - sp.d / reach) * sp.baseAlpha * palette.speckAlphaScale * grow * alphaMul) / speckMaxA
      const bIdx = Math.max(0, Math.min(7, Math.floor(norm * 8)))
      buckets[bIdx]?.push(sp)
    }
    ctx.fillStyle = `rgb(${palette.speckRgb})`
    for (let b = 0; b < 8; b += 1) {
      const list = buckets[b]
      if (!list || list.length === 0) continue
      ctx.globalAlpha = clamp01(((b + 0.5) / 8) * speckMaxA)
      for (let i = 0; i < list.length; i += 1) {
        const sp = list[i]
        if (sp) ctx.fillRect(sp.x, sp.y, sp.size, sp.size)
      }
    }
  }

  // 3. Recursive dendritic fern crystals
  ctx.strokeStyle = `rgb(${palette.fernRgb})`
  for (let i = 0; i < geom.ferns.length; i += 1) {
    const f = geom.ferns[i]
    if (!f) continue
    const prog = clamp01(grow * 1.7 - (1 - f.near) * 0.7)
    drawFern(
      ctx,
      f.seed,
      f.x,
      f.y,
      f.a,
      f.len,
      0,
      f.baseAlpha * palette.fernAlphaScale * alphaMul,
      prog,
    )
  }

  // 4. Crisp 1px icy corner rim arc
  if (drawRim) {
    ctx.globalAlpha = 1
    const rimGrad = ctx.createRadialGradient(0, 0, 0, 0, 0, reach * 0.9)
    rimGrad.addColorStop(0, `rgba(${palette.rimRgb},${(palette.rimAlpha * grow * alphaMul).toFixed(4)})`)
    rimGrad.addColorStop(1, `rgba(${palette.rimRgb},0)`)
    ctx.strokeStyle = rimGrad
    ctx.lineWidth = 1
    ctx.beginPath()
    ctx.moveTo(reach, 0.5)
    ctx.lineTo(cr, 0.5)
    ctx.arc(cr, cr, Math.max(0.5, cr - 0.5), -Math.PI / 2, Math.PI, true)
    ctx.lineTo(0.5, reach)
    ctx.stroke()
  }

  ctx.restore()
}

export function createAmpScopeFrostController(
  initialMode: FrostMode = 'full',
  initialTheme: UiTheme = 'claude',
): AmpScopeFrostController {
  let mode: FrostMode = initialMode
  let theme: UiTheme = initialTheme
  let destroyed = false
  let syncTimer = 0
  let lastSyncAt = 0
  let rafId = 0
  let lastTickMs = 0
  let hostRo: ResizeObserver | null = null
  let domMo: MutationObserver | null = null
  let viewportEntry: FrostEntry | null = null
  const hostEntries = new Map<HTMLElement, FrostEntry>()

  function prefersReducedMotion(): boolean {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
      return false
    }
    return window.matchMedia('(prefers-reduced-motion: reduce)').matches
  }

  function isHidden(): boolean {
    return typeof document !== 'undefined' && Boolean(document.hidden)
  }

  function cancelRaf(): void {
    if (rafId) {
      cancelAnimationFrame(rafId)
      rafId = 0
    }
    lastTickMs = 0
  }

  function cancelSyncTimer(): void {
    if (syncTimer) {
      window.clearTimeout(syncTimer)
      syncTimer = 0
    }
  }

  function parseRadius(cs: CSSStyleDeclaration | null, prop: keyof CSSStyleDeclaration, fallback: number): number {
    if (!cs) return fallback
    const val = parseFloat(String(cs[prop] || ''))
    return Number.isFinite(val) && val >= 0 ? val : fallback
  }

  function createLayerDom(isViewport: boolean): { wrap: HTMLDivElement; cv: HTMLCanvasElement } {
    const wrap = document.createElement('div')
    wrap.className = isViewport ? `${LAYER_CLASS} ampscope-viewport-frost` : LAYER_CLASS
    if (isViewport) wrap.id = VIEWPORT_LAYER_ID
    wrap.setAttribute('aria-hidden', 'true')
    const cv = document.createElement('canvas')
    cv.setAttribute('aria-hidden', 'true')
    wrap.appendChild(cv)
    return { wrap, cv }
  }

  function removeHostEntry(hostEl: HTMLElement): void {
    const entry = hostEntries.get(hostEl)
    if (!entry) return
    hostRo?.unobserve(hostEl)
    if (entry.ctx && entry.cv.width > 0 && entry.cv.height > 0) {
      entry.ctx.clearRect(0, 0, entry.cv.width, entry.cv.height)
    }
    entry.wrap.remove()
    hostEl.removeAttribute('data-ampscope-frost-host')
    hostEl.removeAttribute('data-ampscope-frost-rel')
    hostEntries.delete(hostEl)
  }

  function removeViewportEntry(): void {
    if (!viewportEntry) return
    if (viewportEntry.ctx && viewportEntry.cv.width > 0 && viewportEntry.cv.height > 0) {
      viewportEntry.ctx.clearRect(0, 0, viewportEntry.cv.width, viewportEntry.cv.height)
    }
    viewportEntry.wrap.remove()
    viewportEntry = null
  }

  function syncCanvasResolution(
    entry: FrostEntry,
    cssW: number,
    cssH: number,
    dpr: number,
  ): CanvasRenderingContext2D | null {
    const targetW = Math.max(1, Math.round(cssW * dpr))
    const targetH = Math.max(1, Math.round(cssH * dpr))
    if (entry.cv.width !== targetW || entry.cv.height !== targetH) {
      entry.cv.width = targetW
      entry.cv.height = targetH
    }
    const wPx = `${cssW}px`
    const hPx = `${cssH}px`
    if (entry.cv.style.width !== wPx) entry.cv.style.width = wPx
    if (entry.cv.style.height !== hPx) entry.cv.style.height = hPx
    if (!entry.ctx) {
      entry.ctx = entry.cv.getContext('2d')
    }
    if (!entry.ctx) return null
    entry.ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    return entry.ctx
  }

  function paintEntry(entry: FrostEntry, dpr: number): void {
    if (entry.w <= 0 || entry.h <= 0) return
    const g = clamp01(entry.grow)
    const palette = FROST_PALETTES[theme]
    const sig = `${theme}|${entry.w}|${entry.h}|${dpr}|${g.toFixed(3)}|${entry.kind}|${entry.radii.join(',')}|${entry.alphaMul}`
    if (entry.lastSig === sig) return
    const ctx = syncCanvasResolution(entry, entry.w, entry.h, dpr)
    if (!ctx) return
    entry.lastSig = sig
    ctx.clearRect(0, 0, entry.w, entry.h)
    if (g < 0.01) return

    const w = entry.w
    const h = entry.h

    if (entry.kind === 'viewport') {
      const minDim = Math.max(240, Math.min(w, h))
      drawCornerFrost(ctx, 0, 0, 1, 1, Math.min(1.15, minDim / 520), 11, g, 0, palette, 0.9, false)
      drawCornerFrost(ctx, w, 0, -1, 1, Math.min(1.18, minDim / 500), 17, g, 0, palette, 0.78, false)
      drawCornerFrost(ctx, 0, h, 1, -1, Math.min(1.08, minDim / 540), 29, g, 0, palette, 0.85, false)
      drawCornerFrost(ctx, w, h, -1, -1, Math.min(1.32, minDim / 460), 37, g, 0, palette, 0.92, false)
      return
    }

    const k = Math.min(0.88, (w * 0.9) / 240)
    if (k <= 0.12) return
    const secondaryScale = 0.42 * k
    drawCornerFrost(
      ctx,
      w,
      0,
      -1,
      1,
      k,
      entry.kind === 'osc-card' ? 29 : 19,
      g,
      entry.radii[1],
      palette,
      entry.alphaMul,
      entry.drawRim,
    )
    drawCornerFrost(
      ctx,
      0,
      h,
      1,
      -1,
      secondaryScale,
      entry.kind === 'osc-card' ? 47 : 37,
      g,
      entry.radii[2],
      palette,
      entry.alphaMul,
      entry.drawRim,
    )
  }

  function stepAnim(now: number): void {
    rafId = 0
    if (destroyed || isHidden() || mode === 'off') return

    const dt = lastTickMs > 0 ? Math.min(0.05, Math.max(0, (now - lastTickMs) / 1000)) : 0.016
    lastTickMs = now
    const dpr = Math.min(2, window.devicePixelRatio || 1)
    const staticMode = prefersReducedMotion()
    let needNext = false

    const advance = (entry: FrostEntry | null) => {
      if (!entry) return
      if (staticMode) {
        entry.grow = 1
      } else {
        const diff = 1 - entry.grow
        if (Math.abs(diff) <= 0.004) {
          entry.grow = 1
        } else {
          entry.grow = clamp01(entry.grow + dt * 1.45)
          if (1 - entry.grow > 0.004) {
            needNext = true
          } else {
            entry.grow = 1
          }
        }
      }
      paintEntry(entry, dpr)
    }

    advance(viewportEntry)
    for (const entry of hostEntries.values()) {
      advance(entry)
    }

    if (needNext) {
      rafId = requestAnimationFrame(stepAnim)
    } else {
      lastTickMs = 0
    }
  }

  function kickRender(immediate = false): void {
    if (destroyed || mode === 'off') return
    const hidden = isHidden()
    const dpr = Math.min(2, window.devicePixelRatio || 1)
    const staticMode = prefersReducedMotion() || hidden

    if (immediate || staticMode) {
      if (viewportEntry) {
        if (staticMode) viewportEntry.grow = 1
        paintEntry(viewportEntry, dpr)
      }
      for (const entry of hostEntries.values()) {
        if (staticMode) entry.grow = 1
        paintEntry(entry, dpr)
      }
    }

    if (!staticMode && !hidden) {
      let needsAnim = Boolean(viewportEntry && viewportEntry.grow < 0.996)
      if (!needsAnim) {
        for (const entry of hostEntries.values()) {
          if (entry.grow < 0.996) {
            needsAnim = true
            break
          }
        }
      }
      if (needsAnim && !rafId) {
        rafId = requestAnimationFrame(stepAnim)
      }
    }
  }

  function collectTargets(): Array<{
    el: HTMLElement
    kind: 'osc-card' | 'card'
    w: number
    h: number
    alphaMul: number
    isStaticPos: boolean
    radii: [number, number, number, number]
  }> {
    if (mode !== 'full') return []

    const viewH = Math.max(0, Math.round(window.innerHeight || document.documentElement.clientHeight || 0))
    const nodes = document.querySelectorAll<HTMLElement>('.panel-card, .history-item')
    const measured: Array<{
      el: HTMLElement
      kind: 'osc-card' | 'card'
      w: number
      h: number
      score: number
      alphaMul: number
      isStaticPos: boolean
      radii: [number, number, number, number]
    }> = []

    nodes.forEach((el) => {
      if (!el.isConnected) return
      if (el.closest(`.${LAYER_CLASS}`) || el.closest('.osc-stage')) return

      const rect = el.getBoundingClientRect()
      const w = Math.round(rect.width)
      const h = Math.round(rect.height)
      if (w < 120 || h < 44) return

      const cs = getComputedStyle(el)
      if (cs.display === 'none' || cs.visibility === 'hidden') return

      const isOscPanel = el.classList.contains('osc-panel') || Boolean(el.querySelector('.osc-stage'))
      const isVisible = rect.bottom > -120 && rect.top < viewH + 120
      const radii: [number, number, number, number] = [
        parseRadius(cs, 'borderTopLeftRadius', 10),
        parseRadius(cs, 'borderTopRightRadius', 10),
        parseRadius(cs, 'borderBottomLeftRadius', 10),
        parseRadius(cs, 'borderBottomRightRadius', 10),
      ]

      measured.push({
        el,
        kind: isOscPanel ? 'osc-card' : 'card',
        w,
        h,
        score: (isOscPanel ? 85 : 80) + (isVisible ? 40 : 0),
        alphaMul: isOscPanel ? 0.68 : 0.86,
        isStaticPos: cs.position === 'static',
        radii,
      })
    })

    if (measured.length > MAX_HOST_COUNT) {
      measured.sort((a, b) => b.score - a.score)
      measured.length = MAX_HOST_COUNT
    }
    return measured
  }

  function ensureResizeObserver(): ResizeObserver | null {
    if (hostRo || typeof ResizeObserver !== 'function') return hostRo
    hostRo = new ResizeObserver(() => {
      if (!destroyed) scheduleSync(false)
    })
    return hostRo
  }

  function syncNow(): void {
    if (destroyed) return
    if (mode === 'off') {
      teardownLayers()
      return
    }

    const viewW = Math.max(0, Math.round(window.innerWidth || document.documentElement.clientWidth || 0))
    const viewH = Math.max(0, Math.round(window.innerHeight || document.documentElement.clientHeight || 0))
    const staticMode = prefersReducedMotion()

    if (viewW >= 240 && viewH >= 180) {
      if (!viewportEntry || !viewportEntry.wrap.isConnected) {
        removeViewportEntry()
        const dom = createLayerDom(true)
        document.body.appendChild(dom.wrap)
        viewportEntry = {
          kind: 'viewport',
          wrap: dom.wrap,
          cv: dom.cv,
          ctx: null,
          w: viewW,
          h: viewH,
          radii: [0, 0, 0, 0],
          alphaMul: 1,
          drawRim: false,
          grow: staticMode ? 1 : 0,
          lastSig: '',
        }
      } else {
        viewportEntry.w = viewW
        viewportEntry.h = viewH
      }
    } else {
      removeViewportEntry()
    }

    const targets = collectTargets()
    const keepSet = new Set(targets.map((t) => t.el))
    const ro = ensureResizeObserver()

    for (const hostEl of Array.from(hostEntries.keys())) {
      if (!keepSet.has(hostEl) || !hostEl.isConnected) {
        removeHostEntry(hostEl)
      }
    }

    for (const item of targets) {
      const el = item.el
      if (el.getAttribute('data-ampscope-frost-host') !== '1') {
        el.setAttribute('data-ampscope-frost-host', '1')
      }
      if (item.isStaticPos) {
        if (el.getAttribute('data-ampscope-frost-rel') !== '1') {
          el.setAttribute('data-ampscope-frost-rel', '1')
        }
      } else if (el.hasAttribute('data-ampscope-frost-rel')) {
        el.removeAttribute('data-ampscope-frost-rel')
      }

      let entry = hostEntries.get(el)
      if (!entry || !entry.wrap.isConnected) {
        if (entry) removeHostEntry(el)
        const dom = createLayerDom(false)
        el.appendChild(dom.wrap)
        ro?.observe(el)
        entry = {
          kind: item.kind,
          wrap: dom.wrap,
          cv: dom.cv,
          ctx: null,
          w: item.w,
          h: item.h,
          radii: item.radii,
          alphaMul: item.alphaMul,
          drawRim: true,
          grow: staticMode ? 1 : 0,
          lastSig: '',
        }
        hostEntries.set(el, entry)
      } else {
        entry.w = item.w
        entry.h = item.h
        entry.radii = item.radii
        entry.kind = item.kind
        entry.alphaMul = item.alphaMul
      }
    }

    lastSyncAt = Date.now()
    kickRender(true)
  }

  function scheduleSync(immediate = false): void {
    if (destroyed) return
    if (immediate) {
      cancelSyncTimer()
      syncNow()
      return
    }
    const now = Date.now()
    const elapsed = now - lastSyncAt
    if (elapsed >= 180) {
      cancelSyncTimer()
      syncNow()
      return
    }
    if (!syncTimer) {
      syncTimer = window.setTimeout(() => {
        syncTimer = 0
        syncNow()
      }, Math.max(40, 180 - elapsed))
    }
  }

  function teardownLayers(): void {
    cancelSyncTimer()
    cancelRaf()
    removeViewportEntry()
    for (const hostEl of Array.from(hostEntries.keys())) {
      removeHostEntry(hostEl)
    }
  }

  function onWindowResize(): void {
    if (!destroyed) scheduleSync(false)
  }

  function onVisibilityChange(): void {
    if (destroyed) return
    if (!document.hidden && mode !== 'off') {
      kickRender(true)
    } else {
      cancelRaf()
    }
  }

  function startObservers(): void {
    window.addEventListener('resize', onWindowResize, { passive: true })
    document.addEventListener('visibilitychange', onVisibilityChange)

    if (typeof MutationObserver === 'function') {
      domMo = new MutationObserver((mutations) => {
        if (destroyed || mode !== 'full') return
        for (const m of mutations) {
          if (m.type !== 'childList') continue
          const target = m.target as HTMLElement | null
          if (target?.closest?.(`.${LAYER_CLASS}`)) continue
          const hasRelevantNode = Array.from(m.addedNodes)
            .concat(Array.from(m.removedNodes))
            .some((node) => {
              if (!(node instanceof HTMLElement)) return false
              if (node.classList.contains(LAYER_CLASS)) return false
              return (
                node.classList.contains('panel-card') ||
                node.classList.contains('history-item') ||
                Boolean(node.querySelector('.panel-card, .history-item'))
              )
            })
          if (hasRelevantNode) {
            scheduleSync(false)
            return
          }
        }
      })
      domMo.observe(document.body, { childList: true, subtree: true })
    }
  }

  startObservers()
  scheduleSync(true)

  return {
    setMode(nextMode: FrostMode) {
      if (destroyed || mode === nextMode) return
      mode = nextMode
      if (mode === 'off') {
        teardownLayers()
      } else {
        scheduleSync(true)
      }
    },
    setTheme(nextTheme: UiTheme) {
      if (destroyed || theme === nextTheme) return
      theme = nextTheme
      if (viewportEntry) viewportEntry.lastSig = ''
      for (const entry of hostEntries.values()) entry.lastSig = ''
      if (mode !== 'off') {
        kickRender(true)
      }
    },
    sync(immediate = false) {
      scheduleSync(immediate)
    },
    destroy() {
      if (destroyed) return
      destroyed = true
      teardownLayers()
      window.removeEventListener('resize', onWindowResize)
      document.removeEventListener('visibilitychange', onVisibilityChange)
      hostRo?.disconnect()
      hostRo = null
      domMo?.disconnect()
      domMo = null
    },
  }
}
