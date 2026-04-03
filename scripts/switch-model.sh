#!/bin/bash
# Ollama 模型切换脚本（使用别名机制）
# 用法：./switch-model.sh <模型名称>
# 示例：./switch-model.sh gemma4:31b

MODEL=${1:-"gemma4:31b"}
ALIAS_NAME="default-model"

echo "🔄 切换默认模型别名到：$MODEL"

# 创建新的别名
cat > /tmp/$ALIAS_NAME.modelfile << EOF
# 默认模型别名 - 指向当前主力模型
# 最后更新：$(date +%Y-%m-%d)

FROM $MODEL

# 继承原模型的所有参数
PARAMETER temperature 0.7
PARAMETER top_p 0.95
PARAMETER top_k 64
PARAMETER num_ctx 256000
EOF

# 删除旧别名（如果存在）
ollama rm $ALIAS_NAME 2>/dev/null

# 创建新别名
ollama create $ALIAS_NAME -f /tmp/$ALIAS_NAME.modelfile

echo ""
echo "✅ 模型别名已更新！"
echo ""
echo "📋 当前别名配置:"
ollama show $ALIAS_NAME --modelfile 2>/dev/null | head -10

echo ""
echo "📦 已安装模型:"
ollama list

echo ""
echo "🎯 所有应用将自动使用新模型：$MODEL"
echo "💡 无需修改任何应用配置！"
