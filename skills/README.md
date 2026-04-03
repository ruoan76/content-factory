# Skills 目录索引

_最后更新：2026-04-03_

---

## 📁 目录说明

本目录存放**自定义 AgentSkills**（ClawHub 技能、本地技能）。

**系统技能**位于 `~/.openclaw/skills/`（OpenClaw 内置）。  
**技能文档**位于 `docs/skills/`（说明文档）。

---

## 📂 目录结构

```
skills/
├── README.md                 # 本索引
├── last30days/               # last30days 调研技能
│   ├── README.md
│   ├── SKILL.md
│   └── scripts/
└── ...                       # 其他自定义技能
```

---

## 🔧 已安装技能

### 本地技能

| 技能 | 位置 | 用途 | 状态 |
|------|------|------|------|
| **last30days** | `last30days/` | 趋势调研/竞品分析 | ✅ 可用 |

### ClawHub 技能

通过 ClawHub 安装的技能位于 `~/.claude/skills/` 或 `~/.openclaw/skills/`。

**安装命令**:
```bash
clawhub install <skill-name>
```

---

## 📝 技能规范

每个技能应包含：
- `SKILL.md` - 技能定义（触发词、描述、执行逻辑）
- `README.md` - 使用说明
- `scripts/` 或 `agents/` - 执行代码
- `fixtures/` - 测试数据（可选）

---

## 🔗 相关目录

- **research/** - 调研报告（评估中的项目）
- **projects/** - 实际产品项目
- **docs/skills/** - 技能系统文档

---

## 🚀 添加新技能

1. **创建目录**: `mkdir skills/<skill-name>`
2. **编写 SKILL.md**: 定义触发词和执行逻辑
3. **测试**: 在 OpenClaw 中测试触发
4. **文档**: 更新本索引

---

_自定义技能，持续积累_
