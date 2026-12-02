# Bifocal — 双镜头简历优化

> 双镜头看简历，零虚构改写。 · Two lenses. Zero fabrication.

自托管、单用户的简历优化工具。上传简历、粘贴职位描述（JD），得到一个可导出、经过事实核查的改写版本。

**English summary:** Bifocal is a self-hosted, single-user resume optimizer. Upload a PDF/DOCX/TXT resume and paste a job description; it extracts structured facts, scores the match from both a recruiter/ATS screening view and a hiring-manager competitiveness view, lists evidence-backed matches and severity-ranked gaps, offers a one-page gap supplement, and produces a fact-checked rewrite you can export as DOCX or PDF, plus interview preparation. Everything runs locally with SQLite, resume content is sent only to the OpenAI-compatible LLM endpoint you configure, and there is no telemetry, account system, or shipped vendor key. The rest of this README is in Chinese.

## 这是什么

整个流程围绕一份“会话”展开：

1. 上传 PDF / DOCX / TXT 简历，自动解析为结构化内容；也可以直接粘贴文本。
2. 粘贴 JD，自动提取必备条件、加分项和硬性约束，并可手动修正。
3. 补充 JD 里没写明、但对你有利的项目背景（可选）。
4. 得到双视角分析：招聘方 / ATS 初筛视角与用人经理竞争力视角各自评分；逐条给出有原文依据的匹配点和按严重程度排序的差距。
5. 针对关键差距，填写一页纸的补充说明；只有你确认为真的内容才会被采用。
6. 生成改写版简历，经过事实核查后导出 DOCX / PDF。
7. 查看面试准备建议：优先补齐的差距、可能被问到的问题和能力提升计划。

## 截图

> 截图占位（Screenshot placeholder）：发布前将界面截图保存为 `docs/screenshot.png`，再把下面这行换成图片引用即可。
>
> `![bifocal 界面](docs/screenshot.png)`

## 快速开始（Docker Compose）

前置条件：安装 Docker Engine / Docker Desktop，并带有 Compose v2（`docker compose` 命令）。

```bash
# 1. 从模板创建本地配置（这一步必须做，否则 compose 会因缺少 .env 启动失败）
cp .env.example .env
# Windows PowerShell 用户：Copy-Item .env.example .env

# 2. 编辑 .env，至少填写 LLM_API_KEY；可选修改 base URL 和模型名

# 3. 构建并启动
docker compose up -d --build
```

打开 <http://127.0.0.1:8000> 即可使用。

- 服务只绑定在 `127.0.0.1:8000`，不会暴露到局域网或公网。
- 数据库和上传文件保存在 `./data`（挂载到容器内 `/app/data`），删除容器不会丢数据；备份这个目录即可。
- 停止：`docker compose down`；代码或依赖变化后重新执行 `docker compose up -d --build`。
- 镜像内置 Pango 与中文字体，PDF 导出（含中文）可在容器内正常工作。

## 本地开发

需要 Python 3.11+ 和 Node.js 20+。

### 后端

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -e ".[dev]"
uvicorn app.main:app --reload
```

后端运行在 <http://127.0.0.1:8000>，接口文档在 <http://127.0.0.1:8000/docs>。

### 前端

```bash
cd frontend
npm install
npm run dev
```

开发服务器运行在 <http://127.0.0.1:5173>，会把 `/api` 请求代理到 `127.0.0.1:8000`，所以后端需要同时运行。

生产构建用 `npm run build`，产物在 `frontend/dist`。后端启动时如果检测到这个目录会自动托管前端（直接刷新 `/sessions/<id>`、`/settings` 等页面也能正常打开）；Docker 镜像里已自动完成这一步。

> PDF 导出依赖系统的 Pango 库。部分 Windows 环境没有安装，此时 PDF 导出会返回不可用，可改用打印友好的 HTML 页面，或直接使用 Docker 镜像。

## 配置你自己的 LLM

本工具不自带任何模型 key，需要你提供一个兼容 OpenAI Chat Completions 接口的端点。需要配置三项：Base URL、API Key、模型名。

配置方式二选一（页面设置优先于环境变量）：

- 应用内“模型设置”页面，保存在本地数据库；
- 或复制 `.env.example` 为 `.env` 后填写：

```dotenv
LLM_BASE_URL=https://api.deepseek.com
LLM_API_KEY=你的-key
LLM_MODEL=deepseek-chat
```

常见服务示例：

| 服务 | LLM_BASE_URL | LLM_MODEL 示例 |
| --- | --- | --- |
| DeepSeek | `https://api.deepseek.com` | `deepseek-chat` |
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` |
| Ollama（本机） | `http://127.0.0.1:11434/v1` | `qwen2.5:7b` |

