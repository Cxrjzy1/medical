<script setup lang="ts">
import gsap from "gsap";
import { computed, nextTick, onMounted, ref, watch } from "vue";
import {
  deleteConversation,
  getConversationMessages,
  listConversations,
  sendAnonymousChat,
  sendAuthenticatedChat,
  type ChatResponse,
  type ConversationSummary,
  type RiskLevel
} from "../api/chat";
import { useAuthStore } from "../stores/auth";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  response?: ChatResponse;
}

const authStore = useAuthStore();
const messages = ref<ChatMessage[]>([]);
const conversations = ref<ConversationSummary[]>([]);
const activeConversationId = ref<string | null>(null);
const question = ref("");
const isSending = ref(false);
const isLoadingHistory = ref(false);
const errorMessage = ref("");
const anonymousSessionId = createClientId();
const chatPaneRef = ref<HTMLElement | null>(null);
const rootRef = ref<HTMLElement | null>(null);

const canSend = computed(() => question.value.trim().length > 0 && !isSending.value);
const isLoggedIn = computed(() => authStore.isAuthenticated && Boolean(authStore.accessToken));

const riskText: Record<string, string> = {
  low: "低风险",
  medium: "中风险",
  high: "高风险",
  emergency: "急症风险",
  unknown: "未识别"
};

function riskClass(level: RiskLevel | null | undefined) {
  return `risk-${level || "unknown"}`;
}

function createClientId() {
  if (globalThis.crypto && typeof globalThis.crypto.randomUUID === "function") {
    return globalThis.crypto.randomUUID();
  }

  const randomPart = Math.random().toString(36).slice(2, 12);
  return `${Date.now().toString(36)}-${randomPart}`;
}

onMounted(() => {
  if (rootRef.value) {
    gsap.fromTo(
      rootRef.value.querySelectorAll(".stagger-in"),
      { y: 18 },
      {
        y: 0,
        opacity: 1,
        duration: 0.5,
        stagger: 0.08,
        ease: "power3.out",
        clearProps: "transform,opacity"
      }
    );
  }

  void refreshConversations();
});

watch(
  () => authStore.isAuthenticated,
  () => {
    activeConversationId.value = null;
    messages.value = [];
    void refreshConversations();
  }
);

async function refreshConversations() {
  if (!authStore.accessToken) {
    conversations.value = [];
    return;
  }

  conversations.value = await listConversations(authStore.accessToken).catch(() => []);
}

async function submitQuestion() {
  const content = question.value.trim();
  if (!content || isSending.value) {
    return;
  }

  errorMessage.value = "";
  question.value = "";
  isSending.value = true;

  messages.value.push({
    id: createClientId(),
    role: "user",
    content
  });
  await animateLatestMessage();

  try {
    const response = isLoggedIn.value && authStore.accessToken
      ? await sendAuthenticatedChat(
          {
            message: content,
            conversation_id: activeConversationId.value,
            anonymous_session_id: null
          },
          authStore.accessToken
        )
      : await sendAnonymousChat({
          message: content,
          conversation_id: null,
          anonymous_session_id: anonymousSessionId
        });

    if (response.conversation_id) {
      activeConversationId.value = response.conversation_id;
    }

    messages.value.push({
      id: createClientId(),
      role: "assistant",
      content: response.answer,
      response
    });

    await animateLatestMessage();
    await refreshConversations();
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : "问答请求失败";
  } finally {
    isSending.value = false;
  }
}

async function openConversation(conversationId: string) {
  if (!authStore.accessToken || isLoadingHistory.value) {
    return;
  }

  isLoadingHistory.value = true;
  errorMessage.value = "";

  try {
    const response = await getConversationMessages(conversationId, authStore.accessToken);
    activeConversationId.value = conversationId;
    messages.value = response.messages.map((message) => ({
      id: message.id,
      role: message.role,
      content: message.content,
      response:
        message.role === "assistant"
          ? {
              conversation_id: conversationId,
              answer: message.content,
              risk_level: message.risk_level || "unknown",
            }
          : undefined
    }));

    await nextTick();
    if (chatPaneRef.value) {
      gsap.from(chatPaneRef.value.querySelectorAll(".message"), {
        y: 12,
        opacity: 0,
        duration: 0.35,
        stagger: 0.04,
        ease: "power2.out"
      });
    }
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : "读取历史失败";
  } finally {
    isLoadingHistory.value = false;
  }
}

