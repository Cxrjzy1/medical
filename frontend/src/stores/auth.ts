import { defineStore } from "pinia";
import { computed, ref } from "vue";
import { getCurrentUser, loginUser, registerUser, type UserPublic } from "../api/auth";

const ACCESS_TOKEN_KEY = "medical_qa_access_token";
const REFRESH_TOKEN_KEY = "medical_qa_refresh_token";

export const useAuthStore = defineStore("auth", () => {
  const accessToken = ref(localStorage.getItem(ACCESS_TOKEN_KEY));
  const refreshToken = ref(localStorage.getItem(REFRESH_TOKEN_KEY));
  const user = ref<UserPublic | null>(null);
  const isAuthenticated = computed(() => Boolean(accessToken.value));

  function saveTokens(tokens: { access_token: string; refresh_token: string }) {
    accessToken.value = tokens.access_token;
    refreshToken.value = tokens.refresh_token;
    localStorage.setItem(ACCESS_TOKEN_KEY, tokens.access_token);
    localStorage.setItem(REFRESH_TOKEN_KEY, tokens.refresh_token);
  }

  async function login(account: string, password: string) {
    const tokens = await loginUser({ account, password });
    saveTokens(tokens);
    user.value = await getCurrentUser(tokens.access_token);
  }

  async function register(email: string, password: string, displayName?: string) {
    await registerUser({
      email,
      password,
      display_name: displayName || null
    });
    await login(email, password);
  }

  async function hydrate() {
    if (!accessToken.value || user.value) {
      return;
    }

    try {
      user.value = await getCurrentUser(accessToken.value);
    } catch {
      logout();
    }
  }

  function logout() {
    accessToken.value = null;
    refreshToken.value = null;
    user.value = null;
    localStorage.removeItem(ACCESS_TOKEN_KEY);
    localStorage.removeItem(REFRESH_TOKEN_KEY);
  }

  return {
    accessToken,
    refreshToken,
    user,
    isAuthenticated,
    login,
    register,
    hydrate,
    logout
  };
});
