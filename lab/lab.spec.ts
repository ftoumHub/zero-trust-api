import { lookup } from 'node:dns/promises'
import { request as httpsRequest } from 'node:https'
import { type APIRequestContext, type Browser, expect, type Page, test } from '@playwright/test'
import { Guide } from './guide'

const LOGIN_HOST = 'https://auth.localhost:8443'
const CONSOLE = `https://admin.localhost:9443/admin/master/console/#/zero-trust`
const TITLE = 'Budget 2027'
const ADMIN_PASSWORD = env('KEYCLOAK_ADMIN_PASSWORD')
const PASSWORD = env('DEMO_PASSWORD')

function env(name: string): string {
  const value = process.env[name]
  if (!value) throw new Error(`Variable ${name} absente : lancer le lab avec scripts/lab.sh`)
  return value
}

test('parcours guidé', async ({ browser, playwright }) => {
  test.setTimeout(300_000)
  await waitUntilReady(browser)
  await deleteUser(playwright.request, 'carol') // reste éventuel d'un parcours interrompu

  const guide = new Guide(INTRO)

  await test.step('1. Démarrer', async () => {
    const page = await newPage(browser)
    await page.goto('/')
    await expect(page.getByRole('link', { name: 'Se connecter' })).toBeVisible()
    await guide.shot(page, 'accueil', "Page d'accueil. Sans session, l'application n'affiche aucune donnée.")
    await page.context().close()
  })

  const admin = await newPage(browser)
  await test.step('2. Configuration de Keycloak', async () => {
    guide.text(KEYCLOAK_INTRO)
    await admin.goto(`${CONSOLE}/clients`)
    await signIn(admin, 'admin', ADMIN_PASSWORD)
    const client = admin.getByRole('link', { name: 'documents-web', exact: true })
    await expect(client).toBeVisible()
    await guide.shot(admin, 'keycloak-clients', 'Clients du royaume zero-trust.', admin.getByRole('row').filter({ has: client }))

    guide.text(CLIENT_SETTINGS)
    await client.click()
    const redirect = admin.getByRole('textbox', { name: 'Valid redirect URIs' })
    await expect(redirect).toHaveValue('https://app.localhost:8443/login/oauth2/code/keycloak')
    await guide.shot(admin, 'keycloak-redirections', 'Une seule adresse de retour, sans joker.', redirect)
    const pkce = admin.getByRole('checkbox', { name: 'Require PKCE' })
    await expect(pkce).toBeChecked()
    await expect(admin.getByRole('checkbox', { name: 'Direct access grants' })).not.toBeChecked()
    await admin.getByRole('heading', { name: 'Capability config' }).evaluate((e) => e.scrollIntoView())
    await guide.shot(admin, 'keycloak-flux', 'Standard flow uniquement, avec PKCE obligatoire (S256).')

    guide.text(CLIENT_CREDENTIALS)
    await admin.getByRole('tab', { name: 'Credentials', exact: true }).click()
    const subject = admin.getByRole('textbox', { name: 'Subject DN', exact: true })
    await expect(subject).toHaveValue('CN=documents-web')
    await guide.shot(admin, 'keycloak-certificat', 'Le client est reconnu par son certificat X.509.', subject)

    guide.text(CERTIFICATE_BOUND)
    await admin.getByRole('tab', { name: 'Advanced', exact: true }).click()
    const bound = admin.getByRole('checkbox', { name: /certificate bound access tokens/i })
    await expect(bound).toBeChecked()
    await bound.evaluate((e) => e.scrollIntoView({ block: 'center' }))
    await guide.shot(admin, 'keycloak-jeton-lie', 'Jetons liés au certificat (RFC 8705).')

    guide.text(ROLE_SCOPE)
    await admin.goto(`${CONSOLE}/client-scopes`)
    await admin.getByRole('link', { name: 'documents:write', exact: true }).click()
    await admin.getByRole('tab', { name: 'Scope', exact: true }).click()
    const role = admin.getByRole('row').filter({ hasText: 'redacteur' })
    await expect(role).toBeVisible()
    await guide.shot(admin, 'keycloak-role-scope', 'Le scope documents:write est réservé au rôle redacteur.', role)

    guide.text(USER_PROFILE)
    await admin.goto(`${CONSOLE}/realm-settings/user-profile`)
    await admin.getByRole('link', { name: 'clearance', exact: true }).click()
    const permissions = admin.getByRole('heading', { name: 'Permission', exact: true })
    await expect(permissions).toBeVisible()
    await permissions.evaluate((e) => e.scrollIntoView())
    await guide.shot(admin, 'keycloak-attribut', "L'attribut clearance n'est modifiable que par un administrateur.")
  })

  await test.step('3. Créer une utilisatrice', async () => {
    guide.text(CREATE_USER)
    await admin.goto(`${CONSOLE}/users/add-user`)
    await admin.getByRole('textbox', { name: 'Username' }).fill('carol')
    await admin.getByRole('textbox', { name: 'Email' }).fill('carol@example.com')
    await admin.getByRole('textbox', { name: 'First name' }).fill('Carol')
    await admin.getByRole('textbox', { name: 'Last name' }).fill('Demo')
    const department = admin.getByRole('textbox', { name: 'department' })
    const clearance = admin.getByRole('textbox', { name: 'clearance' })
    await department.fill('finance')
    await clearance.fill('CONFIDENTIAL')
    await guide.shot(admin, 'creer-carol', 'Création de carol, département finance, habilitation CONFIDENTIAL.', department, clearance)
    await admin.getByRole('button', { name: 'Create', exact: true }).click()
    await expect(admin.getByRole('heading', { name: 'carol' })).toBeVisible()

    guide.text(SET_PASSWORD)
    await admin.getByRole('tab', { name: 'Credentials', exact: true }).click()
    await admin.getByRole('button', { name: 'Set password' }).click()
    const dialog = admin.getByRole('dialog')
    await dialog.locator('input[type=password]').nth(0).fill(PASSWORD)
    await dialog.locator('input[type=password]').nth(1).fill(PASSWORD)
    await dialog.getByText('Temporary').first().waitFor()
    await dialog.locator('label:has(input[type=checkbox])').click()
    await expect(dialog.getByRole('checkbox')).not.toBeChecked()
    await guide.shot(admin, 'mot-de-passe-carol', 'Mot de passe de carol, avec Temporary désactivé.')
    await dialog.getByRole('button', { name: 'Save', exact: true }).click()
    await admin.getByRole('button', { name: 'Save password' }).click()
    await expect(admin.getByRole('gridcell', { name: 'Password', exact: true })).toBeVisible()
  })

  const alice = await newPage(browser)
  await test.step("4. Utiliser l'application", async () => {
    guide.text(LOGIN)
    await alice.goto('/')
    await alice.getByRole('link', { name: 'Se connecter' }).click()
    await alice.locator('#username').fill('alice')
    await alice.locator('#password').fill(PASSWORD)
    await guide.shot(alice, 'connexion', "Connexion d'alice. L'adresse est celle de Keycloak (auth.localhost).")
    await alice.locator('#kc-login').click()
    await expect(alice.getByRole('heading', { name: 'Documents accessibles' })).toBeVisible()
    await deleteDocuments(alice)

    guide.text(CREATE_DOCUMENT)
    await alice.getByRole('button', { name: 'Nouveau document' }).click()
    await alice.getByLabel('Titre').fill(TITLE)
    await alice.getByLabel('Contenu').fill('Enveloppe globale : 1,2 M€.\nÀ valider en comité de direction.')
    await alice.getByLabel('Classification').selectOption('CONFIDENTIAL')
    await guide.shot(alice, 'nouveau-document', "Création d'un document confidentiel.")
    await alice.getByRole('button', { name: 'Enregistrer' }).click()
    await expect(alice.getByRole('status')).toHaveText('Document créé.')
    await guide.shot(alice, 'document-cree', 'Alice est propriétaire : elle peut modifier et supprimer.')
  })

  const bob = await newPage(browser)
  const carol = await newPage(browser)
  await test.step('5. Comparer les droits', async () => {
    guide.text(COMPARE)
    await open(bob, 'bob')
    await expect(bob.getByText('Habilitation : Interne')).toBeVisible()
    await expect(bob.getByRole('button', { name: TITLE })).toHaveCount(0)
    await guide.shot(bob, 'bob-liste', "Bob (it, INTERNAL) : le document d'alice n'apparaît pas.")

    guide.text(BOB_DENIED)
    await bob.getByRole('button', { name: 'Nouveau document' }).click()
    await bob.getByLabel('Titre').fill('Plan secret')
    await bob.getByLabel('Classification').selectOption('CONFIDENTIAL')
    await bob.getByRole('button', { name: 'Enregistrer' }).click()
    await expect(bob.getByRole('alert')).toContainText('Accès refusé')
    await guide.shot(bob, 'bob-refus', "L'API refuse à bob un niveau supérieur à son habilitation.", bob.getByRole('alert'))

    guide.text(CAROL_READS)
    await open(carol, 'carol')
    await carol.getByRole('button', { name: TITLE }).click()
    await expect(carol.getByText("votre compte n'a pas le droit d'écrire")).toBeVisible()
    await expect(carol.getByRole('button', { name: 'Modifier' })).toHaveCount(0)
    await expect(carol.getByRole('button', { name: 'Nouveau document' })).toHaveCount(0)
    await guide.shot(carol, 'carol-lecture', 'Carol lit le document. Sans le rôle redacteur, elle ne peut rien créer ni modifier.')
    // L'interface masque le bouton, l'API refuse aussi : le jeton de carol n'a pas documents:write.
    const draft = { title: 'Note', content: 'x', classification: 'PUBLIC' }
    expect(await rawFetch(carol, 'POST', '/api/documents', draft)).toBe(403)

    guide.text(GIVE_ROLE)
    await admin.goto(`${CONSOLE}/users`)
    await admin.getByRole('link', { name: 'carol', exact: true }).click()
    await admin.getByRole('tab', { name: 'Role mapping', exact: true }).click()
    await admin.getByRole('button', { name: 'Assign role' }).first().click()
    await admin.getByRole('menuitem', { name: 'Realm roles' }).click()
    const roles = admin.getByRole('dialog')
    await roles.getByRole('row', { name: /redacteur/ }).getByRole('checkbox').check()
    await guide.shot(admin, 'attribuer-role', 'Attribution du rôle redacteur à carol.')
    await roles.getByRole('button', { name: 'Assign', exact: true }).click()
    await expect(admin.getByRole('row').filter({ hasText: 'redacteur' })).toBeVisible()

    await carol.getByRole('button', { name: 'Se déconnecter' }).click()
    await expect(carol.getByRole('link', { name: 'Se connecter' })).toBeVisible()
    await open(carol, 'carol')
    await carol.getByRole('button', { name: TITLE }).click()
    await expect(carol.getByText('seul le propriétaire peut modifier')).toBeVisible()
    await guide.shot(carol, 'carol-redactrice', "Carol peut créer des documents, mais pas modifier celui d'alice.", carol.getByRole('button', { name: 'Nouveau document' }))
  })

  await test.step('6. Tenter de contourner les contrôles', async () => {
    const id = (await listDocuments(carol)).find((d) => d.title === TITLE)!.id
    const body = { title: 'Piraté', content: 'x', classification: 'PUBLIC' }

    // L'interface masque le bouton, mais c'est bien l'API qui refuse.
    expect(await rawFetch(carol, 'PUT', `/api/documents/${id}`, body)).toBe(403)
    expect(await rawFetch(bob, 'GET', `/api/documents/${id}`)).toBe(404)
    // Requête sans jeton anti-CSRF
    expect(await rawFetch(alice, 'DELETE', `/api/documents/${id}`, undefined, false)).toBe(403)
    // Aucun jeton accessible au JavaScript de la page
    const exposed = await alice.evaluate(() => ({
      cookies: document.cookie.split('; ').map((c) => c.split('=')[0]),
      storage: localStorage.length + sessionStorage.length,
    }))
    expect(exposed).toEqual({ cookies: ['XSRF-TOKEN'], storage: 0 })
    const session = (await alice.context().cookies('https://app.localhost:8443')).find((c) => c.name === '__Host-session')
    expect(session).toMatchObject({ httpOnly: true, secure: true, sameSite: 'Lax' })
    // Sans session
    const visitor = await newPage(browser)
    await visitor.goto('/')
    expect(await rawFetch(visitor, 'GET', '/api/documents')).toBe(401)
    await visitor.context().close()
    // Sans certificat client : par l'entrée publique, puis en contournant HAProxy depuis le réseau interne
    const refused = /certificate|ECONNRESET|socket hang up/i
    await expect(callWithoutCertificate('proxy', 8443, 'api.localhost')).rejects.toThrow(refused)
    await expect(callWithoutCertificate('api', 8443)).rejects.toThrow(refused)
    await expect(callWithoutCertificate('web', 8444)).rejects.toThrow(refused)
    // Console d'administration demandée par l'entrée publique
    const intruder = await newPage(browser)
    expect((await intruder.goto(`${LOGIN_HOST}/admin/master/console/`))!.status()).toBe(404)
    await intruder.context().close()
    // Base absente du réseau du frontend
    await expect(lookup('postgres')).rejects.toThrow(/ENOTFOUND|EAI_AGAIN/)
    guide.text(ATTACKS)

    // Rafale : HAProxy coupe avant que l'application ne soit atteinte
    const statuses = await alice.evaluate(() =>
      Promise.all(Array.from({ length: 150 }, async () => (await fetch('/bff/me')).status)),
    )
    expect(statuses).toContain(200)
    expect(statuses).toContain(429)
    guide.text(RATE_LIMIT)
    await alice.getByRole('button', { name: 'Actualiser' }).click()
    await expect(alice.getByRole('alert')).toContainText('Trop de requêtes')
    await guide.shot(alice, 'limite-debit', 'Après 150 requêtes simultanées, alice est freinée quelques secondes.', alice.getByRole('alert'))
    await expect(async () => expect(await rawFetch(alice, 'GET', '/bff/me')).toBe(200)).toPass({ timeout: 30_000, intervals: [2000] })
  })

  await test.step('7. Retirer un droit', async () => {
    guide.text(REVOKE)
    await admin.goto(`${CONSOLE}/users`)
    await admin.getByRole('link', { name: 'carol', exact: true }).click()
    const clearance = admin.getByRole('textbox', { name: 'clearance' })
    await expect(clearance).toHaveValue('CONFIDENTIAL')
    await clearance.fill('INTERNAL')
    await guide.shot(admin, 'retirer-habilitation', "L'habilitation de carol passe à INTERNAL.", clearance)
    await admin.getByRole('button', { name: 'Save', exact: true }).click()
    await expect(admin.getByText('The user has been saved')).toBeVisible()

    await carol.getByRole('button', { name: 'Se déconnecter' }).click()
    await expect(carol.getByRole('link', { name: 'Se connecter' })).toBeVisible()
    await open(carol, 'carol') // redemande le mot de passe : la session Keycloak est bien fermée
    await expect(carol.getByText('Habilitation : Interne')).toBeVisible()
    await expect(carol.getByRole('button', { name: TITLE })).toHaveCount(0)
    await guide.shot(carol, 'carol-sans-acces', "Après reconnexion, carol n'a plus accès au document.")
  })

  await test.step('8. Modifier et supprimer', async () => {
    guide.text(EDIT)
    await alice.getByRole('button', { name: 'Modifier' }).click()
    await alice.getByLabel('Classification').selectOption('INTERNAL')
    await alice.getByRole('button', { name: 'Enregistrer' }).click()
    await expect(alice.getByRole('status')).toHaveText('Document modifié.')
    await bob.getByRole('button', { name: 'Actualiser' }).click()
    await bob.getByRole('button', { name: TITLE }).click()
    await expect(bob.getByText('Lecture seule')).toBeVisible()
    await guide.shot(bob, 'bob-lecture', 'Le document est devenu interne : bob peut maintenant le lire.')

    guide.text('Alice supprime enfin son document. Une confirmation est demandée.')
    await alice.getByRole('button', { name: 'Supprimer' }).click()
    await guide.shot(alice, 'suppression', 'Confirmation avant suppression.')
    await alice.getByRole('button', { name: 'Supprimer le document' }).click()
    await expect(alice.getByRole('status')).toHaveText('Document supprimé.')
  })

  // En dernier, car la limite bloque ensuite toute connexion pendant une minute.
  await test.step('Essais de mots de passe en masse', async () => {
    const attacker = await newPage(browser)
    await attacker.goto('/')
    await attacker.getByRole('link', { name: 'Se connecter' }).click()
    await expect(attacker.locator('#kc-login')).toBeVisible()
    const statuses = await attacker.evaluate(async () => {
      const url = document.querySelector<HTMLFormElement>('#kc-form-login')!.action
      const results: number[] = []
      for (let i = 0; i < 12; i++) results.push((await fetch(url, { method: 'POST' })).status)
      return results
    })
    expect(statuses.at(-1)).toBe(429)
  })

  await deleteUser(playwright.request, 'carol')
  guide.text(OUTRO)
  guide.write()
})

