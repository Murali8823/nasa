/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: '#3b82f6', // Neon Blue
        secondary: '#60a5fa', // Light Neon Blue
        background: '#0f172a', // Dark Background
        surface: '#1e293b', // Dark Surface
        'text-primary': '#e2e8f0', // Light Text
        'text-secondary': '#94a3b8', // Muted Text
        border: '#334155', // Dark Border
        'nasa-blue': '#0B3D91',
        'nasa-red': '#FC3D21',
        'earth-blue': '#4A90E2',
        'earth-green': '#7ED321',
        'neon-blue': '#3b82f6',
        'neon-blue-light': '#60a5fa',
        'neon-blue-dark': '#1d4ed8',
        'dark-bg': '#0f172a',
        'dark-surface': '#1e293b',
        'dark-border': '#334155',
      },
      fontFamily: {
        sans: ['Inter', 'sans-serif'],
      },
      boxShadow: {
        'neon-blue': '0 0 20px rgba(59, 130, 246, 0.3)',
        'neon-blue-lg': '0 0 30px rgba(59, 130, 246, 0.5)',
        'desktop': '0 25px 50px -12px rgba(0, 0, 0, 0.5)',
      },
      borderRadius: {
        'desktop': '12px',
      },
    },
  },
  plugins: [],
}