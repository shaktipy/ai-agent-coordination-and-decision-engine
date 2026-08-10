# ☁️ Deployment Guide — AI Agent Coordination & Decision Engine

> **Infosys Springboard Virtual Internship 7.0**  
> Enterprise Workflow Platform with Decision Automation System

---

## 📋 Table of Contents
1. [Local Docker Deployment](#1--local-docker-deployment)
2. [Cloud Deployment — AWS App Runner / ECS](#2--cloud-deployment--aws-app-runner--ecs)
3. [Cloud Deployment — Azure App Service](#3--cloud-deployment--azure-app-service)
4. [Cloud Deployment — Render / Railway](#4--cloud-deployment--render--railway)
5. [Environment Variables](#5--environment-variables)

---

## 1 · Local Docker Deployment

### Prerequisites
- Docker Engine & Docker Compose installed.

### Steps
1. Create a `.env` file in the root directory:
   ```env
   GROQ_API_KEY=your_groq_api_key_here
   ```

2. Build and start the container:
   ```bash
   docker-compose up --build -d
   ```

3. Open **http://localhost:8000** in your web browser.

4. To stop the service:
   ```bash
   docker-compose down
   ```

---

## 2 · Cloud Deployment — AWS App Runner / ECS

1. **Push Image to Amazon ECR**:
   ```bash
   aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <aws_account_id>.dkr.ecr.us-east-1.amazonaws.com
   docker build -t ai-agent-coordination-engine .
   docker tag ai-agent-coordination-engine:latest <aws_account_id>.dkr.ecr.us-east-1.amazonaws.com/ai-agent-coordination-engine:latest
   docker push <aws_account_id>.dkr.ecr.us-east-1.amazonaws.com/ai-agent-coordination-engine:latest
   ```

2. **Deploy on AWS App Runner**:
   - Go to AWS Console → App Runner → Create Service.
   - Choose ECR repository `<aws_account_id>.dkr.ecr.us-east-1.amazonaws.com/ai-agent-coordination-engine:latest`.
   - Set Port: `8000`.
   - Add Environment Variable: `GROQ_API_KEY`.
   - Click Deploy.

---

## 3 · Cloud Deployment — Azure App Service

1. **Deploy via Azure CLI**:
   ```bash
   az group create --name ai-agent-rg --location eastus
   az appservice plan create --name ai-agent-plan --resource-group ai-agent-rg --sku B1 --is-linux
   az webapp create --resource-group ai-agent-rg --plan ai-agent-plan --name ai-agent-coordination-engine --deployment-local-git
   ```

2. **Configure Environment Variables**:
   ```bash
   az webapp config appsettings set --resource-group ai-agent-rg --name ai-agent-coordination-engine --settings GROQ_API_KEY="your_key"
   ```

---

## 4 · Cloud Deployment — Render / Railway

1. Push your repository to GitHub.
2. Connect your repo on Render (Web Service) or Railway.
3. Select **Docker Runtime**.
4. Set Environment Variable: `GROQ_API_KEY`.
5. Render will automatically build the `Dockerfile` and expose port `8000`.

---

## 5 · Environment Variables

| Variable | Description | Required | Default |
|---|---|---|---|
| `GROQ_API_KEY` | API Key for LLM provider (Groq Llama 3) | Yes | None |
| `PORT` | Web server listening port | No | `8000` |
