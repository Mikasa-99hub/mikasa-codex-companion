using System;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("三笠 · Q版校服 — 鼠标跟随")]
[assembly: AssemblyDescription("校服版 Codex 智能伙伴的视线、击掌、连点互动、任务表情和四种随机待机。仅在本地运行。")]
[assembly: AssemblyProduct("三笠 · Q版校服")]
[assembly: AssemblyVersion("7.2.0.0")]
[assembly: AssemblyFileVersion("7.2.0.0")]

namespace Scarf
{
    internal sealed class Gaze
    {
        internal const int DefaultRange = 280, ReleaseMargin = 20;
        private int requested = -1, shown = -1;
        private long previous;
        internal bool Near { get; private set; }

        internal static Point Eyes(Rectangle box)
        {
            return new Point(box.Left + (int)Math.Round(box.Width * 97.0/192),
                             box.Top + (int)Math.Round(box.Height * 66.0/208));
        }
        internal static int Sector(double dx, double dy, int last)
        {
            double angle = (Math.Atan2(dx,-dy)*180/Math.PI + 360) % 360;
            if (last >= 0)
            {
                double delta = Math.Abs((angle - last*22.5 + 540) % 360 - 180);
                if (delta <= 14.0) return last;
            }
            return ((int)Math.Floor((angle + 11.25)/22.5)) % 16;
        }
        internal int Track(Rectangle box, Point cursor, int radius, long now)
        {
            Point eyes=Eyes(box);
            double dx = cursor.X-eyes.X, dy = cursor.Y-eyes.Y;
            double range = radius + (Near ? ReleaseMargin : 0);
            if (dx*dx+dy*dy > range*range) { Reset(); return -1; }
            Near=true;
            // Hold the last direction as the cursor passes between her eyes.
            double centre = Math.Max(5, box.Width*0.06);
            if (dx*dx+dy*dy >= centre*centre) requested=Sector(dx,dy,requested);
            if (requested < 0) return -1;
            if (shown < 0) { shown=requested; previous=now; }
            if (shown != requested && now-previous >= 13)
            {
                // Step through existing poses on the short arc, never blend two faces.
                int delta = (requested-shown+24)%16-8;
                shown = (shown + Math.Sign(delta) + 16) % 16;
                previous=now;
            }
            return shown;
        }
        internal void Reset()
        { Near = false; requested = shown = -1; }
    }

    internal sealed class Playback : IDisposable
    {
        private readonly Gaze gaze = new Gaze();
        private readonly PoseLayer layer = new PoseLayer();
        private readonly ActionPlayback actions;
        private PetSpot previous;
        private long releaseAt, lastStep;
        private int reach, desired;
        private bool dragging, hovering;
        internal bool Near { get { return gaze.Near; } }
        internal bool WantsBackground(long now) { return Near || actions.WantsBackground(now); }
        internal bool Showing { get { return layer.Showing; } }
        internal int Pose { get { return layer.Pose; } }
        internal IntPtr Window { get { return layer.Handle; } }

        internal Playback()
        {
            actions = new ActionPlayback(layer.Actions);
        }

