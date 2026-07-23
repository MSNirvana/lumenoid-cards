# 生图提示词模板

## 参考方式

- 先人工查看 `assets/ip-reference-sheet.png`，并把它作为 Image 1 身份参考传给 `generate_with_identity.py`。提示词只描述允许变化的服装、动作、手持物和嘴形；头型、发型/火焰轮廓、面罩、天线、头身比例和黑白分区全部锁定。
- 查看三张风格参考，只提取白底、黑色手绘、红色路径、动作隐喻和留白；禁止复制其文字、数字和构图。
- 当前 ggoo 端点的标准 multipart 编辑不兼容，但 JSON `images[].image_url` 已验证可用。每页必须通过 `generate_with_identity.py` 一次生成“环境 + 道具 + 三位 IP”的完整无文字场景。

## 每页场景模板

```text
Use case: illustration-story
Asset type: 抖音/小红书 3:4 竖版观点图文第 {N} 张，无文字完整场景
Primary request: 把“{本页观点}”画成三个固定凸星人共同执行的物理动作。

Input Image 1 is the sole identity reference. Preserve each mascot exactly. Never redesign, beautify, simplify or reinterpret the head silhouette, top spike/flame hairstyle, visor shape, antenna, ear structures, head-to-body ratio, black/white separation or red infinity eyes.

Recurring protagonists, all three required:
1. 白色机器人型：圆润白色机器人身体、黑色面罩、头顶黑色天线球、红色激光无限眼；本页穿 {服装}，正在 {动作 A}，手/脚/工具明确接触 {物件 A}。
2. 黑色火焰型：全黑火焰精灵轮廓、白色小嘴、红色激光无限眼；本页穿 {服装}，正在 {动作 B}，身体明确推动/拉动/搬运 {物件 B}。
3. 白色探索型：白色水滴状圆头、黑色手脚、红色激光无限眼；本页穿 {服装}，正在 {动作 C}，手持 {工具} 与 {物件 C} 发生连接。

Interaction: 三者通过 {路线/绳子/车票/硬币/纸带} 传递同一个动作结果。每位至少一个可见接触点；手指、工具、物件和身体存在自然前后遮挡；脚落地或踩在真实物件上。角色与环境使用相同笔触、线宽、透视和光感。
Scene layers: 前景 {动作与道具}；中景 {过程物件}；背景 {环境/远景}。至少两处自然遮挡，但不能遮住任何红色无限眼或关键道具。
Text carrier: 在角色正在使用的 {地图折页/车票/账本页/行李牌/路标/箱子标签} 留出少量真实空白，供后期写入短中文；不要生成占画布四分之一以上的横幅或海报牌。不要生成任何文字、字母、数字或伪文字。
Style/medium: 保持身份参考图中三个 IP 的原始材质、圆润体积与精致程度；白底，黑红为主，环境道具使用与 IP 协调的干净编辑插图/轻立体表现。
Composition/framing: 3:4 竖版，三角色形成三角或连续路径构图，不并排站立；角色不覆盖文字载体、路线转折和关键道具。
Color palette: 白色主导，黑色线稿/黑色角色，红色激光无限眼和极少量红色路径；橙/蓝只作极小提示。
Constraints: 只出现这三个角色；只允许服装、动作、手持物、嘴形和姿态变化。头型、发型/火焰轮廓、面罩、天线、耳部、头身比例、黑白分区和红色横向无限眼必须与 Image 1 一致。
Avoid: redesigned heads, changed hairstyle/flame silhouette, changed antenna/visor/body proportions, generic cute mascots, pasted sticker characters, floating feet, ordinary eyes, extra mascots, text, letters, numbers, watermark, PPT, giant blank banner, UI card, gradient, dense clutter.
```

## 文字计划模板

场景通过后再创建 `text-plan.json`。先看图，按 `references/text-integration.md` 选择真实空位：

```json
{
  "input": "working/scenes/01.png",
  "output": "images/01-cover.png",
  "labels": [
    {
      "text": "越早体验，复利越高",
      "xy": [90, 110],
      "max_width": 620,
      "size": 52,
      "color": "#0A0A0A",
      "rotation": -2,
      "font": "pen",
      "underline": "#FF1010"
    }
  ]
}
```

文字坐标必须在查看实际场景后填写，不能沿用固定模板。若找不到不遮挡的语义载体，重新生成场景或删减批注，不能把文字压在角色和道具上。

独立封面不使用这个正文模板。封面先读取 `cover-typography.md`，主标题使用 `font: "brush-heavy"`，黑红分层，并用 `underline_style: "double-brush"` 处理红色重点句。

## 生成与纠错

- 先保存完整提示词，再逐页调用 `generate_with_identity.py` 和固定 gpt-image-2 JSON API。
- 每页单独生成；不同场景不用 `n` 代替不同提示词。
- 角色头型、发型/火焰轮廓、面罩、天线、身体比例、眼睛、接触点、透视或遮挡错误时，更新场景提示词并生成新候选，不得放行。
- 文字只通过 `compose_stylized_text.py` 加入预留载体；禁止白块覆盖、修补伪文字或后贴角色。
