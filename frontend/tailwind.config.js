/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        obsidian: {
          DEFAULT: '#05080A',
          dark: '#020405',
          light: '#070D10',
        },
        cyprus: {
          950: '#070D10',
          900: '#0B181D',
          800: '#0E242B',
          700: '#143840',
          600: '#004040',
          500: '#005555',
          border: '#16363E',
          muted: '#7AA2AC',
        },
        teal: {
          brand: '#00D4C4',
          glow: '#00E5D4',
          dusty: '#007A7A',
          deep: '#004040',
        },
        lava: {
          bright: '#FF3333',
          glow: '#FF4D4D',
          deep: '#7A0000',
        },
        mahogany: {
          DEFAULT: '#3D0000',
          deep: '#250000',
        },
        flame: {
          amber: '#FFB703',
        }
      },
      fontFamily: {
        sans: ['Plus Jakarta Sans', 'Inter', 'sans-serif'],
        mono: ['Fira Code', 'monospace'],
      }
    },
  },
  plugins: [],
}
