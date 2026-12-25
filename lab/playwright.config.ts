import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: '.',
  outputDir: '/tmp/test-results',
  workers: 1,
  timeout: 120_000,
  expect: { timeout: 20_000 },
  reporter: 'list',
  use: {
    baseURL: 'https://localhost:8444',
    ignoreHTTPSErrors: true, // CA de développement, inconnue du navigateur
    locale: 'fr-FR',
    timezoneId: 'Europe/Paris',
    viewport: { width: 1280, height: 800 },
    actionTimeout: 20_000,
    launchOptions: {
      // Depuis le conteneur, « localhost » doit mener aux mêmes services que sur la machine hôte.
      args: ['--host-resolver-rules=MAP localhost:8444 web:8444, MAP localhost:8543 keycloak:8543'],
    },
  },
})
