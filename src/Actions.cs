using System;
using System.Drawing;
using System.IO;

namespace Scarf
{
    internal sealed class ActionFrames : IDisposable
    {
        internal const int Tick = 40, SquatTick = 32;
        internal const int CloudWidth = 64, CloudHeight = 80;
        internal readonly Bitmap Sheet = Art.Load("actions.png");
        internal readonly Bitmap Reactions = Art.Load("reactions.png");
        internal int ReactionFirst { get { return LunchFirst+Lunch; } }
        internal readonly Bitmap Clouds = Art.Load("clouds.png");
        internal readonly int Thought, Variants, Squat, HighFive, Lunch;
        internal int SquatFirst { get { return Thought * Variants; } }
        internal int TapFirst { get { return SquatFirst + 2 * Squat; } }
        internal int LunchFirst { get { return TapFirst + 2 * HighFive; } }

        internal ActionFrames()
        {
            using (var reader = new BinaryReader(Art.Open("action-counts.bin")))
            {
                if (reader.BaseStream.Length != 6 || reader.ReadByte() != 7)
                    throw new InvalidDataException("Unexpected interaction atlas version");
                Thought = reader.ReadByte();
                Variants = reader.ReadByte();
                Squat = reader.ReadByte();
                HighFive = reader.ReadByte();
                Lunch = reader.ReadByte();
            }
            if (Reactions.Width!=8*192 || Reactions.Height!=68*208)
                throw new InvalidDataException("Unexpected reaction atlas");
            int count = Thought + 2 * Squat + 2 * HighFive + Lunch;
            if (Thought == 0 || Variants == 0 || Squat == 0 || HighFive == 0 || Lunch == 0 ||
                Clouds.Width != Variants * CloudWidth || Clouds.Height != Thought * CloudHeight ||
                Sheet.Width != 8 * 192 || Sheet.Height != (count + 7) / 8 * 208)
                throw new InvalidDataException("Unexpected companion action grid");
        }

        // A thought has one logical clip per portrait but only one body strip.
        internal int BodyFrame(int frame)
        {
            return frame < SquatFirst ? frame % Thought : frame - SquatFirst + Thought;
        }

        public void Dispose() { Sheet.Dispose(); Clouds.Dispose(); Reactions.Dispose(); }
    }

    internal sealed class ActionPlayback
    {
        internal const int IdleInterval = 35000;
        internal const int Dwell = 650, GazeCount = 64;
        private readonly ActionFrames frames;
        private readonly Random random;
        private int previousThought = -1;
        private long hoverSince = -1, departed = -1, pendingUntil;
        private Reaction pending;
        private bool manual, idleClip;
        private Activity task;
        private long taskSince, lastTask;
        private bool answered;
        private long retryAt;
        private readonly Pokes pokes = new Pokes();
        private Point hoverOrigin;
        private int side;
        private bool tapped;
        private long nextIdle = -1, playingSince;
        private enum IdleAction { Thought, Squat, Lunch, Sigh }
        private readonly IdleAction[] idleOrder = { IdleAction.Thought, IdleAction.Squat, IdleAction.Lunch, IdleAction.Sigh };
        private int remaining;
        private int start = -1, length;

        internal ActionPlayback(ActionFrames art, Random choices = null)
        {
            frames = art;
            random = choices ?? new Random();
            remaining = idleOrder.Length;
        }

        internal void Reset()
        {
            side = 0;
            tapped = false;
            retryAt=0;
            Interrupt();
        }

        internal void Interrupt()
        {
            // Interrupt the timer without throwing away the current random order.
            nextIdle = hoverSince = -1;
            start = -1;
            pokes.Clear();
            departed=-1;
            pending=Reaction.None;
            task=Activity.Unknown; answered=false;
        }

        internal bool WantsBackground(long now)
        {
            return start >= 0 || pending!=Reaction.None || (nextIdle >= 0 && now >= nextIdle - 250);
        }

        private IdleAction NextIdle()
        {
            // Draw one category without replacement. The final draw of each
            // round leaves that category in slot zero. Skip it on the next draw.
            int first = 0;
            if (remaining == 0)
            {
                remaining = idleOrder.Length;
                first = 1;
            }
            int pick = random.Next(first, remaining);
            IdleAction chosen = idleOrder[pick];
            remaining--;
            idleOrder[pick] = idleOrder[remaining];
            idleOrder[remaining] = chosen;
            return chosen;
        }

