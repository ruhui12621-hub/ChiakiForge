using System;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Threading;

[assembly: System.Reflection.AssemblyVersion("1.0.0.0")]
[assembly: System.Reflection.AssemblyProduct("ChiakiForge")]

class Launcher
{
    static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;

    static string Verify(string relative, string expected)
    {
        var path = Root;
        foreach (string part in relative.Split('\\'))
        {
            path = Path.Combine(path, part);
            if ((File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0)
                throw new Exception("请使用解压后的原始目录。");
        }
        using (var stream = File.OpenRead(path))
        using (var sha = SHA256.Create())
        {
            string hash = BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "");
            if (!hash.Equals(expected, StringComparison.OrdinalIgnoreCase))
                throw new Exception("文件校验失败，请重新完整解压 " + relative);
        }
        return path;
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

    static void StartObs(string path, string controller)
    {
        if (Running("obs64"))
        {
            Console.WriteLine("复用已运行的 OBS。若需要整合版联动，请先退出其他版本。");
            return;
        }
        var info = new ProcessStartInfo(path) {
            WorkingDirectory = Path.GetDirectoryName(path), UseShellExecute = false
        };
        info.EnvironmentVariables["CHIAKI_CONTROLLER_EXE"] = controller;
        info.EnvironmentVariables.Remove("CHIAKI_XBOX_DIRECT");
        using (var p = Process.Start(info))
            if (p.WaitForExit(1800) && !Running("obs64"))
                throw new Exception("OBS 启动后退出，请检查 OBS 日志和显卡驱动。");
    }

    static int Main(string[] args)
    {
        Console.OutputEncoding = Encoding.UTF8;
        bool check = args.Length == 1 && args[0] == "--check";
        if (args.Length != 0 && !check)
        {
            Console.Error.WriteLine("ChiakiForge.exe [--check]");
            return 2;
        }
        try
        {
            bool first;
            using (var mutex = new Mutex(true, @"Local\ChiakiForge.Start", out first))
            {
                if (!first && !check) return 0;
                string chiaki = Verify(@"Chiaki\chiaki-ng-Win\chiaki.exe", Pins.Chiaki);
                string obs = Verify(@"OBS\bin\64bit\obs64.exe", Pins.Obs);
                if (check) Console.WriteLine(chiaki + "\n" + obs);
                else StartObs(obs, chiaki);
                return 0;
            }
        }
        catch (Exception e)
        {
            Console.Error.WriteLine(e.Message);
            if (!check && !Console.IsInputRedirected)
            {
                Console.WriteLine("按 Enter 退出。");
                Console.ReadLine();
            }
            return 1;
        }
    }
}
