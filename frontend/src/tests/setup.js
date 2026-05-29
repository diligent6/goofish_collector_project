import { vi } from 'vitest'

// Mock localStorage
const localStorageMock = (() => {
  let store = {}
  return {
    getItem: (key) => store[key] || null,
    setItem: (key, value) => { store[key] = value.toString() },
    removeItem: (key) => { delete store[key] },
    clear: () => { store = {} }
  }
})()

Object.defineProperty(global, 'localStorage', { value: localStorageMock })

// Mock document.documentElement
Object.defineProperty(document, 'documentElement', {
  value: {
    getAttribute: () => null,
    setAttribute: () => {},
    removeAttribute: () => {}
  },
  writable: true
})

// Mock fetch
global.fetch = vi.fn()

// Mock console.error to avoid noise in tests
const originalError = console.error
console.error = (...args) => {
  if (args[0]?.includes?.('Warning:')) return
  originalError.call(console, ...args)
}

// Mock Vue Router
import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: { template: '<div>Home</div>' } },
    { path: '/settings', name: 'settings', component: { template: '<div>Settings</div>' } }
  ]
})

export { router }
