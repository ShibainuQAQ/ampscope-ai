export type MascotId = 'clawd' | 'cat'
export type MascotReaction = 'work' | 'think' | 'success' | 'alert'
type BubbleKind = 'heart' | 'spark' | 'bang' | 'q' | 'z'
type PoseKind = 'idle' | 'walk' | 'wave' | 'happy' | 'surprise' | 'doze'

interface SpriteLayer {
  rows: string[]
  ox: number
  oy: number
}

interface PaletteMap {
  '#': string
  s: string
  o: string
  h: string
  heart: string
  spark: string
  warn: string
  z: string
}

interface ActorState {
  id: MascotId
  label: string
  x: number
  y: number
  vx: number
  vy: number
  facing: 1 | -1
  pose: PoseKind
  poseUntil: number
  bubble: BubbleKind | null
  bubbleUntil: number
  dragging: boolean
  stackedOn: MascotId | null
  patrolDir: 1 | -1
  patrolUntil: number
  blinkUntil: number
  nextBlinkAt: number
  twitchUntil: number
  nextTwitchAt: number
  el: HTMLDivElement
  cv: HTMLCanvasElement
  ctx: CanvasRenderingContext2D | null
}

export interface MascotStageController {
  react: (kind: MascotReaction) => void
  poke: (id?: MascotId) => void
  destroy: () => void
}

const PX = 3
const CANVAS_W = 84
const CANVAS_H = 72
const OX = 6
const OY = 11
const TICK_MS = 110
const DOZE_IDLE_MS = 20000

const PALETTES: Record<MascotId, PaletteMap> = {
  clawd: {
    '#': '#D97757',
    s: '#BF684C',
    o: '#141413',
    h: 'rgba(20, 20, 19, 0.24)',
    heart: '#E57368',
    spark: '#F2B84B',
    warn: '#E5534B',
    z: '#E59377',
  },
  cat: {
    '#': '#947FD6',
    s: '#735EB5',
    o: '#141413',
    h: 'rgba(20, 20, 19, 0.24)',
    heart: '#EF9AA6',
    spark: '#F2B84B',
    warn: '#E5534B',
    z: '#B6A7E6',
  },
}

const SHADOW_LAYER: SpriteLayer = {
  ox: 2,
  oy: 10,
  rows: ['hhhhhhhhhhhh'],
}

const CLAWD_BODY: Record<string, SpriteLayer> = {
  idle: {
    ox: 2,
    oy: 0,
    rows: [
      '############',
      '############',
      '##o######o##',
      '##o######o##',
      '############',
      '############',
      '############',
      '############',
    ],
  },
  blink: {
    ox: 2,
    oy: 0,
    rows: [
      '############',
      '############',
      '############',
      '#ss######ss#',
      '############',
      '############',
      '############',
      '############',
    ],
  },
  happy: {
    ox: 2,
    oy: 0,
    rows: [
      '############',
      '##o######o##',
      '#o#o####o#o#',
      '############',
      '############',
      '############',
      '############',
      '############',
    ],
  },
  surprise: {
    ox: 2,
    oy: -1,
    rows: [
      '############',
      '#oo######oo#',
      '#oo######oo#',
      '############',
      '############',
      '############',
      '############',
      '############',
      '############',
    ],
  },
  doze: {
    ox: 1,
    oy: 4,
    rows: [
      '.ssssssssssss.',
      '##############',
      '##oo######oo##',
      '##############',
      '##############',
      '##############',
    ],
  },
}

const CLAWD_ARMS: Record<string, SpriteLayer[]> = {
  rest: [
    { ox: 0, oy: 5, rows: ['##', '##'] },
    { ox: 14, oy: 5, rows: ['##', '##'] },
  ],
  waveA: [
    { ox: 0, oy: 5, rows: ['##', '##'] },
    { ox: 14, oy: -1, rows: ['.#', '##', '#.'] },
  ],
  waveB: [
    { ox: -1, oy: 0, rows: ['#.', '##', '.#'] },
    { ox: 14, oy: 5, rows: ['##', '##'] },
  ],
  up: [
    { ox: 0, oy: -1, rows: ['##', '##', '#.'] },
    { ox: 14, oy: -1, rows: ['##', '##', '.#'] },
  ],
}

