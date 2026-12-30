# Mikasa Codex Companion · 三笠校服版

让校服三笠在 Codex 里跟随鼠标转头、伸手击掌，等久了蹲下来画圈，任务完成时右拳抵胸敬礼。项目包含 Python 动画生成器、可选的 Windows x64 托盘程序和离线试播页。

**上游素材与致谢**　感谢 [tkn1540654460-oss](https://github.com/tkn1540654460-oss) 制作并公开 [Mikasa Junior High Codex Pet](https://github.com/tkn1540654460-oss/mikasa_junior_high_chatgpt_pet)。本项目的校服造型、基础动作帧和 16 向视角取自该项目的 V2 图集。我们在这些素材的基础上重排动作、生成过渡帧，并开发了本地交互程序。详见[素材来源与权利说明](NOTICE.md)。

## Windows x64 一句话安装

在 Windows 版 Codex 里发送这句话。

> 帮我在当前 Codex 安装并启用三笠校服版 https://github.com/Mikasa-99hub/mikasa-codex-companion

Codex 请克隆 `v7.2.1`，或下载并解压 [v7.2.1 源码 ZIP](https://github.com/Mikasa-99hub/mikasa-codex-companion/archive/refs/tags/v7.2.1.zip)。在含有 `install.ps1` 的目录运行下方命令并等待完成。手动安装可以双击同目录的 **Install.cmd**。

```shell
git clone --depth 1 --branch v7.2.1 https://github.com/Mikasa-99hub/mikasa-codex-companion.git
```

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
```

安装器需要 Windows 10/11 x64、.NET Framework 4.8 和联网。脚本会自动准备临时编译依赖，从上游下载指定提交的校服图集，并在本机生成动画和交互程序。无需提前安装 Python 或准备图片。安装后会通过 Codex 的配置接口选中三笠，启用宠物可见，并启动托盘互动。若悬浮窗处于关闭状态，按 **Win + Alt + P** 打开 Mini。若仍显示旧角色，重新打开 Codex 即可。

安装器会备份同名旧版本。首次安装需要几分钟。若 Codex 请求联网、执行脚本或写入用户目录的权限，请在本机确认。公开安装版用四张新绘制的思念表情和围巾图标，支持八向跑步、敬礼、鼠标跟随、左右击掌和四种待机。上游素材的来源和原作品声明见下文。[查看更新记录](CHANGELOG.md)

## 来源与作品声明

本项目来源于 [tkn1540654460-oss/mikasa_junior_high_chatgpt_pet](https://github.com/tkn1540654460-oss/mikasa_junior_high_chatgpt_pet)，对照版本为 [提交 187002434ab5a6f27e1c361b68d54bc3c702f39d](https://github.com/tkn1540654460-oss/mikasa_junior_high_chatgpt_pet/commit/187002434ab5a6f27e1c361b68d54bc3c702f39d)。校服造型、基础画格和 16 向视角均以该仓库为上游来源，本仓库是在其基础上的非官方扩展。

本项目同为非官方、非商业同人作品。以下原文保留自上游。原文所述素材包指上游发行内容。[素材来源与权利说明](NOTICE.md)

> This is an unofficial, non-commercial fan-made Codex pet inspired by Mikasa Ackerman and *Attack on Titan: Junior High*. It is not affiliated with, endorsed by, or sponsored by the creators, publishers, studios, licensors, or other rights holders of *Attack on Titan*.
>
> Character names, character designs, series names, and related intellectual property remain the property of their respective rights holders. This package does not grant rights to the underlying character or franchise.
>
> The distributed raster assets were newly generated for this pet. Official anime screenshots and the user's private visual references are not included. Before publishing, modifying, or redistributing the package, confirm that your intended use complies with applicable law and platform policies.

## 与原仓库的区别

对照版本为上游提交 [`1870024`](https://github.com/tkn1540654460-oss/mikasa_junior_high_chatgpt_pet/commit/187002434ab5a6f27e1c361b68d54bc3c702f39d)。V2 和 V3 是 Codex 图集格式。v7.2.1 沿用 v7.2.0 的动作，增加一键安装。

| 场景 | 上游 Mikasa Junior High · V2 | 本项目 · v7.2.1 |
| --- | --- | --- |
| 图集 | 一张 8 列 × 11 行的 WebP，由客户端切换格子 | 8 列 × 17 行的 V3 动态 PNG，192 个时间帧，按脚底位置对齐 |
| 拖动小跑 | 左、右两个方向，含闭眼姿势 | 增加上下及四个斜向，共八向。每个步态周期 24 帧、640 毫秒，左右跑每六轮眨一次眼 |
| 转头 | 提供 16 个方向的视角帧 | 沿用 16 向，增加四档探身、距离判断和连续转向，合成 64 个全身姿势 |
| 鼠标移入 | 黑脸怒视，出现「艾伦！」和抖动排线 | 移入时保留雀跃。将怒视改为三连点触发，新增左右击掌 |
| 待机 | 眨眼、叹气、拉起围巾遮嘴，出现「艾伦……」 | 平时歪头眨眼，拉围巾编入四种长待机。另加云朵思念、侧蹲画圈、吃饭团 |
| 打招呼 | 平静地在脸旁举掌 | 在平静举掌和微笑挥手之间随机选择 |
| 等待输入 | 合掌、皱眉抱臂 | 先蹭围巾、合掌，持续等待时再皱眉抱臂 |
| 工作中 | 半眯眼、阴影和动态黑色排线 | 先托腮、翻书，持续工作时再切换为阴沉半眯眼 |
| 任务失败 | 瞪圆眼睛，漫画排线变化 | 保留排线变化，加入冒汗、身体后缩和手臂反应 |
| 任务完成 | 托下巴后平静举掌 | 完成时改为调查兵团敬礼。原来的托腮再举掌可在托盘点播 |

两句「艾伦」气泡、黑脸、抱臂、平静举掌和跑步闭眼等创意均见上游。这里重新绘制相关动作的过渡、排线和气泡，并改变触发方式。上游细节可查阅[原版说明](https://github.com/tkn1540654460-oss/mikasa_junior_high_chatgpt_pet/blob/187002434ab5a6f27e1c361b68d54bc3c702f39d/README.md)和[更新记录](https://github.com/tkn1540654460-oss/mikasa_junior_high_chatgpt_pet/blob/187002434ab5a6f27e1c361b68d54bc3c702f39d/CHANGELOG.md)。

## 如何互动

安装原生宠物后，Codex 负责显示待机、状态动作、敬礼和八向跑步。启动 `MikasaFollow.exe` 后还可以使用以下功能。

| 操作 | 三笠的反应 |
| --- | --- |
| 鼠标靠近 | 转头看向鼠标。默认范围 280 像素，托盘可调 |
| 在画面左侧或右侧的脸颊旁停约 0.65 秒 | 向对应方向击掌。允许轻微移动，同一位置只触发一次，移开再回来可再次击掌 |
| 1.35 秒内在脸或上半身连点三次左键 | 黑脸怒视「艾伦！」。拖动和点击消息角标不计入 |
| 鼠标移远并保持待机 | 每 35 秒抽取一次。思念、画圈、饭团、拉围巾每轮各一次，顺序随机，跨轮相邻动作不重复 |
| 持续显示工作或等待画面 | 识别到工作约 1.65 秒后半眯眼，识别到等待约 1.95 秒后抱臂 |
| 右键托盘图标 | 点播左右击掌，或从「其他动作」选择七项表演。双击图标可暂停或恢复 |

思念动作有四种头像，连续两次避开同一张。画圈会随机朝左下或右下。鼠标靠近、按下或任务变化可打断长待机，重新待机时从 35 秒开始，保留本轮尚未抽到的动作。

## 无素材测试

使用 Windows x64、.NET Framework 4.8 和 PowerShell 7。在仓库根目录运行以下命令。

```powershell
.\build.ps1 -Test
```

未生成 `build/assets/` 时，脚本用空白图和测试数据验证调度。测试包含 12,000 次随机待机、跨轮去重、双侧击掌、三连点、拖动、九项点播和任务切换。已有完整素材时，测试还会渲染并检查 1,748 个姿势与动作帧。无需启动 Codex，也不会移动系统鼠标。

## 从本地素材构建

以下步骤适合自行替换素材或开发。使用上方一键安装时，可直接跳过本节。

使用 64 位 Python 3.12。渲染器按特定校服图集的布局、五官和关节位置绘制，其他比例或姿势需要调整代码。每个输入都应具备相应的使用许可。

| 输入文件 | 规格 |
| --- | --- |
| `inputs/uniform-spritesheet.webp` | 单帧 RGBA，1536 × 2288，8 列 11 行，每格 192 × 208。只构建原生宠物时仅需这一项 |
| `inputs/eren-faces.png` | 透明 RGBA，1024 × 256。四个 256 × 256 头像依次为挠头、咧嘴笑、欢呼、星星眼 |
| `inputs/scarf.ico` | Windows 程序图标 |
| `inputs/tray.ico` | Windows 托盘图标，建议包含 32 × 32 尺寸 |

行列从 0 开始。第 0 行第 6 列是站姿，第 3 行第 1 列提供手掌，第 5 行第 1 列提供吃惊表情，第 6 行第 2 列的眉眼应与站姿刘海对齐。第 9、10 行是顺时针的 16 个视角。气泡使用系统微软雅黑粗体。缺少该字体时，可将环境变量 `MIKASA_FONT` 设为支持中文的本地字体文件路径。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe animation\render.py
.\build.ps1 -Test
.\build.ps1
.\.venv\Scripts\python.exe animation\preview.py
```

| 输出 | 用途 |
| --- | --- |
| `build/pets/mikasa-junior-high-uniform/` | Codex 原生宠物配置和 1536 × 3536 动态 PNG |
| `build/assets/` | 托盘程序使用的图集、姿势识别数据和图标 |
| `build/MikasaFollow.exe` | 可选的 Windows 交互程序 |
| `build/preview.html` | 离线试播 31 组动作，支持逐帧查看、暂停、随机待机和鼠标互动。方向与表情变体分别计数 |

只生成原生宠物可用 `animation/render.py --only pet`，只生成交互资源可用 `animation/render.py --only helper`。生成试播页需要两部分输出。生成器遇到已有目标目录会停止，重新构建时请先另存旧输出。编译其他资源目录时可指定 `.\build.ps1 -Assets '资源目录' -Destination '新的输出路径.exe'`。

## 在 Codex 中使用

1. 把整个 `mikasa-junior-high-uniform` 目录放进 `%USERPROFILE%\.codex\pets\`。若设置了 `CODEX_HOME`，使用其下的 `pets` 目录。覆盖旧文件前先备份。
2. 在 Codex 外观设置里选择「三笠 · Q版校服」。客户端需要支持 V3 和动态 PNG。若仍显示旧动作，重新选择宠物或重启客户端。
3. 如需鼠标互动，先退出旧版托盘程序，再运行 `MikasaFollow.exe`。击掌无反应时，确认三笠没有被其他窗口遮住、托盘已启用跟随，或右键图标直接点播。
4. 退出托盘程序后，Codex 原生动作仍可使用。卸载时先切换到其他宠物，再移走对应目录。

## 本地运行与兼容性

程序通过 Windows UI Automation 定位 Codex 宠物窗口，根据鼠标位置、按键状态和宠物区域的局部画面判断动作，用可穿透点击的透明窗口绘制。工作与等待由可见画面识别，时长从识别到对应姿势开始计算。窗口遮挡、客户端样式变化或原生动作过短都可能影响触发。程序不读取对话内容，不保存桌面截图，不上传数据，无需 API 密钥。

## 源码导航

- [安装入口](install.ps1) · [下载清单](installer/downloads.json) · [表情与图标](installer/draw_inputs.py) · [Codex 外观配置](installer/activate.ps1)

- [图集生成](animation/render.py) · [APNG 时序](animation/atlas.py) · [八向跑步](animation/uniform_directions.py)
- [动作绘制](animation/reactions.py) · [交互图集与识别数据](animation/reaction_assets.py) · [试播页生成](animation/preview.py)
- [动作调度](src/Actions.cs) · [姿势与连点识别](src/Reactions.cs) · [鼠标跟随和托盘](src/Follow.cs)
- [窗口定位](src/PetWindow.cs) · [局部取样](src/Backdrop.cs) · [透明合成](src/Sprites.cs) · [测试](tests/VerifyActions.cs)

本项目为非官方同人创作。仓库贡献者创作的代码和文档采用 [MIT](LICENSE)。角色与第三方素材的权利范围见 [NOTICE.md](NOTICE.md)。