async function removeConversation(conversationId: string) {
  if (!authStore.accessToken) {
    return;
  }

  await deleteConversation(conversationId, authStore.accessToken);
  if (activeConversationId.value === conversationId) {
    activeConversationId.value = null;
    messages.value = [];
  }
  await refreshConversations();
}

function startNewConversation() {
  activeConversationId.value = null;
  messages.value = [];

  nextTick(() => {
    if (chatPaneRef.value) {
      gsap.fromTo(
        chatPaneRef.value,
        { opacity: 0.7, y: 8 },
        { opacity: 1, y: 0, duration: 0.28, ease: "power2.out" }
      );
    }
  });
}

async function animateLatestMessage() {
  await nextTick();
  const elements = chatPaneRef.value?.querySelectorAll(".message");
  const latest = elements?.[elements.length - 1];
  if (latest) {
    gsap.from(latest, {
      y: 18,
      opacity: 0,
      duration: 0.35,
      ease: "power3.out"
    });
    latest.scrollIntoView({ behavior: "smooth", block: "end" });
  }
}

function submitOnEnter(event: KeyboardEvent) {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    void submitQuestion();
  }
}
</script>

<template>
  <section ref="rootRef" class="chat-layout">
    <aside class="history-sidebar stagger-in">
      <div class="sidebar-header">
        <div>
          <p class="eyebrow">History</p>
          <h2>问答历史</h2>
        </div>
        <button class="icon-button" type="button" title="新建会话" @click="startNewConversation">+</button>
      </div>

      <p v-if="!isLoggedIn" class="sidebar-empty">登录后自动保存问答历史。</p>
      <p v-else-if="conversations.length === 0" class="sidebar-empty">暂无历史记录。</p>

      <ul v-else class="conversation-list">
        <li v-for="conversation in conversations" :key="conversation.id">
          <button
            type="button"
            :class="{ active: activeConversationId === conversation.id }"
            @click="openConversation(conversation.id)"
          >
            <span>{{ conversation.title || "未命名会话" }}</span>
            <small>{{ riskText[conversation.risk_level] || conversation.risk_level }}</small>
          </button>
          <button class="delete-button" type="button" title="删除会话" @click="removeConversation(conversation.id)">
            ×
          </button>
        </li>
      </ul>
    </aside>

    <div class="conversation-area stagger-in">
      <section ref="chatPaneRef" class="chat-pane" aria-live="polite">
        <div v-if="messages.length === 0" class="empty-state">
          <p class="eyebrow">{{ isLoggedIn ? "Authenticated Chat" : "Anonymous Chat" }}</p>
          <h1>{{ isLoggedIn ? "登录问答会保存历史" : "无需登录也可以直接提问" }}</h1>
          <p>回答会基于 Dify Agent 和医疗知识库生成，登录后可保存历史记录。</p>
        </div>

        <article
          v-for="message in messages"
          :key="message.id"
          class="message"
          :class="message.role === 'user' ? 'message-user' : 'message-assistant'"
        >
          <div class="message-header">
            <span>{{ message.role === "user" ? "你" : "医疗问答助手" }}</span>
            <span v-if="message.response" class="risk-badge" :class="riskClass(message.response.risk_level)">
              {{ riskText[message.response.risk_level] || message.response.risk_level }}
            </span>
          </div>

          <p class="message-content">{{ message.content }}</p>
        </article>

        <div v-if="isSending" class="loading-row">
          <span class="loader"></span>
          <span>Dify Agent 正在检索知识库并生成回答...</span>
        </div>

        <p v-if="errorMessage" class="error-message">{{ errorMessage }}</p>
      </section>

      <form class="composer" @submit.prevent="submitQuestion">
        <textarea
          v-model="question"
          placeholder="例如：我最近头痛发热，需要注意什么？"
          rows="3"
          @keydown="submitOnEnter"
        ></textarea>
        <button class="primary-button" type="submit" :disabled="!canSend">
          {{ isSending ? "生成中" : "发送" }}
        </button>
      </form>
    </div>
  </section>
</template>
