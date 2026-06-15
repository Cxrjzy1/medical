# Medical LangGraph Multi-Agent Upgrade Design

## 1. Project Goal

Build a demonstration-ready multi-agent medical Q&A system based on the existing
medical project. The upgraded system keeps the current FastAPI, Vue, MySQL, JWT,
history, and Dify RAG foundation, then adds LangGraph orchestration, medical
triage, department recommendation, medicine reference advice, and Amap-based
nearby pharmacy or hospital search.

The existing GitHub project should remain usable as the current stable version.
The upgraded version should later be copied or pushed to a new repository, for
example `medical-langgraph-agent`, so the deployed demo and the original project
do not block each other.

## 2. Scope

### In Scope

- Upgrade backend question answering from direct Dify call to LangGraph workflow.
- Add specialized medical agents:
  - Symptom analysis agent
  - Emergency triage agent
  - Dify RAG answer agent
  - Medicine reference agent
  - Department recommendation agent
  - Amap location agent
  - Safety review agent
- Add custom tools:
  - Department routing rules
  - Emergency red-flag rules
  - OTC medicine reference rules
  - Dify RAG tool
  - Amap place search tool
  - Amap static map image tool
- Add optional location input for nearby pharmacy or hospital search.
- Return structured results to the frontend.
- Upgrade frontend to a more production-like tri-panel medical assistant UI.
- Keep anonymous Q&A available without saving history.
- Keep authenticated Q&A with MySQL history.

### Out of Scope For First Version

- Real hospital appointment booking.
- Diagnosis confirmation.
- Prescription drug recommendation.
- Insurance, payment, or hospital account integration.
- Heavy high-concurrency optimization.
- Real medical image diagnosis.

## 3. Recommended Architecture

```mermaid
flowchart TD
    A["User input: text, optional location, optional image later"] --> B["FastAPI chat API"]
    B --> C["LangGraph Medical Supervisor"]

    C --> D["SymptomAnalysisAgent"]
    C --> E["EmergencyTriageAgent"]
    C --> F["DifyRagAgent"]
    C --> G["MedicineReferenceAgent"]
    C --> H["DepartmentRecommendAgent"]
    C --> I["AmapLocationAgent"]
    C --> J["SafetyReviewAgent"]

    D --> K["Structured symptoms"]
    E --> L["Risk level and red flags"]
    F --> M["Medical Q&A answer with evidence"]
    G --> N["OTC medicine reference"]
    H --> O["Recommended department"]
    I --> P["Nearby pharmacies or hospitals and map image"]
    J --> Q["Safety-filtered final response"]

    K --> R["Final structured response"]
    L --> R
    M --> R
    N --> R
    O --> R
    P --> R
    Q --> R

    R --> S["Vue tri-panel frontend"]
    R --> T["MySQL history for logged-in users"]
```

## 4. Backend Design

### 4.1 New Dependencies

Add to `backend/pyproject.toml`:

```toml
"langgraph>=0.2.0",
"langchain-core>=0.3.0",
```

The first implementation can use deterministic Python rules for triage,
department routing, and medicine reference. LLM calls should stay inside the
existing Dify service first. This reduces instability and makes the demo easier
to explain.

### 4.2 New Backend Files

```text
backend/app/agents/
  medical_graph.py
  state.py
  nodes/
    symptom_node.py
    triage_node.py
    rag_node.py
    medicine_node.py
    department_node.py
    amap_node.py
    safety_node.py
  tools/
    department_rules.py
    emergency_rules.py
    medicine_rules.py
    dify_rag_tool.py
    amap_tool.py

backend/app/schemas/
  triage.py

backend/app/services/
  multi_agent_chat_service.py
```

Existing files to modify:

```text
backend/app/schemas/chat.py
backend/app/services/chat_service.py
backend/app/api/routes/chat.py
backend/app/core/config.py
backend/pyproject.toml
```

### 4.3 LangGraph State

The shared graph state should be explicit and serializable:

```python
class MedicalAgentState(TypedDict, total=False):
    message: str
    user_id: str | None
    conversation_id: str | None
    location: dict[str, float | str] | None
    symptoms: dict[str, Any]
    risk_level: Literal["low", "medium", "high", "emergency", "unknown"]
    red_flags: list[str]
    rag_answer: str
    citations: list[dict[str, Any]]
    medicine_advice: dict[str, Any] | None
    department_recommendation: dict[str, Any]
    nearby_places: list[dict[str, Any]]
    map_image_url: str | None
    safety_notice: str
    final_answer: str
```

