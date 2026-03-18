/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        // UPST Intelligence Platform brand colors
        background: {
          primary: '#0a0e1a',
          secondary: '#0f1526',
          card: '#141c2e',
          hover: '#1a2440',
        },
        accent: {
          blue: '#2563eb',
          cyan: '#06b6d4',
          green: '#10b981',
          red: '#ef4444',
          yellow: '#f59e0b',
          purple: '#8b5cf6',
          orange: '#f97316',
        },
        text: {
          primary: '#f0f4ff',
          secondary: '#8b9cc8',
          muted: '#4a5578',
          success: '#10b981',
          danger: '#ef4444',
          warning: '#f59e0b',
        },
        border: {
          default: '#1e2d4d',
          hover: '#2a3f6f',
          active: '#3b5998',
        },
      },
      fontFamily: {
        mono: ['JetBrains Mono', 'Fira Code', 'Consolas', 'monospace'],
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'fade-in': 'fadeIn 0.3s ease-in-out',
        'slide-up': 'slideUp 0.3s ease-out',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { transform: 'translateY(8px)', opacity: '0' },
          '100%': { transform: 'translateY(0)', opacity: '1' },
        },
      },
    },
  },
  plugins: [],
}
