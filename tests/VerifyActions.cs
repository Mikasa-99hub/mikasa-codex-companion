using System;
using System.Collections.Generic;
using System.Drawing;
using System.Reflection;
namespace Scarf {
internal static class VerifyActions {
    static void Must(bool v,string label){if(!v)throw new Exception(label);}
    static readonly Point R=new Point(93,43),L=new Point(27,42),Away=new Point(800,940),Mid=new Point(60,43);
    static readonly PetSpot Spot=new PetSpot(new IntPtr(1),Rectangle.Empty,new Rectangle(0,0,120,130));
    static ActionPlayback play;
    static int Step(long ms,Point p,Activity act=Activity.Idle,bool pressed=false,bool back=true)
    {return play.Step(Spot,p,pressed,pressed,p!=Away,act,back,ms)-64;}
    static void Schedule(ActionFrames f) {
        int rt=f.TapFirst,lt=rt+f.HighFive,extra=f.ReactionFirst;
        Must(rt==928 && lt==980 && extra==1144 && f.HighFive==52,"atlas counts");
        play=new ActionPlayback(f,new Random(85));
        for(int i=0;i<650;i+=10)Must(Step(i,new Point(R.X+(i/10%5),R.Y+2),Activity.Jump)<0,"early");
        Must(Step(650,R,Activity.Jump)==rt,"jump trigger");
        for(int k=0;k<52;k++)Must(Step(650+40*k,new Point(94+k%6,40),k<35?Activity.Jump:Activity.Idle)==rt+k,"tap frame");
        Must(Step(2780,R)<0 && Step(4500,R)<0,"once");
        Must(Step(4510,L)<0 && Step(5159,L)<0 && Step(5160,L)==lt,"left after right");
        Must(Step(5170,L,Activity.Review)<0,"review priority");
        play.Reset();
        Step(0,R,Activity.Unknown);Step(260,R,Activity.Jump);
        Must(Step(650,R,Activity.Jump,false,false)<0 && Step(690,R,Activity.Jump)==rt,"missing background");
        play.Reset();
        Must(Step(0,L)<0 && Step(650,L)==lt && Step(2760,L)<0,"first left");
        Step(2800,Mid);Step(3100,L);
        Must(Step(3750,L)==lt,"same side re-entry");
        foreach(int width in new[]{48,64,96,120,160,240,385,620}){
            Rectangle r=new Rectangle(-1500,37,width,(int)Math.Round(width*208/192.0));
            new NativePose(r.Size);
            foreach(int x in new[]{-109,-89,-54,-32,32,54,89,109}) {
                var c=new Point(r.Left+(x+96)*width/192,r.Top+73*r.Height/208);
                Must(ActionPlayback.PalmSide(r,c)==Math.Sign(x),"scaled hands");
            }
        }
        for(int d=0;d<8;d++){
            play.Reset();
            Step(0,R,Activity.Jump,true);
            play.Interrupt();
            int dx=(int)Math.Round(30*Math.Sin(d*Math.PI/4)),dy=(int)Math.Round(30*Math.Cos(d*Math.PI/4));
            var moved=new PetSpot(Spot.Handle,Rectangle.Empty,new Rectangle(dx,dy,120,130));
            Point tip=new Point(R.X+dx,R.Y+dy);
            play.Step(moved,tip,true,true,true,Activity.Unknown,false,20);
            for(int i=0;i<120;i++)
                Must(play.Step(moved,tip,false,false,true,Activity.Idle,true,40+40*i)<0,"drag release");
        }
        for(int k=0;k<4;k++) {
            play.Reset();
            Point point=k==2?new Point(93,12):Mid;
            int i=0;
            for(int t=0;t<3;t++){
                int tm=t*(k==1?800:195);
                Step(tm,point,Activity.Jump,true);
                i=Step(tm+65,k==3?new Point(67,43):point,Activity.Jump);
                Must((t==2&&k==0)?i==extra:i<0,"triple or drag");
            }
        }
        Console.WriteLine("PASS hands + jitter + Jump + interrupted background + re-entry + sizes + triple + drag suppression");
        int[] expected={0,lt,rt,extra,extra+68,extra+160,extra+260,extra+376,extra+424,extra+508};
        int[] lengths={0,52,52,68,92,100,116,48,84,32};
        for(int k=1;k<expected.Length;k++){
            play.Reset();play.Manual((Reaction)k,0);
            Must(Step(0,Away,Activity.Idle,false,false)<0 && play.WantsBackground(15),"wake for tray");
            for(int i=0;i<lengths[k];i++)Must(Step(56+40*i,Away)==expected[k]+i,"menu "+k+" frame"+i);
            Must(Step(56+40*lengths[k],Away)<0,"menu release");
        }
        Console.WriteLine("PASS 9 independent tray requests, every frame and end");
        int[] totals=new int[4],thoughts=new int[4];
        int mask=0,order=0,prior=-1,lastPortrait=-1;
        var orders=new HashSet<int>();
        long t0=0;play.Reset();Step(t0,Away);
        for(int n=0;n<12000;n++){
            if(n%11==8){play.Reset();t0+=5000;Step(t0,Away);}
            if(n%7==3){Step(t0+9500,L);t0+=10000;Step(t0,Away);}
            Must(!play.WantsBackground(t0+34749) && play.WantsBackground(t0+34750) && Step(t0+34999,Away)<0,"timer");
            t0+=35000;
            int idx=Step(t0,Away),kind=idx<0?-1:idx<f.SquatFirst?0:idx<rt?1:idx==f.LunchFirst?2:idx==extra+260?3:-1;
            Must(kind>=0 && kind!=prior && (mask&(1<<kind))==0,"equal idle");
            if(kind==0) {
                int portrait=idx/f.Thought;Must(portrait!=lastPortrait,"portrait");
                thoughts[portrait]++;lastPortrait=portrait;
            }
            prior=kind;mask|=1<<kind;totals[kind]++;order=order*10+kind+1;
            if(n%4==3){Must(mask==15,"round");orders.Add(order);mask=0;order=0;}
            int duration=kind==0?144:kind==1?176:kind==2?112:116;
            int tick=kind==1?32:40;
            for(int i=0;i<duration;i++)Must(Step(t0+i*tick,Away)==idx+i,"idle timeline");
            Must(Step(t0+duration*tick,Away)<0,"clip ends");
        }
        Must(orders.Count==24,"all permutations");
        Console.WriteLine("PASS 12000 idle starts "+String.Join("/",totals)+", 24 orders, portraits "+String.Join("/",thoughts));
        play.Reset();
        Step(0,Away);
        Must(Step(35000,Away,Activity.Idle,false,false)<0 && Step(35100,Away)>=0 &&
             Step(35150,L)<0,"fresh background and proximity interruption");
        Step(36000,Away);
        Must(Step(70999,Away)<0 && Step(71000,Away)>=0 &&
             Step(71040,Away,Activity.Work)<0,"host activity cancels idle");
        Step(80000,Away);
        Must(Step(115000,Away)>=0 && Step(115040,Away,Activity.Idle,true)<0,"press cancels idle");
        // Sweep APNG start times in 5 ms increments with 155 ms passive polling.
        int calm=0,normal=0;
        foreach(Activity state in new[]{Activity.Wait,Activity.Work,Activity.Wave}){
            for(int phase=0;phase<3840;phase+=5){
                play.Reset();
                int fired=-1;
                int duration=state==Activity.Wait?3030:state==Activity.Work?2460:2100;
                long previous=-1,next=0;Activity sample=Activity.Unknown;
                for(int t=0;t<duration;t+=15){
                    if(t>=next){
                        int frame=((t+phase)/40)%(state==Activity.Wave?32:96);
                        sample=frame==0 || (state==Activity.Wave && frame>=30) ? Activity.Idle : state;
                        previous=t;next=t+(play.WantsBackground(t)?35:155);
                    }
                    int n=Step(t,Away,sample,false,play.WantsBackground(t)&&previous==t);
                    if(n>=0){fired=n;break;}
                }
                if(state==Activity.Wave){if(fired==extra+376)calm++;else if(fired==-1)normal++;else throw new Exception("wave");}
                else Must(fired==extra+(state==Activity.Wait?160:68),"task "+state+" missed phase "+phase);
            }
        }
        Must(calm>275&&normal>275,"unbalanced wave");
        Console.WriteLine("PASS 768 phases each for wait and work. Calm/normal greetings "+calm+"/"+normal);
    }
    static void Render(){
        using(var layer=new PoseLayer()){
            var prepare=typeof(PoseLayer).GetMethod("Prepare",BindingFlags.Instance|BindingFlags.NonPublic);
            for(int k=0;k<64+1144+540;k++){
                int[] px=(int[])prepare.Invoke(layer,new object[]{new Size(120,130),k});
                int opaque=0;
                for(int i=0;i<px.Length;i++)if((uint)px[i]>>24>127)opaque++;
                Must(opaque>1600 && opaque<9400,"bad pose "+k);
            }
            Console.WriteLine("PASS 1748 poses rendered at 120 x 130");
        }
    }
    [STAThread] public static int Main(string[] args){
        try {
            using(var art=new ActionFrames()){
                Schedule(art);
                Must(art.BodyFrame(575)==143 && art.BodyFrame(576)==144 &&
                     art.BodyFrame(art.LunchFirst+111)==711, "body sheet offsets");
            }
            if(Array.IndexOf(args,"--render")>=0) Render();
            return 0;
        }
        catch(Exception err){Console.WriteLine(err);return 1;}
    }
}
}
