#!/bin/bash
# Obsidian CLI 工具
# 用法：obsidian {create|read|search|list|daily} [args]

VAULT="$HOME/Documents/Obsidian/ruoan/knowledge1"
VAULT_NAME="knowledge1"

# 颜色
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

usage() {
    echo -e "${YELLOW}用法:${NC} obsidian <command> [args]"
    echo ""
    echo -e "${GREEN}命令:${NC}"
    echo "  create <title> [content] [tags]  - 创建笔记"
    echo "  read <title>                     - 读取笔记"
    echo "  search <keyword>                 - 搜索笔记"
    echo "  list [folder]                    - 列出笔记"
    echo "  daily                            - 创建今日笔记"
    echo "  inbox <text>                     - 快速记录到 inbox"
    exit 1
}

create_note() {
    local title="$1"
    local content="$2"
    local tags="$3"
    local file="$VAULT/00-inbox/$title.md"
    
    cat > "$file" << EOF
# $title

$content

$([ -n "$tags" ] && echo "$tags")
EOF
    echo -e "${GREEN}✅ 创建:${NC} $title"
    open -a Obsidian "$file" 2>/dev/null || true
}

read_note() {
    local title="$1"
    local file=$(find "$VAULT" -name "$title.md" -type f | head -1)
    
    if [ -n "$file" ]; then
        cat "$file"
    else
        echo -e "${RED}❌ 未找到:${NC} $title"
        exit 1
    fi
}

search_notes() {
    local term="$1"
    echo -e "${GREEN}搜索:${NC} '$term'"
    echo ""
    grep -rn "$term" "$VAULT"/*.md "$VAULT"/*/*.md 2>/dev/null | head -20
}

list_notes() {
    local folder="$1"
    local path="$VAULT"
    
    if [ -n "$folder" ]; then
        path="$VAULT/$folder"
    fi
    
    echo -e "${GREEN}笔记列表:${NC} $path"
    echo ""
    find "$path" -name "*.md" -type f 2>/dev/null | xargs -n1 basename | sed 's/.md//' | sort
}

create_daily() {
    local today=$(date +%Y-%m-%d)
    local weekday=$(date +%A)
    local file="$VAULT/10-daily/$today.md"
    
    if [ -f "$file" ]; then
        echo -e "${YELLOW}⚠️ 今日笔记已存在${NC}"
        open "obsidian://open?file=$today" 2>/dev/null || true
        return
    fi
    
    cat > "$file" << EOF
# $today

## 📅 日期
$(date +%Y 年 %m 月 %d 日) $weekday

## 🎯 今日重点
1. 

## ✅ 待办事项
- [ ] 

## 📝 笔记
### 工作


### 学习


## 🌟 今日总结

### 完成的事


### 改进的地方


### 感恩的事


---

#daily #$today
EOF
    echo -e "${GREEN}✅ 创建今日笔记:${NC} $today"
    open -a Obsidian "$file" 2>/dev/null || true
}

quick_inbox() {
    local text="$*"
    local timestamp=$(date +%Y%m%d-%H%M)
    local file="$VAULT/00-inbox/$timestamp.md"
    
    cat > "$file" << EOF
# 快速笔记 $timestamp

$text

#inbox #quick
EOF
    echo -e "${GREEN}✅ 已记录到 inbox${NC}"
    open -a Obsidian "$file" 2>/dev/null || true
}

# 主逻辑
case $1 in
    create)
        create_note "$2" "$3" "$4"
        ;;
    read)
        read_note "$2"
        ;;
    search)
        search_notes "$2"
        ;;
    list)
        list_notes "$2"
        ;;
    daily)
        create_daily
        ;;
    inbox)
        shift
        quick_inbox "$*"
        ;;
    *)
        usage
        ;;
esac
