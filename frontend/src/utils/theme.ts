import { ref } from 'vue'
import type { FrostMode, UiTheme } from './frost'

const THEME_KEY = 'ampscope_ui_theme_v3'
const FROST_KEY = 'ampscope_frost_mode_v3'
const MASCOTS_KEY = 'ampscope_mascots_v3'

/** Warm editorial dark ("暖炭") is the default: matte surfaces, hairline borders, serif display type. */
const DEFAULT_THEME: UiTheme = 'parchment'
const THEME_CYCLE: UiTheme[] = ['claude', 'parchment', 'graphite', 'ocean']
const FROST_CYCLE: FrostMode[] = ['full', 'frame', 'off']

export const THEME_LABELS: Record<UiTheme, string> = {
  claude: '暖炭',
  parchment: '羊皮纸',
  graphite: '石墨',
  ocean: '冷灰',
}

function readTheme(): UiTheme {
  try {
    const val = localStorage.getItem(THEME_KEY)
    if (val === 'claude' || val === 'parchment' || val === 'graphite' || val === 'ocean') {
      return val
    }
  } catch {
    // Ignore storage errors
  }
  return DEFAULT_THEME
}

function readFrostMode(): FrostMode {
  try {
    const val = localStorage.getItem(FROST_KEY)
    if (val === 'full' || val === 'frame' || val === 'off') return val
  } catch {
    // Ignore storage errors
  }
  return 'full'
}

function readMascotsEnabled(): boolean {
  try {
    const val = localStorage.getItem(MASCOTS_KEY)
    if (val === '0' || val === 'false') return false
    if (val === '1' || val === 'true') return true
  } catch {
    // Ignore storage errors
  }
  return false
}

function applyThemeAttribute(theme: UiTheme): void {
  if (typeof document !== 'undefined') {
    document.documentElement.dataset.ampscopeTheme = theme
  }
}

export const uiTheme = ref<UiTheme>(readTheme())
export const frostMode = ref<FrostMode>(readFrostMode())
export const mascotsEnabled = ref<boolean>(readMascotsEnabled())

applyThemeAttribute(uiTheme.value)

export function toggleUiTheme(): void {
  const idx = THEME_CYCLE.indexOf(uiTheme.value)
  const next = THEME_CYCLE[(idx + 1) % THEME_CYCLE.length] ?? DEFAULT_THEME
  uiTheme.value = next
  applyThemeAttribute(next)
  try {
    localStorage.setItem(THEME_KEY, next)
  } catch {
    // Ignore storage errors
  }
}

export function setUiTheme(theme: UiTheme): void {
  uiTheme.value = theme
  applyThemeAttribute(theme)
  try {
    localStorage.setItem(THEME_KEY, theme)
  } catch {
    // Ignore storage errors
  }
}

export function cycleFrostMode(): void {
  const idx = FROST_CYCLE.indexOf(frostMode.value)
  const next = FROST_CYCLE[(idx + 1) % FROST_CYCLE.length] ?? 'full'
  frostMode.value = next
  try {
    localStorage.setItem(FROST_KEY, next)
  } catch {
    // Ignore storage errors
  }
}

export function toggleMascots(): void {
  const next = !mascotsEnabled.value
  mascotsEnabled.value = next
  try {
    localStorage.setItem(MASCOTS_KEY, next ? '1' : '0')
  } catch {
    // Ignore storage errors
  }
}
