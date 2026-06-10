<script setup lang="ts">
import { onMounted } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "./stores/auth";

const authStore = useAuthStore();
const router = useRouter();

onMounted(() => {
  void authStore.hydrate();
});

function logout() {
  authStore.logout();
  void router.push("/");
}
</script>

<template>
  <main class="app-shell">
    <header class="topbar">
      <RouterLink class="brand" to="/">
        <span class="brand-mark">M</span>
        <span>
          <span class="eyebrow">Medical QA</span>
          <strong>医疗问答系统</strong>
        </span>
      </RouterLink>

      <nav class="nav-actions">
        <span v-if="authStore.user" class="user-chip">
          {{ authStore.user.display_name || authStore.user.email || "已登录" }}
        </span>
        <RouterLink v-if="!authStore.isAuthenticated" class="ghost-button" to="/auth">登录 / 注册</RouterLink>
        <button v-else class="ghost-button" type="button" @click="logout">退出</button>
      </nav>
    </header>

    <RouterView v-slot="{ Component }">
      <Transition name="page-fade" mode="out-in">
        <component :is="Component" />
      </Transition>
    </RouterView>
  </main>
</template>
