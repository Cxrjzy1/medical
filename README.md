# 基于 Dify Agent 与 LangGraph 的智能医疗问答系统

本项目是一个面向 AI 应用开发与 Agent 应用开发场景的智能医疗问答系统，基于 FastAPI + Vue3 + MySQL + Redis + JWT + Dify Agent / Workflow + RAG + LangGraph 实现。

系统支持匿名问答、用户注册登录、登录用户问答历史保存、RAG 知识库问答、多智能体协作分析、风险判断、药品参考、科室推荐以及附近药店 / 医院查询。项目已完成本地开发、接口调试、前后端联调，并部署到阿里云 ECS 服务器上线演示。

> 说明：本项目仅用于 AI 医疗问答与 Agent 应用开发学习展示，不构成真实医疗诊断或治疗建议。如有身体不适，请及时前往正规医疗机构就诊。

## 在线演示

- 前端地址：http://47.97.10.155
- 后端健康检查：http://47.97.10.155/api/v1/health
- 后端 Swagger 文档：http://47.97.10.155/docs
- GitHub 仓库：https://github.com/Cxrjzy1/medical

## 项目特点

- 支持匿名问答：未登录用户可直接进行医疗问答，但不保存历史记录
- 支持用户系统：注册、登录、JWT Token 鉴权
- 支持历史记录：登录用户的会话与问答记录保存到 MySQL
- 支持 RAG：通过 Dify Knowledge Base 检索医疗知识库内容
- 支持 Dify Agent / Workflow：后端统一调用 Dify 应用完成知识库问答
- 支持 LangGraph 多智能体协作：将医疗问答拆分为多个 Agent 节点
- 支持风险判断：根据用户症状识别低风险、中风险、高风险、急症等情况
- 支持科室推荐：根据症状推荐内科、外科、儿科、神经内科、急诊科等科室
- 支持药品参考：对普通低风险症状给出常见药品方向，仅作为参考
- 支持地图工具调用：调用高德地图 API 查询附近药店或医院
- 支持前端生产级展示：展示问答结果、风险等级、推荐科室、附近机构和智能体流程
- 支持云端部署：后端部署在阿里云 ECS，Nginx 负责前端静态资源和 API 反向代理

## 技术栈

### 后端

- Python
- FastAPI
- SQLAlchemy
- Alembic
- MySQL
- Redis
- JWT
- Pydantic
- LangGraph
- Dify API
- 高德地图 API
- Uvicorn
- Pytest
- Ruff

### 前端

- Vue3
- TypeScript
- Vite
- Axios
- GSAP
- CSS3

### AI / Agent

- Dify Agent / Workflow
- Dify Knowledge Base
- RAG 检索增强生成
- LangGraph 多智能体流程编排
- Tool Calling 工具调用
- Ollama 本地模型调试
- DeepSeek-R1 / Qwen 本地模型测试
- 线上外部大模型 API 调用

### 部署

- 阿里云 ECS
- Ubuntu 22.04
- Nginx
- systemd
- Docker
- Docker Compose
- MySQL 容器
- Redis 容器
- Git / GitHub

## 系统架构

