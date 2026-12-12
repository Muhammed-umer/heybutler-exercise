<script setup lang="ts">
import { CircleCheck, MessageSquareText, Plus, X } from '@lucide/vue'
import { computed, ref } from 'vue'
import type { Review, Room } from '../types'
import { api, messageFrom } from '../api'

const props = defineProps<{ reviews: Review[]; rooms: Room[] }>()
const emit = defineEmits<{ changed: [message: string] }>()
const activeId = ref<string | null>(null)
const items = ref([{ kind: 'task', title: '' }])
const busy = ref(false)
const error = ref('')
const activeReview = computed(() => props.reviews.find((review) => review.id === activeId.value))
const canAdd = computed(() => props.rooms.some((room) =>
  room.number === activeReview.value?.room && room.status === 'occupied' && room.stay_id === activeReview.value?.stay_id,
))

function open(id: string) {
  activeId.value = id
  items.value = [{ kind: 'task', title: '' }]
  error.value = ''
}

async function resolve(id: string, closeOnly = false) {
  error.value = ''
  busy.value = true
  try {
    await api(`/guest/requests/${id}/review`, 'POST', {
      items: closeOnly ? [] : items.value.map((item) => ({ ...item, title: item.title.trim() })),
    })
    activeId.value = null
    emit('changed', closeOnly ? 'Request closed.' : 'Items added to the room.')
  } catch (failure) {
    error.value = messageFrom(failure)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div v-if="!reviews.length" class="content-card empty-state">
    <span class="section-icon"><CircleCheck :size="23" /></span>
    <h2>You're all caught up</h2>
    <p>Guest messages that need staff attention will appear here.</p>
  </div>
  <section v-for="review in reviews" :key="review.id" class="content-card review-card">
    <div class="section-heading">
      <span class="section-icon"><MessageSquareText :size="21" /></span>
      <div><h2>Room {{ review.room }}</h2><p>{{ review.reason }}</p></div>
    </div>
    <blockquote>{{ review.message }}</blockquote>
    <button v-if="activeId !== review.id" class="button secondary" type="button" :disabled="busy" @click="open(review.id)">
      Review request
    </button>
    <form v-else @submit.prevent="resolve(review.id)">
      <template v-if="canAdd">
        <div v-for="(item, index) in items" :key="index" class="review-item">
          <select v-model="item.kind" :aria-label="`Item ${index + 1} type`" :disabled="busy">
            <option value="task">Task</option><option value="note">Note</option>
          </select>
          <input v-model="item.title" :aria-label="`Item ${index + 1} description`"
            placeholder="What should staff do or know?" maxlength="160" required :disabled="busy" />
          <button v-if="items.length > 1" class="icon-button" type="button" :aria-label="`Remove item ${index + 1}`"
            :disabled="busy" @click="items.splice(index, 1)"><X :size="18" /></button>
        </div>
        <button v-if="items.length < 5" class="text-button add-item" type="button" :disabled="busy"
          @click="items.push({ kind: 'task', title: '' })"><Plus :size="15" /> Add another item</button>
      </template>
      <p v-else class="muted">This guest's stay has ended. You can close the request after reviewing the message.</p>
      <p v-if="error" class="error-box" role="alert">{{ error }}</p>
      <div class="form-actions">
        <button class="button secondary" type="button" :disabled="busy" @click="resolve(review.id, true)">
          Close without items
        </button>
        <button v-if="canAdd" class="button primary" type="submit" :disabled="busy || items.some((item) => !item.title.trim())">
          Add to room
        </button>
      </div>
    </form>
  </section>
</template>
