using System;
using System.ComponentModel;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Windows.Forms;

namespace Scarf
{
    internal static class Art
    {
        internal static Stream Open(string name)
        { return Assembly.GetExecutingAssembly().GetManifestResourceStream(name); }

        internal static Bitmap Load(string name)
        {
            using (Stream file = Open(name))
            using (Bitmap picture = new Bitmap(file))
                return picture.Clone(new Rectangle(0, 0, picture.Width, picture.Height), PixelFormat.Format32bppArgb);
        }
        internal static int[] Pixels(Bitmap bitmap)
        {
            var source=bitmap.LockBits(new Rectangle(Point.Empty,bitmap.Size),ImageLockMode.ReadOnly,PixelFormat.Format32bppPArgb);
            try
            {
                int[] data=new int[bitmap.Width*bitmap.Height];
                Marshal.Copy(source.Scan0,data,0,data.Length);
                return data;
            }
            finally {bitmap.UnlockBits(source);}
        }
    }

    // A top-down 32-bit bitmap backed by a memory DC. No image file or
    // clipboard passes through the running application.
    internal sealed class Surface : IDisposable
    {
        [StructLayout(LayoutKind.Sequential)]
        private struct Header
        {
            internal uint Size;
            internal int Width, Height;
            internal ushort Planes, BitCount;
            internal uint Compression, ImageSize;
            internal int XMetres, YMetres;
            internal uint Used, Important;
        }
        [DllImport("gdi32.dll", SetLastError=true)] private static extern IntPtr CreateCompatibleDC(IntPtr dc);
        [DllImport("gdi32.dll", SetLastError=true)] private static extern IntPtr CreateDIBSection(IntPtr dc,
            ref Header header, int usage, out IntPtr bits, IntPtr section, int offset);
        [DllImport("gdi32.dll")] private static extern IntPtr SelectObject(IntPtr dc, IntPtr item);
        [DllImport("gdi32.dll")] private static extern bool DeleteObject(IntPtr item);
        [DllImport("gdi32.dll")] private static extern bool DeleteDC(IntPtr dc);
        private IntPtr image, bits, previous;
        internal IntPtr DC { get; private set; }
        internal readonly Size Size;
        internal Surface(int width, int height)
        {
            Size = new Size(width, height);
            Header info = new Header { Size = 40, Width = width, Height = -height, Planes = 1, BitCount = 32 };
            DC = CreateCompatibleDC(IntPtr.Zero);
            image = CreateDIBSection(DC, ref info, 0, out bits, IntPtr.Zero, 0);
            if (DC != IntPtr.Zero && image != IntPtr.Zero) previous = SelectObject(DC, image);
            if (previous == IntPtr.Zero || previous == new IntPtr(-1))
            {
                int error = Marshal.GetLastWin32Error();
                Dispose(); throw new Win32Exception(error);
            }
        }
        internal void Write(int[] data)
        {
            if(data.Length!=Size.Width*Size.Height)throw new ArgumentException("Frame size");
            Marshal.Copy(data,0,bits,data.Length);
        }
        public void Dispose()
        {
            if (previous != IntPtr.Zero && previous != new IntPtr(-1)) SelectObject(DC, previous);
            if (image != IntPtr.Zero) DeleteObject(image);
            if (DC != IntPtr.Zero) DeleteDC(DC);
            previous = image = bits = DC = IntPtr.Zero;
        }
    }


    // Compare only the unoccluded clothing samples. The pose stays fully opaque.
    internal sealed class Cloth
    {
        internal const int Count = 8;
        private static readonly int[] X={69,47,47,58,62,70,51,66}, Y={68,70,69,68,69,69,70,68};
        internal readonly int[] Inside = new int[Count];
        internal readonly int[] Model = new int[Count*96];
        internal readonly Rectangle Patch;
        internal readonly Size Size;
        private static readonly int[] Pixels = LoadSamples();