```text
用户浏览器
   |
   | HTTP
   v
Vue3 前端
   |
   | /api/*
   v
Nginx 反向代理
   |
   v
FastAPI 后端
   |
   |-------------------- MySQL
   |                       用户、会话、消息、问答历史
   |
   |-------------------- Redis
   |                       缓存、扩展预留
   |
   |-------------------- Dify Agent / Workflow
   |                       RAG 知识库问答
   |
   |-------------------- LangGraph 多智能体流程
   |                       症状理解、风险判断、药品参考、科室推荐、地图查询
   |
   |-------------------- 高德地图 API
                           附近药店 / 医院查询

多智能体协作流程
本项目将一次医疗问答拆分为多个智能体节点，每个节点负责独立任务，最后由后端统一整理为面向用户的回答。
用户问题
  |
  v
症状理解 Agent
  |
  v
Dify RAG 问答 Agent
  |
  v
风险分诊 Agent
  |
  v
药品参考 Agent
  |
  v
科室推荐 Agent
  |
  v
地图工具 Agent
  |
  v
最终回答生成


Agent 节点说明
症状理解 Agent：提取用户描述中的症状、年龄、人群、持续时间和可能风险信息
Dify RAG 问答 Agent：调用 Dify Knowledge Base 检索医疗知识库，生成基础回答
风险分诊 Agent：判断是否存在急症或高风险信号
药品参考 Agent：对普通低风险问题给出常见药品方向，仅供参考
科室推荐 Agent：根据症状推荐挂号科室
地图工具 Agent：调用高德地图 API 查询附近药店或医院
汇总 Agent：整合问答、风险提示、科室推荐和附近机构信息



项目目录结构
medical
├── backend
│   ├── app
│   │   ├── agents
│   │   │   ├── medical_graph.py
│   │   │   ├── state.py
│   │   │   ├── nodes
│   │   │   └── tools
│   │   ├── api
│   │   ├── core
│   │   ├── db
│   │   ├── models
│   │   ├── schemas
│   │   ├── services
│   │   └── main.py
│   ├── tests
│   ├── alembic
│   ├── docker-compose.yml
│   ├── pyproject.toml
│   └── README.md
│
├── frontend
│   ├── src
│   │   ├── api
│   │   ├── views
│   │   ├── router
│   │   ├── stores
│   │   └── styles.css
│   ├── package.json
│   └── vite.config.ts
│
├── docs
└── README.md



后端环境变量示例
在 backend/.env 中配置：
APP_NAME=Medical QA Backend
APP_ENV=local
DEBUG=true
API_PREFIX=/api/v1

DATABASE_URL=mysql+pymysql://medical:medical@localhost:3307/medical_qa?charset=utf8mb4
REDIS_URL=redis://localhost:6380/0

JWT_SECRET_KEY=please-change-this-in-production
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

DIFY_BASE_URL=http://localhost/v1
DIFY_API_KEY=your_dify_app_api_key
DIFY_TIMEOUT_SECONDS=180

LLM_PROVIDER=dify

AMAP_API_KEY=your_amap_web_service_key
AMAP_CITY=南京

注意：.env 文件不要提交到 GitHub，线上服务器应单独配置真实密钥。


本地运行
1. 克隆项目
git clone https://github.com/Cxrjzy1/medical.git
cd medical
2. 启动 MySQL 和 Redis
进入后端目录：
cd backend
docker-compose up -d mysql redis
确认容器运行：
docker ps
3. 创建 Python 虚拟环境
python -m venv .venv
Windows PowerShell：
.\.venv\Scripts\activate
Linux / macOS：
source .venv/bin/activate
4. 安装后端依赖
pip install -e .
5. 执行数据库迁移
alembic upgrade head
6. 启动后端
python -m uvicorn app.main:app --reload --port 8000


后端启动后访问：
http://127.0.0.1:8000/docs
http://127.0.0.1:8000/api/v1/health
前端运行
进入前端目录：
cd frontend
npm install
npm run dev
默认访问：
http://127.0.0.1:5173
如果 5173 被占用，可指定端口：
npm run dev -- --host 127.0.0.1 --port 5174



Dify 配置说明
本项目问答能力依赖 Dify Agent / Workflow 和 Knowledge Base。
Dify 需要配置
创建 Dify 应用，类型可选择 Chatflow / Workflow / Agent
创建医疗知识库 Knowledge Base
上传医疗安全规则、常见疾病问答、急症分诊规则、科室推荐规则等 Markdown 文档
在 Dify 应用中连接知识库
设置模型供应商，可以使用：OpenAI 兼容 API
DeepSeek API
通义千问 API
Ollama 本地模型


发布 Dify 应用
在“访问 API”中获取 API Key
将 API Key 填入后端 .env 的 DIFY_API_KEY
Dify 输出建议
建议 Dify Workflow 最终输出结构化 JSON，后端会解析其中的字段：
{
  "answer": "最终回答",
  "risk_level": "low",
  "safety_reason": "风险判断原因"
}


高德地图工具配置
项目支持调用高德地图 Web 服务 API，用于查询附近药店或医院。
需要在高德开放平台申请 Web 服务 Key，并写入：
AMAP_API_KEY=your_amap_web_service_key
功能包括：
根据用户经纬度查询附近药店
根据用户经纬度查询附近医院
返回机构名称、地址、距离、地图链接
生成静态地图图片链接
如果地图接口异常，不影响主问答流程，会自动降级为普通医疗建议
API 示例
匿名问答
POST /api/v1/chat/anonymous
Content-Type: application/json
请求体：
{
  "message": "头痛发热怎么办？",
  "anonymous_session_id": "anonymous-user-001"
}
登录问答
POST /api/v1/chat
Authorization: Bearer your_token
Content-Type: application/json
请求体：
{
  "message": "孩子咳嗽发热应该挂什么科？",
  "conversation_id": "optional-conversation-id",
  "latitude": 32.0603,
  "longitude": 118.7969
}
获取会话列表
GET /api/v1/chat/conversations
Authorization: Bearer your_token
获取会话消息
GET /api/v1/chat/conversations/{conversation_id}/messages
Authorization: Bearer your_token
前端功能
首页问答
匿名问答
登录 / 注册
登录用户历史会话
会话切换
问答结果展示
风险等级展示
科室推荐展示
药品参考展示
附近药店 / 医院展示
地图图片展示
多智能体流程展示
GSAP 页面动效
响应式布局
Docker 说明
本项目本地开发阶段使用 Docker 启动 MySQL 和 Redis。
后端目录下执行：
docker-compose up -d mysql redis
停止容器：
docker-compose down
查看日志：
docker-compose logs -f mysql
docker-compose logs -f redis
如果需要完全删除数据卷：
docker-compose down -v
注意：删除数据卷会清空 MySQL 和 Redis 中的数据。

云服务器部署说明
本项目已在阿里云 ECS Ubuntu 22.04 上部署。
服务器部署结构
/opt/medical
├── backend
├── frontend
└── docs



后端部署
cd /opt/medical/backend
source .venv/bin/activate
pip install -e .
alembic upgrade head
systemctl restart medical-backend



前端部署
cd /opt/medical/frontend
npm install
npm run build
Nginx 指向：
/opt/medical/frontend/dist
Nginx 反向代理示例
server {
    listen 80 default_server;
    listen [::]:80 default_server;

    server_name _;

    root /opt/medical/frontend/dist;
    index index.html;

    client_max_body_size 20m;

    location /api/ {
        proxy_pass http://127.0.0.1:8000/api/;
        proxy_http_version 1.1;

        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        proxy_read_timeout 240s;
        proxy_connect_timeout 60s;
        proxy_send_timeout 240s;
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}



检查 Nginx 配置：
nginx -t
systemctl reload nginx
systemd 后端服务示例
[Unit]
Description=Medical QA Backend
After=network.target

[Service]
WorkingDirectory=/opt/medical/backend
ExecStart=/opt/medical/backend/.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=5
EnvironmentFile=/opt/medical/backend/.env

[Install]
WantedBy=multi-user.target



启动服务：
systemctl daemon-reload
systemctl enable medical-backend
systemctl start medical-backend
systemctl status medical-backend



测试
后端测试：
cd backend
pytest -q
代码检查：
ruff check app tests
前端构建：
cd frontend
npm run build



已实现功能
用户注册
用户登录
JWT 鉴权
匿名问答
登录用户问答
登录用户历史记录
会话列表
会话消息查询
Dify Agent / Workflow 调用
Dify Knowledge Base RAG 问答


LangGraph 多智能体协作
症状理解
风险判断
药品参考
科室推荐
高德地图附近药店 / 医院查询
前端问答页面
前端登录注册页面
前端历史记录页面




云服务器部署
Nginx 反向代理
后续优化方向
增加流式输出
增加更完整的工具调用日志
增加 Agent 评测集
增加 Prompt Eval
增加向量数据库独立部署方案
增加更完善的限流和并发控制
增加 Docker Compose 一键部署全栈服务
增加 HTTPS 和正式域名
增加用户反馈与答案质量评分
增加更细粒度的科室推荐规则



AI 使用说明
开发过程中使用了 AI Coding 工具辅助完成需求拆解、接口设计、代码生成、问题排查、文档整理和部署调试。
使用过的工具包括：
Codex
Cursor
ChatGPT
Dify
Ollama



AI 主要参与：
后端接口设计
FastAPI 服务编写
Dify Agent / Workflow 接入
LangGraph 多智能体流程设计



前端页面设计与交互优化
README 和部署文档整理
本地调试与云端部署问题排查
核心业务逻辑、接口联调、环境配置、密钥配置和上线验证均经过人工确认与调试。



免责声明
本项目仅用于 AI 应用开发、Agent 编排、RAG 问答和 Web 系统开发学习展示。
系统输出内容不能替代医生诊断、处方或治疗建议。若出现胸痛、呼吸困难、意识不清、持续高热、严重外伤、剧烈头痛、肢体无力等急症信号，请立即拨打急救电话或前往正规医院急诊就医。








