/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          primary: '#38BDF8',
          secondary: '#3B82F6',
          accent: '#818CF8'
        },
        status: {
          champions: '#10B981',
          potentialVip: '#3B82F6',
          needsAttention: '#F59E0B',
          highRisk: '#EF4444',
          lowRisk: '#64748B',
          standard: '#94A3B8'
        }
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', '-apple-system', 'BlinkMacSystemFont', 'sans-serif'],
      }
    },
  },
  plugins: [],
}
