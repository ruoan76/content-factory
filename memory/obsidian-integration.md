# Obsidian 集成方案

_调研时间：2026-03-26 15:56 PDT_

---

## 🎯 为什么选择 Obsidian？

### 对比 Bear Notes

| 特性 | Bear | Obsidian |
|------|------|----------|
| **数据存储** | 专有数据库 | ✅ 本地 Markdown 文件 |
| **API 访问** | ❌ 需要 grizzly（已消失） | ✅ 直接读写文件 |
| **平台** | 仅 Apple | ✅ 全平台 |
| **价格** | 订阅制 | ✅ 免费（同步付费） |
| **集成难度** | ❌ 高（依赖第三方） | ✅ 低（直接文件操作） |
| **双向链接** | ✅ 支持 | ✅ 支持 |
| **插件生态** | ❌ 有限 | ✅ 丰富 |

---

## ✅ Obsidian 集成优势

### 1. 本地 Markdown 文件
- **存储位置**: `~/Documents/Obsidian Vault/`
- **格式**: 标准 `.md` 文件
- **访问**: 任何文本编辑器可读写

### 2. 无需 API
- 直接用 `read`/`write`/`edit` 工具操作
- 无依赖，无认证
- 离线可用

### 3. 强大的链接系统
- 双向链接：`[[笔记名]]`
- 标签系统：`#标签`
- 图谱视图

### 4. 丰富的插件
- Dataview（数据库查询）
- Templater（模板）
- QuickAdd（快速捕获）
- 等等...

---

## 📦 安装步骤

### 1. 下载 Obsidian

访问：https://obsidian.md/download

选择 macOS 版本（Intel/Apple Silicon）

### 2. 安装并创建仓库

1. 打开 Obsidian
2. 创建新仓库（Vault）
3. 选择位置：`~/Documents/Obsidian/`

### 3. 配置同步（可选）

- **iCloud**: 自动同步
- **Git**: 版本控制
- **Obsidian Sync**: 付费服务
- **第三方**: Syncthing, Resilio

---

## 🔧 OpenClaw 集成方案

### 方案 A: 直接文件操作（推荐）✅

**原理**: Obsidian 仓库就是普通文件夹，直接用文件工具操作。

**示例**:

```bash
# 创建笔记
cat > ~/Documents/Obsidian/会议记录.md << EOF
# 会议记录

日期：2026-03-26

## 讨论内容
- 议题 1
- 议题 2

#会议 #工作
EOF

# 读取笔记
cat ~/Documents/Obsidian/会议记录.md

# 搜索笔记
grep -r "OpenClaw" ~/Documents/Obsidian/

# 列出所有笔记
ls ~/Documents/Obsidian/*.md
```

**OpenClaw 工具映射**:
- `read` → 读取笔记
- `write` → 创建笔记
- `edit` → 修改笔记
- `exec` → 搜索/批量操作

---

### 方案 B: Obsidian URI Scheme

Obsidian 支持 URL scheme 进行应用内操作：

```bash
# 打开笔记
open "obsidian://open?vault=MyVault&file=NoteName"

# 创建新笔记
open "obsidian://new?vault=MyVault&name=NewNote"

# 搜索
open "obsidian://search?vault=MyVault&query=OpenClaw"
```

**格式**:
- `obsidian://open` - 打开笔记
- `obsidian://new` - 创建笔记
- `obsidian://search` - 搜索

---

### 方案 C: Obsidian CLI 工具（社区）

第三方 CLI 工具：

1. **obsidian-cli** (Go)
   ```bash
   brew install obsidian-cli
   obsidian open "Note Name"
   obsidian create "Note Name" --content "..."
   ```

2. **Advanced URI** 插件
   - 更强大的 URL scheme
   - 支持更多操作

---

## 📝 集成实现

### 1. 创建 Obsidian 技能脚本

