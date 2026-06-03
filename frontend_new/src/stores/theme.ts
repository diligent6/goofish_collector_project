import { defineStore } from 'pinia'
import { ref } from 'vue'

const STORAGE_KEY = 'gf:theme'
type ThemeMode = 'light' | 'dark'

export const useThemeStore = defineStore('theme', () => {
  const mode = ref<ThemeMode>((localStorage.getItem(STORAGE_KEY) as ThemeMode) || 'light')

  function apply() {
    document.documentElement.classList.toggle('dark', mode.value === 'dark')
  }

  function set(next: ThemeMode) {
    mode.value = next
    localStorage.setItem(STORAGE_KEY, next)
    apply()
  }

  function toggle() {
    set(mode.value === 'light' ? 'dark' : 'light')
  }

  return { mode, apply, set, toggle }
})
