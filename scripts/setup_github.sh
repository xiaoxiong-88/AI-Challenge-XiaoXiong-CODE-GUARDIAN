#!/bin/bash

# GitHub集成设置脚本

set -e

echo "🔗 Setting up GitHub integration..."

# 检查必要的环境变量
if [ -z "$GITHUB_TOKEN" ]; then
    echo "❌ GITHUB_TOKEN not set"
    exit 1
fi

if [ -z "$GITHUB_WEBHOOK_SECRET" ]; then
    echo "❌ GITHUB_WEBHOOK_SECRET not set"
    exit 1
fi

# 验证GitHub令牌
echo "🔐 Verifying GitHub token..."
response=$(curl -s -H "Authorization: token $GITHUB_TOKEN" https://api.github.com/user)

if echo "$response" | grep -q '"login"'; then
    username=$(echo "$response" | grep '"login"' | cut -d'"' -f4)
    echo "✅ GitHub authentication successful as @$username"
else
    echo "❌ GitHub authentication failed"
    exit 1
fi

echo ""
echo "GitHub integration setup complete!"
echo ""
echo "To add a webhook to your repository:"
echo "1. Go to Settings → Webhooks"
echo "2. Click 'Add webhook'"
echo "3. Set Payload URL to: https://your-app-domain.com/webhook/github"
echo "4. Set Content type to: application/json"
echo "5. Set Secret to your GITHUB_WEBHOOK_SECRET"
echo "6. Select 'Pull requests' event"
echo ""
