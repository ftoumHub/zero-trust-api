<script setup lang="ts">
import { reactive } from 'vue'
import { LABELS, LEVELS, type Document, type DocumentInput } from '../api'

const props = defineProps<{ document: Document | null; busy: boolean }>()
const emit = defineEmits<{ save: [DocumentInput]; cancel: [] }>()

const form = reactive<DocumentInput>({
  title: props.document?.title ?? '',
  content: props.document?.content ?? '',
  classification: props.document?.classification ?? 'INTERNAL',
})
</script>

<template>
  <form @submit.prevent="emit('save', { ...form })">
    <h2>{{ document ? 'Modifier le document' : 'Nouveau document' }}</h2>
    <label>Titre <input v-model.trim="form.title" required maxlength="200" /></label>
    <label>Contenu <textarea v-model="form.content" rows="8" maxlength="10000"></textarea></label>
    <!-- Tous les niveaux sont proposés : c'est l'API qui décide, pas l'interface. -->
    <label>
      Classification
      <select v-model="form.classification">
        <option v-for="level in LEVELS" :key="level" :value="level">{{ LABELS[level] }}</option>
      </select>
    </label>
    <div class="actions">
      <button :disabled="busy">Enregistrer</button>
      <button type="button" class="quiet" :disabled="busy" @click="emit('cancel')">Annuler</button>
    </div>
  </form>
</template>
