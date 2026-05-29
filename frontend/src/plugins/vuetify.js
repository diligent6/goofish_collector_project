import { createVuetify } from 'vuetify'
import * as components from 'vuetify/components'
import * as directives from 'vuetify/directives'
import { aliases, mdi } from 'vuetify/iconsets/mdi'

export default createVuetify({
  components,
  directives,
  icons: {
    defaultSet: 'mdi',
    aliases,
    sets: {
      mdi
    }
  },
  theme: {
    defaultTheme: 'light',
    themes: {
      light: {
        colors: {
          primary: '#6366f1',
          secondary: '#8b5cf6',
          accent: '#3b82f6',
          success: '#22c55e',
          warning: '#f59e0b',
          danger: '#ef4444',
          info: '#06b6d4',
          background: '#f8fafc',
          surface: '#ffffff',
          'on-primary': '#ffffff',
          'on-surface': '#1e293b'
        }
      },
      dark: {
        colors: {
          primary: '#818cf8',
          secondary: '#a78bfa',
          accent: '#60a5fa',
          success: '#4ade80',
          warning: '#fbbf24',
          danger: '#f87171',
          info: '#22d3ee',
          background: '#0f172a',
          surface: '#1e293b',
          'on-primary': '#0f172a',
          'on-surface': '#f1f5f9'
        }
      }
    }
  }
})