// --- Outils ---

async function newPage(browser: Browser): Promise<Page> {
  return (await browser.newContext()).newPage()
}

async function signIn(page: Page, username: string, password: string) {
  await page.locator('#username').fill(username)
  await page.locator('#password').fill(password)
  await page.locator('#kc-login').click()
}

async function open(page: Page, username: string) {
  await page.goto('/')
  await page.getByRole('link', { name: 'Se connecter' }).click()
  await signIn(page, username, PASSWORD)
  await expect(page.getByRole('heading', { name: 'Documents accessibles' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Actualiser' })).toBeEnabled()
}

/** Appel depuis la page, comme le ferait un script malveillant ou un utilisateur dans la console du navigateur. */
function rawFetch(page: Page, method: string, path: string, body?: object, csrf = true): Promise<number> {
  return page.evaluate(
    async ({ method, path, body, csrf }) => {
      const token = document.cookie.match(/XSRF-TOKEN=([^;]*)/)?.[1] ?? ''
      const headers: Record<string, string> = { 'Content-Type': 'application/json' }
      if (csrf) headers['X-XSRF-TOKEN'] = token
      return (await fetch(path, { method, headers, body: body && JSON.stringify(body) })).status
    },
    { method, path, body, csrf },
  )
}

function listDocuments(page: Page): Promise<{ id: string; title: string }[]> {
  return page.evaluate(async () => (await fetch('/api/documents?size=100')).json())
}

/** Supprime les documents laissés par un parcours interrompu. */
async function deleteDocuments(page: Page) {
  for (const d of (await listDocuments(page)).filter((d) => d.title === TITLE)) {
    await rawFetch(page, 'DELETE', `/api/documents/${d.id}`)
  }
  await page.reload()
  await expect(page.getByRole('button', { name: 'Actualiser' })).toBeEnabled()
}

function callWithoutCertificate(host: string, port: number, servername = host): Promise<number> {
  return new Promise((resolve, reject) => {
    httpsRequest({ host, port, servername, path: '/', rejectUnauthorized: false, timeout: 10_000 }, (r) => resolve(r.statusCode!))
      .on('error', reject)
      .end()
  })
}

type Requests = { newContext(options: object): Promise<APIRequestContext> }

async function waitUntilReady(browser: Browser) {
  const page = await newPage(browser)
  for (const url of [`${LOGIN_HOST}/realms/zero-trust`, '/']) {
    await expect(async () => expect((await page.goto(url))!.ok()).toBe(true)).toPass({ timeout: 180_000, intervals: [2000] })
  }
  await page.context().close()
}

async function deleteUser(requests: Requests, username: string) {
  const http = await requests.newContext({ ignoreHTTPSErrors: true, baseURL: 'https://keycloak:8543' })
  const login = await http.post('/realms/master/protocol/openid-connect/token', {
    form: { grant_type: 'password', client_id: 'admin-cli', username: 'admin', password: ADMIN_PASSWORD },
  })
  expect(login.ok()).toBe(true)
  const headers = { Authorization: `Bearer ${(await login.json()).access_token}` }
  const users = await (await http.get(`/admin/realms/zero-trust/users?exact=true&username=${username}`, { headers })).json()
  for (const user of users) await http.delete(`/admin/realms/zero-trust/users/${user.id}`, { headers })
  await http.dispose()
}

// --- Textes du guide ---

const INTRO = `
<!-- Fichier généré par lab/lab.spec.ts : modifier la source, pas ce fichier. -->
# Lab : une application zero-trust de bout en bout

Ce guide montre comment démarrer le projet, comprendre sa configuration et utiliser l'application.
Il est produit par le parcours Playwright \`lab/lab.spec.ts\` : chaque capture vient d'une exécution réussie.

## Ce que contient le lab

\`\`\`mermaid
flowchart LR
  N[Navigateur<br>application Vue] -- "cookie HttpOnly" --> H[HAProxy :8443<br>filtre et limite]
  C[Client à certificat] -- "mTLS" --> H
  H -- "TLS rechiffré" --> W[web<br>BFF Spring]
  H -- "connexion" --> K[keycloak]
  H -- "relais sans déchiffrer" --> A
  W -- "mTLS, code + PKCE" --> K
  W -- "mTLS + jeton lié" --> A[api<br>Spring Boot]
  A -- "clés publiques" --> K
  A -- "mTLS, sans mot de passe" --> P[(postgres)]
\`\`\`

Le navigateur ne reçoit jamais de jeton d'accès. Le service \`web\` les garde côté serveur et les relaie à l'API avec
son propre certificat. L'API revérifie tout : l'application, l'utilisateur, puis le document demandé.

## 1. Démarrer

Prérequis : Docker avec Compose, OpenSSL et environ 4 Go de mémoire libre.

\`\`\`bash
./scripts/lab.sh up
\`\`\`

Le script génère les certificats et les mots de passe dans \`~/.zero-trust-api\`, puis construit et démarre les services
avec Docker Compose. Vault délivre à chacun son certificat. Keycloak met une à deux minutes à être prêt. Pour afficher les mots de passe :

\`\`\`bash
cat ~/.zero-trust-api/.env
\`\`\`

| Compte | Mot de passe | Département | Habilitation |
|---|---|---|---|
| \`alice\` | \`DEMO_PASSWORD\` | finance | CONFIDENTIAL |
| \`bob\` | \`DEMO_PASSWORD\` | it | INTERNAL |
| \`diane\`, lecture seule | \`DEMO_PASSWORD\` | finance | CONFIDENTIAL |
| \`admin\` (console Keycloak) | \`KEYCLOAK_ADMIN_PASSWORD\` | | |

Ouvrir <https://app.localhost:8443>. Les noms en \`.localhost\` désignent votre machine, sans rien configurer. Le navigateur affiche un avertissement, car l'autorité de certification est locale :
l'accepter pour ce lab, ici puis sur la page de Keycloak.`

const KEYCLOAK_INTRO = `
## 2. Comprendre la configuration de Keycloak

Tout est importé au démarrage depuis \`infra/realm.json\` : il n'y a rien à saisir dans cette partie. Elle montre les
réglages à reproduire sur un autre serveur.

Ouvrir <https://admin.localhost:9443/admin>, se connecter avec \`admin\`, choisir le royaume **zero-trust** puis **Clients**.
\`documents-web\` est l'application web ; \`documents-cli\` sert à \`scripts/demo.sh\`.`

const CLIENT_SETTINGS = `
### Adresses de retour et flux autorisés

Dans \`documents-web\`, onglet **Settings**. Une adresse de retour trop large permettrait de détourner une connexion.`

const CLIENT_CREDENTIALS = `
### Authentification du client

Onglet **Credentials**. Il n'y a aucun secret partagé : Keycloak reconnaît l'application à son certificat.`

const CERTIFICATE_BOUND = `
### Jetons liés au certificat

Onglet **Advanced**. Keycloak inscrit l'empreinte du certificat dans le jeton. Volé, il est inutilisable sans la clé
privée correspondante.`

const ROLE_SCOPE = `
### Réserver l'écriture à un rôle

Menu **Client scopes**, \`documents:write\`, onglet **Scope**. Sans rôle dans cette liste, Keycloak accorderait le droit
d'écrire à tout le monde. Avec \`redacteur\`, seules les personnes ayant ce rôle le reçoivent dans leur jeton.
Pour le refaire : **Realm roles** > **Create role**, puis ici **Assign role** > **Realm roles**.`

const USER_PROFILE = `
### Attributs de l'utilisateur

**Realm settings**, onglet **User profile**. Les décisions d'accès reposent sur \`department\` et \`clearance\`.
Si l'utilisateur pouvait les modifier lui-même, il choisirait ses propres droits.`

const CREATE_USER = `
## 3. Créer une utilisatrice

Menu **Users**, bouton **Add user**. L'habilitation accepte \`PUBLIC\`, \`INTERNAL\` ou \`CONFIDENTIAL\`.`

const SET_PASSWORD = `
Une fois carol créée, onglet **Credentials**, bouton **Set password**. Désactiver **Temporary** pour éviter un
changement de mot de passe à la première connexion.`

const LOGIN = `
## 4. Utiliser l'application

Sur <https://app.localhost:8443>, cliquer sur **Se connecter**. Le mot de passe est saisi chez Keycloak, jamais dans
l'application.`

const CREATE_DOCUMENT = `
### Créer un document

Cliquer sur **Nouveau document**. Le propriétaire et le département ne sont pas demandés : l'API les lit dans le jeton.`

const COMPARE = `
## 5. Comparer les droits de chacun

Utiliser une fenêtre privée par utilisateur pour garder plusieurs sessions ouvertes.

| | alice (propriétaire) | carol (finance, CONFIDENTIAL) | bob (it, INTERNAL) |
|---|---|---|---|
| Lire un document confidentiel d'alice | oui | oui, même département | non, il ne le voit pas |
| Le modifier ou le supprimer | oui | non | non |`

const BOB_DENIED = `
L'interface laisse bob choisir « Confidentiel ». Elle n'est pas une barrière : c'est l'API qui décide, et elle refuse.`

const CAROL_READS = `Carol, créée à l'étape 3, partage le département d'alice et a l'habilitation requise.
Elle n'a pas encore le rôle \`redacteur\` : l'application ne lui propose pas d'écrire, et l'API le refuserait.`

const GIVE_ROLE = `
### Donner le droit d'écrire

Dans Keycloak, menu **Users**, ouvrir carol, onglet **Role mapping**, puis **Assign role** > **Realm roles**. Un rôle
ajouté prend effet à la connexion suivante : carol se déconnecte, puis se reconnecte.`

const ATTACKS = `
## 6. Tenter de contourner les contrôles

Le parcours exécute ces tentatives et échoue si l'une d'elles réussit.

| Tentative | Résultat |
|---|---|
| Sans le rôle \`redacteur\`, carol envoie elle-même une requête de création | 403 |
| Avec ce rôle, elle envoie une requête de modification du document d'alice | 403 |
| Bob demande le document par son identifiant | 404, comme s'il n'existait pas |
| Requête de suppression sans jeton anti-CSRF | 403 |
| Appel sans session | 401 |
| Recherche d'un jeton dans la page (cookies lisibles, stockage local) | rien, hormis le jeton anti-CSRF |
| Appel de l'API sans certificat client, par HAProxy ou directement | connexion TLS refusée |
| Appel de \`web\` sans passer par HAProxy | connexion TLS refusée |
| Console d'administration par l'entrée publique | 404 |
| Douze envois de mot de passe à la suite | 429 à partir du onzième en une minute |
| Recherche de la base depuis le réseau du frontend | hôte introuvable |

Chaque décision est journalisée par l'API :

\`\`\`bash
docker compose --env-file ~/.zero-trust-api/.env logs api | grep AUDIT
\`\`\``

const RATE_LIMIT = `
### Limite de débit

HAProxy accepte 100 requêtes par adresse IP en 10 secondes, puis répond 429. L'accès revient seul quand le débit baisse.`

const REVOKE = `
## 7. Retirer un droit

Dans Keycloak, menu **Users**, ouvrir carol et abaisser son habilitation.`

const EDIT = `
Sans déconnexion, le changement s'applique au renouvellement du jeton, soit 5 minutes au plus. L'habilitation affichée
en haut de page reste celle de la connexion.

## 8. Modifier et supprimer

Alice ouvre son document, clique sur **Modifier** et le passe en « Interne ». Bob clique sur **Actualiser**.`

const OUTRO = `
## 9. Rejouer ou arrêter

\`\`\`bash
./scripts/lab.sh         # rejoue ce parcours et régénère ce guide
./scripts/lab.sh stop    # arrête en gardant les données
./scripts/lab.sh down    # arrête tout et efface les données
\`\`\`

## En cas de problème

| Symptôme | Cause probable |
|---|---|
| \`KeyError: 'ContainerConfig'\` | Ancien \`docker-compose\` 1.x : passer par \`./scripts/lab.sh up\`, qui contourne le problème |
| Page Keycloak injoignable juste après le démarrage | Keycloak n'a pas fini de démarrer, attendre une à deux minutes |
| « La connexion a échoué » | Voir \`docker compose --env-file ~/.zero-trust-api/.env logs web\` |
| Port déjà utilisé | Libérer 8443 ou 9443 |
| « Trop de requêtes » | Limite de débit de HAProxy : attendre 10 secondes, ou une minute pour la connexion |
| \`app.localhost\` introuvable | Navigateur qui ne gère pas \`.localhost\` : ajouter \`127.0.0.1 app.localhost auth.localhost admin.localhost api.localhost\` au fichier hosts |
| Certificats renouvelés mais refusés | \`./scripts/lab.sh up\` recrée les conteneurs sans toucher aux données |

Sauvegardes, certificats et mises à jour : voir [MAINTENANCE.md](MAINTENANCE.md).`
