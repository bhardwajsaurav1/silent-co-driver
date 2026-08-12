/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'monospace'],
      },
      colors: {
        racing: {
          50: '#fff1f1',
          100: '#ffe0e0',
          200: '#ffc6c6',
          300: '#ff9d9d',
          400: '#ff5b5b',
          500: '#e10600',
          600: '#c00500',
          700: '#a00400',
          800: '#780300',
          900: '#520200',
        },
        carbon: {
          50: '#f5f5f6',
          100: '#e7e7ea',
          200: '#c9c9cf',
          300: '#9a9aa3',
          400: '#6b6b75',
          500: '#4a4a52',
          600: '#34343a',
          700: '#26262b',
          800: '#1a1a1f',
          900: '#121216',
          950: '#0a0a0d',
        },
      },
      boxShadow: {
        'glow-red': '0 0 0 1px rgba(225, 6, 0, 0.4), 0 0 24px -4px rgba(225, 6, 0, 0.25)',
        'inset-line': 'inset 0 1px 0 0 rgba(255,255,255,0.03)',
      },
      animation: {
        'pulse-soft': 'pulse-soft 2s ease-in-out infinite',
        'blink': 'blink 1.2s ease-in-out infinite',
        'fade-in': 'fade-in 0.4s ease-out',
        'slide-up': 'slide-up 0.35s ease-out',
      },
      keyframes: {
        'pulse-soft': {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.5' },
        },
        'blink': {
          '0%, 100%': { opacity: '0.25' },
          '50%': { opacity: '1' },
        },
        'fade-in': {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        'slide-up': {
          '0%': { opacity: '0', transform: 'translateY(8px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
      },
    },
  },
  plugins: [],
};
