# 素材来源与权利说明

Mikasa Codex Companion 是一个非官方同人项目，与《进击的巨人》《进击的巨人 中学校》的作者、版权方、动画制作方及 OpenAI 均无隶属或背书关系。

## 上游署名

本项目的校服版美术与基础姿势取自 [tkn1540654460-oss](https://github.com/tkn1540654460-oss) 制作的 [Mikasa Junior High Codex Pet](https://github.com/tkn1540654460-oss/mikasa_junior_high_chatgpt_pet)。以下链接均指向本次对照的上游版本。

- [对照提交 187002434ab5a6f27e1c361b68d54bc3c702f39d](https://github.com/tkn1540654460-oss/mikasa_junior_high_chatgpt_pet/commit/187002434ab5a6f27e1c361b68d54bc3c702f39d)
- [上游图集 mikasa-junior-high-pet/spritesheet.webp](https://github.com/tkn1540654460-oss/mikasa_junior_high_chatgpt_pet/blob/187002434ab5a6f27e1c361b68d54bc3c702f39d/mikasa-junior-high-pet/spritesheet.webp)
- [上游配置 pet.json](https://github.com/tkn1540654460-oss/mikasa_junior_high_chatgpt_pet/blob/187002434ab5a6f27e1c361b68d54bc3c702f39d/mikasa-junior-high-pet/pet.json) · [动作说明](https://github.com/tkn1540654460-oss/mikasa_junior_high_chatgpt_pet/blob/187002434ab5a6f27e1c361b68d54bc3c702f39d/README.md) · [更新记录](https://github.com/tkn1540654460-oss/mikasa_junior_high_chatgpt_pet/blob/187002434ab5a6f27e1c361b68d54bc3c702f39d/CHANGELOG.md)
- [上游同人作品声明 NOTICE.md](https://github.com/tkn1540654460-oss/mikasa_junior_high_chatgpt_pet/blob/187002434ab5a6f27e1c361b68d54bc3c702f39d/mikasa-junior-high-pet/NOTICE.md)

上游将作品描述为非官方、非商业同人创作。角色设计、名称、商标与作品的相关权利归各自权利人所有。上游声明没有授予原作角色或系列的使用权。

## 上游作品声明（原文）

以下文字保留自上游仓库的 `mikasa-junior-high-pet/NOTICE.md`，用于明确本项目的来源和同人作品属性。

> This is an unofficial, non-commercial fan-made Codex pet inspired by Mikasa Ackerman and *Attack on Titan: Junior High*. It is not affiliated with, endorsed by, or sponsored by the creators, publishers, studios, licensors, or other rights holders of *Attack on Titan*.
>
> Character names, character designs, series names, and related intellectual property remain the property of their respective rights holders. This package does not grant rights to the underlying character or franchise.
>
> The distributed raster assets were newly generated for this pet. Official anime screenshots and the user's private visual references are not included. Before publishing, modifying, or redistributing the package, confirm that your intended use complies with applicable law and platform policies.

## 哪些部分来自哪里

| 部分 | 来源与处理方式 |
| --- | --- |
| 校服三笠、红围巾、站姿、手掌、表情和 16 向视角 | 取自上游 2D 图集。本项目以这些画格为基础，统一落脚点，重排肢体、步态与转头动作 |
| 黑脸「艾伦！」、拉围巾「艾伦……」、皱眉抱臂、阴沉排线、平静举掌、托腮再举掌、瞪眼排线和左右跑步闭眼 | 这些表现已见于上游图集或说明。本项目重新绘制过渡、气泡及表情效果，并调整触发条件 |
| V3 动画生成、八向跑步、鼠标跟随、左右击掌、四种待机轮换、托盘点播和离线播放器 | 本项目开发的功能。具体差异见 [README](README.md#与原仓库的区别) 和[版本记录](CHANGELOG.md) |
| 思念云朵中的四张头像 | 本地版本使用单独提供的截图裁片，与上游校服图集来源不同。公开安装器在本机绘制四种表情，供思念动作使用 |
| 字体和图标 | 气泡使用构建环境的中文字体。公开安装器在本机绘制围巾图标 |

## 许可范围

[MIT 许可证](LICENSE)适用于本项目贡献者创作的代码和文档。该许可不涵盖原作角色、第三方图集、头像、图标、字体或由这些素材生成的图像和嵌入资源。工具依赖遵循各自的许可证。

Release 安装包内的 CPython、NumPy、OpenCV、Pillow 和 Noto Sans SC 依赖保留各自的许可文件。许可位于运行库原始压缩文件内或安装包的 `dependencies` 目录。

公开仓库提供源代码、安装脚本、测试、配置和播放器模板。安装时由用户设备从所署名的上游仓库获取原图集，并在本机生成宠物与互动程序。图集、截图、素材包、含图播放器和可执行文件均不随源码发布。使用或再分发含素材的构建产物前，需另行确认素材许可与适用的平台规则。标注来源本身不构成再分发许可。