const CLAWD_LEGS: Record<string, SpriteLayer> = {
  stand: { ox: 2, oy: 8, rows: ['.#.#....#.#.', '.#.#....#.#.'] },
  walkA: { ox: 2, oy: 8, rows: ['.#.s....#.s.', '.#......#...'] },
  walkB: { ox: 2, oy: 8, rows: ['.s.#....s.#.', '...#......#.'] },
  crouch: { ox: 2, oy: 9, rows: ['.#.#....#.#.'] },
}

const CAT_EARS: Record<string, SpriteLayer> = {
  stand: { ox: 2, oy: -1, rows: ['#..........#', '##........##'] },
  twitch: { ox: 2, oy: -1, rows: ['...........#', '##........##'] },
  doze: { ox: 2, oy: 2, rows: ['#..........#', '##........##'] },
}

const CAT_BODY: Record<string, SpriteLayer> = {
  idle: {
    ox: 2,
    oy: 1,
    rows: [
      '############',
      '############',
      '##o######o##',
      '##o######o##',
      '############',
      '############',
      '############',
    ],
  },
  blink: {
    ox: 2,
    oy: 1,
    rows: [
      '############',
      '############',
      '############',
      '#ss######ss#',
      '############',
      '############',
      '############',
    ],
  },
  happy: {
    ox: 2,
    oy: 1,
    rows: [
      '############',
      '##o######o##',
      '#o#o####o#o#',
      '############',
      '############',
      '############',
      '############',
    ],
  },
  surprise: {
    ox: 2,
    oy: 0,
    rows: [
      '############',
      '#oo######oo#',
      '#oo######oo#',
      '############',
      '############',
      '############',
      '############',
      '############',
    ],
  },
  doze: {
    ox: 1,
    oy: 4,
    rows: [
      '.ssssssssssss.',
      '##############',
      '##oo######oo##',
      '##############',
      '##############',
      '##############',
    ],
  },
}

const CAT_TAIL: Record<string, SpriteLayer> = {
  a: { ox: 14, oy: 5, rows: ['.#', '##', '#.'] },
  b: { ox: 14, oy: 4, rows: ['.#', '.#', '##'] },
}

const BUBBLES: Record<BubbleKind, { rows: string[]; colorKey: keyof PaletteMap }> = {
  heart: {
    colorKey: 'heart',
    rows: ['.o.o.', 'ooooo', 'ooooo', '.ooo.', '..o..'],
  },
  spark: {
    colorKey: 'spark',
    rows: ['..o..', '.ooo.', 'ooooo', '.ooo.', '..o..'],
  },
  bang: {
    colorKey: 'warn',
    rows: ['.oo.', '.oo.', '.oo.', '....', '.oo.'],
  },
  q: {
    colorKey: 'spark',
    rows: ['.ooo.', 'o...o', '..oo.', '.....', '..o..'],
  },
  z: {
    colorKey: 'z',
    rows: ['oooo', '..o.', '.o..', 'oooo'],
  },
}

function drawLayer(
  ctx: CanvasRenderingContext2D,
  layer: SpriteLayer,
  palette: PaletteMap,
  flip: boolean,
  offsetY = 0,
): void {
  const maxW = layer.rows.reduce((acc, row) => Math.max(acc, row.length), 0)
  for (let r = 0; r < layer.rows.length; r += 1) {
    const row = layer.rows[r] ?? ''
    for (let c = 0; c < row.length; c += 1) {
      const ch = row[c]
      if (!ch || ch === '.' || ch === ' ') continue
      const color =
        ch === '#'
          ? palette['#']
          : ch === 's'
            ? palette.s
            : ch === 'o'
              ? palette.o
              : ch === 'h'
                ? palette.h
                : null
      if (!color) continue
      ctx.fillStyle = color
      const gx = flip ? 16 - (layer.ox + c + 1) : layer.ox + c
      const gy = layer.oy + r + offsetY
      ctx.fillRect((OX + gx) * PX, (OY + gy) * PX, PX, PX)
    }
  }
  void maxW
}

