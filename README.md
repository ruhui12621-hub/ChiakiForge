# ChiakiForge

[下载 Windows x64 整合包](https://github.com/ruhui12621-hub/ChiakiForge/releases/latest/download/ChiakiForge-Windows-x64.zip) · [查看版本与校验值](https://github.com/ruhui12621-hub/ChiakiForge/releases/latest) · [同步状态](https://github.com/ruhui12621-hub/ChiakiForge/actions/workflows/sync.yml)

启动器打开 [OBS Studio](https://github.com/ruhui12621-hub/obs-studio) 和 [PadForge](https://github.com/ruhui12621-hub/padforge)。虚拟 DualSense 的控制和音频接口就绪后，启动 [chiaki-ng-controller](https://github.com/ruhui12621-hub/chiaki-ng-controller) 向主机发送手柄输入。

## 第一次使用

1. 在 Windows 10 / 11 x64 上将整个 ZIP 解压到独立、可写的短路径，例如 `C:\Games`。请勿在压缩包内直接运行。启动器使用系统 .NET Framework 4.8。
2. 连接一只支持扳机震动的 Xbox One / Series 手柄，双击 **ChiakiForge.exe**。按提示允许 PadForge 启动和安装 HIDMaestro。需要时安装 HidHide、重启电脑后再次启动。PadForge 在空配置下自动创建完整 DualSense。
3. OBS 沿用当前用户的配置。首次使用请在场景中添加采集卡的视频和音频源。启动器不会自动录制或直播。若 OBS 已运行，将复用当前会话中的实例。要使用包内版本，请先退出其他版本。
4. 仅手柄版 Chiaki 默认关闭游戏音视频并保留原生触觉。已有配置优先，如仍有画面，请在 Settings → General → Audio/Video 选择 Audio and Video Disabled 并重连。首次在 Chiaki 中配对主机，把目标主机设为自动连接。以后启动时由 Chiaki 发现并连接该主机。主机须可达，未设置时会显示主机列表。启动器不读取账号、配对密钥或 PIN。

关闭 Chiaki 后，OBS 和 PadForge 继续运行。再次启动时会复用当前会话的 PadForge。切换版本前请退出三个程序。请将新包解压到新目录，如需保留映射可复制旧版 PadForge.xml 到新 PadForge.exe 旁。没有本机后台更新服务。

## 全屏投影控制

确认启动的是整合包内的 OBS 和 Chiaki。连接主机后，在 OBS 中右键单个来源、场景或预览，选择全屏投影和显示器。移动鼠标即可显示底部控制栏，停止操作 3 秒后自动隐藏。

| 操作 | 手柄输入 |
| --- | --- |
| 点击或长按 PS | 短按或长按 PS 键 |
| 在画面上按住鼠标左键拖动 | 单指滑动触控板，松开即抬起 |
| 点击 Touchpad | 按下触控板 |
| 点击 Create 或 Options | 按下对应按键 |

右键保留投影菜单。窗口投影、OBS 主界面和多画面投影不会接管手柄输入。控制栏独立于场景渲染，若直接录制整个显示器，屏幕上的浮层仍可能被录入。失去焦点、退出全屏或断线会释放投影输入。

## 排查

- 启动器按文件名与构建时记录的 SHA-256 在自身目录下递归定位程序。可移动完整子目录，请勿混放多个版本或单独替换 EXE。用 `ChiakiForge.exe --check` 仅检查文件。
- 运行 `ChiakiForge.exe --pad-only` 只启动与检查 PadForge。运行 `ChiakiForge.exe --probe` 检查当前虚拟手柄，返回 0 表示接口就绪，2 表示未就绪。
- 等待超过 120 秒时，请检查 PadForge 的输出是否为完整 DualSense（dualsense-composite），实体手柄是否有输入、驱动是否就绪。启动器仅对新启动的 Chiaki 进程限制 SDL 的手柄来源，不改系统环境、默认音频或用户配置。
- 已运行的 Chiaki 不会被强制退出。若连接时出现重复输入，请退出 Chiaki，检查 HidHide 后重新启动。

## 同步与打包

### 各仓库独立发布

| 组件 | 发布入口 | ChiakiForge 读取的文件 |
| --- | --- | --- |
| [OBS Studio](https://github.com/ruhui12621-hub/obs-studio/actions/workflows/ruhui-release.yaml) | 推送匹配 `*-ruhui.*` 的版本标签，或手动运行 Windows x64 Release | 最新正式版的 Windows x64 ZIP |
| [Chiaki Controller](https://github.com/ruhui12621-hub/chiaki-ng-controller/actions/workflows/build-msys2.yml) | main 上的 Windows 构建成功后发布 latest | 程序 ZIP、对应源码和历史源码校验值 |
| [PadForge](https://github.com/ruhui12621-hub/padforge/actions/workflows/build.yml) | 沿用 PadForge portable release | 最新正式版的 win-x64 ZIP |

### 通知与检查

三个组件发布成功后都可请求 [ChiakiForge 同步](https://github.com/ruhui12621-hub/ChiakiForge/actions/workflows/sync.yml)。各来源仓库单独设置 Actions Secret `CHIAKIFORGE_DISPATCH_TOKEN`，使用仅授权 ChiakiForge 的细粒度令牌，权限为 Actions 读写。通知只请求重新检查，不传入下载地址或任意代码。OBS 手动运行时选中 `notify_only` 可只验证通知。Chiaki 和 PadForge 可单独运行 Notify ChiakiForge。

密钥缺失、失效或通知失败时，定时检查仍可发现新版本。默认每小时第 02、17、32、47 分钟检查，GitHub 可能延迟执行。确认通知都已生效后，可把 ChiakiForge 变量 `CF_DAILY_FALLBACK` 设为 `true`，仅在每天 UTC 03:17 补查。推送 main 或手动运行也能立即触发检查。

### 发布前验证

1. Linux 任务比对三个发行版的提交、附件编号、SHA-256 和启动器提交。没有变化且附件完整时跳过 Windows 任务。
2. 只读 Windows 任务检出发行标签对应的 OBS 和 Chiaki 源码，用模拟投影窗口测试实际的 Qt 控制栏、命名管道、全屏切换、按键、滑动和断线释放。该测试不需要 PS5，也不代替真实设备验证。
3. 独立的发布任务核对测试时记录的版本，校验三个原始 ZIP、Chiaki 源码、启动器和整合包。若输入发生变化或测试失败，停止本次发布，保留上个正式版。下一次同步将重新检查。
4. 先上传草稿，核对附件摘要后才切换最新版。包内 `manifest.json` 记录各组件提交及程序摘要。发布页保留原始 ZIP、Chiaki 对应源码、整合包和 SHA256SUMS.txt。

### 备用流程

[Emergency OBS build](https://github.com/ruhui12621-hub/ChiakiForge/actions/workflows/emergency-obs.yml) 仅供 OBS 自身构建不可用时手动运行。选择 main，输入 obs-studio 的完整 40 位提交号，调用固定版本的 [ci/obs-projector](https://github.com/ruhui12621-hub/ChiakiForge/tree/ci/obs-projector) 流程。它只生成构建附件，不会修改任何正式版。正常同步仍从 OBS 正式发行版取包。[ci/projector-tests](https://github.com/ruhui12621-hub/ChiakiForge/tree/ci/projector-tests) 保留用于独立联调，正式发布使用 main 的测试和本次实际发行提交。

## 组件与许可

启动器、OBS Studio、PadForge 和 Chiaki-ng 是单独的程序。启动器源码许可见 LICENSE。PadForge © 2025–2026 PadForge Contributors，采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)，详见 PadForge-LICENSE.txt。Chiaki-ng 采用 GNU AGPL v3 及 OpenSSL 附加许可，详见原包的 COPYING、MODIFICATIONS.txt 和 THIRD-PARTY-NOTICES.txt。对应源码为同一发布页的 chiaki-ng-Windows-Source.zip。OBS Studio 的源码与许可见[对应发行版](https://github.com/ruhui12621-hub/obs-studio/releases)。上游二进制文件未经修改。
