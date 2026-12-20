# ChiakiForge 后台 API

完整解压后，用外层的 **Start-ChiakiForge.bat** 启动。以下命令在解压后的 ChiakiForge 子目录执行。调用脚本只需 Windows x64 和 Python 3.9 或更新版本，无需 pip。手柄与视频独立工作。原生手柄和 OBS 全屏投影控制功能保持可用。

## 快速检查

~~~powershell
python menu.py status
python video.py status
python video.py -o frame.png
~~~

手柄返回 READY 表示已连接。视频命令成功时返回 JSON，包含路径、原始尺寸、图像尺寸、OBS 进程号和渲染序号。失败返回非零退出码，请不要读取遗留的旧文件。直接启动 obs64.exe 不会指定取帧插件目录。也可用 python start.py --background 最小化启动。

## 后台手柄

在确认当前游戏界面和操作授权后再发送命令。每次按键后留出游戏响应时间，再读新画面判断结果。

~~~powershell
python menu.py right --count 3
python menu.py cross
python menu.py triangle
python menu.py stop
~~~

- 按键支持 up、down、left、right、cross、circle、triangle、square、l1、r1。默认按住 95 毫秒，--ms 接受 60 至 1500。方向键和肩键可重复 1 至 50 次，含间隔的总时长上限 12 秒。
- stop 取消接口输入，不会释放实体手柄的按键。客户端断开或会话结束会取消未完成的请求。OK 仅表示本机指令完成，BUSY 表示已有请求，OFFLINE 表示主机未就绪。
- 整合包模式下默认启用。托盘菜单 AI Menu API 可关闭。接口只用 Windows 本机命名管道，当前用户和登录会话内的其他软件也可能调用。请勿分享运行时的 menu.endpoint。

## 视频与只读 MCP

默认仅在 OBS 当前场景中查找型号为 UGREEN 95348 的活动 DirectShow 设备。若使用其他采集卡，启动之前在同一终端设置下列变量，替换为 OBS 设备下拉列表中的型号。它不是场景中自定义的源名称。

~~~powershell
$env:CHIAKIFORGE_VIDEO_DEVICE = "Device model"
python start.py --background
~~~

同型号多设备时仅启用目标源。接口按需渲染该源及其滤镜，不合成其他场景源，不采集音频。画面可能包含主机通知。仅限当前用户会话内有权限的进程使用。最后一帧保留在共享内存中直至覆盖或退出。视频不会自动退回桌面截图。无信号、黑屏或画面冻结时 OBS 仍可能返回图片。

~~~powershell
python video.py --step 1 -o full.png
python video.py --step 4 -o small.png
python video.py --step 1 --crop 0 0 640 360 -o detail.png
~~~

step 为 1、2 或 4，默认 2。裁剪先于缩放，以滤镜后的原图左上角为原点，依次指定 x、y、宽、高。并发请求可共享同一帧。age_ms 表示渲染结果发布后的毫秒数。使用 -o - 可将 PNG 写入二进制标准输出。程序也可直接调用 Python。

~~~python
import video
meta, png_bytes = video.snapshot()
meta, rgba = video.capture()
~~~

For local vision agents, copy the server entry in mcp.example.json into the MCP client and replace the example path with the full path to video_mcp.py. Start OBS with the bundled launcher first. The stdio server exposes only ps5_video_status and ps5_frame. Call ps5_frame with {} or {"step":1,"crop":[0,0,640,360]}. Results include JSON metadata and a PNG image. Check isError before using the image. No controller tools are exposed via MCP.

## 从源码编译视频插件

Windows x64，MinGW-w64 GCC。以下示例在解压后的 ChiakiForge 子目录执行，编译前先退出该副本。关闭最后一个联动 OBS 可能使主机进入待机。

~~~powershell
gcc -std=c17 -O2 -Wall -Wextra -shared -static-libgcc forge-frame.c OBS/bin/64bit/obs.dll -ladvapi32 -o video-plugins/forge-frame/forge-frame.dll
~~~
