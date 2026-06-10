<script setup lang="ts">
import gsap from "gsap";
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";

const router = useRouter();
const authStore = useAuthStore();
const mode = ref<"login" | "register">("login");
const account = ref("");
const email = ref("");
const displayName = ref("");
const password = ref("");
const errorMessage = ref("");
const isSubmitting = ref(false);
const panelRef = ref<HTMLElement | null>(null);

onMounted(() => {
  if (panelRef.value) {
    gsap.from(panelRef.value, {
      y: 24,
      opacity: 0,
      duration: 0.55,
      ease: "power3.out"
    });
  }
});

async function submit() {
  errorMessage.value = "";
  isSubmitting.value = true;

  try {
    if (mode.value === "login") {
      await authStore.login(account.value, password.value);
    } else {
      await authStore.register(email.value, password.value, displayName.value);
    }

    await router.push("/");
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : "认证失败";
  } finally {
    isSubmitting.value = false;
  }
}

function switchMode(nextMode: "login" | "register") {
  mode.value = nextMode;
  errorMessage.value = "";

  if (panelRef.value) {
    gsap.fromTo(
      panelRef.value,
      { x: nextMode === "login" ? -12 : 12, opacity: 0.75 },
      { x: 0, opacity: 1, duration: 0.28, ease: "power2.out" }
    );
  }
}
</script>

<template>
  <section class="auth-layout">
    <div ref="panelRef" class="auth-panel">
      <div class="auth-copy">
        <p class="eyebrow">Account</p>
        <h1>{{ mode === "login" ? "登录后保存问答历史" : "创建账号并开始记录" }}</h1>
        <p>登录用户的问答会保存到后端 MySQL，之后可以按会话查看历史记录。</p>
      </div>

      <div class="segmented-control">
        <button type="button" :class="{ active: mode === 'login' }" @click="switchMode('login')">
          登录
        </button>
        <button type="button" :class="{ active: mode === 'register' }" @click="switchMode('register')">
          注册
        </button>
      </div>

      <form class="auth-form" @submit.prevent="submit">
        <label v-if="mode === 'login'">
          <span>邮箱或手机号</span>
          <input v-model="account" type="text" autocomplete="username" required />
        </label>

        <template v-else>
          <label>
            <span>邮箱</span>
            <input v-model="email" type="email" autocomplete="email" required />
          </label>
          <label>
            <span>显示名称</span>
            <input v-model="displayName" type="text" autocomplete="nickname" />
          </label>
        </template>

        <label>
          <span>密码</span>
          <input v-model="password" type="password" autocomplete="current-password" required minlength="8" />
        </label>

        <p v-if="errorMessage" class="error-message">{{ errorMessage }}</p>

        <button class="primary-button" type="submit" :disabled="isSubmitting">
          {{ isSubmitting ? "处理中..." : mode === "login" ? "登录" : "注册并登录" }}
        </button>
      </form>
    </div>
  </section>
</template>
