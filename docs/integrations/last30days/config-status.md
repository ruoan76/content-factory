# last30days 配置状态

_最后更新：2026-04-03_

---

## 📊 配置概览

| 类别 | 已配置 | 待配置 | 完成率 |
|------|--------|--------|--------|
| **数据源** | 4/8 | 4 | 50% |
| **LLM** | 1/1 | 0 | 100% |
| **工具** | 1/1 | 0 | 100% |

---

## ✅ 已完成配置

### 1. LLM 模型
- **状态**: ✅ 完成
- **配置**: Ollama `qwen3-coder-next:q4_k_m`
- **位置**: `~/.config/last30days/.env`
- **说明**: 使用本地 Ollama 模型，无需 API key

### 2. YouTube 支持
- **状态**: ✅ 完成
- **工具**: `yt-dlp` (v2026.03.17)
- **安装方式**: `brew install yt-dlp`
- **说明**: 支持 YouTube 搜索和视频字幕提取

### 3. 免费数据源
- **状态**: ✅ 完成
- **可用数据源**:
  - Reddit (公开帖子)
  - Hacker News
  - Polymarket
- **说明**: 无需配置，开箱即用

---

## ⚠️ 待配置项目

### 1. X/Twitter 搜索 - 🔴 高优先级

**状态**: ❌ 未配置

**配置方法** (3 选 1):

#### 方案 A: 浏览器 Cookie (推荐，免费)
```bash
cd /Users/tianfch/.openclaw/workspace/skills/last30days
python3 scripts/last30days.py setup
```
**需要**: 登录 x.com，脚本自动提取 cookie

#### 方案 B: 手动配置
```bash
# 添加到 ~/.config/last30days/.env
AUTH_TOKEN=你的_token
CT0=你的_ct0
```
**需要**: x.com → F12 → Application → Cookies

#### 方案 C: xAI API Key
```bash
# 添加到 ~/.config/last30days/.env
XAI_API_KEY=你的_key
```
**需要**: 注册 https://api.x.ai

---

### 2. ScrapeCreators API - 🔴 高优先级

**状态**: ❌ 未配置

**用途**: Reddit 评论 + TikTok + Instagram

**配置步骤**:
1. 访问 https://scrapecreators.com
2. 注册获取免费 API key (100 次免费)
3. 添加到 `~/.config/last30days/.env`

```bash
SCRAPECREATORS_API_KEY=你的_key
```

**为什么重要**: Reddit 评论往往比帖子本身更有价值

---

### 3. Exa Web 搜索 - 🟡 中优先级

**状态**: ❌ 未配置

**用途**: 语义 web 搜索

**配置步骤**:
1. 访问 https://exa.ai
2. 注册获取免费 API key (1000 次/月)
3. 添加到 `~/.config/last30days/.env`

```bash
EXA_API_KEY=你的_key
```

---

### 4. Bluesky - 🟢 低优先级

**状态**: ❌ 未配置

**用途**: 新兴社交平台搜索

**配置步骤**:
1. 访问 https://bsky.app/settings/app-passwords
2. 创建应用专用密码
3. 添加到 `~/.config/last30days/.env`

```bash
BSKY_HANDLE=你的账号.bsky.social
BSKY_APP_PASSWORD=你的密码
```

---

## 🎯 配置优先级建议

### 立即配置 (免费且重要)
1. ✅ ~~yt-dlp~~ (已完成)
2. ⚠️ X/Twitter Cookie (登录 x.com 即可)

### 强烈推荐 (免费额度高)
3. ScrapeCreators (100 次免费，Reddit 评论质量高)
4. Exa (1000 次/月免费，web 搜索)

### 可选配置
5. Bluesky (新兴平台，可选)

---

## 📈 配置效果对比

| 配置阶段 | 可用数据源 | 调研质量 | 速度 |
|---------|-----------|---------|------|
| **当前** | Reddit+HN+Polymarket+YouTube | ⭐⭐⭐⭐ 良好 | 快速 |
| **+X/Twitter** | + 社交媒体动态 | ⭐⭐⭐⭐⭐ 优秀 | 中等 |
| **+ScrapeCreators** | + Reddit 评论+TikTok | ⭐⭐⭐⭐⭐⭐ 完美 | 中等 |
| **+Exa** | + Web 搜索 | ⭐⭐⭐⭐⭐⭐ 完美 | 稍慢 |

---

## 🔧 配置文件位置

- **全局配置**: `~/.config/last30days/.env`
- **项目配置**: `.claude/last30days.env` (项目根目录)

---

## 📝 测试命令

```bash
# 诊断配置
cd /Users/tianfch/.openclaw/workspace/skills/last30days
python3 scripts/last30days.py --diagnose

# 快速测试
python3 scripts/last30days.py --quick "AI agent frameworks"

# 完整调研
python3 scripts/last30days.py "Claude Code vs Codex"
```

---

## 📊 当前诊断结果

```json
{
  "openai": true,
  "reddit_public": true,
  "youtube": true,
  "hackernews": true,
  "polymarket": true,
  "xai": false,
  "x_source": null,
  "tiktok": false,
  "instagram": false,
  "bluesky": false,
  "exa": false,
  "scrapecreators": false
}
```

---

## 🚀 下一步行动

### 我可以做的
- ✅ 已安装 yt-dlp
- ✅ 已更新配置文件
- ✅ 已创建文档

### 需要你协助的
1. **登录 x.com** → 我运行自动配置脚本
2. **注册 ScrapeCreators** → 获取 API key
3. **(可选) 注册 Exa** → 获取 API key

---

_配置状态持续更新中_
