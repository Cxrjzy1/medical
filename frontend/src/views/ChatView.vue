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
  type NearbyPlace,
  type RiskLevel
} from "../api/chat";
import { useAuthStore } from "../stores/auth";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  response?: ChatResponse;
}

interface ClientLocation {
  longitude: number;
  latitude: number;
}

const authStore = useAuthStore();
const messages = ref<ChatMessage[]>([]);
const conversations = ref<ConversationSummary[]>([]);
const activeConversationId = ref<string | null>(null);
const question = ref("");
const isSending = ref(false);
const isLoadingHistory = ref(false);
const errorMessage = ref("");
const locationMessage = ref("");
const enablePlaceSearch = ref(false);
const clientLocation = ref<ClientLocation | null>(null);
const usingDemoLocation = ref(false);
const anonymousSessionId = createClientId();
const chatPaneRef = ref<HTMLElement | null>(null);
const rootRef = ref<HTMLElement | null>(null);

const canSend = computed(() => question.value.trim().length > 0 && !isSending.value);
const isLoggedIn = computed(() => authStore.isAuthenticated && Boolean(authStore.accessToken));
const latestAssistantResponse = computed(() => {
  const assistant = [...messages.value].reverse().find((message) => message.response);
  return assistant?.response;
});
const workflowSteps = ["症状理解", "RAG 检索", "风险分诊", "科室推荐", "附近机构"];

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
      { y: 18, opacity: 0 },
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

watch(enablePlaceSearch, async (enabled) => {
  if (!enabled) {
    locationMessage.value = "";
    usingDemoLocation.value = false;
    return;
  }

  if (usingDemoLocation.value) {
    return;
  }

  await requestLocation();
});

async function refreshConversations() {
  if (!authStore.accessToken) {
    conversations.value = [];
    return;
  }

  conversations.value = await listConversations(authStore.accessToken).catch(() => []);
}

async function requestLocation() {
  usingDemoLocation.value = false;

  if (!navigator.geolocation) {
    locationMessage.value = "当前浏览器不支持定位，可使用示例位置演示附近机构查询。";
    enablePlaceSearch.value = false;
    return;
  }

  locationMessage.value = "正在获取当前位置...";
  navigator.geolocation.getCurrentPosition(
    (position) => {
      clientLocation.value = {
        longitude: position.coords.longitude,
        latitude: position.coords.latitude
      };
      locationMessage.value = "已获取当前位置，本轮问答会尝试查询附近药店或医院。";
    },
    () => {
      clientLocation.value = null;
      enablePlaceSearch.value = false;
      locationMessage.value = "定位授权失败，已关闭附近机构查询。";
    },
    { enableHighAccuracy: false, timeout: 8000, maximumAge: 300000 }
  );
}

function canUseBrowserLocation() {
  const hostname = window.location.hostname;
  const isLocalhost = ["localhost", "127.0.0.1", "::1"].includes(hostname);
  return window.isSecureContext || isLocalhost;
}

function handlePlaceSearchToggle(event: Event) {
  const checkbox = event.target as HTMLInputElement;

  if (!checkbox.checked) {
    enablePlaceSearch.value = false;
    return;
  }

  if (!canUseBrowserLocation()) {
    checkbox.checked = false;
    enablePlaceSearch.value = false;
    clientLocation.value = null;
    usingDemoLocation.value = false;
    locationMessage.value = "当前 HTTP 环境浏览器禁止定位，请先使用示例位置访问。";
    return;
  }

  enablePlaceSearch.value = true;
}

function useDemoLocation() {
  usingDemoLocation.value = true;
  clientLocation.value = {
    longitude: 118.7969,
    latitude: 32.0603
  };
  enablePlaceSearch.value = true;
  locationMessage.value = "已使用南京市中心示例位置，可用于演示附近药店/医院查询。";
}