        private void PlayIdle(long now)
        {
            // Only choose a portrait or direction after selecting the action.
            switch (NextIdle())
            {
                case IdleAction.Thought:
                    Play(NextThought() * frames.Thought, frames.Thought, now);
                    break;
                case IdleAction.Squat:
                    Play(frames.SquatFirst + random.Next(2) * frames.Squat, frames.Squat, now);
                    break;
                case IdleAction.Sigh:
                    Play(frames.ReactionFirst+260,116,now);
                    break;
                case IdleAction.Lunch:
                    Play(frames.LunchFirst, frames.Lunch, now);
                    break;
            }
            // Count from the actual start. Never replay missed ticks in a burst.
            idleClip=true;
            nextIdle = now + IdleInterval;
        }

        private int NextThought()
        {
            // Choose once per visit. Do not repeat a portrait on successive visits.
            int n = frames.Variants;
            if (n <= 1) return 0;
            int choice = random.Next(previousThought < 0 ? n : n - 1);
            if (previousThought >= 0 && choice >= previousThought) choice++;
            previousThought = choice;
            return choice;
        }

        internal static int PalmSide(Rectangle sprite, Point cursor)
        {
            double x=192.0*(cursor.X-sprite.Left)/sprite.Width-96;
            double y=208.0*(cursor.Y-sprite.Top)/sprite.Height;
            // Include the hair, the raised palm and a little space outside
            // the button. Exclude the nose and the notification badge.
            return Math.Abs(x)>=23 && Math.Abs(x)<=115 && y>=39 && y<=108 ? Math.Sign(x) : 0;
        }


        private void TrackHand(Rectangle sprite,Point cursor,bool near,bool pressed,long now)
        {
            int target=near ? PalmSide(sprite,cursor) : 0;
            if (pressed)
            {
                side=target; tapped=target!=0;
                hoverSince=departed=-1;
                return;
            }
            if(target==0)
            {
                if(departed<0)departed=now;
                hoverSince=-1;
                if(now-departed>=180) {side=0;tapped=false;}
                return;
            }
            if(target!=side || (departed>=0 && now-departed>=180))
            {tapped=false;hoverSince=-1;}
            side=target; departed=-1;
            int tolerance=Math.Max(6,sprite.Width/13);
            long dx=cursor.X-hoverOrigin.X,dy=cursor.Y-hoverOrigin.Y;
            if(hoverSince<0 || dx*dx+dy*dy>tolerance*tolerance)
            {hoverOrigin=cursor;hoverSince=now;}
        }

        internal int SidePose(long now)
        {
            if(hoverSince<0 || now-hoverSince<Dwell-155 || tapped || now<retryAt)return -1;
            return side>0 ? 52 : 60;
        }

        private void Play(int frame,int count,long now)
        {
            start=frame;length=count;playingSince=now;idleClip=manual=false;
        }

        internal void Request(Reaction what,long now)
        {
            if(what==Reaction.None)return;
            pending=what;pendingUntil=now+4000;
        }

        private void Begin(Reaction what,long now,bool direct)
        {
            int f=frames.ReactionFirst;
            switch(what)
            {
                case Reaction.Left:
                case Reaction.Right:
                    Play(frames.TapFirst+(what==Reaction.Left?frames.HighFive:0),frames.HighFive,now);
                    tapped=true;retryAt=now+frames.HighFive*ActionFrames.Tick+120;
                    break;
                case Reaction.Angry: Play(f,68,now);tapped=true;break;
                case Reaction.Gloom: Play(f+68,92,now);break;
                case Reaction.Fold: Play(f+160,100,now);break;
                case Reaction.Sigh: Play(f+260,116,now);break;
                case Reaction.Calm: Play(f+376,48,now);break;
                case Reaction.Chin: Play(f+424,84,now);break;
                case Reaction.Failure: Play(f+508,32,now);break;
                default: throw new ArgumentException("Unrecognised reaction");
            }
            manual=direct; nextIdle=-1;
        }

        private static bool IsTask(Activity kind)
        {
            return kind==Activity.Work || kind==Activity.Wait || kind==Activity.Wave;
        }

