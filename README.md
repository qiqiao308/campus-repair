# 校园维养 · 基于 LangGraph 的校园设施报修系统

面向高校后勤场景的全栈报修平台：学生在线报修、维修人员移动作业、管理员审核派单与统计、智能客服自然语言报修，以及**人工客服代客操作 + 客户授权 + 全过程审计**。

系统按「两个独立前端 + 一个 API 服务 + MySQL/Redis」组织，可直接本地运行，也可用 Docker Compose 一键部署。

---

## 一、功能一览

| 角色 | 主要能力 |
| --- | --- |
| 学生 | 注册登录、在线报修（图片/紧急程度/预约时间）、我的工单、进度跟踪、验收评价、申请重开、投诉、授权管理、人工客服、智能客服 |
| 维修人员 | 维修工作台、待接单/维修中/待验收任务、接单、更新维修进度、提交维修结果、维修记录、技能与在岗状态 |
| 客服人员 | 客服工作台（排队/沟通/结束）、代客操作申请、按客户授权执行、执行结果回执 |
| 管理员 | 数据概览、工单管理、审核派单、设施与位置管理、用户与维修人员管理、客服与授权审计、投诉处理、统计分析、CSV 导出、操作日志 |

**智能客服（LangGraph）**：意图识别 → 条件路由（自然语言报修 / 工单查询 / 知识问答 / 转人工），报修分支完成信息提取、完整性校验、多轮追问、故障分类、安全建议、结构化确认，确认后才调用业务服务建单；未配置大模型密钥时自动使用本地规则引擎，全流程仍可演示。

**代客操作安全模型**（本项目重点）：

1. 客服发起申请时绑定操作类型、操作对象与参数快照；
2. 客户在「授权管理」查看客服身份、操作对象与影响后明确同意；
3. 授权 30 分钟有效、仅可使用一次，客户可随时撤销；
4. 执行时依次校验：申请存在 → 已授权未撤销 → 未过期 → 客服身份 → 授权范围与参数哈希一致；
5. 执行前后数据写入审计表并通知客户，管理员可追溯。

> 客服无法借代客操作绕过工单审核、派单等管理员权限。

---

## 二、技术栈

| 层次 | 选型 |
| --- | --- |
| 后端 | Python 3.11、FastAPI、SQLAlchemy 2.0、Pydantic v2、PyJWT、bcrypt |
| 智能体 | LangGraph、LangChain Core、OpenAI 兼容模型接口（可切换 DeepSeek / 本地模型） |
| 前端 | Vue 3、Vite 6、Vue Router、Pinia、Element Plus、ECharts、Axios |
| 数据 | MySQL 8.0（业务数据）、Redis（缓存/会话状态，可降级） |
| 部署 | Docker、Docker Compose、Nginx |

设计风格：深绿侧边栏 + 米色背景 + 白色圆角卡片，与 `ui.docx` 中的四张界面稿一致。

---

## 三、目录结构

```
campus-repair-system/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # 路由层：认证、用户、设施、工单、智能客服、代客操作、客服、统计、附件
│   │   ├── core/            # 配置、枚举、异常、日志、中间件、JWT 与口令
│   │   ├── models/          # 20 张 ORM 表
│   │   ├── schemas/         # 请求/响应模型
│   │   ├── repositories/    # 数据访问
│   │   ├── services/        # 业务规则（工单状态机、代客授权、Agent 编排）
│   │   ├── agent/           # LangGraph 状态、节点、工具、规则引擎、模型封装
│   │   ├── infrastructure/  # 数据库、Redis 缓存、文件存储
│   │   └── main.py
│   ├── scripts/             # init_db / seed_data / init.sql / smoke_test / wait_for_db
│   ├── tests/               # 34 个 pytest 用例
│   ├── requirements.txt     # 运行时依赖（进生产镜像）
│   ├── requirements-dev.txt # 测试依赖（pytest / httpx）
│   └── Dockerfile
├── frontend/
│   ├── client/              # 客户端：学生 / 维修人员 / 客服
│   └── admin/               # 管理后台（部署在 /admin/）
├── deploy/nginx/nginx.conf  # 统一入口与反向代理
├── docker-compose.yml
└── docs/                    # 设计、数据库、测试记录
```

---

## 四、本地运行

### 1. 环境要求

- Python 3.11
- Node.js 18+
- MySQL 8.0（必需）
- Redis 7（可选：未启动时自动降级为进程内缓存，功能不受影响）

### 2. 后端

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env          # 修改 DB_PASSWORD、SECRET_KEY
python -m scripts.init_db     # 建库建表 + 演示数据
uvicorn app.main:app --reload --port 8000
```

- 接口文档：<http://127.0.0.1:8000/docs>
- 健康检查：<http://127.0.0.1:8000/api/v1/ready>

### 3. 客户端与管理后台

```bash
cd frontend/client && npm install && npm run dev   # http://localhost:5173
cd frontend/admin  && npm install && npm run dev   # http://localhost:5174
```

两个前端通过 Vite 代理访问 `http://127.0.0.1:8000`。

