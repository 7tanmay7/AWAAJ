import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/hooks/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-sans)", "system-ui", "sans-serif"],
        serif: ["var(--font-serif)", "Georgia", "serif"],
      },
      colors: {
        awaaz: {
          bg: "var(--awaaz-bg)",
          surface: "var(--awaaz-surface)",
          sand: "var(--awaaz-sand)",
          forest: "var(--awaaz-forest)",
          forestText: "var(--awaaz-forest-text)",
          text: "var(--awaaz-text)",
          muted: "var(--awaaz-muted)",
          primary: "var(--awaaz-primary)",
          primaryText: "var(--awaaz-primary-text)",
          border: "var(--awaaz-border)",
          warning: "var(--awaaz-warning)",
        },
      },
    },
  },
  plugins: [],
};

export default config;