Ollama 不校验 key，随便填一个非空值即可。若用 Docker 运行而 Ollama 装在宿主机上，Base URL 通常要写成 `http://host.docker.internal:11434/v1`（Docker Desktop）。设置页提供“测试连接”，可以先确认配置可用。建议使用能稳定输出 JSON 的模型。

## 隐私

- 单用户、无账号、无登录；默认只监听 `127.0.0.1`，请不要把它直接暴露到公网。
- 数据保存在本机 SQLite（`data/bifocal.db`），上传的简历文件在 `data/uploads/`，导出的文件也在本机生成。
- 简历、JD 和你补充的上下文**只会**发送给你配置的 LLM 端点。使用 DeepSeek / OpenAI 等云端服务时，这些内容会按该服务商的条款离开你的机器；使用本机 Ollama 时则不会。
- 没有遥测、没有埋点、没有统计上报，不包含任何厂商 API key，也不会向其他第三方服务发送数据。

## 支持的文件格式与限制

- 支持 `.pdf`（需要文本层）、`.docx`、`.txt`，单个文件最大 10 MB。
- 扫描件或纯图片 PDF 无法解析（本项目**不做 OCR**）。
- 不支持旧版 `.doc`、`.rtf`、图片等格式；请先转换或复制文本。
- 面向单用户本机使用，没有多租户、权限或登录体系。

## 事实核查保证

改写版里出现的数字、公司、职位和技术栈会经过逐条校验：

- 改写不能凭空增加原简历中不存在、也无法从你确认的补充内容中追溯的事实；
- 无法验证或超出依据的表述会在事实核查中标出，需要你逐条确认；
- 只有你标记为确实发生过的补充内容才会进入改写；
- 事实核查未完成或未确认时，服务端会阻止导出。

它不能替你保证内容“绝对真实”，但能保证导出的版本经过你确认的核查流程，而不是模型自由发挥。

## 项目边界

这个项目只做候选人侧的基础匹配与改写，不包含招聘方侧的深层智能或结构化多维评估。详见 [docs/BOUNDARY.md](docs/BOUNDARY.md)。

## 示例文件

`examples/` 下有一份虚构的中文后端工程师简历和一份带必备条件、加分项与硬性约束的 JD，可直接用于试用或测试：

- [examples/sample-resume.txt](examples/sample-resume.txt)
- [examples/sample-jd.txt](examples/sample-jd.txt)

示例中的人物、公司、联系方式和项目均为虚构，仅用于演示。

## 许可证

本项目使用 MIT 许可证，详见 [LICENSE](LICENSE)。

## 联系作者 / Contact

本仓库是免费开源的。如果你需要更专业的简历优化服务（人工深度优化、求职策略咨询），欢迎联系作者：

- 中文：微信：`Abram_Star`（添加时请注明「简历优化」）
- English: WeChat: `Abram_Star` (please mention "resume optimization" when adding)

也欢迎通过 GitHub Issues 反馈问题或提出建议。如果这个项目对你有帮助，欢迎点一个 Star ⭐。
