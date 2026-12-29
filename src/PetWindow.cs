using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows.Automation;

namespace Scarf
{
    internal static class Desktop
    {
        private static readonly Stopwatch clock = Stopwatch.StartNew();
        internal static long Now { get { return clock.ElapsedMilliseconds; } }

        [StructLayout(LayoutKind.Sequential)]
        internal struct Box { public int Left, Top, Right, Bottom; }
        internal delegate bool EnumProc(IntPtr hwnd, IntPtr parameter);
        [DllImport("user32.dll")] internal static extern bool EnumWindows(EnumProc fn, IntPtr parameter);
        [DllImport("user32.dll")] internal static extern bool IsWindowVisible(IntPtr hwnd);
        [DllImport("user32.dll")] internal static extern bool IsIconic(IntPtr hwnd);
        [DllImport("user32.dll")] internal static extern bool GetWindowRect(IntPtr hwnd, out Box box);
        [DllImport("user32.dll")] internal static extern bool GetCursorPos(out Point point);
        [DllImport("user32.dll")] private static extern short GetAsyncKeyState(int key);
        [DllImport("user32.dll")] internal static extern int GetWindowLongW(IntPtr hwnd, int flag);
        [DllImport("user32.dll")] internal static extern uint GetWindowThreadProcessId(IntPtr hwnd, out int process);
        [DllImport("user32.dll", CharSet=CharSet.Unicode)] internal static extern int GetClassName(IntPtr hwnd, StringBuilder text, int size);
        [DllImport("dwmapi.dll")] internal static extern int DwmGetWindowAttribute(IntPtr hwnd, int attr, out int value, int size);
        [DllImport("user32.dll")] private static extern bool SetProcessDpiAwarenessContext(IntPtr context);
        [DllImport("user32.dll")] private static extern bool SetProcessDPIAware();

        internal static void PhysicalCoordinates()
        {
            try { SetProcessDpiAwarenessContext(new IntPtr(-4)); }
            catch (EntryPointNotFoundException) { SetProcessDPIAware(); }
        }
        internal static bool MousePressed()
        {
            return (GetAsyncKeyState(1) < 0 || GetAsyncKeyState(2) < 0 || GetAsyncKeyState(4) < 0);
        }
        internal static bool PrimaryPressed() { return GetAsyncKeyState(1) < 0; }
        internal static Rectangle Bounds(IntPtr hwnd)
        {
            Box b;
            if (!GetWindowRect(hwnd, out b)) return Rectangle.Empty;
            return Rectangle.FromLTRB(b.Left, b.Top, b.Right, b.Bottom);
        }
        internal static bool Visible(IntPtr hwnd)
        {
            int cloaked;
            return hwnd != IntPtr.Zero && IsWindowVisible(hwnd) && !IsIconic(hwnd)
                && (DwmGetWindowAttribute(hwnd, 14, out cloaked, 4) != 0 || cloaked == 0);
        }
    }

    internal sealed class PetSpot
    {
        internal readonly IntPtr Handle;
        internal readonly Rectangle Host, Sprite;
        internal PetSpot(IntPtr handle, Rectangle host, Rectangle sprite)
        { Handle = handle; Host = host; Sprite = sprite; }

        internal bool StillThere()
        { return Desktop.Visible(Handle) && Desktop.Bounds(Handle) == Host; }

        internal bool SameAs(PetSpot other)
        { return other != null && Handle == other.Handle && Host == other.Host && Sprite == other.Sprite; }
    }

    // All UI Automation calls stay on a separate MTA thread. Only the native
    // floating avatar is eligible, never the gallery or settings previews.
    internal sealed class PetLocator
    {
        private const string PetName = "三笠 · Q版校服";
        private const string AvatarClass = "codex-avatar-button";
        private IntPtr owner;
        private AutomationElement button;
        private readonly CacheRequest properties = new CacheRequest();

