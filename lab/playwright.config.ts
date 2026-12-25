import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: '.',
  outputDir: '/tmp/test-results',
  workers: 1,
  timeout: 120_000,
  expect: { timeout: 20_000 },
  reporter: 'list',
  use: {
    baseURL: 'https://app.localhost:8443',
    ignoreHTTPSErrors: true, // CA de développement, inconnue du navigateur
    locale: 'fr-FR',
    timezoneId: 'Europe/Paris',
    viewport: { width: 1280, height: 800 },
    actionTimeout: 20_000,
    launchOptions: {
      // Chromium dirige *.localhost vers la machine locale ; dans ce conteneur, l'entrée est le service proxy.
      args: ['--host-resolver-rules=MAP app.localhost:8443 proxy:8443, MAP auth.localhost:8443 proxy:8443, MAP admin.localhost:9443 proxy:9443'],
    },
  },
})
