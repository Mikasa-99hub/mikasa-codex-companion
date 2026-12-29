using System;
using System.Drawing;
using System.IO;

namespace Scarf
{
    internal enum Activity : byte { Unknown, Idle, Jump, Gaze, Wave, Wait, Work, Review, Failure }

    // Sample a small opaque patch from the visible pet. This also works when
    // the native hover animation, a look pose or a task has replaced idle.
    internal sealed class NativePose
    {
        private const int W=40,H=80, Stride=1+3*W*H;
        private static readonly byte[] Cels=Load();
        private readonly int[] offsets;
        private readonly int[] models;
        internal readonly Rectangle Patch;
        private static byte[] Load()
        {
            using(var s=Art.Open("recognition.bin"))
            using(var r=new BinaryReader(s))
            {
                if(s.Length!=528*Stride) throw new InvalidDataException("Native pose table");
                return r.ReadBytes((int)s.Length);
            }
        }
        internal NativePose(Size size)
        {
            int[] xs={80,84,89,94,98,103,108,111}, ys={61,67,73,81,88,93,99,106,111,116,121,126};
            offsets=new int[xs.Length*ys.Length];
            models=new int[offsets.Length*(Cels.Length/Stride)];
            int left=(int)(xs[0]*size.Width/192.0),top=(int)(ys[0]*size.Height/208.0);
            Patch=Rectangle.FromLTRB(left,top,(int)(111*size.Width/192.0)+1,(int)(126*size.Height/208.0)+1);
            int p=0;
            foreach(int sy in ys)foreach(int sx in xs)
            {
                int x=(int)(sx*size.Width/192.0), y=(int)(sy*size.Height/208.0);
                offsets[p]=(y-top)*Patch.Width+x-left;
                double u=(x+.5)*192/size.Width-76.5,v=(y+.5)*208/size.Height-52.5;
                int a=(int)u,b=(int)v;
                u-=a;v-=b;
                for(int t=0;t<Cels.Length/Stride;t++)
                {
                    int origin=t*Stride+1+3*(b*W+a);
                    int rgb=0;
                    for(int j=origin;j<origin+3;j++)
                    {
                        double low=Cels[j]*(1-u)+Cels[j+3]*u;
                        double high=Cels[j+3*W]*(1-u)+Cels[j+3*W+3]*u;
                        rgb=(rgb<<8)|(int)(low*(1-v)+high*v+.5);
                    }
                    models[t*offsets.Length+p]=rgb;
                }
                p++;
            }
        }
        internal Activity Classify(int[] patch)
        {
            int best=offsets.Length*3*8,kind=0;
            for(int t=0;t<Cels.Length/Stride;t++)
            {
                int sum=0,k=t*offsets.Length;
                for(int j=0;j<offsets.Length;j++)
                {
                    int x=patch[offsets[j]],y=models[k+j];
                    sum+=Math.Abs((x&255)-(y&255))+Math.Abs(((x>>8)&255)-((y>>8)&255))
                         +Math.Abs(((x>>16)&255)-((y>>16)&255));
                    if(sum>=best) break;
                }
                // The first frame of wave, wait, work and failure is the
                // same resting drawing. It alone must never imply a greeting.
                if(sum<best) {best=sum;kind=t==144 ? (int)Activity.Idle : Cels[t*Stride];}
                if(best==0)break;
            }
            return (Activity)kind;
        }
    }

    internal enum Reaction { None, Left, Right, Angry, Gloom, Fold, Sigh, Calm, Chin, Failure }

    // A held mouse button, the corner badge, other buttons, and dragging do
    // not count as pokes. The companion never captures or injects input.
    internal sealed class Pokes
    {
        private bool wasDown, valid;
        private Point down;
        private long downAt,first;
        private int count;
        internal void Clear() { wasDown=valid=false; count=0; }
        internal bool Update(Rectangle box,Point at,bool primary,bool any,long now)
        {
            double x=192.0*(at.X-box.X)/box.Width-96,y=208.0*(at.Y-box.Y)/box.Height;
            bool body=Math.Abs(x)<(y<96?35:26) && y>=19 && y<163;
            if(any && !primary){Clear();return false;}
            if(primary && !wasDown){down=at;downAt=now;valid=body;}
            if(primary || wasDown)
            {
                if(!body || now-downAt>360 || Math.Abs(at.X-down.X)>4 || Math.Abs(at.Y-down.Y)>4)
                {valid=false;count=0;}
            }
            bool click=wasDown && !primary && valid;
            wasDown=primary;
            if(!click)return false;
            if(count==0 || now-first>1350){count=0;first=now;}
            if(++count<3)return false;
            count=0;return true;
        }
    }
}
