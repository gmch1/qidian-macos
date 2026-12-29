# 起点读书 macOS 适配 · qidian-macos

基于 [noname122021/ipa2mac](https://github.com/noname122021/ipa2mac) 为**起点读书 iOS/iPadOS `5.9.488`** 整理的 Apple Silicon Mac 适配配置，在本地将你已有的安装包转换为原生 macOS 应用。

仅作系统运行兼容，不提供安装包，不修改原应用业务逻辑，不涉及破解或绕过任何官方机制。

| 书城精选（iPad 宽屏布局） | 双栏阅读与工具栏 |
| :---: | :---: |
| ![书城精选](docs/images/bookstore.png) | ![双栏阅读与工具栏](docs/images/reader-menu.png) |

## 适配内容

- **宽屏与自由窗口**：默认 iPad 宽屏布局（`1000×760`），支持自由缩放与独立数据目录隔离。
- **保持登录状态**：在当前用户容器目录中保存本地 Keychain（`0600` 权限），重启无需重登。
- **动效防闪退**：跳过在 macOS 上触发崩溃的部分 PAG 动画渲染，不影响正常阅读。
- **阅读手势兼容**：仅屏蔽阅读容器内引发冲突的 Catalyst 系统指针/选词手势（不改动原有安全属性），恢复中央菜单、翻页、滚轮与目录跳转，保留正常中文输入法。

## 快速开始

**环境要求**：Apple Silicon Mac、macOS 14+、Xcode Command Line Tools、Git、原生 arm64 Python 3.9+，以及本人合法获取、未加密的起点读书 `5.9.488`（`m.qidian.QDReaderAppStore`）arm64 `.ipa`。

```sh
python3 scripts/build.py ~/Downloads/Qidian.ipa
```

原始 `.ipa` 仅作只读输入，不会被修改。构建完成后在 `dist/起点读书.app` 生成应用：

1. 将 `dist/起点读书.app` 拖入 `/Applications`（如已有旧产物请先移走）。
2. 首次打开如提示“无法验证开发者”，执行 `xattr -cr "/Applications/起点读书.app"`。

- **数据目录**：`~/Library/Containers/m.qidian.QDReaderAppStore/Data`（Keychain 文件位于 `Library/Application Support/ipa2mac_keychain.plist`）
- **调整窗口尺寸**：修改 [recipes/m.qidian.QDReaderAppStore@5.9.488.ini](recipes/m.qidian.QDReaderAppStore@5.9.488.ini) 中的 `width` / `height` 后重新构建

## 本地自检

无需 IPA 即可验证上游引擎、补丁与配方完整性（兼容性记录见 [docs/compatibility.md](docs/compatibility.md)）：

```sh
python3 scripts/build.py --check
python3 -m unittest discover -s tests -v
```

## 免责声明

- **仅作兼容适配**：本仓库仅为 `ipa2mac` 的系统适配配置，不修改原应用业务代码，不包含任何破解、去广告或解锁付费内容功能。
- **不提供安装包**：不提供也不引导获取 `.ipa` 或成品应用；仅限个人学习与兼容性研究，请勿对外分发构建产物。
- **风控提示**：建议仅用于日常看书，充值、领币、活动等操作请使用官方客户端；相关风险由使用者自行承担。
- **版权归属**：非官方、纯非营利项目，与阅文集团 / 起点中文网无任何关联，相关商标与内容版权归原版权方所有；如权利人认为内容不当，请通过 GitHub Issue 联系，确认后将第一时间处理。

## 许可证

感谢 [noname122021/ipa2mac](https://github.com/noname122021/ipa2mac) 提供底层转换引擎。本仓库代码采用 [MIT 许可证](LICENSE)，并保留 [ipa2mac 原始许可证](upstream/LICENSE)；不涵盖起点读书应用及其任何资源。
