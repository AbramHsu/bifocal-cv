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
          // Darkened from #8A857C so 12–13px helper text clears 4.5:1 on paper.
          faint: "#6E6960",
        },
        rule: {
          DEFAULT: "#E2DDD3",
          // 3:1 against white for form boundaries and small badges.
          strong: "#9A9385",
        },
        accent: {
          DEFAULT: "#0F766E",
          deep: "#0B5B55",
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
      transitionTimingFunction: {
        editorial: "cubic-bezier(0.22, 0.61, 0.36, 1)",
      },
    },
  },
  plugins: [],
};
