import { apiRequest } from "./http";

export interface RegisterPayload {
  email?: string | null;
  phone?: string | null;
  password: string;
  display_name?: string | null;
}

export interface LoginPayload {
  account: string;
  password: string;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface UserPublic {
  id: string;
  email: string | null;
  phone: string | null;
  display_name: string | null;
  is_active: boolean;
  created_at: string;
}

export function registerUser(payload: RegisterPayload): Promise<UserPublic> {
  return apiRequest<UserPublic>("/api/v1/auth/register", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function loginUser(payload: LoginPayload): Promise<TokenPair> {
  return apiRequest<TokenPair>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function getCurrentUser(accessToken: string): Promise<UserPublic> {
  return apiRequest<UserPublic>("/api/v1/users/me", {}, accessToken);
}
