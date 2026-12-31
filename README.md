# Blender Anime Skills

用 Codex 在 Blender 里制作日系角色，从原画比例校准到眼睑、虹膜和侧脸精修。已有三视图可以直接开始建模，也可以只给截图做诊断。

> [!IMPORTANT]
> **`create-modeling-design-sheets` 是为网页版 ChatGPT 编写的。** 本仓库保留了原版工作流。尚未在 Codex 中测试完整的八图生成、跨页一致性和图包交付流程，实际效果未知。建议在网页版 ChatGPT 准备好设定图，再交给 Codex 建模。

<p align="center">
  <img src="skills/blender-anime-character/assets/front.png" width="32%" alt="时序魔女正脸">
  <img src="skills/blender-anime-character/assets/three-quarter.png" width="32%" alt="时序魔女斜侧脸">
  <img src="skills/blender-anime-character/assets/profile.png" width="32%" alt="时序魔女纯侧脸">
</p>

[时序魔女 V1.2 全身参考](skills/blender-anime-character/assets/full.png) · [表情参考](skills/blender-anime-character/assets/expression.png) · [前置技能](#prerequisites) · [Blender MCP](#mcp) · [测试提示词](#test)

## 选哪个技能

| 要完成的工作 | 入口 | 使用环境 |
| --- | --- | --- |
| 校准三视图、做灰模、检查发型和服饰、规划材质及绑定 | [blender-anime-character](skills/blender-anime-character/SKILL.md) | Codex + Blender。涉及脸和眼睛时会调用下一项 |
| 分析眼裂、构建曲面眼白、厚眼睑与虹膜，检查侧视和眨眼 | [blender-anime-face](skills/blender-anime-face/SKILL.md) | Codex。可以单独使用，截图诊断无需打开工程 |
| 把原画拆成八张单主题建模参考图，附中文说明和 ZIP | [create-modeling-design-sheets](skills/create-modeling-design-sheets/SKILL.md) | **网页版 ChatGPT，Codex 使用效果未测试** |

示例图用于比较完成度。每个角色的身材、脸型、气质、配色和服饰都以你提供的原画为准。仓库不含示例角色的 `.blend` 工程。

## 在 Codex 中安装

**方法一，直接把这段话粘贴到 Codex 对话框。** 默认只安装两个建模技能。

```text
$skill-installer 请从 https://github.com/xingyungames/blender-anime-skills 的 main 分支
安装 skills/blender-anime-character 和 skills/blender-anime-face 到当前用户的技能目录。
先检查已有同名技能，遇到本地修改请保留，列出差异。安装后核对两个 SKILL.md 和 references 目录。
```

**方法二，在 Windows PowerShell 手动安装。** 在一个空的工作目录里运行，需已安装 Git。整个技能目录都要保留，包括 `assets`、`references`、`agents` 和 `scripts`。

```powershell
git clone https://github.com/xingyungames/blender-anime-skills.git
if ($LASTEXITCODE -ne 0) { throw "下载失败，请检查网络和目标目录" }
$dest = Join-Path $HOME ".agents/skills"
New-Item -ItemType Directory -Force -Path $dest | Out-Null
foreach ($name in "blender-anime-character", "blender-anime-face") {
    $target = Join-Path $dest $name
    if ((Test-Path $target) -or (Test-Path "$HOME/.codex/skills/$name")) {
        Write-Host "已存在，跳过 $name"
        continue
    }
    Copy-Item -LiteralPath "blender-anime-skills/skills/$name" -Destination $target -Recurse
}
```

按 [Codex Skills 文档](https://developers.openai.com/codex/skills/)，用户级目录为 `~/.agents/skills`，仅当前项目使用时可放在项目的 `.agents/skills` 下。某些版本的安装器使用 `~/.codex/skills`，已经能识别就不用重复安装。在下一轮输入 `$` 查找技能。没有出现时重启 Codex，再检查是否多套了一层文件夹。

## 在 Codex 中调用

把原画、正侧背三视图或工程副本放进工作目录，在对话里指出文件位置、当前阶段和需要保留的部分。下列提示词可直接修改使用。

**最无脑方法**
```text
GPT，现在确认case需求
接下来第一步试着调用Blender，确认Blender可运行后
第二步阅读{网页GPT生成的完整文件的路径}，并依次观看建模需求的png设计图，评估建模该角色可行性
然后下一步建立在建模可行之上，建模可行时请你'建模' '精细化' '绘制贴图' '设定材质' '设定骨骼'完成该角色建模；
用于游戏开发，优先高模；理解我的意思吗？有不理解的就问我
注意，你需要建模的是T-Post，而不是图片上的立绘姿势；先做灰度模型出效果先；
先看看两个skills[$blender-anime-character](C:\\Users\\DELL\\.codex\\skills\\blender-anime-character\\SKILL.md)  [$blender-anime-face](C:\\Users\\DELL\\.codex\\skills\\blender-anime-face\\SKILL.md)
```

**先做灰模**

```text
$blender-anime-character 请读取 refs/ 里的原画和三视图，先校准头身比、肩宽、眼线和脚底。
新建 T-Pose 高模，只做灰模。保留原画的不对称设计，列出背面推测的部分。
另存 Hero_gray_v01.blend，输出正、侧、背和斜侧预览。不要覆盖已有工程。
```

**只诊断脸部**

```text
$blender-anime-face 对照原画和这三张截图，分析正面眼神呆、侧面眼白突出的原因。
分开检查眼裂、眼睑遮挡、虹膜位置和眼球曲率，列出建议修改顺序。这一轮不改模型。
```

**在工程副本里精修**

```text
$blender-anime-character 配合 $blender-anime-face，先确认当前工程、场景和未保存修改。
仅在副本中调整眼睑与眼白，保持发型、身体、骨骼和服装不变。
用同一镜头和光照比较正面、斜侧、近侧和纯侧，检查半闭眼和闭眼，另存新版本并重开验证。
```

想让 Codex 在某个项目里自动采用这些习惯，可以把以下文字追加到该项目的 `AGENTS.md`，保留原有指令。

```markdown
在 Blender 中新建或精修日系游戏角色时，默认使用 $blender-anime-character。
涉及脸型、五官和眼睛时配合 $blender-anime-face。
以本次原画为准，按时序魔女 V1.2 的完成度进行多角度验证。
只执行当前请求的阶段，保护原工程、已有配置和未保存修改。
```

<a id="prerequisites"></a>
## 前置技能与上游链接

**本仓库内的依赖**　`blender-anime-character` 做脸部时需要 [blender-anime-face](skills/blender-anime-face/)。已有参考图可跳过设计图制作。实际建模需要 Blender，可通过 MCP 操作当前窗口，也可在独立副本中用后台命令运行 Blender。

**外部推荐技能**　下面只提供原仓库链接，按需选装。建议先选 `blender-core`、`anime-style`、`character-artist` 和 `blender-asset-qa`。它们提供额外流程与工具，三个本地技能都可以独立于这些外部包读取。

| 阶段 | 直接前往上游技能目录 |
| --- | --- |
| 基础与参考图 | [blender-core](https://github.com/EL4CTEO/blender-skills/tree/b41afe28b202d88502666979493aaf093e3fccef/skills/blender-core) |
| 原画对齐与验收 | [blender-image-to-3d](https://github.com/majidmanzarpour/blender-game-skills/tree/f5a1a73aad4a75911185df76dcafd60b1a506c6d/skills/blender-image-to-3d) |
| 日系角色与 Q 版比例 | [anime-style](https://github.com/arjun988/blender-skills/tree/7867ac6d76b274f6b7fce65d53d996e4aed3ef2c/.claude/skills/anime-style) · [character-artist](https://github.com/arjun988/blender-skills/tree/7867ac6d76b274f6b7fce65d53d996e4aed3ef2c/.claude/skills/character-artist) · [chibi-style](https://github.com/arjun988/blender-skills/tree/7867ac6d76b274f6b7fce65d53d996e4aed3ef2c/.claude/skills/chibi-style) |
| 造型与服装 | [blender-sculpting](https://github.com/EL4CTEO/blender-skills/tree/b41afe28b202d88502666979493aaf093e3fccef/skills/blender-sculpting) · [blender-hair-grooming](https://github.com/EL4CTEO/blender-skills/tree/b41afe28b202d88502666979493aaf093e3fccef/skills/blender-hair-grooming) · [blender-clothing](https://github.com/EL4CTEO/blender-skills/tree/b41afe28b202d88502666979493aaf093e3fccef/skills/blender-clothing) |
| 三渲二与纹理 | [blender-stylized-npr](https://github.com/EL4CTEO/blender-skills/tree/b41afe28b202d88502666979493aaf093e3fccef/skills/blender-stylized-npr) |
| 手绘风格和材质预览 | [hand-painted-style](https://github.com/arjun988/blender-skills/tree/7867ac6d76b274f6b7fce65d53d996e4aed3ef2c/.claude/skills/hand-painted-style) · [texture-workflow](https://github.com/arjun988/blender-skills/tree/7867ac6d76b274f6b7fce65d53d996e4aed3ef2c/.claude/skills/texture-workflow) · [lookdev](https://github.com/arjun988/blender-skills/tree/7867ac6d76b274f6b7fce65d53d996e4aed3ef2c/.claude/skills/lookdev) |
| 拓扑、绑定与表情 | [blender-retopology-uv](https://github.com/EL4CTEO/blender-skills/tree/b41afe28b202d88502666979493aaf093e3fccef/skills/blender-retopology-uv) · [blender-character-rigging](https://github.com/EL4CTEO/blender-skills/tree/b41afe28b202d88502666979493aaf093e3fccef/skills/blender-character-rigging) · [blender-facial-shapekeys](https://github.com/EL4CTEO/blender-skills/tree/b41afe28b202d88502666979493aaf093e3fccef/skills/blender-facial-shapekeys) |
| 几何和多角度检查 | [blender-asset-qa](https://github.com/EL4CTEO/blender-skills/tree/b41afe28b202d88502666979493aaf093e3fccef/skills/blender-asset-qa) |

将所需技能的目录链接复制给 `$skill-installer` 即可。例如只装日系风格指导时，使用下面这句。

```text
$skill-installer 请从 arjun988/blender-skills 安装 .claude/skills/anime-style。
先检查同名目录，保留本地改动，不重复安装 .cursor 版本。
```

<details>
<summary>四个上游仓库的内容与兼容性</summary>

- [EL4CTEO/blender-skills · b41afe2](https://github.com/EL4CTEO/blender-skills/tree/b41afe28b202d88502666979493aaf093e3fccef) 提供 28 个技能。上游核心面向 Blender 5.2 LTS 和 5.3。
- [arjun988/blender-skills · 7867ac6](https://github.com/arjun988/blender-skills/tree/7867ac6d76b274f6b7fce65d53d996e4aed3ef2c) 提供 两套目录各有 95 个同名技能，去重后 95 个。风格说明可直接阅读，工具调用须适配实际 MCP 接口。
- [majidmanzarpour/blender-game-skills · f5a1a73](https://github.com/majidmanzarpour/blender-game-skills/tree/f5a1a73aad4a75911185df76dcafd60b1a506c6d) 提供 1 个技能 blender-image-to-3d。上游声明支持 Blender 4.2 及以上，包含后台脚本。
- [ahujasid/mcp-for-blender · b4b723b](https://github.com/ahujasid/mcp-for-blender/tree/b4b723bbe1f26c3c24ac14802c31eabddc50b0d9) 提供 0 个技能。原链接 [ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp) 会跳转到此项目。它提供服务端与 Blender 插件，2.4.0 起采用 GPL-3.0-or-later。

以上数量按链接所指提交中的 `SKILL.md` 统计。EL4CTEO 的 5.x 示例在 Blender 4.5 上需先核对 API。已有 4.5 适配时请保留。各上游项目遵循各自的许可证。

</details>

<a id="mcp"></a>
## 让 Codex 连接 Blender

1. 安装 Blender 和 [uv](https://docs.astral.sh/uv/)，确认 `uvx --version` 能运行。先查看 `codex mcp list` 或 Codex 设置中的 MCP 列表。已有可用的 `blender` 时直接进行下方测试。
2. 新环境按 [MCP for Blender 安装说明](https://github.com/ahujasid/mcp-for-blender#readme) 运行 `uvx mcp-for-blender setup`，选择 Codex 和目标 Blender 版本，安装并启用插件。配置前备份已有设置。
3. 如果已经装好 Blender 插件，只缺 Codex 的用户级服务，使用下方命令。已通过 setup 注册的用户跳过此步。
4. 重启 Codex 和 Blender，打开空白测试工程。如果插件没有自动连接，在 3D 视图按 `N`，打开 MCP for Blender 面板并连接。默认地址为 `localhost:9876`。运行多个 Blender 时，先让 Codex 报告实际连接的文件和场景。

```sh
codex mcp add blender -- uvx mcp-for-blender
codex mcp get blender
```

用户级 MCP 配置可跨项目使用，详见 [Codex MCP 文档](https://developers.openai.com/codex/mcp/)。插件能在 Blender 进程中执行 Python，请仅信任本机连接，并检查脚本会读写的路径。

<a id="test"></a>
## 环境检查与测试提示词

```text
检查以下 GitHub 仓库能否访问、是否改名、实际提供哪些 SKILL.md，以及它们和本机 Blender 的兼容性。
https://github.com/EL4CTEO/blender-skills
https://github.com/arjun988/blender-skills
https://github.com/majidmanzarpour/blender-game-skills
https://github.com/ahujasid/blender-mcp

选择适合日系二次元角色建模的技能，按需补装到用户级目录，并配置全局 Blender MCP。
保留已有配置、同名技能的本地修改、原工程和未保存的编辑。
在独立空白实例中通过 MCP 建一个角色饰件，先渲染，再修改材质节点并同机位复渲。
另存新的 .blend，重开核对网格和材质，从另一角度再渲染。
报告版本、文件位置、前后对比图、失败和未测项目。
```

**已验证范围**　Windows、Blender 4.5.1 LTS、MCP 服务 2.6.7、插件 2.9、协议 22。独立实例中通过 MCP 创建胸针、修改 Principled BSDF 基色、执行 Cycles 渲染并保存。后台重开后核对了 88 个场景对象、材质数值和另一角度的渲染。还用合成标记点检查了 `fit_reference.py`，并用两层网格测试了 `eye_section.py` 的截面采样。完整角色、绑定、Unity 导入及网页版设计图流程在 Codex 中的表现均不在这次测试范围内。

## 网页版 ChatGPT 的设计图流程

在支持图片生成和文件处理的网页版 ChatGPT 中提供角色原画、[技能说明](skills/create-modeling-design-sheets/SKILL.md) 和 [逐页规范](skills/create-modeling-design-sheets/references/sheet-specs.md)，可使用以下提示词。

```text
请按附件中的八图标准，把这张原画拆成单主题建模设定图。先生成全身正侧背，
再以已确认的图页约束头部、眼睛、服饰和配件。标明推测部分，附中文建模说明和 ZIP。
```

[打包脚本](skills/create-modeling-design-sheets/scripts/package_references.py) 处理已有 PNG，需要 Python 和 Pillow。网页端的 Library、图片生成和文件交付能力取决于所用环境。**尚未测试该技能在 Codex 中的完整使用效果。**

## 许可

本仓库采用 [MIT License](LICENSE)。外部技能和 MCP 通过链接引用，未随本仓库分发。
