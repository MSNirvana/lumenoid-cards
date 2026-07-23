# gpt-image-2 运行配置

## 私有配置

本机配置固定放在：

```text
~/.config/tuxingren-thought-cards/config.env
```

该文件必须设置：

```bash
export OPENAI_API_KEY='本机私有密钥'
export OPENAI_BASE_URL='https://api.ggoo.ai/v1'
export TUXINGREN_IMAGE_MODEL='gpt-image-2'
export TUXINGREN_IMAGE_SIZE='1152x1536'
export TUXINGREN_IMAGE_QUALITY='high'
export TUXINGREN_OUTPUT_ROOT='/Users/gaoyunhong/Desktop/凸先生/图片素材/图文'
```

配置文件权限必须为 `600`。不得复制到 Skill、任务目录、Git 仓库、提示词、日志或交付文件；不得回显完整密钥。

## 硬校验

每次生图前运行等价检查：

```bash
CONFIG="$HOME/.config/tuxingren-thought-cards/config.env"
test -f "$CONFIG" || { echo "Missing private image config" >&2; exit 1; }
source "$CONFIG"
test "$OPENAI_BASE_URL" = 'https://api.ggoo.ai/v1' || { echo "Wrong OPENAI_BASE_URL" >&2; exit 1; }
test "$TUXINGREN_IMAGE_MODEL" = 'gpt-image-2' || { echo "Wrong image model" >&2; exit 1; }
test -n "$OPENAI_API_KEY" || { echo "Missing OPENAI_API_KEY" >&2; exit 1; }
```

不要把 Base URL 改成 OpenAI 官方地址或其他代理地址；本工作流只使用上面的兼容端点。

## 端点兼容性

截至 2026-07-22，`https://api.ggoo.ai/v1/models` 能列出 `gpt-image-2`。该端点不接受 OpenAI SDK 默认的 multipart `/images/edits`，但已验证接受 JSON 请求，图片字段必须为 `images[].image_url`（data URL）。因此新工作流使用 `scripts/generate_with_identity.py` 传入身份表并生成完整场景。

该端点可能把 `1152x1536` 正常化返回为同样 3:4 的 `1086x1448`；`compose_stylized_text.py` 会在加入文字前把完整场景统一缩放到最终交付尺寸 `1152x1536`。

## 第 1 张完整场景命令

用户明确指定了 API/model 路径；使用本 Skill 的身份参考脚本：

```bash
source "$HOME/.config/tuxingren-thought-cards/config.env"
SKILL_ROOT="${CODEX_HOME:-$HOME/.codex}/skills/tuxingren-thought-cards"
IDENTITY_GEN="$SKILL_ROOT/scripts/generate_with_identity.py"

python "$IDENTITY_GEN" \
  --image "$SKILL_ROOT/assets/ip-reference-sheet.png" \
  --model "$TUXINGREN_IMAGE_MODEL" \
  --prompt-file "$TASK_DIR/prompts/01-cover.md" \
  --size "$TUXINGREN_IMAGE_SIZE" \
  --quality "$TUXINGREN_IMAGE_QUALITY" \
  --output-format png \
  --out "$TASK_DIR/working/scenes/01.png"
```

脚本会把身份图编码为 data URL，并按 ggoo 要求发送 JSON `images[].image_url`。`gpt-image-2` 对图片输入始终使用高保真，不传 `input_fidelity`。

## 第 2–5 张完整场景命令

为每页写独立的 `prompts/NN-<slug>.md`，继续使用身份参考编辑端点：

```bash
python "$IDENTITY_GEN" \
  --image "$SKILL_ROOT/assets/ip-reference-sheet.png" \
  --model "$TUXINGREN_IMAGE_MODEL" \
  --prompt-file "$TASK_DIR/prompts/02-reality.md" \
  --size "$TUXINGREN_IMAGE_SIZE" \
  --quality "$TUXINGREN_IMAGE_QUALITY" \
  --output-format png \
  --out "$TASK_DIR/working/scenes/02.png"
```

为后续页面替换提示词和输出文件名。每张场景必须包含环境、道具和三个身份锁定 IP，要求无文字，并预留小型、真实、由角色使用的文字载体。

## 风格化中文合成

```bash
python "$SKILL_ROOT/scripts/compose_stylized_text.py" "$TASK_DIR/text-plan.json"
```

`text-plan.json` 必须在查看实际场景后编写。默认使用 `font: "pen"`，只在角色正在使用的地图、车票、账本、路标或标签中加入精确短句；不加入角色，不使用白块覆盖场景，不生成巨型标题。

旧任务可继续使用 `extract_ip_refs.py` 和 `compose_ip_card.py`，但新任务禁止用它们粘贴角色。

## 失败处理

- 连接失败：先检查配置文件和固定 Base URL；不要切换域名。
- 模型不可用：报告错误并停止；不要降级到其他图片模型。
- 已存在输出：生成 `-v2` 候选，或在用户明确允许替换时使用 `--force`。
- API 返回参数不兼容：只移除非必要参数；模型、Base URL、3:4 比例和参考图不能删。
