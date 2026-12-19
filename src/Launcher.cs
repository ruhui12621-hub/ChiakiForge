using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Management;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;

[assembly: System.Reflection.AssemblyVersion("1.0.0.0")]
[assembly: System.Reflection.AssemblyProduct("ChiakiForge")]

class Launcher
{
    static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;
    const string Usb = @"USB\VID_054C&PID_0CE6\HM";
    [DllImport("cfgmgr32.dll", CharSet=CharSet.Unicode)]
    static extern int CM_Locate_DevNodeW(out uint node, string id, int flags);
    [DllImport("cfgmgr32.dll")]
    static extern int CM_Get_Parent(out uint parent, uint node, int flags);
    [DllImport("cfgmgr32.dll", CharSet=CharSet.Unicode)]
    static extern int CM_Get_Device_IDW(uint node, StringBuilder id, int size, int flags);

    static string ParentHub(string id)
    {
        uint node;
        if (CM_Locate_DevNodeW(out node, id, 0) != 0) return null;
        var name = new StringBuilder(512);
        for (int i = 0; i < 5; i++)
        {
            uint parent;
            if (CM_Get_Parent(out parent, node, 0) != 0 ||
                CM_Get_Device_IDW(parent, name, name.Capacity, 0) != 0) break;
            if (name.ToString().StartsWith(Usb, StringComparison.OrdinalIgnoreCase)) return name.ToString();
            node = parent;
        }
        return null;
    }

    // Both interfaces must belong to the same live HIDMaestro composite.
    static bool Ready()
    {
        var hid = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        var audio = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        using (var query = new ManagementObjectSearcher(
            "SELECT PNPDeviceID,PNPClass FROM Win32_PnPEntity WHERE ConfigManagerErrorCode=0 AND PNPDeviceID LIKE '%VID_054C&PID_0CE6%'"))
        using (var rows = query.Get())
        foreach (ManagementObject row in rows)
        using (row)
        {
            string id = (string)row["PNPDeviceID"];
            var group = id.StartsWith(@"HID\", StringComparison.OrdinalIgnoreCase) ? hid :
                String.Equals((string)row["PNPClass"], "MEDIA", StringComparison.OrdinalIgnoreCase) ? audio : null;
            if (group == null) continue;
            string parent = ParentHub(id);
            if (parent != null) group.Add(parent);
        }
        return hid.Overlaps(audio);
    }

    static string Locate(string file, string expected)
    {
        var queue = new Queue<string>();
        queue.Enqueue(Root);
        string match = null;
        while (queue.Count > 0)
        {
            string dir = queue.Dequeue();
            foreach (var sub in Directory.GetDirectories(dir))
                if ((File.GetAttributes(sub) & FileAttributes.ReparsePoint) == 0) queue.Enqueue(sub);
            string path = Path.Combine(dir, file);
            if (!File.Exists(path) || (File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0) continue;
            using (var stream = File.OpenRead(path))
            using (var sha = SHA256.Create())
            {
                string hash = BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "");
                if (!hash.Equals(expected, StringComparison.OrdinalIgnoreCase)) continue;
            }
            if (match != null) throw new Exception("找到多份 " + file + "，请将整包解压到单独的目录。");
            match = path;
        }
        if (match == null) throw new Exception("找不到匹配的 " + file + "，请重新完整解压本次发行包。");
        return match;
    }

    static bool Running(string name)
    {
        using (var current = Process.GetCurrentProcess())
        foreach (var p in Process.GetProcessesByName(name))
        using (p)
        {
            try { if (p.SessionId == current.SessionId) return true; }
            catch (InvalidOperationException) {}
        }
        return false;
    }

    static void Start(string path, bool pad)
    {
        var info = new ProcessStartInfo(path, pad ? "--minimized" : "") {
            WorkingDirectory = Path.GetDirectoryName(path), UseShellExecute = pad
        };
        if (!pad)
        {
            // Limit only this child's SDL input. Do not change the user's system.
            info.EnvironmentVariables["SDL_XINPUT_ENABLED"] = "0";
            info.EnvironmentVariables["SDL_GAMECONTROLLER_IGNORE_DEVICES_EXCEPT"] = "0x054c/0x0ce6";
        }
        using (var p = Process.Start(info))
            if (!pad && p.WaitForExit(1800) && !Running("chiaki"))
                throw new Exception("Chiaki 启动后退出，请检查是否完整解压及显卡驱动。");
    }

    static void StartObs(string path)
    {
        if (Running("obs64")) return;
        var info = new ProcessStartInfo(path) {
            WorkingDirectory = Path.GetDirectoryName(path), UseShellExecute = false
        };
        using (var p = Process.Start(info))
            if (p.WaitForExit(1800) && !Running("obs64"))
                throw new Exception("OBS 启动后退出，请检查 OBS 日志和显卡驱动。");
    }

    static int Main(string[] args)
    {
        Console.OutputEncoding = Encoding.UTF8;
        bool check = args.Contains("--check"), probe = args.Contains("--probe");
        try
        {
            if (probe) return Ready() ? 0 : 2;
            bool first;
            using (var mutex = new Mutex(true, @"Local\ChiakiForge.Start", out first))
            {
                if (!first) return 0;
                Console.WriteLine("ChiakiForge   |   1 / 3   正在定位并校验程序…");
                string pad = Locate("PadForge.exe", Pins.Pad);
                bool padOnly = args.Contains("--pad-only");
                string chiaki = null;
                if (check || !padOnly)
                {
                    chiaki = Locate("chiaki.exe", Pins.Chiaki);
                    string obs = Locate("obs64.exe", Pins.Obs);
                    if (check) { Console.WriteLine(pad + "\n" + chiaki + "\n" + obs); return 0; }
                    Console.WriteLine("正在启动或复用 OBS Studio…");
                    StartObs(obs);
                    if (Running("chiaki")) { Console.WriteLine("Chiaki 已在运行。"); return 0; }
                }
                if (!Running("PadForge")) Start(pad, true);
                Console.WriteLine("2 / 3   等待 PadForge 的虚拟 DualSense 和音频接口。请连接 Xbox 手柄并完成首次驱动安装。");
                var timer = Stopwatch.StartNew();
                while (true)
                {
                    if (Running("PadForge") && Ready())
                    {
                        Thread.Sleep(1500);
                        if (Running("PadForge") && Ready()) break;
                    }
                    if (timer.Elapsed.TotalSeconds > 120)
                        throw new Exception("未检测到完整虚拟 DualSense。请检查 PadForge、HIDMaestro 和手柄映射，必要时重启电脑。");
                    Thread.Sleep(1000);
                }
                if (padOnly) return 0;
                Console.WriteLine("3 / 3   正在启动 Chiaki，使用其已保存的自动连接设置。");
                if (!Running("chiaki")) Start(chiaki, false);
                return 0;
            }
        }
        catch (Exception e)
        {
            Console.Error.WriteLine(e.Message);
            if (!check && !probe && !args.Contains("--pad-only") && !Console.IsInputRedirected)
            {
                Console.WriteLine("按 Enter 退出。");
                Console.ReadLine();
            }
            return 1;
        }
    }
}
