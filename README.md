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

GitHub Actions 检查 PadForge、chiaki-ng-controller 和 obs-studio 的 Windows x64 发行包。推送到 main、手动运行和定时检查均可触发同步。默认每小时第 17 分钟检查。若启用 CF_DAILY_FALLBACK，则每天 UTC 03:17 检查。PadForge 和仅手柄版 Chiaki 设置 CHIAKIFORGE_DISPATCH_TOKEN 后也可通知同步。OBS 通过定时检查更新。

Linux 任务先比较元数据。只有来源文件或启动器发生变化、发布缺少附件时，才由 Windows 任务校验文件、编译启动器并打包。OBS 使用 ZIP，保留完整目录和插件。发布页提供三个原始 ZIP、Chiaki 对应源码、整合包和 SHA256SUMS.txt。包内 manifest.json 记录各版本。草稿附件校验通过后才切换最新版。

## 组件与许可

启动器、OBS Studio、PadForge 和 Chiaki-ng 是单独的程序。启动器源码许可见 LICENSE。PadForge © 2025–2026 PadForge Contributors，采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)，详见 PadForge-LICENSE.txt。Chiaki-ng 采用 GNU AGPL v3 及 OpenSSL 附加许可，详见原包的 COPYING、MODIFICATIONS.txt 和 THIRD-PARTY-NOTICES.txt。对应源码为同一发布页的 chiaki-ng-Windows-Source.zip。OBS Studio 的源码与许可见[对应发行版](https://github.com/ruhui12621-hub/obs-studio/releases)。上游二进制文件未经修改。
