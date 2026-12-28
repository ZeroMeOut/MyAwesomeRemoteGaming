// Clicks once inside the Genshin window, at the spot the server asked for.
//
// Genshin runs as administrator, and Windows ignores clicks sent to it by a
// normal program. So this tiny program runs as administrator instead of the
// server. It can't do anything except this one click.
//
// setup.ps1 compiles it and creates the scheduled task that runs it.

using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;

static class Click
{
    // The exit code shows up as "Last Run Result" in Task Scheduler. It's also
    // written to click-result.txt, because the server can't see the exit code.
    const int Clicked = 0, NoRequest = 1, NoWindow = 2, Covered = 3, Refused = 4;

    static string Folder()
    {
        string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        return Path.Combine(local, "MyLameCloudGaming");
    }

    static int Main()
    {
        int result = Run();
        try
        {
            File.WriteAllText(Path.Combine(Folder(), "click-result.txt"),
                              result.ToString(CultureInfo.InvariantCulture));
        }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
        return result;
    }

    static int Run()
    {
        SetProcessDpiAwarenessContext(new IntPtr(-4)); // use real pixels on scaled screens

        double x, y;
        if (!ReadRequest(out x, out y)) return NoRequest;

        IntPtr window = FindGenshin();
        if (window == IntPtr.Zero || IsIconic(window)) return NoWindow;

        SetForegroundWindow(window);
        Thread.Sleep(200);

        // The video shows the inside of the window, so measure that part only.
        Rect inside;
        if (!GetClientRect(window, out inside)) return NoWindow;
        Point spot;
        spot.X = (int)(x * (inside.Right - 1));
        spot.Y = (int)(y * (inside.Bottom - 1));
        if (!ClientToScreen(window, ref spot)) return NoWindow;

        // If something else is on top there, don't click on it by mistake.
        if (GetAncestor(WindowFromPoint(spot), 2) != window) return Covered;

        SetCursorPos(spot.X, spot.Y);
        Thread.Sleep(50);
        if (!SendButton(0x0002)) return Refused; // left button down
        Thread.Sleep(80);
        return SendButton(0x0004) ? Clicked : Refused; // left button up
    }

    // The server writes "x y", each from 0 to 1. Requests older than 10 seconds
    // are ignored, so running the task by hand can't repeat an old click.
    static bool ReadRequest(out double x, out double y)
    {
        x = y = 0;
        try
        {
            FileInfo file = new FileInfo(Path.Combine(Folder(), "click.txt"));
            if (!file.Exists || file.Length > 100) return false;
            if (Math.Abs((DateTime.UtcNow - file.LastWriteTimeUtc).TotalSeconds) > 10) return false;

            string[] parts = File.ReadAllText(file.FullName).Trim().Split(' ');
            return parts.Length == 2 && ReadFraction(parts[0], out x) && ReadFraction(parts[1], out y);
        }
        catch (IOException) { return false; }
        catch (UnauthorizedAccessException) { return false; }
    }

    static bool ReadFraction(string text, out double value)
    {
        return double.TryParse(text, NumberStyles.Float, CultureInfo.InvariantCulture, out value)
            && value >= 0 && value <= 1;
    }

    static IntPtr FindGenshin()
    {
        foreach (Process game in Process.GetProcessesByName("GenshinImpact"))
            if (game.MainWindowHandle != IntPtr.Zero) return game.MainWindowHandle;
        return IntPtr.Zero;
    }

    static bool SendButton(uint flag)
    {
        Input[] inputs = new Input[1];
        inputs[0].Type = 0; // mouse
        inputs[0].Mouse.Flags = flag;
        return SendInput(1, inputs, Marshal.SizeOf(typeof(Input))) == 1;
    }

    // --- Windows functions ---

    [StructLayout(LayoutKind.Sequential)] struct Point { public int X, Y; }
    [StructLayout(LayoutKind.Sequential)] struct Rect { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] struct MouseInput { public int X, Y; public uint Data, Flags, Time; public IntPtr Extra; }
    [StructLayout(LayoutKind.Sequential)] struct Input { public uint Type; public MouseInput Mouse; }

    [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr value);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr window);
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr window);
    [DllImport("user32.dll")] static extern bool GetClientRect(IntPtr window, out Rect rect);
    [DllImport("user32.dll")] static extern bool ClientToScreen(IntPtr window, ref Point point);
    [DllImport("user32.dll")] static extern IntPtr WindowFromPoint(Point point);
    [DllImport("user32.dll")] static extern IntPtr GetAncestor(IntPtr window, uint flags);
    [DllImport("user32.dll")] static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] static extern uint SendInput(uint count, Input[] inputs, int size);
}