## 5. Agent Responsibilities

### 5.1 SymptomAnalysisAgent

Extract structured information from the user message.

Output examples:

```json
{
  "main_symptoms": ["咳嗽", "流鼻涕", "发热"],
  "duration": "2天",
  "age_group": "adult",
  "is_child": false,
  "has_trauma": false,
  "body_part": null
}
```

### 5.2 EmergencyTriageAgent

Detect red flags before normal Q&A.

Emergency examples:

- Chest pain with dyspnea
- Unconsciousness
- Severe bleeding
- Stroke-like symptoms
- Severe trauma
- Anaphylaxis
- Child with persistent high fever, convulsion, or poor mental status

If emergency is detected, the final response should prioritize urgent care:

```text
请立即拨打 120 或前往急诊科。以下内容仅作为安全提醒，不作为居家处理建议。
```

### 5.3 DifyRagAgent

Wrap the existing `DifyService`. Dify remains responsible for medical knowledge
base retrieval and evidence-grounded answer generation.

This keeps the current Dify Knowledge Base useful and prevents duplicated RAG
logic in Python.

### 5.4 MedicineReferenceAgent

Only provide OTC reference suggestions for low-risk common symptoms. It must not
recommend prescription drugs, antibiotics, or exact pediatric dosing.

Example output:

```json
{
  "type": "otc_reference",
  "items": [
    {
      "name": "对乙酰氨基酚",
      "purpose": "退热、缓解头痛或肌肉酸痛",
      "warning": "肝功能异常、长期饮酒、儿童、孕妇需先咨询医生或药师"
    }
  ],
  "note": "仅供参考，请按说明书或医生、药师指导使用。"
}
```

For high-risk cases, output:

```json
{
  "type": "avoid_self_medication",
  "items": [],
  "note": "当前情况不建议自行用药，应尽快就医。"
}
```

### 5.5 DepartmentRecommendAgent

Recommend registration department from symptoms and risk level.

Rule examples:

```text
普通感冒、咳嗽、鼻塞 -> 呼吸内科 / 全科医学科
儿童发热、儿童咳嗽 -> 儿科
外伤、流血、割伤 -> 外科 / 急诊外科
骨折、扭伤、关节疼痛 -> 骨科
胸痛、呼吸困难、晕厥 -> 急诊科 / 心内科
腹痛、腹泻、呕吐 -> 消化内科
皮疹、瘙痒、过敏 -> 皮肤科
牙痛、口腔溃疡 -> 口腔科
眼痛、视物模糊 -> 眼科
```

### 5.6 AmapLocationAgent

Use Amap Web Service API to search nearby POIs.

Inputs:

```json
{
  "longitude": 118.78,
  "latitude": 32.04,
  "intent": "pharmacy|hospital",
  "department": "呼吸内科"
}
```

Outputs:

```json
{
  "places": [
    {
      "name": "某某大药房",
      "address": "南京市鼓楼区...",
      "distance": "850",
      "tel": "025-xxxx",
      "location": "118.78,32.04"
    }
  ],
  "map_image_url": "https://restapi.amap.com/v3/staticmap?..."
}
```

The API key must stay on the backend:

```env
AMAP_API_KEY=your_amap_web_service_key
```

The frontend should never expose the Amap API key.

### 5.7 SafetyReviewAgent

Final safety rules:

- Do not present a confirmed diagnosis.
- Do not replace medical consultation.
- Do not recommend antibiotics or prescription drugs.
- Do not give exact child dosage.
- Always add urgent-care reminders for red flags.
- If the user asks about severe symptoms, prioritize emergency advice.

## 6. API Design

### 6.1 Request

Extend the current `ChatRequest`:

```json
{
  "message": "我感冒咳嗽两天了，附近哪里可以买药？",
  "conversation_id": null,
  "anonymous_session_id": "client-session-id",
  "location": {
    "latitude": 32.04,
    "longitude": 118.78,
    "city": "南京"
  },
  "enable_place_search": true
}
```

### 6.2 Response

Extend `ChatResponse`:

```json
{
  "conversation_id": "string",
  "answer": "基础医疗问答内容",
  "risk_level": "low",
  "medicine_advice": {
    "type": "otc_reference",
    "items": [],
    "note": "仅供参考，请按说明书或咨询医生、药师。"
  },
  "department_recommendation": {
    "primary": "呼吸内科",
    "alternatives": ["全科医学科"],
    "reason": "用户描述咳嗽、流涕等普通上呼吸道症状。"
  },
  "nearby_places": [],
  "map_image_url": null,
  "safety_notice": "本回答仅供健康科普参考，不能替代医生诊断。"
}
```

