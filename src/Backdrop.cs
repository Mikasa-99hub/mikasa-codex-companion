using System;
using System.ComponentModel;
using System.Drawing;
using System.Runtime.InteropServices;
using System.Windows.Forms;

namespace Scarf
{
    // A local 1:1 magnifier control can omit specific windows from its source.
    // Both controls are hidden. No desktop-wide magnification or input changes.
    internal sealed class FilteredPatch : NativeWindow, IDisposable
    {
        [StructLayout(LayoutKind.Sequential)]
        private struct Header
        {
            public uint Width, Height;
            public Guid Format;
            public uint Stride, Offset;
            public UIntPtr Length;
        }
        [StructLayout(LayoutKind.Sequential)]
        private struct Transform { public float A,B,C,D,E,F,G,H,I; }
        private delegate bool Receive(IntPtr control,IntPtr src,Header input,IntPtr dst,Header output,
            Desktop.Box raw,Desktop.Box clip,IntPtr dirty);

        [DllImport("Magnification.dll")] internal static extern bool MagInitialize();
        [DllImport("Magnification.dll")] internal static extern bool MagUninitialize();
        [DllImport("Magnification.dll",SetLastError=true)] private static extern bool MagSetWindowTransform(IntPtr wnd,ref Transform m);
        [DllImport("Magnification.dll",SetLastError=true)] private static extern bool MagSetWindowSource(IntPtr wnd,Desktop.Box box);
        [DllImport("Magnification.dll",SetLastError=true)] private static extern bool MagSetWindowFilterList(IntPtr wnd,int mode,int count,IntPtr[] ids);
        [DllImport("Magnification.dll",SetLastError=true)] private static extern bool MagSetImageScalingCallback(IntPtr wnd,Receive handler);
        [DllImport("user32.dll",SetLastError=true,CharSet=CharSet.Unicode)] private static extern IntPtr CreateWindowEx(
            int flags,string cls,string name,uint style,int x,int y,int w,int h,IntPtr owner,IntPtr menu,IntPtr instance,IntPtr data);
        [DllImport("user32.dll")] private static extern bool DestroyWindow(IntPtr w);
        [DllImport("user32.dll")] private static extern bool InvalidateRect(IntPtr h,IntPtr r,bool erase);
        [DllImport("user32.dll")] private static extern bool UpdateWindow(IntPtr h);

        private static readonly Guid BGRA = new Guid("f5c7ad2d-6a8d-43dd-a7a8-a29935261ae9");
        private readonly IntPtr[] omitted;
        private readonly Receive receiver;
        private readonly Size size;
        private IntPtr child;
        private bool received;
        internal readonly int[] Pixels;

        internal FilteredPatch(Size dimensions,params IntPtr[] exclude)
        {
            size=dimensions;omitted=exclude;
            Pixels=new int[size.Width*size.Height];
            receiver=Copy;
            try
            {
                CreateHandle(new CreateParams { Caption="三笠 · 局部取样", ExStyle=0x080800A0,
                    Style=unchecked((int)0x80000000), Width=size.Width, Height=size.Height });
                child=CreateWindowEx(0,"Magnifier","",0x50000000,0,0,size.Width,size.Height,
                    Handle,IntPtr.Zero,IntPtr.Zero,IntPtr.Zero);
                Transform unit=new Transform { A=1,E=1,I=1 };
                if(child==IntPtr.Zero || !MagSetWindowTransform(child,ref unit)
                    || !MagSetWindowFilterList(child,0,exclude.Length,exclude)
                    || !MagSetImageScalingCallback(child,receiver))
                    throw new Win32Exception(Marshal.GetLastWin32Error());
            }
            catch { Dispose(); throw; }
        }
        private bool Copy(IntPtr control,IntPtr src,Header input,IntPtr dst,Header output,
                          Desktop.Box raw,Desktop.Box clip,IntPtr dirty)
        {
            if(child==IntPtr.Zero || src==IntPtr.Zero || input.Width!=size.Width || input.Height!=size.Height
                || input.Format!=BGRA || input.Stride<4*size.Width
                || input.Offset+(long)(size.Height-1)*input.Stride+4*size.Width>(long)input.Length.ToUInt64())return false;
            if(input.Stride==size.Width*4)Marshal.Copy(IntPtr.Add(src,(int)input.Offset),Pixels,0,Pixels.Length);
            else for(int y=0;y<size.Height;y++)
                Marshal.Copy(IntPtr.Add(src,(int)(input.Offset+y*input.Stride)),Pixels,y*size.Width,size.Width);
            received=true;
            return true;
        }
        internal bool Read(Point origin)
        {
            received=false;
            var rect=new Desktop.Box { Left=origin.X,Top=origin.Y,Right=origin.X+size.Width,Bottom=origin.Y+size.Height };
            // A visibility change invalidates the magnifier exclusion list.
            if(!MagSetWindowFilterList(child,0,omitted.Length,omitted) || !MagSetWindowSource(child,rect))return false;
            if(!received) { InvalidateRect(child,IntPtr.Zero,false); UpdateWindow(child); }
            return received;
        }
        public void Dispose()
        {
            if(child!=IntPtr.Zero)
            {
                MagSetImageScalingCallback(child,null);
                DestroyWindow(child);
                child=IntPtr.Zero;
            }
            if(Handle!=IntPtr.Zero)DestroyHandle();
            Array.Clear(Pixels,0,Pixels.Length);
        }
    }

