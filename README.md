# ChiakiForge

[下载 Windows x64 整合包](https://github.com/ruhui12621-hub/ChiakiForge/releases/latest/download/ChiakiForge-Windows-x64.zip) · [查看版本与校验值](https://github.com/ruhui12621-hub/ChiakiForge/releases/latest) · [同步状态](https://github.com/ruhui12621-hub/ChiakiForge/actions/workflows/sync.yml)

用 Xbox 手柄串流 PlayStation。启动器先运行 [PadForge](https://github.com/ruhui12621-hub/padforge)，确认虚拟 DualSense 的控制和音频接口都已连接，再启动 [Chiaki-ng](https://github.com/ruhui12621-hub/chiaki-ng)。

## 第一次使用

1. 在 Windows 10 / 11 x64 上将整个 ZIP 解压到独立、可写的短路径，例如 `C:\Games`。请勿在压缩包内直接运行。启动器使用系统 .NET Framework 4.8。
2. 连接一只支持扳机震动的 Xbox One / Series 手柄，双击 **ChiakiForge.exe**。按提示允许 PadForge 启动和安装 HIDMaestro。需要时安装 HidHide、重启电脑后再次启动。PadForge 在空配置下自动创建完整 DualSense。
3. 首次在 Chiaki 中配对主机，按需开启 DualSense 支持，把目标主机设为自动连接。以后启动时由 Chiaki 发现并连接该主机。主机须可达，未设置时会显示主机列表。启动器不读取账号、配对密钥或 PIN。

关闭 Chiaki 后，PadForge 继续运行。再次启动时会复用当前会话的 PadForge。切换版本前请退出两个程序。请将新包解压到新目录，如需保留映射可复制旧版 PadForge.xml 到新 PadForge.exe 旁。没有本机后台更新服务。

## 排查

- 启动器按文件名与构建时记录的 SHA-256 在自身目录下递归定位程序。可移动完整子目录，请勿混放多个版本或单独替换 EXE。用 `ChiakiForge.exe --check` 仅检查文件。
- 运行 `ChiakiForge.exe --pad-only` 只启动与检查 PadForge。运行 `ChiakiForge.exe --probe` 检查当前虚拟手柄，返回 0 表示接口就绪，2 表示未就绪。
- 等待超过 120 秒时，请检查 PadForge 的输出是否为完整 DualSense（dualsense-composite），实体手柄是否有输入、驱动是否就绪。启动器仅对新启动的 Chiaki 进程限制 SDL 的手柄来源，不改系统环境、默认音频或用户配置。
- 已运行的 Chiaki 不会被强制退出。若连接时出现重复输入，请退出 Chiaki，检查 HidHide 后重新启动。

## 同步与打包

两个来源仓库的 Notify ChiakiForge 工作流在各自 Windows 正式发布流程成功后请求同步。通知只触发 main 的 sync.yml，来源文件始终由 ChiakiForge 从指定仓库重新读取。也可在 Actions 手动运行。先由 Linux 任务比对元数据，只有发现变化或缺失文件才启动 Windows 打包。

维护者需在两个来源仓库分别设置 Actions Secret `CHIAKIFORGE_DISPATCH_TOKEN`，使用仅限 ChiakiForge 的细粒度令牌，授予 Actions 读写权限。令牌过期前请轮换。缺少令牌时使用定时检查，通知失败不影响上游发布。默认每小时第 17 分钟检查，确认两边的通知都能到达后，可将 ChiakiForge 的 Actions 变量 `CF_DAILY_FALLBACK` 设为 `true`，只保留每日 UTC 03:17 的检查。删除变量即可恢复每小时检查。定时任务可能排队，若因长期无活动暂停，可在 Actions 页重新启用。

即使 Chiaki 继续使用 latest 标签，替换资产也会触发打包。相同来源文件和启动器提交跳过发布。构建会比对来源 SHA-256、Chiaki 的 SOURCE.txt 和匹配源码归档，保留原始 ZIP 与内部文件，另生成整合包、manifest.json 和 SHA256SUMS.txt。所有文件上传到草稿并校验后才切换最新正式版。来源变更或校验失败会中止发布，保留上一个可用版本。

本地构建需 Windows x64、Python 3.12、Git、curl 和 .NET Framework 4.8。克隆后在根目录执行 `python -m unittest discover -s tests` 和 `python tools/release.py`。请使用空的 dist 目录。本地构建不发布。

## 组件与许可

启动器、PadForge 和 Chiaki-ng 是单独的程序。启动器源码许可见 LICENSE。PadForge © 2025–2026 PadForge Contributors，采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)，详见 PadForge-LICENSE.txt。Chiaki-ng 采用 GNU AGPL v3 及 OpenSSL 附加许可，详见原包的 COPYING、MODIFICATIONS.txt 和 THIRD-PARTY-NOTICES.txt。对应源码为同一发布页的 chiaki-ng-Windows-Source.zip。上游二进制文件未经修改。
