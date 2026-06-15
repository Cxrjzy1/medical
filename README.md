# 基于 Dify Agent 与 LangGraph 的智能医疗问答系统

一个面向 AI 应用开发与 Agent 实践的智能医疗问答系统，支持匿名问答、用户登录、问答历史保存、RAG 知识库问答、多智能体分诊、药品参考、科室推荐以及附近药店 / 医院查询。

> 说明：本项目仅用于健康科普、AI 应用开发学习与工程实践展示，不能替代医生诊断和治疗建议。如出现胸痛、呼吸困难、意识异常、持续高热、严重出血等情况，请立即就医或拨打 120。

## 在线演示

- 前端页面：http://47.97.10.155
- 后端接口文档：http://47.97.10.155/docs
- 健康检查：http://47.97.10.155/api/v1/health

## 项目特点

- 支持无需登录直接问答，匿名问答不保存历史记录
- 支持用户注册、登录、JWT 鉴权和登录用户问答历史保存
- 接入 Dify Agent / Workflow，通过 Dify Knowledge Base 实现 RAG 问答
- 基于 LangGraph 拆分多智能体流程，完成症状理解、风险判断、药品参考、科室推荐和附近机构查询
- 接入高德地图 API，可根据用户位置查询附近药店或医院
- 前端使用 Vue3 构建，支持问答交互、历史记录、风险标签、科室推荐和地图结果展示
- 支持本地 Docker 启动 MySQL、Redis 等依赖
- 已完成阿里云 ECS 部署，使用 Nginx 反向代理和 systemd 管理后端服务

## 技术栈

### 后端

- Python
- FastAPI
- SQLAlchemy
- Alembic
- MySQL
- Redis
- JWT
- LangGraph
- Dify API
- 高德地图 API
- Pytest
- Ruff

### 前端

- Vue3
- TypeScript
- Vite
- GSAP
- Fetch API

### 部署

- Docker / Docker Compose
- Nginx
- systemd
- 阿里云 ECS
- GitHub

## 系统架构

```text
用户浏览器
   |
   | HTTP
   v
Vue3 前端
   |
   | REST API
   v
FastAPI 后端
   |
   |-- JWT 鉴权
   |-- MySQL：用户、会话、消息、问答历史
   |-- Redis：缓存与后续扩展
   |-- Dify Agent / Workflow：RAG 知识库问答
   |-- LangGraph：多智能体流程编排
   |-- 高德地图 API：附近药店 / 医院查询
