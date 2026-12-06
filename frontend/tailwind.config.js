/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#0a0b0f",
          900: "#0f1117",
          800: "#161922",
          700: "#1f2430",
          600: "#2b3240",
          500: "#3a4152",
        },
        brand: {
          400: "#7c9cff",
          500: "#5b7cfa",
          600: "#4661e6",
        },
        accent: {
          400: "#4fd1c5",
          500: "#2dd4bf",
        },
      },
      fontFamily: {
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
    },
  },
  plugins: [],
};