function useQuickQuestion(text: string) {
  question.value = text;
  nextTick(() => {
    const composer = rootRef.value?.querySelector(".composer");
    if (!composer) {
      return;
    }

    gsap.fromTo(
      composer,
      { boxShadow: "0 0 0 rgba(37, 99, 235, 0)" },
      { boxShadow: "0 0 0 4px rgba(37, 99, 235, 0.12)", duration: 0.25, yoyo: true, repeat: 1 }
    );
  });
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
    const payload = {
      message: content,
      conversation_id: activeConversationId.value,
      anonymous_session_id: isLoggedIn.value ? null : anonymousSessionId,
      location: enablePlaceSearch.value ? clientLocation.value : null,
      enable_place_search: enablePlaceSearch.value
    };
    const response =
      isLoggedIn.value && authStore.accessToken
        ? await sendAuthenticatedChat(payload, authStore.accessToken)
        : await sendAnonymousChat(payload);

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
              risk_level: message.risk_level || "unknown"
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

function medicineSummary(response?: ChatResponse) {
  const advice = response?.medicine_advice;
  if (!advice) {
    return "暂无药品参考。";
  }

  const note = advice.note;
  if (typeof note === "string" && note) {
    return note;
  }

  const items = advice.items;
  if (Array.isArray(items) && items.length > 0) {
    return items
      .map((item) => {
        const record = item as Record<string, string>;
        return `${record.name || "药品"}：${record.purpose || "按说明书或医嘱使用"}`;
      })
      .join("\n");
  }

  return "暂无药品参考。";
}

function placeDistance(place: NearbyPlace) {
  return place.distance ? `${place.distance} 米` : "距离未知";
}

function amapSearchUrl(place: NearbyPlace) {
  const keyword = encodeURIComponent(`${place.name} ${place.address || ""}`);
  return `https://uri.amap.com/search?keyword=${keyword}`;
}
</script>

<template>
  <section ref="rootRef" class="chat-workspace">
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

    <main class="conversation-area stagger-in">
      <section ref="chatPaneRef" class="chat-pane" aria-live="polite">
        <div v-if="messages.length === 0" class="empty-state">
          <p class="eyebrow">{{ isLoggedIn ? "Authenticated Chat" : "Anonymous Chat" }}</p>
          <h1>{{ isLoggedIn ? "登录问答会保存历史" : "无需登录也可以直接提问" }}</h1>
          <p>系统会调用 Dify RAG 生成基础回答，再由 LangGraph 多智能体补充分诊科室、药品参考和安全提醒。</p>
          <div class="quick-prompts">
            <button type="button" @click="useQuickQuestion('我最近头痛发热，需要注意什么？')">
              头痛发热
            </button>
            <button type="button" @click="useQuickQuestion('小朋友咳嗽流鼻涕，可以先怎么处理？')">
              儿童咳嗽
            </button>
            <button type="button" @click="useQuickQuestion('脚踝扭伤肿痛，应该挂什么科？')">
              外伤分诊
            </button>
          </div>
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

          <div v-if="message.response?.nearby_places?.length" class="place-strip">
            <div v-for="place in message.response.nearby_places" :key="`${place.name}-${place.address}`">
              <strong>{{ place.name }}</strong>
              <span>{{ place.address || "暂无地址" }}</span>
              <a :href="amapSearchUrl(place)" target="_blank" rel="noreferrer">打开地图搜索</a>
            </div>
          </div>
        </article>

        <div v-if="isSending" class="loading-row">
          <span class="loader"></span>
          <span>多智能体正在检索知识库、判断风险并生成回答...</span>
        </div>

        <p v-if="errorMessage" class="error-message">{{ errorMessage }}</p>
      </section>

      <form class="composer" @submit.prevent="submitQuestion">
        <div class="composer-main">
          <textarea
            v-model="question"
            placeholder="例如：我最近头痛发热，附近可以去哪里买药或就医？"
            rows="3"
            @keydown="submitOnEnter"
          ></textarea>
          <label class="location-toggle">
            <input :checked="enablePlaceSearch" type="checkbox" @change="handlePlaceSearchToggle" />
            <span>查询附近药店/医院</span>
          </label>
          <button class="text-button" type="button" @click="useDemoLocation">使用南京示例位置</button>
          <p v-if="locationMessage" class="location-message">{{ locationMessage }}</p>
        </div>
        <button class="primary-button" type="submit" :disabled="!canSend">
          {{ isSending ? "生成中" : "发送" }}
        </button>
      </form>
    </main>

    <aside class="insight-panel stagger-in">
      <div class="insight-card workflow-card">
        <p class="eyebrow">Workflow</p>
        <h2>多智能体流程</h2>
        <ol class="workflow-list">
          <li v-for="step in workflowSteps" :key="step">{{ step }}</li>
        </ol>
      </div>

      <div class="insight-card">
        <p class="eyebrow">Triage</p>
        <h2>分诊建议</h2>
        <span class="risk-badge large" :class="riskClass(latestAssistantResponse?.risk_level)">
          {{ riskText[latestAssistantResponse?.risk_level || "unknown"] }}
        </span>
        <p class="insight-primary">
          {{ latestAssistantResponse?.department_recommendation?.primary || "等待问答后生成" }}
        </p>
        <p class="insight-muted">
          {{ latestAssistantResponse?.department_recommendation?.reason || "系统会根据症状、风险和儿童/外伤等线索推荐科室。" }}
        </p>
      </div>

      <div class="insight-card">
        <p class="eyebrow">Medicine</p>
        <h2>药品参考</h2>
        <p class="message-content compact">{{ medicineSummary(latestAssistantResponse) }}</p>
      </div>

      <div class="insight-card">
        <p class="eyebrow">Nearby</p>
        <h2>附近机构</h2>
        <img
          v-if="latestAssistantResponse?.map_image_url"
          class="map-preview"
          :src="latestAssistantResponse.map_image_url"
          alt="附近医疗机构地图"
        />
        <ul v-if="latestAssistantResponse?.nearby_places?.length" class="place-list">
          <li v-for="place in latestAssistantResponse.nearby_places" :key="`${place.name}-${place.address}`">
            <strong>{{ place.name }}</strong>
            <span>{{ place.address || "暂无地址" }}</span>
            <small>{{ placeDistance(place) }}</small>
            <a :href="amapSearchUrl(place)" target="_blank" rel="noreferrer">在高德中查看</a>
          </li>
        </ul>
        <p v-else class="insight-muted">开启位置查询后，低风险普通症状优先查药店，高风险或急症优先查医院。</p>
      </div>
    </aside>
  </section>
</template>
