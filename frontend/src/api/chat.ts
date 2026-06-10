import { apiRequest } from "./http";

export type RiskLevel = "low" | "medium" | "high" | "emergency" | "unknown" | string;

export interface ChatResponse {
  conversation_id: string | null;
  answer: string;
  risk_level: RiskLevel;
}

export interface ChatRequest {
  message: string;
  conversation_id?: string | null;
  anonymous_session_id?: string | null;
}

export interface ConversationSummary {
  id: string;
  title: string | null;
  risk_level: string;
  created_at: string;
  updated_at: string;
}

export interface MessageDetail {
  id: string;
  role: "user" | "assistant";
  content: string;
  risk_level: string | null;
  created_at: string;
}

export interface ConversationMessagesResponse {
  conversation: ConversationSummary;
  messages: MessageDetail[];
}

export function sendAnonymousChat(payload: ChatRequest): Promise<ChatResponse> {
  return apiRequest<ChatResponse>("/api/v1/chat/anonymous", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function sendAuthenticatedChat(
  payload: ChatRequest,
  accessToken: string
): Promise<ChatResponse> {
  return apiRequest<ChatResponse>(
    "/api/v1/chat",
    {
      method: "POST",
      body: JSON.stringify(payload)
    },
    accessToken
  );
}

export function listConversations(accessToken: string): Promise<ConversationSummary[]> {
  return apiRequest<ConversationSummary[]>("/api/v1/chat/conversations", {}, accessToken);
}

export function getConversationMessages(
  conversationId: string,
  accessToken: string
): Promise<ConversationMessagesResponse> {
  return apiRequest<ConversationMessagesResponse>(
    `/api/v1/chat/conversations/${conversationId}/messages`,
    {},
    accessToken
  );
}

export function deleteConversation(
  conversationId: string,
  accessToken: string
): Promise<{ conversation_id: string; deleted: boolean }> {
  return apiRequest<{ conversation_id: string; deleted: boolean }>(
    `/api/v1/chat/conversations/${conversationId}`,
    { method: "DELETE" },
    accessToken
  );
}