        internal PetLocator()
        {
            properties.TreeScope = TreeScope.Element;
            properties.Add(AutomationElement.NameProperty);
            properties.Add(AutomationElement.ClassNameProperty);
            properties.Add(AutomationElement.IsOffscreenProperty);
            properties.Add(AutomationElement.BoundingRectangleProperty);
        }
        internal static bool IsUniform(string name, string cssClass)
        {
            return name != null && cssClass != null
                && (name == PetName || name.StartsWith(PetName + " ", StringComparison.Ordinal))
                && (" " + cssClass + " ").Contains(" " + AvatarClass + " ");
        }
        private static bool CodexProcess(int pid)
        {
            try
            {
                using (Process p = Process.GetProcessById(pid))
                {
                    if (!String.Equals(p.ProcessName, "ChatGPT", StringComparison.OrdinalIgnoreCase)
                        && !String.Equals(p.ProcessName, "Codex", StringComparison.OrdinalIgnoreCase)) return false;
                    string path = p.MainModule.FileName;
                    return path.IndexOf(@"\OpenAI.Codex_", StringComparison.OrdinalIgnoreCase) >= 0
                        || path.IndexOf(@"\Codex\", StringComparison.OrdinalIgnoreCase) >= 0;
                }
            }
            catch (Exception) { return false; }
        }
        private static List<IntPtr> Candidates()
        {
            var windows = new List<IntPtr>();
            var label = new StringBuilder(80);
            Desktop.EnumWindows(delegate(IntPtr hwnd, IntPtr unused)
            {
                if (!Desktop.IsWindowVisible(hwnd) || Desktop.IsIconic(hwnd)) return true;
                int flags = Desktop.GetWindowLongW(hwnd, -20);
                if ((flags & 0x00000008) == 0 || (flags & 0x00080080) == 0) return true;
                if (Desktop.GetClassName(hwnd, label, label.Capacity) == 0 || label.ToString() != "Chrome_WidgetWin_1") return true;
                int pid;
                Desktop.GetWindowThreadProcessId(hwnd, out pid);
                if (Desktop.Visible(hwnd) && CodexProcess(pid)) windows.Add(hwnd);
                return true;
            }, IntPtr.Zero);
            return windows;
        }
        private PetSpot Inspect()
        {
            if (button == null || !Desktop.Visible(owner)) return null;
            AutomationElement.AutomationElementInformation info = button.GetUpdatedCache(properties).Cached;
            if (info.IsOffscreen || !IsUniform(info.Name, info.ClassName)) return null;
            System.Windows.Rect r = info.BoundingRectangle;
            if (r.IsEmpty || r.Width < 48 || r.Width > 620 || Math.Abs(r.Height - r.Width*208/192.0) > 4) return null;
            Rectangle sprite = Rectangle.FromLTRB((int)Math.Round(r.Left), (int)Math.Round(r.Top),
                (int)Math.Round(r.Right), (int)Math.Round(r.Bottom));
            Rectangle host = Desktop.Bounds(owner);
            if (!host.Contains(sprite)) return null;
            return new PetSpot(owner, host, sprite);
        }
        internal PetSpot Locate()
        {
            try
            {
                PetSpot old = Inspect();
                if (old != null) return old;
            }
            catch (Exception) { /* Chromium may have replaced the node. */ }
            button = null;
            foreach (IntPtr w in Candidates())
            {
                try
                {
                    AutomationElement root = AutomationElement.FromHandle(w);
                    var names = new OrCondition(
                        new PropertyCondition(AutomationElement.NameProperty, PetName + " 智能伙伴"),
                        new PropertyCondition(AutomationElement.NameProperty, PetName + " companion"),
                        new PropertyCondition(AutomationElement.NameProperty, PetName + " Companion"),
                        new PropertyCondition(AutomationElement.NameProperty, PetName));
                    owner = w;
                    button = root.FindFirst(TreeScope.Descendants, names);
                    PetSpot spot = Inspect();
                    if (spot != null) return spot;
                    // Localised versions can append a different accessible role.
                    var pictures = root.FindAll(TreeScope.Descendants, new OrCondition(
                        new PropertyCondition(AutomationElement.ControlTypeProperty, ControlType.Image),
                        new PropertyCondition(AutomationElement.ControlTypeProperty, ControlType.Group),
                        new PropertyCondition(AutomationElement.ControlTypeProperty, ControlType.Button)));
                    foreach (AutomationElement part in pictures)
                    {
                        button = part;
                        spot = Inspect();
                        if (spot != null) return spot;
                    }
                }
                catch (Exception) { /* Closed or hidden during discovery. */ }
            }
            button = null;
            return null;
        }
    }

