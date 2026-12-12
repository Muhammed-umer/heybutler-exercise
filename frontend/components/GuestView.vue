<script setup lang="ts">
import { ArrowLeft, BedDouble, Check, MessageCircle, Send } from '@lucide/vue'
import { computed, onMounted, ref } from 'vue'
import { api, boardLink, messageFrom } from '../api'
import type { GuestReceipt, GuestRoom } from '../types'

const rooms = ref<GuestRoom[]>([])
const room = ref('')
const message = ref('')
const loading = ref(true)
const submitting = ref(false)
const error = ref('')
const roomError = ref('')
const receipt = ref<GuestReceipt | null>(null)
const staffLink = boardLink('/')
let attempt: { request_id: string; room: string; message: string } | null = null

const statusMessage = computed(() => {
  if (receipt.value?.status === 'needs_review') return 'A staff member will review your message.'
  if (receipt.value?.status === 'processing') return 'Your message is saved and is being processed.'
  return 'Your message is with the hotel team.'
})

async function loadRooms() {
  roomError.value = ''
  loading.value = true
  try {
    rooms.value = await api<GuestRoom[]>('/guest/rooms')
    if (!rooms.value.some((item) => item.number === room.value)) room.value = ''
  } catch (failure) {
    roomError.value = messageFrom(failure)
  } finally {
    loading.value = false
  }
}

async function submit() {
  if (submitting.value || !room.value || message.value.trim().length < 3) return
  error.value = ''
  const trimmed = message.value.trim()
  if (attempt?.room !== room.value || attempt.message !== trimmed) {
    attempt = { request_id: crypto.randomUUID(), room: room.value, message: trimmed }
  }
  submitting.value = true
  try {
    receipt.value = await api<GuestReceipt>('/guest/requests', 'POST', attempt)
  } catch (failure) {
    error.value = messageFrom(failure)
  } finally {
    submitting.value = false
  }
}

function anotherRequest() {
  receipt.value = null
  message.value = ''
  attempt = null
  void loadRooms()
}

onMounted(loadRooms)
</script>

<template>
  <div class="guest-page">
    <header class="guest-header">
      <a :href="staffLink" class="brand"><span class="brand-icon"><BedDouble :size="21" /></span><span>Roomline</span></a>
      <a :href="staffLink" class="button secondary"><ArrowLeft :size="16" /> Staff board</a>
    </header>
    <main class="guest-content">
      <span class="guest-icon"><MessageCircle :size="29" :stroke-width="1.7" /></span>
      <h1>How can we help?</h1>
      <p class="page-description">Send a request to the hotel team during your stay.</p>

      <div v-if="receipt" class="content-card guest-success" role="status">
        <span class="section-icon success-icon"><Check :size="23" /></span>
        <h2>Request received</h2>
        <p>{{ statusMessage }} <strong>Room {{ room }}</strong></p>
        <blockquote>{{ message }}</blockquote>
        <button class="button secondary" type="button" @click="anotherRequest">Send another request</button>
      </div>
      <form v-else class="content-card guest-form" @submit.prevent="submit">
        <label for="guest-room">Your room</label>
        <select id="guest-room" v-model="room" :disabled="loading || submitting || !!roomError" required>
          <option value="">{{ loading ? 'Loading occupied rooms…' : 'Choose a demo room' }}</option>
          <option v-for="option in rooms" :key="option.number" :value="option.number">
            Room {{ option.number }} · {{ option.category }}
          </option>
        </select>
        <p v-if="roomError" class="error-box" role="alert">{{ roomError }}</p>
        <button v-if="roomError" class="text-button" type="button" @click="loadRooms">Retry room list</button>
        <p v-else-if="!loading && !rooms.length" class="muted">
          Check in a guest from a Ready room on the staff board to make it available here.
        </p>
        <label for="guest-message">What do you need?</label>
        <textarea id="guest-message" v-model="message" rows="5" maxlength="600" minlength="3"
          placeholder="Could we get fresh towels, please?" :disabled="submitting" aria-describedby="guest-demo-hint" required />
        <p id="guest-demo-hint" class="input-hint">Use a fictional request for this demo.</p>
        <p v-if="error" class="error-box" role="alert">{{ error }}</p>
        <div class="form-actions">
          <span class="character-count">{{ message.length }} / 600</span>
          <button class="button primary" type="submit" :disabled="submitting || loading || !room || message.trim().length < 3">
            <Send :size="16" /> {{ submitting ? 'Sending…' : 'Send request' }}
          </button>
        </div>
      </form>
    </main>
  </div>
</template>
