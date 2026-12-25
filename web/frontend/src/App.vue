<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import * as api from './api'
import DocumentForm from './components/DocumentForm.vue'

const user = ref<api.Me | null>(null)
const ready = ref(false)
const documents = ref<api.Document[]>([])
const page = ref(0)
const selected = ref<api.Document | null>(null)
const mode = ref<'view' | 'create' | 'edit'>('view')
const confirming = ref(false)
const busy = ref(false)
const error = ref('')
const notice = ref('')

const canEdit = computed(() => !!user.value?.canWrite && selected.value?.ownerId === user.value.id)
const date = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'medium', timeStyle: 'short' })

onMounted(async () => {
  if (new URLSearchParams(location.search).has('erreur')) error.value = 'La connexion a échoué. Réessayez.'
  try {
    user.value = await api.me()
  } catch (e) {
    if (!(e instanceof api.HttpError && e.status === 401)) error.value = message(e)
  }
  ready.value = true
  if (user.value) await run(load)
})

function message(e: unknown) {
  return e instanceof api.HttpError ? e.message : 'Le serveur est injoignable. Vérifiez votre connexion.'
}

async function run(action: () => Promise<void>) {
  busy.value = true
  error.value = notice.value = ''
  try {
    await action()
  } catch (e) {
    if (e instanceof api.HttpError && e.status === 401) user.value = null
    error.value = message(e)
  } finally {
    busy.value = false
  }
}

async function load() {
  documents.value = await api.list(page.value)
  selected.value = documents.value.find((d) => d.id === selected.value?.id) ?? null
  if (!selected.value && mode.value === 'edit') mode.value = 'view'
}

function show(document: api.Document | null, next: typeof mode.value = 'view') {
  selected.value = document
  mode.value = next
  confirming.value = false
  error.value = notice.value = ''
}

const goTo = (target: number) =>
  run(async () => {
    page.value = target
    await load()
  })

const save = (input: api.DocumentInput) =>
  run(async () => {
    const editing = mode.value === 'edit' ? selected.value : null
    const saved = editing ? await api.update(editing.id, input) : await api.create(input)
    page.value = 0
    selected.value = saved
    mode.value = 'view'
    await load()
    notice.value = editing ? 'Document modifié.' : 'Document créé.'
  })

const remove = () =>
  run(async () => {
    await api.remove(selected.value!.id)
    show(null)
    await load()
    notice.value = 'Document supprimé.'
  })

const logout = () => run(async () => location.assign(await api.logout()))
</script>

<template>
  <header v-if="user">
    <strong>Documents</strong>
    <p class="identity">
      {{ user.name }}
      <span>Département : {{ user.department ?? 'non renseigné' }}</span>
      <span>Habilitation : {{ api.LABELS[user.clearance ?? 'PUBLIC'] }}</span>
    </p>
    <button class="quiet" :disabled="busy" @click="logout">Se déconnecter</button>
  </header>

  <main v-if="ready && !user" class="welcome">
    <h1>Documents</h1>
    <p>Chaque accès est vérifié : votre identité, votre habilitation et le document demandé.</p>
    <p v-if="error" class="message error" role="alert">{{ error }}</p>
    <a class="button" href="/oauth2/authorization/keycloak">Se connecter</a>
  </main>

  <main v-else-if="user" class="workspace">
    <section class="list" aria-label="Liste des documents">
      <div class="bar">
        <h1>Documents accessibles</h1>
        <button v-if="user.canWrite" :disabled="busy" @click="show(null, 'create')">Nouveau document</button>
      </div>
      <ul v-if="documents.length">
        <li v-for="d in documents" :key="d.id">
          <button class="row" :aria-current="d.id === selected?.id" @click="show(d)">
            <span class="title">{{ d.title }}</span>
            <span class="level" :data-level="d.classification">{{ api.LABELS[d.classification] }}</span>
            <span class="meta">{{ d.ownerId === user.id ? 'Vous' : 'Autre propriétaire' }}, {{ date.format(new Date(d.updatedAt)) }}</span>
          </button>
        </li>
      </ul>
      <p v-else-if="!busy" class="empty">Aucun document accessible avec vos droits.{{ user.canWrite ? ' Créez le premier.' : '' }}</p>
      <div v-if="page > 0 || documents.length === api.PAGE_SIZE" class="bar">
        <button class="quiet" :disabled="busy || page === 0" @click="goTo(page - 1)">Précédents</button>
        <button class="quiet" :disabled="busy || documents.length < api.PAGE_SIZE" @click="goTo(page + 1)">Suivants</button>
      </div>
      <button class="quiet" :disabled="busy" @click="run(load)">Actualiser</button>
    </section>

    <section class="detail" aria-label="Détail">
      <p v-if="error" class="message error" role="alert">{{ error }}</p>
      <p v-if="notice" class="message" role="status">{{ notice }}</p>

      <DocumentForm
        v-if="mode !== 'view'"
        :key="mode + selected?.id"
        :document="mode === 'edit' ? selected : null"
        :busy="busy"
        @save="save"
        @cancel="show(selected)"
      />
      <article v-else-if="selected">
        <h2>{{ selected.title }}</h2>
        <p class="meta">
          <span class="level" :data-level="selected.classification">{{ api.LABELS[selected.classification] }}</span>
          Département : {{ selected.department ?? 'non renseigné' }}
        </p>
        <p class="content">{{ selected.content }}</p>
        <div v-if="canEdit && !confirming" class="actions">
          <button :disabled="busy" @click="show(selected, 'edit')">Modifier</button>
          <button class="quiet" :disabled="busy" @click="confirming = true">Supprimer</button>
        </div>
        <div v-else-if="canEdit" class="actions">
          <span>Supprimer définitivement ?</span>
          <button class="danger" :disabled="busy" @click="remove">Supprimer le document</button>
          <button class="quiet" :disabled="busy" @click="confirming = false">Annuler</button>
        </div>
        <p v-else class="meta">
          Lecture seule :
          {{ user.canWrite ? 'seul le propriétaire peut modifier ce document.' : "votre compte n'a pas le droit d'écrire." }}
        </p>
      </article>
      <p v-else class="empty">Sélectionnez un document pour le lire.</p>
    </section>
  </main>
</template>