        private static int[] LoadSamples()
        {
            using (Bitmap img=Art.Load("jacket.png"))
            {
                if (img.Width!=64 || img.Height!=56*96) throw new InvalidDataException("Unexpected jacket grid");
                var pixels=new int[img.Width*img.Height];
                var data=img.LockBits(new Rectangle(Point.Empty,img.Size),ImageLockMode.ReadOnly,PixelFormat.Format32bppArgb);
                try { Marshal.Copy(data.Scan0,pixels,0,pixels.Length); }
                finally {img.UnlockBits(data);}
                return pixels;
            }
        }
        private static int Sample(int a,int b,int c,int d,double u,double v,int shift)
        {
            double top=((a>>shift)&255)*(1-u)+((b>>shift)&255)*u;
            double bottom=((c>>shift)&255)*(1-u)+((d>>shift)&255)*u;
            return (int)(top*(1-v)+bottom*v+.5);
        }
        internal Cloth(Size size)
        {
            Size=size;
            Point[] points=new Point[Count];
            int left=size.Width,top=size.Height,right=0,bottom=0;
            for(int n=0;n<Count;n++)
            {
                int x=(int)Math.Floor((X[n]+.5)*size.Width/120);
                int y=(int)Math.Floor((Y[n]+.5)*size.Height/130);
                points[n]=new Point(x,y);
                left=Math.Min(x,left); top=Math.Min(y,top);
                right=Math.Max(x+1,right); bottom=Math.Max(y+1,bottom);
            }
            Patch=Rectangle.FromLTRB(left,top,right,bottom);
            for(int n=0;n<Count;n++)
            {
                Inside[n]=(points[n].Y-top)*Patch.Width+points[n].X-left;
                double px=(points[n].X+.5)*192.0/size.Width-64.5;
                double py=(points[n].Y+.5)*208.0/size.Height-104.5;
                int dx=(int)px,dy=(int)py;
                if (px<0 || dx>=63 || py<0 || dy>=55) throw new ArgumentException("Invalid avatar size.");
                for(int f=0;f<96;f++)
                {
                    int o=(f*56+dy)*64+dx;
                    int a=Pixels[o],b=Pixels[o+1],c=Pixels[o+64],d=Pixels[o+65];
                    int r=Sample(a,b,c,d,px-dx,py-dy,16);
                    int g=Sample(a,b,c,d,px-dx,py-dy,8);
                    int blue=Sample(a,b,c,d,px-dx,py-dy,0);
                    Model[f*Count+n]=(r<<16)|(g<<8)|blue;
                }
            }
        }
        internal double Score(int[] patch)
        {
            int best=Int32.MaxValue;
            for(int f=0;f<Model.Length;f+=Count)
            {
                int sum=0;
                for(int j=0;j<Count;j++)
                {
                    int seen=patch[Inside[j]],basePixel=Model[f+j];
                    int want=basePixel;
                    sum+=Math.Abs(((seen>>16)&255)-((want>>16)&255))
                       +Math.Abs(((seen>>8)&255)-((want>>8)&255))+Math.Abs((seen&255)-(want&255));
                    if(sum>=best)break;
                }
                if(sum<best)best=sum;
                if(best==0)break;
            }
            return best/(3.0*Count);
        }
    }

    // A single click-through window paints exactly one complete character.
    // No separate head, previous pose or cross-fade is ever drawn.
    internal sealed class PoseLayer : NativeWindow, IDisposable
    {
        [StructLayout(LayoutKind.Sequential, Pack=1)]
        private struct Blend { internal byte Op, Flags, Opacity, Format; }
        [DllImport("user32.dll", SetLastError=true)] private static extern bool UpdateLayeredWindow(
            IntPtr hwnd, IntPtr screen, ref Point position, ref Size size, IntPtr source,
            ref Point origin, int key, ref Blend blend, int flags);
        [DllImport("user32.dll")] private static extern bool ShowWindow(IntPtr hwnd, int mode);
        [DllImport("user32.dll")] private static extern bool SetWindowPos(IntPtr hwnd, IntPtr after,
            int x, int y, int cx, int cy, uint flags);
        [DllImport("user32.dll")] private static extern IntPtr GetWindow(IntPtr hwnd, int command);


        private readonly Bitmap sheet=Art.Load("poses.png");
        internal readonly ActionFrames Actions = new ActionFrames();
        private readonly int[][] poses=new int[64][];
        private int actionIndex = -1;
        private int[] actionPixels;
        private Surface surface;
        private int[] buffer;
        private Backdrop background;
        private int direction=-1;
        internal bool Showing {get{return direction>=0;}}
        internal int Pose {get{return direction;}}

