/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{vue,ts}"],
  theme: {
    extend: {
      colors: {
        paper: {
          DEFAULT: "#FAFAF7",
          deep: "#F4F1E9",
        },
        surface: "#FFFFFF",
        ink: {
          DEFAULT: "#111827",
          soft: "#57534E",
          faint: "#8A857C",
        },
        rule: {
          DEFAULT: "#E3DFD6",
          strong: "#C9C4B8",
        },
        accent: {
          DEFAULT: "#0F766E",
          soft: "#E7F1EF",
        },
        danger: {
          DEFAULT: "#9F1239",
          soft: "#FBF3F4",
          deep: "#831843",
        },
      },
      fontFamily: {
        display: [
          '"Noto Serif SC"',
          '"Source Han Serif SC"',
          '"Songti SC"',
          "SimSun",
          "Georgia",
          "serif",
        ],
        body: [
          '"Noto Sans SC"',
          '"Source Han Sans SC"',
          '"PingFang SC"',
          '"Microsoft YaHei"',
          "system-ui",
          "sans-serif",
        ],
      },
      maxWidth: {
        reading: "56rem",
      },
    },
  },
  plugins: [],
};
