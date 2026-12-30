/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        cio: {
          blue: "#123B5D",
          dark: "#0B2942",
          green: "#1F7A5A",
          light: "#F3F6F9",
        },
      },
    },
  },
  plugins: [],
};
