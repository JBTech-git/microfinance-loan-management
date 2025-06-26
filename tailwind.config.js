/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './headquater/templates/**/*.html',
    './agent/templates/**/*.html',
    './static/js/**/*.js',
    './node_modules/flowbite/**/*.js',
  ],
  darkMode: 'class',
  important: true, // Add this to ensure Tailwind styles take precedence
  corePlugins: {
    preflight: false, // Disable preflight to avoid conflicts with existing styles
  },
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: '#3C50E0',
          dark: '#1E40AF',
        },
        secondary: {
          DEFAULT: '#10B981',
          dark: '#059669',
        },
        dark: {
          DEFAULT: '#1E293B',
          light: '#334155',
          lighter: '#475569',
        },
      },
      fontFamily: {
        sans: ['Inter', 'sans-serif'],
      },
      spacing: {
        'sidebar': '290px',
        'sidebar-collapsed': '90px',
      },
      transitionProperty: {
        'width': 'width',
        'spacing': 'margin, padding',
      },
    },
  },
  plugins: [
    require('@tailwindcss/forms'),
    require('@tailwindcss/typography'),
  ],
}

