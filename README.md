# ChiakiForge

[下载 Windows x64 整合包](https://github.com/ruhui12621-hub/ChiakiForge/releases/latest/download/ChiakiForge-Windows-x64.zip) · [查看版本与校验值](https://github.com/ruhui12621-hub/ChiakiForge/releases/latest) · [同步状态](https://github.com/ruhui12621-hub/ChiakiForge/actions/workflows/sync.yml)

启动器校验 OBS 与 Chiaki 后打开 OBS。OBS 加载完成后启动托盘版 Chiaki，自动连接上次使用的 PS5。整合包只包含启动器、OBS 和 Chiaki 及其依赖与说明。

## 第一次使用

1. 在 Windows 10 / 11 x64 上解压到新的可写目录。升级前退出旧版 OBS、Chiaki 和虚拟手柄映射程序。保留解压后的目录结构。启动器使用系统 .NET Framework 4.8。
2. 双击 **ChiakiForge.exe**，也可以直接启动包内 OBS。无需预先连接手柄、安装虚拟手柄驱动或配置映射。若其他版本的 OBS 已运行，请先退出。
3. OBS 沿用当前用户的配置。首次使用请在场景添加采集卡的视频和音频源。启动器不会自动录制或直播。
4. 首次使用请点击托盘里的 Chiaki 图标，配对并连接 PS5。只注册一台时自动选择，多台时先手动连接一次。OBS 启动的 Chiaki 只在本次运行中禁用游戏音视频，保留触觉反馈。

## 手柄切换与独立启动

- Xbox One / Series 直连，握把和扳机震动取决于设备及驱动支持，Share 对应触摸板点击。
- DualSense 和 DualSense Edge 优先使用原生反馈。高清触觉建议使用 USB，确保 Windows 中的手柄音频设备已启用。
- 同时连接时优先 DualSense 系列。拔掉后自动切回在线的 Xbox。全部拔掉时保持 PS5 会话，可以随时接入手柄。同类手柄保持当前选择。
- 退出最后一个关联的 OBS 约 3 秒后，Chiaki 请求已连接的 PS5 待机并退出。OBS 崩溃也会触发此行为。
- 单独启动 `Chiaki\chiaki-ng-Win\chiaki.exe` 仍使用自动选择，但不会被之后启动的 OBS 接管。需要联动时先退出独立实例。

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

- 运行 `ChiakiForge.exe --check` 只校验两个程序的 SHA-256。不要混合不同版本文件。
- 若 Xbox 不可见，检查旧版 HidHide 是否还在隐藏实体手柄。退出旧映射程序，避免残留的虚拟 DualSense 被优先选中。启动器不会修改系统驱动或解除隐藏。

## 同步与打包

### 各仓库独立发布

| 组件 | 发布入口 | ChiakiForge 读取的文件 |
| --- | --- | --- |
| [OBS Studio](https://github.com/ruhui12621-hub/obs-studio/actions/workflows/ruhui-release.yaml) | 推送匹配 `*-ruhui.*` 的版本标签，或手动运行 Windows x64 Release | 最新正式版的 Windows x64 ZIP |
| [Chiaki Controller](https://github.com/ruhui12621-hub/chiaki-ng-controller/actions/workflows/build-msys2.yml) | main 上的 Windows 构建成功后发布 latest | 程序 ZIP、对应源码和历史源码校验值 |

### 通知与检查

OBS 和 Chiaki 发布成功后可请求 [ChiakiForge 同步](https://github.com/ruhui12621-hub/ChiakiForge/actions/workflows/sync.yml)。各来源仓库单独设置 Actions Secret `CHIAKIFORGE_DISPATCH_TOKEN`，使用仅授权 ChiakiForge 的细粒度令牌，权限为 Actions 读写。通知只请求重新检查，不传入下载地址或任意代码。OBS 手动运行时选中 `notify_only` 可只验证通知。Chiaki 可单独运行 Notify ChiakiForge。

密钥缺失、失效或通知失败时，定时检查仍可发现新版本。默认每小时第 02、17、32、47 分钟检查，GitHub 可能延迟执行。确认通知都已生效后，可把 ChiakiForge 变量 `CF_DAILY_FALLBACK` 设为 `true`，仅在每天 UTC 03:17 补查。推送 main 或手动运行也能立即触发检查。

### 发布前验证

1. Linux 任务比对两个发行版的提交、附件编号、SHA-256 和启动器提交。没有变化且附件完整时跳过 Windows 任务。
2. 只读 Windows 任务检出发行标签对应的 OBS 和 Chiaki 源码，用模拟投影窗口测试实际的 Qt 控制栏、命名管道、全屏切换、按键、滑动和断线释放。该测试不需要 PS5，也不代替真实设备验证。
3. 独立的发布任务核对测试时记录的版本，校验两个程序 ZIP、Chiaki 源码、启动器和整合包。若输入发生变化或测试失败，停止本次发布，保留上个正式版。下一次同步将重新检查。

### 备用流程

[Emergency OBS build](https://github.com/ruhui12621-hub/ChiakiForge/actions/workflows/emergency-obs.yml) 仅供 OBS 自身构建不可用时手动运行。选择 main 并输入 obs-studio 的完整 40 位提交号。工作流先验证提交，再生成 Windows 构建附件，不修改正式版。正常同步仍从 OBS 正式发行版取包。投影联调已纳入 [main 的同步流程](.github/workflows/sync.yml)。

## 组件与许可

启动器源码许可见 LICENSE。Chiaki-ng 采用 GNU AGPL v3 及 OpenSSL 附加许可，详见原包的 COPYING、MODIFICATIONS.txt 和 THIRD-PARTY-NOTICES.txt。对应源码为同一发布页的 chiaki-ng-Windows-Source.zip。OBS Studio 的源码与许可见[对应发行版](https://github.com/ruhui12621-hub/obs-studio/releases)。上游二进制文件未经修改。