## 7. Frontend Upgrade

The current frontend should be upgraded from a simple chat page to a production-
style medical assistant workspace.

Recommended layout:

```text
┌──────────────────────────────────────────────────────────────┐
│ Top Bar: Medical QA, login status, model/RAG status           │
├───────────────┬──────────────────────────────┬───────────────┤
│ Left Sidebar  │ Main Chat                    │ Right Panel   │
│ History       │ Question / answer stream     │ Triage card   │
│ New chat      │ Image/location controls      │ Department    │
│ Saved chats   │ Streaming-like loading       │ Medicine      │
│               │                              │ Map places    │
└───────────────┴──────────────────────────────┴───────────────┘
```

Right panel cards:

- Risk level
- Recommended department
- Medicine reference
- Nearby pharmacy or hospital
- Map image preview
- Safety notice
- Evidence sources

Production-like UX:

- Clear loading state for each agent step
- Retry button when Dify or Amap times out
- Empty state for no location permission
- Responsive layout for mobile
- Safer copywriting for medical advice
- No raw JSON shown to the user

## 8. Amap Map Image Strategy

For a simple demo, prefer static map image URLs returned by the backend.

The frontend displays:

```text
附近药店地图
[static map image]
1. XX 大药房  850m
2. XX 药店    1.2km
```

The backend generates the static map URL using the Amap key and selected POI
markers. If no location is provided, the frontend asks the user to enter city or
enable location.

## 9. Safety Copy Template

Every final response should include:

```text
以上内容仅供健康科普参考，不能替代医生诊断和治疗。若症状持续加重，
或出现高热不退、胸痛、呼吸困难、意识异常、严重出血等情况，请立即
前往急诊或拨打 120。
```

For medicine advice:

```text
药品建议仅限常见非处方药参考，请严格阅读说明书。儿童、孕妇、老人、
慢病患者、肝肾功能异常或有药物过敏史者，应先咨询医生或药师。
```

## 10. Implementation Order

### Phase 1: Design And Stable Backend Skeleton

1. Add LangGraph dependencies.
2. Add state schema.
3. Add department rules tool.
4. Add emergency rules tool.
5. Add medicine rules tool.
6. Add LangGraph nodes without changing frontend first.
7. Make current chat endpoint call `MultiAgentChatService`.

### Phase 2: Dify And Amap Tools

1. Wrap current `DifyService` as `DifyRagAgent`.
2. Add Amap API config.
3. Add nearby pharmacy search.
4. Add nearby hospital search.
5. Add static map image URL generation.
6. Add timeout and fallback messages.

### Phase 3: Frontend Upgrade

1. Extend chat API types.
2. Add right-side triage panel.
3. Add medicine advice card.
4. Add nearby places and map image card.
5. Add location permission or manual city input.
6. Polish layout and loading states.

### Phase 4: Demo Hardening

1. Add tests for rules and response parsing.
2. Verify anonymous chat.
3. Verify authenticated chat and history.
4. Verify no API keys appear in frontend build.
5. Prepare a new GitHub repository for the upgraded version.

## 11. Repository Strategy

Current stable project:

```text
https://github.com/Cxrjzy1/medical.git
```

Keep this repository usable for the existing deployed system.

Recommended new repository for the upgraded project:

```text
https://github.com/Cxrjzy1/medical-langgraph-agent.git
```

Before pushing the upgraded version:

1. Copy or branch the current project.
2. Confirm `.env`, `.venv`, `node_modules`, `dist`, and local Dify files are not committed.
3. Commit the LangGraph version to the new repository.
4. Keep README clear about how to run backend, frontend, MySQL, Redis, Dify, and Amap.

## 12. Demo Success Criteria

The upgraded system is considered successful when:

- Anonymous user can ask a medical question.
- Logged-in user can ask and save history.
- Common cold-style questions return:
  - Basic medical answer
  - OTC medicine reference
  - Nearby pharmacy or hospital list when location is provided
  - Recommended department
  - Safety notice
- Trauma or emergency-style questions return:
  - Emergency warning
  - No self-medication recommendation
  - Emergency department recommendation
- Frontend shows results in user-friendly cards rather than raw JSON.
- No secrets are exposed to the browser or GitHub.