        internal void Request(Reaction action,long now) {actions.Manual(action,now);}
        private void Yield()
        {
            layer.Hide();
            reach=desired=0;
            lastStep=0;
        }
        internal void Stop()
        {
            Yield(); gaze.Reset(); previous=null;
            dragging=false; hovering=false; releaseAt=0;
            actions.Reset();
        }
        private int Lean(Rectangle sprite,Point cursor,int range,long now)
        {
            Point eyes=Gaze.Eyes(sprite);
            double dx=cursor.X-eyes.X,dy=cursor.Y-eyes.Y;
            double proximity=1-Math.Sqrt(dx*dx+dy*dy)/range;
            // Move in three small steps when the pointer comes closer.
            // The final pose is held indefinitely without any idle loop.
            while(desired<3 && proximity>.13+desired*.22+.024)desired++;
            while(desired>0 && proximity<.13+(desired-1)*.22-.024)desired--;
            if(lastStep==0)lastStep=now;
            if(desired!=reach && now-lastStep>=31)
            { reach+=Math.Sign(desired-reach); lastStep=now; }
            return reach;
        }
        internal void Step(Observation sample,Point cursor,bool pressed,int radius,long now,bool primary=false)
        {
            if(sample==null || sample.Spot==null || now-sample.Stamp>1800)
            { Stop(); return; }
            PetSpot spot=sample.Spot;
            if(!spot.SameAs(previous))
            {
                if(previous!=null)releaseAt=now+78;
                if(previous!=null)actions.Interrupt();
                Yield(); gaze.Reset(); hovering=false; previous=spot;
            }
            Rectangle hit=spot.Sprite;
            hit.Inflate(5,5);
            if(pressed && hit.Contains(cursor))dragging=true;
            if(dragging)
            {
                if(!pressed)dragging=false;
                releaseAt=now+190;
                gaze.Reset();
            }
            // Chromium starts a jump on pointer-enter. Relinquish the
            // original avatar BEFORE the next jacket measurement can arrive.
            bool inside=spot.Sprite.Contains(cursor);
            if(!dragging && inside!=hovering)
            {
                hovering=inside;
                releaseAt=now+(inside?180:65);
                Yield();
            }
            int direction=gaze.Track(spot.Sprite,cursor,radius,now);
            bool visible = spot.StillThere();
            bool background = visible && sample.Background != null && now-sample.Stamp <= 145;
            int action=actions.Step(spot,cursor,pressed,primary,gaze.Near,
                visible ? sample.State : Activity.Unknown,background,now);
            if (action >= 0)
            {
                layer.Draw(spot,action,sample.Background);
                return;
            }
            int prepareHand=actions.SidePose(now);
            bool nativeLook=sample.State==Activity.Idle || sample.State==Activity.Gaze ||
                            (sample.State==Activity.Jump && prepareHand>=0);
            if(pressed || dragging || !gaze.Near || direction<0 || !nativeLook
                || !background || sample.Stamp<releaseAt)
            {Yield();return;}
            int amount=Lean(spot.Sprite,cursor,radius,now);
            layer.Draw(spot,prepareHand >= 0 ? prepareHand : direction+16*amount,sample.Background);
        }
        public void Dispose(){ layer.Dispose(); }
    }

    internal sealed class Companion : ApplicationContext
    {
        private readonly PetMonitor monitor;
        private readonly Playback playback = new Playback();
        private readonly System.Windows.Forms.Timer timer = new System.Windows.Forms.Timer();
        private readonly ContextMenuStrip menu = new ContextMenuStrip();
        private readonly ToolStripMenuItem state = new ToolStripMenuItem();
        private readonly ToolStripMenuItem enabled = new ToolStripMenuItem("启用鼠标跟随");
        private readonly ToolStripMenuItem distances = new ToolStripMenuItem("触发范围");
        private readonly NotifyIcon tray;
        private readonly Icon icon;
        private int radius = Gaze.DefaultRange;
        private bool closing;

