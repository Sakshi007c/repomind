/** @type {import('tailwindcss').Config} */
// Engineering-pad world: pale computation-pad green paper, graphite-green ink,
// pine for the printed header and primary actions, a red margin rule, and
// stamp blue reserved for "verified".
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: {
          DEFAULT: "#e9f0e4", // pad sheet
          raised: "#f5f8f2", // entry / panel surface
          sunk: "#dde7d6", // wells, code blocks on paper
          field: "#fbfcf9", // form inputs
        },
        line: {
          DEFAULT: "#c3d3bb", // hairline rules
          strong: "#93ab89", // control borders
        },
        ink: {
          DEFAULT: "#1b2820", // graphite-green text
          soft: "#33463a",
          muted: "#526457",
        },
        pine: {
          DEFAULT: "#2d5537", // printed header, primary actions
          deep: "#21412a",
          tint: "#d3e3cc",
        },
        margin: {
          DEFAULT: "#c63a2c", // the margin rule
          ink: "#a12d21", // readable red text
          tint: "#f6dcd6",
        },
        stamp: {
          DEFAULT: "#1f4c9c", // verified
          tint: "#dbe4f3",
        },
        caution: {
          DEFAULT: "#7c5200",
          tint: "#f2e4bf",
        },
      },
      fontFamily: {
        sans: ['"Archivo Variable"', "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ['"JetBrains Mono Variable"', "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      keyframes: {
        // A rubber stamp landing: settles from slightly large, already visible.
        stamp: {
          "0%": { transform: "scale(1.18) rotate(-4deg)", opacity: "0.35" },
          "100%": { transform: "scale(1) rotate(0deg)", opacity: "1" },
        },
      },
      borderRadius: {
        DEFAULT: "4px",
      },
    },
  },
  plugins: [],
};