function drawBubble(
  ctx: CanvasRenderingContext2D,
  kind: BubbleKind,
  palette: PaletteMap,
  floatPx: number,
): void {
  const spec = BUBBLES[kind]
  ctx.fillStyle = palette[spec.colorKey]
  const startX = 11 * PX
  const startY = Math.round((OY - 7) * PX - floatPx)
  for (let r = 0; r < spec.rows.length; r += 1) {
    const row = spec.rows[r] ?? ''
    for (let c = 0; c < row.length; c += 1) {
      if (row[c] === 'o') {
        ctx.fillRect(startX + c * PX, startY + r * PX, PX, PX)
      }
    }
  }
}

export function createMascotStageController(
  hostEl: HTMLElement,
  onUserActivity?: () => void,
): MascotStageController {
  let disposed = false
  let tickIdx = 0
  let tickTimer = 0
  let animRaf = 0
  let lastActivityAt = performance.now()
  let dozing = false

  const prefersReducedMotion = (): boolean =>
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches

  const readStageWidth = (): number => Math.max(240, hostEl.clientWidth || window.innerWidth - 40)

  const clampX = (x: number): number => Math.max(4, Math.min(readStageWidth() - CANVAS_W - 4, x))

  function createActor(id: MascotId, label: string, startX: number): ActorState {
    const el = document.createElement('div')
    el.className = 'ampscope-mascot-actor'
    el.dataset.mascotId = id
    el.setAttribute('role', 'button')
    el.setAttribute('tabindex', '0')
    el.setAttribute('aria-label', label)

    const cv = document.createElement('canvas')
    cv.className = 'ampscope-mascot-canvas'
    const dpr = Math.min(2, window.devicePixelRatio || 1)
    cv.width = Math.round(CANVAS_W * dpr)
    cv.height = Math.round(CANVAS_H * dpr)
    el.appendChild(cv)
    hostEl.appendChild(el)

    const now = performance.now()
    return {
      id,
      label,
      x: clampX(startX),
      y: 0,
      vx: 0,
      vy: 0,
      facing: id === 'cat' ? 1 : -1,
      pose: 'idle',
      poseUntil: 0,
      bubble: null,
      bubbleUntil: 0,
      dragging: false,
      stackedOn: null,
      patrolDir: id === 'cat' ? 1 : -1,
      patrolUntil: now + (id === 'cat' ? 2800 : 3400),
      blinkUntil: 0,
      nextBlinkAt: now + 2400 + (id === 'cat' ? 900 : 0),
      twitchUntil: 0,
      nextTwitchAt: now + 4500,
      el,
      cv,
      ctx: cv.getContext('2d'),
    }
  }

  const startBaseX = Math.max(24, readStageWidth() - 196)
  const clawd = createActor('clawd', 'Claude Clawd 桌面宠物', startBaseX + 90)
  const cat = createActor('cat', 'Lavender Cat 桌面宠物', startBaseX)
  const allActors: ActorState[] = [cat, clawd]

  function otherActor(actor: ActorState): ActorState {
    return actor.id === 'cat' ? clawd : cat
  }

  function wakeUp(now = performance.now()): void {
    lastActivityAt = now
    if (dozing) {
      dozing = false
      for (const a of allActors) {
        if (a.pose === 'doze') a.pose = 'idle'
        if (a.bubble === 'z') a.bubble = null
      }
    }
  }

  function renderActor(actor: ActorState, now: number): void {
    const ctx = actor.ctx
    if (!ctx) return

    const dpr = Math.min(2, window.devicePixelRatio || 1)
    const targetW = Math.round(CANVAS_W * dpr)
    const targetH = Math.round(CANVAS_H * dpr)
    if (actor.cv.width !== targetW || actor.cv.height !== targetH) {
      actor.cv.width = targetW
      actor.cv.height = targetH
    }

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    ctx.imageSmoothingEnabled = false
    ctx.clearRect(0, 0, CANVAS_W, CANVAS_H)

    const palette = PALETTES[actor.id]
    const flip = actor.facing < 0
    const activePose: PoseKind =
      actor.pose !== 'idle' && (actor.pose === 'doze' || now < actor.poseUntil)
        ? actor.pose
        : 'idle'

    const breathOffset =
      activePose === 'idle' && !prefersReducedMotion() && tickIdx % 16 >= 14 ? 0.35 : 0
    const isBlinking = activePose === 'idle' && now < actor.blinkUntil

    if (actor.y === 0 && !actor.stackedOn) {
      drawLayer(ctx, SHADOW_LAYER, palette, false)
    }

    if (actor.id === 'clawd') {
      const bodyKey =
        activePose === 'doze'
          ? 'doze'
          : activePose === 'happy'
            ? 'happy'
            : activePose === 'surprise'
              ? 'surprise'
              : isBlinking
                ? 'blink'
                : 'idle'
      const legKey =
        activePose === 'doze'
          ? 'crouch'
          : activePose === 'walk'
            ? tickIdx % 2 === 0
              ? 'walkA'
              : 'walkB'
            : 'stand'
      const arms =
        activePose === 'wave'
          ? tickIdx % 2 === 0
            ? CLAWD_ARMS.waveA
            : CLAWD_ARMS.waveB
          : activePose === 'happy' || activePose === 'surprise'
            ? CLAWD_ARMS.up
            : CLAWD_ARMS.rest

      drawLayer(ctx, CLAWD_LEGS[legKey]!, palette, flip)
      for (const arm of arms ?? []) {
        drawLayer(ctx, arm, palette, flip, breathOffset)
      }
      drawLayer(ctx, CLAWD_BODY[bodyKey]!, palette, flip, breathOffset)
    } else {
      const bodyKey =
        activePose === 'doze'
          ? 'doze'
          : activePose === 'happy'
            ? 'happy'
            : activePose === 'surprise'
              ? 'surprise'
              : isBlinking
                ? 'blink'
                : 'idle'
      const earKey =
        activePose === 'doze'
          ? 'doze'
          : now < actor.twitchUntil
            ? 'twitch'
            : 'stand'
      const legKey =
        activePose === 'doze'
          ? 'crouch'
          : activePose === 'walk'
            ? tickIdx % 2 === 0
              ? 'walkA'
              : 'walkB'
            : 'stand'
      const tailKey = tickIdx % 6 < 3 ? 'a' : 'b'

      drawLayer(ctx, CLAWD_LEGS[legKey]!, palette, flip)
      drawLayer(ctx, CAT_TAIL[tailKey]!, palette, flip, breathOffset)
      drawLayer(ctx, CAT_EARS[earKey]!, palette, flip, breathOffset)
      drawLayer(ctx, CAT_BODY[bodyKey]!, palette, flip, breathOffset)
    }

    if (actor.bubble && (actor.bubble === 'z' || now < actor.bubbleUntil)) {
      const floatPx =
        actor.bubble === 'z' ? ((tickIdx % 8) / 8) * 10 : Math.sin((tickIdx % 6) * 0.5) * 2
      drawBubble(ctx, actor.bubble, palette, floatPx)
    } else if (actor.bubble && now >= actor.bubbleUntil) {
      actor.bubble = null
    }
  }

  function applyDomTransforms(): void {
    for (const actor of allActors) {
      if (actor.stackedOn) {
        const holder = otherActor(actor)
        actor.x = holder.x
        actor.y = holder.y - 26
      }
      actor.el.style.transform = `translate3d(${Math.round(actor.x)}px, ${Math.round(actor.y)}px, 0)`
      actor.el.style.zIndex = actor.dragging ? '92' : actor.stackedOn ? '91' : '89'
    }
  }

  function ensurePhysicsLoop(): void {
    if (animRaf || disposed) return
    const step = () => {
      animRaf = 0
      if (disposed) return
      let moving = false
      for (const actor of allActors) {
        if (actor.dragging || actor.stackedOn) continue
        if (actor.y < 0 || Math.abs(actor.vx) > 0.15 || Math.abs(actor.vy) > 0.15) {
          moving = true
          actor.x = clampX(actor.x + actor.vx)
          actor.y += actor.vy
          actor.vy += 0.55
          actor.vx *= 0.96
          if (actor.x <= 4 || actor.x >= readStageWidth() - CANVAS_W - 4) {
            actor.vx = -actor.vx * 0.5
          }
          if (actor.y >= 0) {
            actor.y = 0
            if (Math.abs(actor.vy) > 2.2) {
              actor.vy = -actor.vy * 0.35
            } else {
              actor.vy = 0
              actor.vx = 0
            }
          }
        }
      }
      applyDomTransforms()
      if (moving) {
        animRaf = requestAnimationFrame(step)
      }
    }
    animRaf = requestAnimationFrame(step)
  }

  function triggerReaction(actor: ActorState, kind: MascotReaction): void {
    const now = performance.now()
    wakeUp(now)
    if (kind === 'work') {
      actor.pose = 'walk'
      actor.poseUntil = now + 1400
      actor.bubble = 'spark'
      actor.bubbleUntil = now + 1400
    } else if (kind === 'think') {
      actor.pose = 'wave'
      actor.poseUntil = now + 1500
      actor.bubble = 'q'
      actor.bubbleUntil = now + 1500
    } else if (kind === 'success') {
      actor.pose = 'happy'
      actor.poseUntil = now + 1400
      actor.bubble = 'heart'
      actor.bubbleUntil = now + 1400
      if (!actor.stackedOn && actor.y === 0) {
        actor.vy = -4.2
        ensurePhysicsLoop()
      }
    } else {
      actor.pose = 'surprise'
      actor.poseUntil = now + 1200
      actor.bubble = 'bang'
      actor.bubbleUntil = now + 1200
      if (!actor.stackedOn && actor.y === 0) {
        actor.vy = -5.0
        ensurePhysicsLoop()
      }
    }
    renderActor(actor, now)
  }

  function triggerPoke(actor: ActorState): void {
    const now = performance.now()
    wakeUp(now)
    actor.pose = Math.random() > 0.45 ? 'happy' : 'wave'
    actor.poseUntil = now + 1100
    actor.bubble = Math.random() > 0.45 ? 'heart' : 'spark'
    actor.bubbleUntil = now + 1100
    if (!actor.stackedOn && actor.y === 0) {
      actor.vy = -4.4
      ensurePhysicsLoop()
    }
    renderActor(actor, now)
  }

  function bindPointerEvents(actor: ActorState): () => void {
    let startClientX = 0
    let startClientY = 0
    let startActorX = 0
    let startActorY = 0
    let moved = false
    let prevX = 0
    let prevY = 0
    let throwVx = 0
    let throwVy = 0

    const onPointerMove = (e: PointerEvent) => {
      if (!actor.dragging || disposed) return
      const dx = e.clientX - startClientX
      const dy = e.clientY - startClientY
      if (Math.abs(dx) > 5 || Math.abs(dy) > 5) {
        moved = true
      }
      throwVx = (e.clientX - prevX) * 0.45
      throwVy = (e.clientY - prevY) * 0.45
      prevX = e.clientX
      prevY = e.clientY

      actor.x = clampX(startActorX + dx)
      actor.y = Math.min(0, Math.max(-220, startActorY + dy))
      if (Math.abs(throwVx) > 0.6) {
        actor.facing = throwVx >= 0 ? 1 : -1
      }
      applyDomTransforms()
    }

    const onPointerUp = () => {
      if (!actor.dragging) return
      actor.dragging = false
      actor.el.style.cursor = 'grab'
      window.removeEventListener('pointermove', onPointerMove)
      window.removeEventListener('pointerup', onPointerUp)
      window.removeEventListener('pointercancel', onPointerUp)

      if (!moved) {
        triggerPoke(actor)
        return
      }

      const partner = otherActor(actor)
      const distX = Math.abs(actor.x - partner.x)
      if (!partner.stackedOn && distX < 32 && actor.y <= -10) {
        actor.stackedOn = partner.id
        actor.vx = 0
        actor.vy = 0
        actor.pose = 'happy'
        actor.poseUntil = performance.now() + 1200
        actor.bubble = 'heart'
        actor.bubbleUntil = performance.now() + 1200
        applyDomTransforms()
        renderActor(actor, performance.now())
        return
      }

      actor.vx = Math.max(-8, Math.min(8, throwVx))
      actor.vy = Math.max(-9, Math.min(4, throwVy))
      ensurePhysicsLoop()
    }

    const onPointerDown = (e: PointerEvent) => {
      if (e.button !== 0 || disposed) return
      e.stopPropagation()
      wakeUp()
      if (actor.stackedOn) {
        const holder = otherActor(actor)
        actor.x = holder.x
        actor.y = holder.y - 26
        actor.stackedOn = null
      }
      actor.dragging = true
      actor.vx = 0
      actor.vy = 0
      actor.el.style.cursor = 'grabbing'
      startClientX = e.clientX
      startClientY = e.clientY
      prevX = e.clientX
      prevY = e.clientY
      startActorX = actor.x
      startActorY = actor.y
      moved = false
      window.addEventListener('pointermove', onPointerMove)
      window.addEventListener('pointerup', onPointerUp)
      window.addEventListener('pointercancel', onPointerUp)
    }

    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault()
        triggerPoke(actor)
      }
    }

    actor.el.addEventListener('pointerdown', onPointerDown)
    actor.el.addEventListener('keydown', onKeyDown)

    return () => {
      actor.el.removeEventListener('pointerdown', onPointerDown)
      actor.el.removeEventListener('keydown', onKeyDown)
      window.removeEventListener('pointermove', onPointerMove)
      window.removeEventListener('pointerup', onPointerUp)
      window.removeEventListener('pointercancel', onPointerUp)
    }
  }

  const cleanups = allActors.map((a) => bindPointerEvents(a))

  const onGlobalActivity = () => {
    wakeUp()
    onUserActivity?.()
  }
  const onResize = () => {
    for (const a of allActors) {
      a.x = clampX(a.x)
    }
    applyDomTransforms()
  }
  const onVisibility = () => {
    if (!document.hidden && !disposed) {
      const now = performance.now()
      for (const a of allActors) renderActor(a, now)
    }
  }

  window.addEventListener('pointerdown', onGlobalActivity, { passive: true })
  window.addEventListener('keydown', onGlobalActivity, { passive: true })
  window.addEventListener('resize', onResize, { passive: true })
  document.addEventListener('visibilitychange', onVisibility)

  function onTick(): void {
    if (disposed || document.hidden) return
    tickIdx += 1
    const now = performance.now()
    const reduced = prefersReducedMotion()

    if (!dozing && !reduced && now - lastActivityAt > DOZE_IDLE_MS) {
      dozing = true
      for (const a of allActors) {
        if (!a.dragging && a.y === 0) {
          a.pose = 'doze'
          a.bubble = 'z'
          a.bubbleUntil = now + 600000
        }
      }
    }

    for (const actor of allActors) {
      if (now >= actor.nextBlinkAt) {
        actor.blinkUntil = now + 150
        actor.nextBlinkAt = now + 2600 + Math.random() * 3400
      }
      if (actor.id === 'cat' && now >= actor.nextTwitchAt) {
        actor.twitchUntil = now + 240
        actor.nextTwitchAt = now + 4500 + Math.random() * 5000
      }

      if (!reduced && !dozing && !actor.dragging && !actor.stackedOn && actor.y === 0) {
        if (actor.pose === 'idle' && now >= actor.patrolUntil) {
          actor.pose = 'walk'
          actor.poseUntil = now + 900 + Math.random() * 900
          actor.patrolDir = Math.random() > 0.5 ? 1 : -1
          actor.facing = actor.patrolDir
          actor.patrolUntil = now + 4000 + Math.random() * 4500
        } else if (actor.pose === 'walk' && now < actor.poseUntil) {
          const nextX = clampX(actor.x + actor.patrolDir * 1.6)
          if (nextX === actor.x) {
            actor.patrolDir = (actor.patrolDir * -1) as 1 | -1
            actor.facing = actor.patrolDir
          } else {
            actor.x = nextX
          }
        } else if (actor.pose !== 'idle' && now >= actor.poseUntil) {
          actor.pose = 'idle'
        }
      }

      renderActor(actor, now)
    }

    applyDomTransforms()
  }

  tickTimer = window.setInterval(onTick, TICK_MS)
  applyDomTransforms()
  const initNow = performance.now()
  for (const a of allActors) renderActor(a, initNow)

  return {
    react(kind: MascotReaction) {
      triggerReaction(clawd, kind)
      triggerReaction(cat, kind)
    },
    poke(id: MascotId = 'clawd') {
      triggerPoke(id === 'cat' ? cat : clawd)
    },
    destroy() {
      if (disposed) return
      disposed = true
      if (tickTimer) {
        window.clearInterval(tickTimer)
        tickTimer = 0
      }
      if (animRaf) {
        cancelAnimationFrame(animRaf)
        animRaf = 0
      }
      window.removeEventListener('pointerdown', onGlobalActivity)
      window.removeEventListener('keydown', onGlobalActivity)
      window.removeEventListener('resize', onResize)
      document.removeEventListener('visibilitychange', onVisibility)
      for (const fn of cleanups) fn()
      for (const a of allActors) a.el.remove()
    },
  }
}