        internal Companion()
        {
            monitor=new PetMonitor(playback.Window);
            using (Stream input = Art.Open("tray.ico")) using (var original = new Icon(input, 32, 32))
                icon = (Icon)original.Clone();
            state.Enabled = false;
            menu.Items.Add(state);
            menu.Items.Add(new ToolStripSeparator());
            enabled.Checked = true;
            enabled.CheckOnClick = true;
            enabled.CheckedChanged += delegate { RefreshMode(); };
            menu.Items.Add(enabled);
            foreach (int distance in new int[] {160, 220, Gaze.DefaultRange, 360, 460})
            {
                var item = new ToolStripMenuItem(distance + " 像素" + (distance == Gaze.DefaultRange ? "（默认）" : ""));
                item.Tag=distance;
                item.Checked=distance == radius;
                item.Click += delegate(object sender, EventArgs args)
                {
                    var selected = (ToolStripMenuItem)sender;
                    radius=(int)selected.Tag;
                    foreach (ToolStripMenuItem choice in distances.DropDownItems) choice.Checked=choice==selected;
                    RefreshMode();
                };
                distances.DropDownItems.Add(item);
            }
            menu.Items.Add(distances);
            AddReaction(menu.Items,"向左击掌",Reaction.Left);
            AddReaction(menu.Items,"向右击掌",Reaction.Right);
            var more=new ToolStripMenuItem("其他动作");
            AddReaction(more.DropDownItems,"黑脸怒视「艾伦！」",Reaction.Angry);
            AddReaction(more.DropDownItems,"皱眉抱臂",Reaction.Fold);
            AddReaction(more.DropDownItems,"拉起围巾「艾伦……」",Reaction.Sigh);
            AddReaction(more.DropDownItems,"阴沉半眯眼",Reaction.Gloom);
            AddReaction(more.DropDownItems,"瞪眼冒汗",Reaction.Failure);
            AddReaction(more.DropDownItems,"平静举掌",Reaction.Calm);
            AddReaction(more.DropDownItems,"托腮再举掌",Reaction.Chin);
            menu.Items.Add(more);
            menu.Items.Add(new ToolStripMenuItem("脸旁停留 0.65 秒击掌 · 连点三次生气") {Enabled=false});
            menu.Items.Add(new ToolStripSeparator());
            menu.Items.Add("退出跟随", null, delegate { ExitThread(); });
            menu.Opening += delegate
            {
                Observation current=monitor.Latest;
                state.Text = !enabled.Checked ? "三笠 · 已暂停"
                    : current == null || current.Spot == null ? "等待 Codex 显示校服版三笠"
                    : playback.Pose >= ActionPlayback.GazeCount ? "三笠 · 播放互动动作"
                    : playback.Showing ? "三笠 · 全身跟随中" : "三笠 · 已连接";
            };
            tray = new NotifyIcon { Icon=icon, ContextMenuStrip=menu };
            tray.DoubleClick += delegate { enabled.Checked=!enabled.Checked; };
            RefreshMode();
            tray.Visible=true;
            timer.Tick += delegate { Tick(); };
            timer.Interval=35;
            timer.Start();
        }
        private void AddReaction(ToolStripItemCollection items,string title,Reaction reaction)
        {
            items.Add(title,null,delegate {
                if(!enabled.Checked)enabled.Checked=true;
                playback.Request(reaction,Desktop.Now);
                monitor.Interest(true,true);
                timer.Interval=15;
            });
        }
        private void RefreshMode()
        {
            playback.Stop();
            monitor.Interest(enabled.Checked, false);
            tray.Text="三笠 · Q版校服  |  " + (enabled.Checked ? "鼠标跟随 " + radius + " 像素" : "已暂停");
            timer.Enabled = enabled.Checked;
        }
        private void Tick()
        {
            if (closing || !enabled.Checked) return;
            Point mouse;
            try
            {
                Observation snapshot=monitor.Latest;
                long now=Desktop.Now;
                if (snapshot != null && snapshot.Spot != null && Desktop.GetCursorPos(out mouse))
                    playback.Step(snapshot,mouse,Desktop.MousePressed(),radius,now,Desktop.PrimaryPressed());
                else playback.Stop();
                bool active=playback.WantsBackground(now);
                monitor.Interest(true, active);
                int interval = active ? 15 : (snapshot != null && snapshot.Spot != null ? 44 : 240);
                if (timer.Interval != interval) timer.Interval=interval;
            }
            catch (Exception)
            {
                playback.Stop();
                monitor.Interest(true, false);
                timer.Interval=450;
            }
        }
        protected override void ExitThreadCore()
        {
            if (closing) return;
            closing=true;
            timer.Stop();
            tray.Visible=false;
            playback.Stop(); monitor.Dispose(); playback.Dispose();
            tray.Dispose(); menu.Dispose(); icon.Dispose(); timer.Dispose();
            base.ExitThreadCore();
        }
    }

    internal static class Program
    {
        [STAThread]
        private static void Main()
        {
            bool first;
            using (var instance = new Mutex(true, @"Local\MikasaUniform.CursorFollow.1", out first))
            {
                if (!first) return;
                Desktop.PhysicalCoordinates();
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                using (var session = new Companion()) Application.Run(session);
                instance.ReleaseMutex();
            }
        }
    }
}
