# 基于 Dify Agent 与 RAG 的智能医疗问答系统

本项目是一个面向医疗健康咨询场景的 AI 问答系统，支持匿名问答、用户注册登录、登录用户问答历史保存、历史会话查询与删除等功能。系统通过 FastAPI 负责后端业务接口与用户数据管理，通过 Vue3 构建前端交互页面，通过 Dify Agent / Workflow 接入医疗知识库，实现基于 RAG 的智能问答生成。

项目已完成云服务器部署，可作为 AI 应用开发、Agent 应用开发、RAG 知识库问答系统的完整实践项目。

## 在线演示

- 在线地址：http://47.97.10.155
- GitHub 地址：https://github.com/Cxrjzy1/medical

> 说明：当前在线地址为阿里云 ECS 临时演示环境，后续可根据需要绑定正式域名和 HTTPS。

## 技术栈

### 后端

- Python
- FastAPI
- SQLAlchemy
- Alembic
- MySQL
- Redis
- JWT
- Uvicorn / Gunicorn
- Nginx

### 前端

- Vue3
- TypeScript
- Vite
- Pinia
- Vue Router
- GSAP

### AI / Agent

- Dify Agent
- Dify Workflow
- Dify Knowledge Base
- RAG
- DeepSeek API
- Ollama
- DeepSeek-R1 / Qwen 本地模型调试

### 部署

- 阿里云 ECS
- Ubuntu 22.04
- Nginx 反向代理
- systemd 后台服务
- Git / GitHub

## 功能特性

- 支持匿名用户直接问答
- 支持用户注册与登录
- 支持 JWT Token 鉴权
- 支持登录用户问答历史保存
- 支持历史会话列表查询
- 支持历史会话消息查看
- 支持删除历史会话
- 支持接入 Dify Agent / Workflow
- 支持基于 Dify Knowledge Base 的 RAG 问答
- 支持医疗问答风险等级返回
- 支持前后端分离开发
- 支持云服务器部署上线

## 项目架构

```text
用户浏览器
  ↓
Vue3 前端页面
  ↓
FastAPI 后端接口
  ↓
MySQL / Redis
  ↓
Dify Agent / Workflow
  ↓
Dify Knowledge Base / RAG
  ↓
大模型 API