        private void ObserveTask(Activity state,long now)
        {
            // Some native cels match neutral at either end of a movement.
            // A short gap may bridge a neutral frame, never a different task.
            if(!IsTask(state))
            {
                if(state==Activity.Review || state==Activity.Failure || now-lastTask>420)
                    task=Activity.Unknown;
                return;
            }
            if(state!=task)
            {
                task=state;taskSince=now;
                answered=task==Activity.Wave && random.Next(2)==0;
            }
            lastTask=now;
            long delay=task==Activity.Wait ? 1950 : task==Activity.Work ? 1650 : 80;
            if(!answered && now-taskSince>=delay)
            {
                if(start<0 && pending==Reaction.None)
                {
                    pending=task==Activity.Wait ? Reaction.Fold :
                            task==Activity.Work ? Reaction.Gloom : Reaction.Calm;
                    pendingUntil=now+550;
                }
                answered=true;
            }
        }

        private bool AutomaticTask(Reaction what)
        {
            return what==Reaction.Fold || what==Reaction.Gloom || what==Reaction.Calm;
        }

        private bool MatchesTask(Activity state)
        {
            int offset=start-frames.ReactionFirst;
            return (state==Activity.Wave && offset==0)
                || (state==Activity.Work && offset==68) || (state==Activity.Wait && offset==160)
                || (state==Activity.Wave && offset==376);
        }

        private bool directPending;
        internal void Manual(Reaction what,long now)
        {
            Request(what,now);directPending=true;
        }

        internal int Step(PetSpot spot,Point cursor,bool pressed,bool primary,bool near,
                          Activity state,bool freshBackground,long now)
        {
            if(pending==Reaction.None)directPending=false;
            if(pokes.Update(spot.Sprite,cursor,primary,pressed,now))
            {Request(Reaction.Angry,now);directPending=false;}
            TrackHand(spot.Sprite,cursor,near,pressed,now);
            if(!pressed)ObserveTask(state,now);
            if(pending!=Reaction.None && now>pendingUntil){pending=Reaction.None;directPending=false;}
            bool idle=state==Activity.Idle;
            bool free=idle || state==Activity.Jump || state==Activity.Gaze;
            bool reserved=state==Activity.Review || state==Activity.Failure;
            if(pressed || reserved)
            {
                start=-1;nextIdle=-1;
                if(!directPending)pending=Reaction.None;
                return -1;
            }
            if(!idle || near)nextIdle=-1;
            else if(nextIdle<0 && start<0) nextIdle=now+IdleInterval;
            if(state==Activity.Unknown)return -1;

            if(start>=0 && ((idleClip && (!idle || near)) ||
               (!manual && !free && !MatchesTask(state))))start=-1;
            if(pending!=Reaction.None && freshBackground)
            {
                bool matches=(pending==Reaction.Gloom && state==Activity.Work)
                    || (pending==Reaction.Fold && state==Activity.Wait)
                    || (pending==Reaction.Calm && state==Activity.Wave);
                // The first drawing of a new cycle is a neutral pose across
                // several rows. Keep the confirmed cue over this single gap.
                bool neutralGap=idle && task!=Activity.Unknown && now-lastTask<=420;
                if(directPending || (AutomaticTask(pending)?matches || neutralGap:free) ||
                   (pending==Reaction.Angry && state==Activity.Wave))
                {
                    Begin(pending,now,directPending);
                    pending=Reaction.None;directPending=false;
                }
                else if(!directPending && AutomaticTask(pending))pending=Reaction.None;
            }
            if(start>=0)
            {
                int tick=start>=frames.SquatFirst && start<frames.TapFirst
                    ? ActionFrames.SquatTick : ActionFrames.Tick;
                int frame=(int)((now-playingSince)/tick);
                if(frame<length)return freshBackground ? GazeCount+start+frame : -1;
                start=-1;
            }
            if(!freshBackground || !free)return -1;
            if(!tapped && now>=retryAt && hoverSince>=0 && now-hoverSince>=Dwell)
                Begin(side<0 ? Reaction.Left : Reaction.Right,now,false);
            else if(nextIdle>=0 && now>=nextIdle)PlayIdle(now);
            return start>=0 ? GazeCount+start : -1;
        }
    }
}
