/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#eef4ff",
          100: "#dbe7ff",
          500: "#3b6ff5",
          600: "#2753d6",
          700: "#1f43ad",
        },
      },
    },
  },
  plugins: [],
};
