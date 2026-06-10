from dataclasses import dataclass, field

from app.schemas.chat import Citation


@dataclass
class AgentResult:
    answer: str
    risk_level: str = "low"
    citations: list[Citation] = field(default_factory=list)


class SupervisorAgent:
    async def run(self, message: str, *, anonymous: bool) -> AgentResult:
        risk_level = self._classify_risk(message)
        if risk_level == "emergency":
            return AgentResult(
                answer=(
                    "你描述的情况可能存在急症风险。请立即联系当地急救电话或前往最近的急诊科，"
                    "不要等待在线问答结果。"
                ),
                risk_level=risk_level,
            )

        return AgentResult(
            answer=(
                "后端框架已就绪：这里会接入 Dify/RAG 和多 Agent 编排后生成正式回答。"
                "当前阶段先返回安全占位回复。"
            ),
            risk_level=risk_level,
        )

    def _classify_risk(self, message: str) -> str:
        emergency_keywords = ["胸痛", "呼吸困难", "昏迷", "大出血", "抽搐", "中风", "自杀"]
        if any(keyword in message for keyword in emergency_keywords):
            return "emergency"
        return "low"