### 4. 演示账号

| 角色 | 账号 | 密码 | 入口 |
| --- | --- | --- | --- |
| 管理员 | `admin` | `123456` | 管理后台 5174 |
| 学生 | `student` | `123456` | 客户端 5173 |
| 维修人员 | `repairer1` ~ `repairer6` | `123456` | 客户端 5173 |
| 客服 | `support1` / `support2` | `123456` | 客户端 5173 |

> 演示数据包含 7 栋楼、14 个设施、12 条维修知识、近 10 天 40+ 条不同状态工单、1 条待授权代客申请、1 条已执行审计记录、1 条排队客服会话。

### 5. Docker 部署

只启动 Redis（本地 MySQL 保持不变，适合本地开发）：

```bash
docker compose -f docker-compose.infra.yml up -d
# 仅绑定 127.0.0.1:6379，开启 AOF；docker compose -f docker-compose.infra.yml down 停止
```

完整容器化部署：

```bash
cp .env.example .env          # 必填 SECRET_KEY，建议同时改口令
docker compose up -d --build
```

访问 <http://localhost:8080>（客户端）、<http://localhost:8080/admin/>（管理后台）、<http://localhost:8080/docs>（接口文档）。

容器说明：MySQL 首次启动会自动建库，后端等待数据库就绪后建表并写入演示数据；上传文件与日志使用数据卷持久化；Nginx 统一入口并反向代理 API。

---

## 五、关键接口

统一前缀 `/api/v1`，完整定义见 `/docs`。

| 模块 | 方法与路径 | 说明 |
| --- | --- | --- |
| 认证 | `POST /auth/login`、`/auth/refresh`、`/auth/logout` | 访问令牌 30 分钟；刷新令牌 HttpOnly Cookie，7 天，自动轮换 |
| 工单 | `POST /repair-orders`、`GET /repair-orders`、`GET /{id}` | 创建与查询（按角色自动限定可见范围） |
| 流转 | `POST /{id}/review`、`/dispatch`、`/accept`、`/progress`、`/complete`、`/evaluate`、`/reopen`、`/cancel` | 状态机由服务层校验 |
| 智能客服 | `POST /agent/chat`、`GET /agent/sessions`、`POST /agent/repair/confirm` | 对话、历史、确认建单 |
| 代客操作 | `POST /operation-requests`、`/{id}/authorize`、`/reject`、`/revoke`、`/execute` | 申请—授权—执行 |
| 审计 | `GET /operation-audit-logs`、`GET /operation-logs` | 代客操作审计与业务操作日志 |
| 客服 | `POST /support/sessions`、`/{id}/claim`、`/{id}/messages` | 人工客服会话 |
| 设施 | `GET/POST/PUT /facilities`、`/buildings` | 设施与楼栋 |
| 统计 | `GET /statistics/dashboard`、`/export`、`/my-summary` | 概览、CSV 导出、个人统计 |
| 附件 | `POST /files`、`GET /files/{id}` | 类型/大小/魔术字节校验，访问需鉴权 |

---

## 六、测试

```bash
cd backend
pip install -r requirements-dev.txt   # 含 requirements.txt + pytest / httpx
pytest                     # 34 个用例：认证、工单状态机、权限、Agent、代客授权
python scripts/smoke_test.py   # 需先启动后端，52 项端到端断言
```

本地实测：`pytest` 34 passed；`smoke_test.py` 52 项全部通过（覆盖登录、工单闭环、智能客服两轮补全与建单、代客授权执行与拒绝、统计导出、人工客服）。

---

## 七、安全设计要点

- 访问令牌保存在内存，不写 localStorage；刷新令牌为 HttpOnly + SameSite=Lax + 轮换 + 撤销。
- 后端逐接口校验角色与数据归属，前端隐藏菜单不作为权限依据。
- 工单状态只能通过业务服务流转，Agent 与客服都不能直接改状态。
- 代客授权与操作参数哈希绑定，防止授权后篡改；执行即失效。
- 上传图片校验 MIME、大小与文件头，使用 UUID 命名，读取需登录且有数据权限。
- 配置全部来自环境变量，生产环境强制 `SECRET_KEY` 长度与 CORS 白名单；日志为结构化 JSON 并带 `request_id`，不记录口令与令牌。
- 登录失败按账号 + IP 限流，错误响应不返回堆栈。

生产上线前还需：启用 HTTPS（Secure Cookie）、将 `ENVIRONMENT=prod`、配置真实模型密钥、为 MySQL/Redis 使用独立低权限账号、配置备份与监控。

---

## 八、已知边界

- 人工客服为轮询（6 秒）而非 WebSocket，满足毕设演示，后续可替换为 SSE/WebSocket。
- 大模型不可用时使用规则引擎，复杂表达的识别率低于模型路径，但不会编造信息。
- Redis 缺失时降级为单进程缓存，多副本部署必须启用 Redis。
- 数据库结构由 SQLAlchemy 模型统一创建，并导出 `backend/scripts/init.sql`；如需团队协作可平滑接入 Alembic。
