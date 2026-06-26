<!-- ─────────────────────────────────────────────────────────────────────────────
  ExpChat — Real-time discussion (comments with @mentions)
────────────────────────────────────────────────────────────────────────────── -->
<template>
  <div class="chat-container">
    <div class="chat-messages" ref="chatContainer">
      <div v-for="(c, i) in comments" :key="i" class="chat-msg">
        <div class="chat-msg-header">
          <span class="chat-author">{{ c.author }}</span>
          <span class="chat-time">{{ formatTime(c.time) }}</span>
          <button class="chat-delete" @click="emit('delete', c.id)" :title="t('general_delete')">✕</button>
        </div>
        <div class="chat-text" v-html="renderMentions(c.text)"></div>
      </div>
      <div v-if="!comments.length" class="empty" style="padding:24px">
        <p>{{ t('exp_no_comments') }}</p>
      </div>
    </div>

    <div class="chat-input-area">
      <!-- @mention dropdown -->
      <div v-if="mentionOpen" class="mention-dropdown">
        <div
          v-for="m in filteredMembers"
          :key="m.id"
          class="mention-item"
          @click="insertMention(m.name)"
        >
          {{ m.name }}
        </div>
      </div>
      <textarea
        v-model="message"
        rows="2"
        :placeholder="t('exp_chat_ph')"
        @input="onTyping"
        @keydown.enter.exact.prevent="doSend"
        @keydown.shift.enter.exact="newline"
      ></textarea>
      <button class="btn btn-blue btn-sm" :disabled="!message.trim()" @click="doSend">
        {{ t('exp_send') }}
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { Comment } from '~/types'
const { t } = useI18n()

const props = defineProps<{
  comments: Comment[]
  expId: string
}>()

const emit = defineEmits<{
  send: [text: string]
  delete: [commentId: string]
}>()

const message = ref('')
const mentionOpen = ref(false)
const mentionSearch = ref('')
const chatContainer = ref<HTMLElement | null>(null)

// In a real app, fetch team members from a team store
const teamMembers = ref<{ id: string; name: string }[]>([])

const filteredMembers = computed(() => {
  if (!mentionSearch.value) return teamMembers.value
  return teamMembers.value.filter(m =>
    m.name.toLowerCase().includes(mentionSearch.value.toLowerCase())
  )
})

// ── Auto-scroll ──────────────────────────────────────────────────────────────
watch(() => props.comments.length, () => {
  nextTick(() => {
    if (chatContainer.value) {
      chatContainer.value.scrollTop = chatContainer.value.scrollHeight
    }
  })
})

// ── @mention handling ────────────────────────────────────────────────────────
function onTyping() {
  const text = message.value
  const cursorPos = (document.querySelector('.chat-input-area textarea') as HTMLTextAreaElement)?.selectionStart || text.length

  // Find @ before cursor
  const beforeCursor = text.substring(0, cursorPos)
  const atMatch = beforeCursor.match(/@(\w*)$/)

  if (atMatch) {
    mentionSearch.value = atMatch[1]
    mentionOpen.value = true
  } else {
    mentionOpen.value = false
  }
}

function insertMention(name: string) {
  const textarea = document.querySelector('.chat-input-area textarea') as HTMLTextAreaElement
  if (!textarea) return

  const cursorPos = textarea.selectionStart
  const beforeCursor = message.value.substring(0, cursorPos)
  const afterCursor = message.value.substring(cursorPos)

  const atIdx = beforeCursor.lastIndexOf('@')
  const newBefore = beforeCursor.substring(0, atIdx) + '@' + name + ' '
  message.value = newBefore + afterCursor
  mentionOpen.value = false

  nextTick(() => {
    textarea.focus()
    textarea.setSelectionRange(newBefore.length, newBefore.length)
  })
}

// ── Send ─────────────────────────────────────────────────────────────────────
function doSend() {
  if (!message.value.trim()) return
  emit('send', message.value.trim())
  message.value = ''
  mentionOpen.value = false
}

function newline() {
  message.value += '\n'
}

// ── Render mentions ──────────────────────────────────────────────────────────
function renderMentions(text: string) {
  return text.replace(
    /@(\w+)/g,
    '<span style="color:var(--cyan);font-weight:600">@$1</span>'
  )
}

function formatTime(d: string) {
  return new Date(d).toLocaleString()
}
</script>

<style scoped>
.chat-container {
  display: flex; flex-direction: column; height: 400px;
  background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
  overflow: hidden;
}
.chat-messages {
  flex: 1; overflow-y: auto; padding: 14px;
  display: flex; flex-direction: column; gap: 10px;
}
.chat-msg {
  padding: 8px 12px; background: rgba(0,0,0,.2); border-radius: 8px;
}
.chat-msg-header { display: flex; gap: 8px; align-items: center; margin-bottom: 4px; }
.chat-author { font-weight: 700; font-size: 12px; }
.chat-time { font-size: 10px; color: var(--muted); }
.chat-delete {
  margin-left: auto; background: none; border: none; cursor: pointer;
  color: var(--muted); font-size: 10px; padding: 1px 4px; border-radius: 3px;
  opacity: 0; transition: opacity .15s, color .15s;
}
.chat-msg:hover .chat-delete { opacity: 1; }
.chat-delete:hover { color: var(--red); }
.chat-text { font-size: 13px; line-height: 1.5; }
.chat-input-area {
  display: flex; gap: 8px; padding: 12px;
  border-top: 1px solid var(--border); position: relative;
}
.chat-input-area textarea {
  flex: 1; padding: 8px 12px; border: 1.5px solid var(--border); border-radius: 8px;
  background: rgba(0,0,0,.3); color: var(--text); resize: none; font-family: inherit; font-size: 13px;
}
.chat-input-area textarea:focus { border-color: var(--cyan); outline: none; }

.mention-dropdown {
  position: absolute; bottom: 100%; left: 12px; margin-bottom: 4px;
  background: var(--surface2); border: 1px solid var(--border2); border-radius: 8px;
  min-width: 180px; max-height: 150px; overflow-y: auto; z-index: 20;
}
.mention-item {
  padding: 8px 14px; cursor: pointer; font-size: 13px; color: var(--text);
}
.mention-item:hover { background: var(--cyan-dim); }
</style>
