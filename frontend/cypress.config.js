// cypress.config.js
import { defineConfig } from "cypress";

export default defineConfig({
  e2e: {
    specPattern: 'tests/e2e/**/*.cy.{js,jsx,ts,tsx}',   // Where your E2E tests are
    supportFile: 'cypress/support/e2e.js',                // Your E2E support file (create if missing)
    baseUrl: 'http://localhost:5173',                     // ⚡ Your Vite dev server URL (default is 5173)
  },

  component: {
    specPattern: 'tests/component/**/*.cy.{js,jsx,ts,tsx}',
    devServer: {
      framework: "react",
      bundler: "vite",
    },
  },
});