```bash
#!/bin/bash
# ~/bin/obsidian-cli.sh

VAULT="~/Documents/Obsidian"

case $1 in
    create)
        title="$2"
        content="$3"
        tags="$4"
        file="$VAULT/$title.md"
        cat > "$file" << EOF
# $title

$([ -n "$content" ] && echo "$content")

$([ -n "$tags" ] && echo "$tags")
EOF
        open "obsidian://open?vault=MyVault&file=$title"
        echo "✅ 创建：$title"
        ;;
    read)
        title="$2"
        cat "$VAULT/$title.md"
        ;;
    search)
        term="$2"
        grep -r "$term" "$VAULT"/*.md
        ;;
    list)
        ls "$VAULT"/*.md | xargs -n1 basename | sed 's/.md//'
        ;;
    *)
        echo "用法：obsidian {create|read|search|list} [args]"
        exit 1
        ;;
esac
```

### 2. OpenClaw 集成

在 `TOOLS.md` 中配置：

```markdown
### Obsidian

- **仓库位置**: `~/Documents/Obsidian/`
- **默认标签**: `#work`, `#ideas`, `#todo`
- **集成方式**: 直接文件操作
```

---

## 🎯 推荐工作流

### 1. 快速捕获

```bash
# 创建快速笔记
echo "# 想法\n\n$(date)\n\n今天的想法..." > ~/Documents/Obsidian/inbox/$(date +%Y%m%d-%H%M).md
```

### 2. 每日笔记

```bash
# 创建今日笔记
cat > ~/Documents/Obsidian/daily/$(date +%Y-%m-%d).md << EOF
# $(date +%Y-%m-%d)

## 待办
- [ ] 

## 笔记
- 

## 总结
EOF
```

### 3. 项目管理

```
Obsidian Vault/
├── inbox/          # 快速捕获
├── daily/          # 每日笔记
├── projects/       # 项目笔记
│   ├── OpenClaw/
│   └── 数据分析工具/
├── areas/          # 责任领域
├── resources/      # 参考资料
└── archive/        # 归档
```

---

## 🔌 推荐插件

### 效率提升
- **Templater** - 模板系统
- **QuickAdd** - 快速捕获
- **Dataview** - 数据库查询
- **Calendar** - 日历视图

### 知识管理
- **Zettelkasten** - 卡片盒笔记
- **Outliner** - 大纲视图
- **Kanban** - 看板

### 开发相关
- **Code Styler** - 代码高亮
- **Execute Code** - 运行代码块
- **Git** - 版本控制

---

## 📊 与 OpenClaw 集成测试

### 测试 1: 创建笔记

```bash
mkdir -p ~/Documents/Obsidian
cat > ~/Documents/Obsidian/测试笔记.md << 'EOF'
# 测试笔记

这是通过 OpenClaw 创建的 Obsidian 笔记。

#OpenClaw #测试
EOF
echo "✅ 创建成功"
```

### 测试 2: 读取笔记

```bash
cat ~/Documents/Obsidian/测试笔记.md
```

### 测试 3: 搜索笔记

```bash
grep -r "OpenClaw" ~/Documents/Obsidian/
```

---

## 🎯 实施计划

### 阶段 1: 安装配置（今天）
1. ✅ 下载 Obsidian
2. ✅ 创建仓库
3. ✅ 配置基础文件夹结构
4. ✅ 测试文件操作

### 阶段 2: 集成开发（1-2 天）
1. 创建 `obsidian-cli` 脚本
2. 更新 OpenClaw `TOOLS.md`
3. 测试常用工作流

### 阶段 3: 插件配置（3-7 天）
1. 安装推荐插件
2. 配置模板
3. 设置自动化

---

## 💡 最佳实践

### 文件命名
- 使用日期：`YYYY-MM-DD-标题.md`
- 使用项目：`项目名 - 内容.md`
- 避免特殊字符

### 标签系统
- `#work` - 工作相关
- `#ideas` - 想法灵感
- `#todo` - 待办事项
- `#meeting` - 会议记录
- `#project/项目名` - 项目笔记

### 文件夹结构
```
Vault/
├── 00-inbox/      # 临时收集
├── 10-daily/      # 每日笔记
├── 20-projects/   # 项目
├── 30-areas/      # 领域
├── 40-resources/  # 资源
└── 90-archive/    # 归档
```

---

## 🔗 参考资源

- 官网：https://obsidian.md
- 帮助文档：https://help.obsidian.md
- 插件市场：https://obsidian.md/plugins
- 社区：https://forum.obsidian.md

---

_下一步：安装 Obsidian 并测试基础集成_
