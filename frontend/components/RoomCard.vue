<script setup lang="ts">
import { BedDouble, CalendarClock, ChevronRight, UserRound } from '@lucide/vue'
import { computed } from 'vue'
import type { Cleaner, Room } from '../types'

const props = defineProps<{ room: Room; cleaner?: Cleaner }>()
defineEmits<{ open: [] }>()

const openRequests = computed(() =>
  props.room.tasks.filter((task) => task.kind !== 'cleaning' && task.status === 'open').length,
)

const detail = computed(() => {
  if (openRequests.value) return `${openRequests.value} ${openRequests.value === 1 ? 'guest item' : 'guest items'}`
  return props.room.status === 'occupied' ? 'Guest in house' : 'Ready for arrival'
})
</script>

<template>
  <button
    class="room-card"
    :class="{ 'priority-card': room.arrives_today }"
    type="button"
    :aria-label="`Open room ${room.number}, ${room.status}${room.arrives_today ? ', arrival today' : ''}`"
    @click="$emit('open')"
  >
    <div class="room-card-head">
      <span class="room-icon"><BedDouble :size="20" :stroke-width="1.65" /></span>
      <ChevronRight class="card-chevron" :size="17" aria-hidden="true" />
    </div>
    <div class="room-identity">
      <strong>Room {{ room.number }}</strong>
      <span>{{ room.category }} · Floor {{ room.floor }}</span>
    </div>
    <div class="room-meta">
      <span v-if="room.arrives_today" class="priority-label"><CalendarClock :size="14" />Arrival today</span>
      <span v-if="room.status === 'dirty'" class="assignee-label">
        <span v-if="cleaner" class="avatar">{{ cleaner.initials }}</span>
        <UserRound v-else :size="15" />
        {{ cleaner?.name ?? 'Unassigned' }}
      </span>
      <span v-else-if="!room.arrives_today">{{ detail }}</span>
    </div>
  </button>
</template>