        internal PoseLayer()
        {
            CreateHandle(new CreateParams {
                Caption="三笠 · 校服鼠标跟随", Style=unchecked((int)0x80000000),
                ExStyle=0x080800A8, Width=1, Height=1
            });
        }
        protected override void WndProc(ref Message m)
        {
            if(m.Msg==0x84){m.Result=new IntPtr(-1);return;}
            if(m.Msg==0x21){m.Result=new IntPtr(3);return;}
            if(m.Msg==0x7e || m.Msg==0x02e0)Hide();
            base.WndProc(ref m);
        }
        private int[] Prepare(Size size,int index)
        {
            if(surface==null || surface.Size!=size)
            {
                Hide();
                if(surface!=null)surface.Dispose();
                surface=null;
                Array.Clear(poses,0,poses.Length);
                actionIndex = -1;
                buffer=new int[size.Width*size.Height];
                surface=new Surface(size.Width,size.Height);
            }
            bool isAction = index >= ActionPlayback.GazeCount;
            if (isAction && index == actionIndex) return actionPixels;
            if (!isAction && poses[index] != null) return poses[index];
            int clip = index - ActionPlayback.GazeCount;
            bool extra = clip >= Actions.ReactionFirst;
            int frame = extra ? clip-Actions.ReactionFirst : isAction ? Actions.BodyFrame(clip) : index;
            int[] pixels;
            using(var image=new Bitmap(size.Width,size.Height,PixelFormat.Format32bppPArgb))
            using(var g=Graphics.FromImage(image))
            using(var attrs=new ImageAttributes())
            {
                g.CompositingMode=CompositingMode.SourceCopy;
                g.InterpolationMode=InterpolationMode.HighQualityBicubic;
                g.PixelOffsetMode=PixelOffsetMode.Half;
                attrs.SetWrapMode(WrapMode.TileFlipXY);
                g.Clear(Color.Transparent);
                g.DrawImage(extra ? Actions.Reactions : isAction ? Actions.Sheet : sheet,new Rectangle(Point.Empty,size),
                            frame%8*192,frame/8*208,192,208,GraphicsUnit.Pixel,attrs);
                if (isAction && clip < Actions.SquatFirst)
                {
                    const int w = ActionFrames.CloudWidth, h = ActionFrames.CloudHeight;
                    int variant = clip / Actions.Thought;
                    // Composite the small transparent cloud onto the same surface.
                    // DrawImage uses a single scale for the body and its thought.
                    var bounds = new Rectangle(0,0,(size.Width*w+96)/192,(size.Height*h+104)/208);
                    g.CompositingMode=CompositingMode.SourceOver;
                    g.DrawImage(Actions.Clouds,bounds,variant*w,frame*h,w,h,GraphicsUnit.Pixel,attrs);
                }
                g.Flush();
                pixels=Art.Pixels(image);
            }
            if (isAction) { actionIndex = index; actionPixels = pixels; }
            else poses[index] = pixels;
            return pixels;
        }
        internal static void Compose(int[] pose,Backdrop back,int[] output)
        {
            // Always start with one untouched full-body frame. Only replace
            // the native silhouette where this frame leaves it exposed.
            Array.Copy(pose,output,pose.Length);
            for(int k=0;k<back.At.Length;k++)
            {
                int index=back.At[k];
                int pixel=pose[index], through=255-(int)((uint)pixel>>24);
                if(through==0)continue;
                int rgb=back.RGB[k];
                if(through==255){output[index]=rgb;continue;}
                int r=(((rgb>>16)&255)*through+127)/255;
                int g=(((rgb>>8)&255)*through+127)/255;
                int b=((rgb&255)*through+127)/255;
                output[index]=unchecked((int)0xff000000)|((pixel&0xffffff)+(r<<16)+(g<<8)+b);
            }
        }
        internal void Draw(PetSpot spot,int index,Backdrop back)
        {
            if(back==null || !spot.SameAs(back.Source) || !spot.StillThere())
            {Hide();return;}
            if(direction==index && background==back && Desktop.IsWindowVisible(Handle)
                && GetWindow(spot.Handle,3)==Handle)return;
            int[] pose = Prepare(spot.Sprite.Size,index);
            Compose(pose,back,buffer);
            surface.Write(buffer);
            Point pos=spot.Sprite.Location,source=Point.Empty;
            Size size=surface.Size;
            Blend alpha=new Blend {Opacity=255,Format=1};
            if(!UpdateLayeredWindow(Handle,IntPtr.Zero,ref pos,ref size,surface.DC,ref source,0,ref alpha,2))
            {Hide();return;}
            IntPtr preceding=GetWindow(spot.Handle,3);
            if(preceding==IntPtr.Zero)preceding=new IntPtr(-1);
            uint options=0x0010|0x0040|0x0200|0x0001|0x0002;
            if(preceding==Handle)options|=0x0004;
            if(!SetWindowPos(Handle,preceding,0,0,0,0,options))
            {ShowWindow(Handle,0);Hide();return;}
            background=back;
            direction=index;
        }
        internal void Hide()
        {
            if(direction>=0)
            {
                ShowWindow(Handle,0);
                Array.Clear(buffer,0,buffer.Length);
                surface.Write(buffer);
            }
            background=null;
            direction=-1;
        }
        public void Dispose()
        {
            Hide();
            if(surface!=null)surface.Dispose();
            sheet.Dispose();
            Actions.Dispose();
            if(Handle!=IntPtr.Zero)DestroyHandle();
        }
    }
}