    // Sparse list of the native silhouette's pixels only. The frame outside
    // these pixels remains genuinely transparent, including the corner badge.
    internal sealed class Backdrop
    {
        internal readonly int[] At, RGB;
        internal readonly PetSpot Source;
        internal Backdrop(PetSpot spot,int[] at,int[] rgb) { Source=spot; At=at; RGB=rgb; }
    }

    internal sealed class SceneSampler : IDisposable
    {
        private readonly IntPtr overlay;
        private FilteredPatch shirt, behind;
        private bool initialized;
        private PetSpot previous;
        private NativePose cloth;
        private Rectangle region;
        private int[] at, indices;
        private Backdrop last;
        internal SceneSampler(IntPtr overlayHandle) { overlay=overlayHandle; }

        internal void Prepare(PetSpot spot)
        {
            if(previous!=null && previous.Handle==spot.Handle && previous.Sprite.Size==spot.Sprite.Size
                && shirt!=null && behind!=null)
            {
                if(!spot.SameAs(previous)) { last=null; previous=spot; }
                return;
            }
            Clear();
            if(!initialized) initialized=FilteredPatch.MagInitialize();
            if(!initialized)throw new InvalidOperationException("Local magnifier is unavailable");
            Size size=spot.Sprite.Size;
            cloth=new NativePose(size);
            using(var source=Art.Load("coverage.png"))
            using(var scaled=new Bitmap(source,size))
            {
                int left=size.Width,top=size.Height,right=0,bottom=0;
                var area=new Point[size.Width*size.Height];
                int count=0;
                var pixels=Art.Pixels(scaled);
                for(int y=0;y<size.Height;y++)
                for(int x=0;x<size.Width;x++)
                {
                    if((pixels[y*size.Width+x]&255)==0)continue;
                    area[count++]=new Point(x,y);
                    left=Math.Min(left,x);right=Math.Max(right,x+1);
                    top=Math.Min(top,y);bottom=Math.Max(bottom,y+1);
                }
                region=Rectangle.FromLTRB(left,top,right,bottom);
                if(count==0 || !region.Contains(cloth.Patch))throw new InvalidOperationException("Missing silhouette");
                at=new int[count];indices=new int[count];
                for(int i=0;i<count;i++)
                {
                    at[i]=area[i].Y*size.Width+area[i].X;
                    indices[i]=(area[i].Y-top)*region.Width+area[i].X-left;
                }
            }
            shirt=new FilteredPatch(cloth.Patch.Size,overlay);
            behind=new FilteredPatch(region.Size,overlay,spot.Handle);
            previous=spot;
        }

        internal Activity Detect(PetSpot spot)
        {
            if(!spot.SameAs(previous) || !spot.StillThere())return Activity.Unknown;
            Point origin=spot.Sprite.Location;
            Point chest=new Point(origin.X+cloth.Patch.Left,origin.Y+cloth.Patch.Top);
            // Measure the out-of-view original even when a full pose is covering it.
            try { return shirt.Read(chest) ? cloth.Classify(shirt.Pixels) : Activity.Unknown; }
            finally { Array.Clear(shirt.Pixels,0,shirt.Pixels.Length); }
        }

        internal Backdrop ReadBackground(PetSpot spot)
        {
            if(overlay==IntPtr.Zero || !spot.SameAs(previous) || !spot.StillThere())return null;
            Point origin=spot.Sprite.Location;
            Point chest=new Point(origin.X+cloth.Patch.Left,origin.Y+cloth.Patch.Top);
            Point back=new Point(origin.X+region.Left,origin.Y+region.Top);
            try
            {
                if(!behind.Read(back) || !spot.StillThere())return null;
                // A failed exclusion would copy the old body back into the
                // visible silhouette. Reject it instead of showing two poses.
                for(int y=0;y<cloth.Patch.Height;y++)
                    Array.Copy(behind.Pixels,(chest.Y-back.Y+y)*region.Width+chest.X-back.X,
                               shirt.Pixels,y*cloth.Patch.Width,cloth.Patch.Width);
                if(cloth.Classify(shirt.Pixels)!=Activity.Unknown)return null;
                bool same=last!=null;
                if(same)
                {
                    for(int i=0;i<indices.Length;i++)
                        if(last.RGB[i]!=(behind.Pixels[indices[i]]|unchecked((int)0xff000000)))
                        { same=false;break; }
                }
                if(!same)
                {
                    var rgb=new int[indices.Length];
                    for(int i=0;i<indices.Length;i++)rgb[i]=behind.Pixels[indices[i]]|unchecked((int)0xff000000);
                    last=new Backdrop(spot,at,rgb);
                }
                return last;
            }
            finally
            {
                Array.Clear(shirt.Pixels,0,shirt.Pixels.Length);
                Array.Clear(behind.Pixels,0,behind.Pixels.Length);
            }
        }
        internal void Forget() { last=null; }
        internal void Clear()
        {
            if(shirt!=null){shirt.Dispose();shirt=null;}
            if(behind!=null){behind.Dispose();behind=null;}
            previous=null;last=null;at=indices=null;
        }
        public void Dispose()
        {
            Clear();
            if(initialized){FilteredPatch.MagUninitialize();initialized=false;}
        }
    }
}