    internal sealed class Observation
    {
        internal readonly PetSpot Spot;
        internal readonly long Stamp;
        internal readonly Backdrop Background;
        internal readonly Activity State;
        internal Observation(PetSpot spot, Activity state, Backdrop back)
        { Spot = spot; Stamp = Desktop.Now; State=state; Background=back; }
    }

    internal sealed class PetMonitor : IDisposable
    {
        private readonly AutoResetEvent changed = new AutoResetEvent(false);
        private readonly AutoResetEvent findNow = new AutoResetEvent(false);
        private readonly Thread worker, finder;
        private sealed class Located
        {
            internal readonly PetSpot Spot;
            internal readonly long Stamp=Desktop.Now;
            internal Located(PetSpot spot) { Spot=spot; }
        }
        private volatile Located location;
        private volatile bool stopping, active, paused;
        internal volatile Observation Latest;

        private readonly IntPtr overlay;
        internal PetMonitor(IntPtr window)
        {
            overlay=window;
            worker = new Thread(Observe) { IsBackground = true, Name = "Codex companion" };
            worker.SetApartmentState(ApartmentState.MTA);
            finder = new Thread(Find) { IsBackground = true, Name = "Codex pet location" };
            finder.SetApartmentState(ApartmentState.MTA);
            finder.Start();
            worker.Start();
        }
        internal void Interest(bool enabled, bool needsBackground)
        {
            if (paused == !enabled && active == needsBackground) return;
            paused = !enabled;
            if(paused)Latest=null;
            active = needsBackground;
            changed.Set();
            findNow.Set();
        }

        // A busy Chromium process can take hundreds of milliseconds to answer
        // UI Automation. Never hold up the sampler waiting for a second lookup.
        private void Find()
        {
            var locator = new PetLocator();
            while(!stopping)
            {
                if(paused){location=null;findNow.WaitOne();continue;}
                PetSpot found=null;
                try { found=locator.Locate(); }
                catch(Exception) { /* closed between two UI Automation calls */ }
                Located prior=location;
                location=found==null || paused ? null : new Located(found);
                if(found==null ? prior!=null : prior==null || !found.SameAs(prior.Spot))changed.Set();
                if(!stopping)findNow.WaitOne(found==null ? 950 : active ? 145 : 600);
            }
        }
        private PetSpot Current()
        {
            Located seen=location;
            return seen!=null && Desktop.Now-seen.Stamp<1350 && seen.Spot.StillThere() ? seen.Spot : null;
        }
        private void Observe()
        {
            PetSpot spot = null;
            int matches = 0;
            using (var scene = new SceneSampler(overlay))
            {
                while (!stopping)
                {
                    if (paused)
                    {
                        Latest = null; scene.Clear(); matches = 0; spot = null;
                        changed.WaitOne();
                        continue;
                    }
                    int delay = 1250;
                    try
                    {
                        bool interested = active;
                        Backdrop back=null;
                        Activity state=Activity.Unknown;
                        PetSpot found = Current();
                        if(found==null || !found.SameAs(spot))matches=0;
                        if(found==null && spot!=null)findNow.Set();
                        spot=found;
                        if (spot != null)
                        {
                            long before = Desktop.Now;
                            scene.Prepare(spot);
                            state=scene.Detect(spot);
                            bool known=state!=Activity.Unknown;
                            if (interested && known && spot.SameAs(Current())) back=scene.ReadBackground(spot);
                            if (!spot.SameAs(Current())) {Latest=null;matches=0;continue;}
                            matches = known ? Math.Min(2, matches + 1) : 0;
                            delay = Math.Max(3, (interested ? 35 : 155) - (int)(Desktop.Now - before));
                        }
                        else { matches = 0; delay=300; }
                        if(paused){ Latest=null;matches=0;scene.Clear();continue; }
                        if(spot==null)scene.Clear();
                        else if(!active) scene.Forget();
                        Latest = paused ? null : new Observation(spot, matches>=2 ? state : Activity.Unknown, matches>=2 && interested && active ? back : null);
                    }
                    catch (Exception)
                    {
                        Latest = null; scene.Clear(); matches = 0; spot = null;
                        delay = 650;
                    }
                    if (!stopping) changed.WaitOne(delay);
                }
            }
        }
        public void Dispose()
        {
            stopping = true;
            changed.Set();
            findNow.Set();
            if(worker.Join(500) && finder.Join(500)){changed.Dispose();findNow.Dispose();}
        }
    }
}
