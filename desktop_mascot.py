#!/usr/bin/env python3
"""xQc desktop mascot: local pixel animation, no automated input."""
import argparse
import ctypes as C
from ctypes.util import find_library
import math
import random
import re
import sys
import time

WIDTH, HEIGHT, PIXEL = 31, 25, 4
SHAPE_BOUNDING, SHAPE_INPUT = 0, 2
AGENT = re.compile(r"(?<![a-z0-9])(?:codex|chatgpt|claude|opencode|cursor|windsurf|copilot)(?![a-z0-9])",re.I)
PALETTE = dict(h="#ffd46a", k="#e5a84e", s="#f4bc93", d="#a06c68",
               q="#211a31", a="#fff4b0", v="#ae83ff", p="#8051d0",
               n="#493974", f="#baa6d8", w="#ffd28b", b="#a68bcb",
               r="#6b558b", l="#d8ff3f")
HEAD = [
    "....hhh.....","..hhhhhh....",".hhkhhhhhh..","hhhhhhhhhh..",
    "khkssssshh..","kkssqqqqss..",".kssqaaqss..",".sssssssds..",
    "..ssssdds...","...ssss.....",
]
BOT = ["....l....","....r....","..rrrrr..",".rrqqqrr.",
       ".rqlqlqr.",".rrqqqrr.","..rrrrr..","...b.b..."]

def clamp(x, low, high):
    return min(max(low, x), max(low, high))

def draw_cells(t, walking, face, strike, roll):
    pixels = {}
    def place(x,y,k):
        if face<0: x=WIDTH-1-x
        if k in PALETTE and 0<=x<WIDTH and 0<=y<HEIGHT: pixels[x,y]=k
    def box(x,y,w,h,k):
        for j in range(y,y+h):
            for i in range(x,x+w):place(i,j,k)
    def stamp(rows,x,y):
        for j,row in enumerate(rows):
            for i,k in enumerate(row):place(x+i,y+j,k)
    def segment(a,b,k):
        dx=b[0]-a[0];dy=b[1]-a[1]
        steps=max(1,abs(dx),abs(dy))*2
        for step in range(steps+1):
            place(round(a[0]+dx*step/steps),round(a[1]+dy*step/steps),k)
    yy=2 if walking and int(t*9)%2 else 3
    if roll and walking and not strike:
        # Rounded tuck silhouette with the head circling once per flip.
        n=(t*2.7)%1
        for y in range(8,21):
            for x in range(1,16):
                if ((x-8)/7)**2+((y-14)/6)**2<1: place(x,y,"p" if y>14 else "v")
        dx=round(4+3*math.cos(n*math.tau));dy=round(11+4*math.sin(n*math.tau))
        stamp(["..hhh..",".hhskk.","hssqqs.","hsaass.",".ssss..","..dd..."],dx,dy)
        box(max(1,12-dx),19,5,2,"n");box(2,20,3,1,"f")
        place(0,20,"b");place(1,22,"b")
    else:
        stamp(HEAD,0,yy)
        box(3,yy+9,9,7,"p");box(4,yy+9,6,6,"v");box(6,yy+10,1,5,"f")
        box(2,yy+11,3,4,"n")
        box(11,yy+10,4 if strike else 2,2,"v");box(14 if strike else 12,yy+10,2,2,"s")
        step=int(t*10)%2 if walking else 0
        box(4-step,yy+16,3,3,"n");box(3-step*2,yy+18,5,2,"f")
        box(8+step,yy+15+step,3,4,"q");box(8+step*2,yy+18,5,2,"b")
    if strike:
        tip_y=11 if strike>0.42 else 13
        path=[(15,yy+10),(18,9),(20,6),(23,6),(25,8),(26,tip_y)]
        for a,b in zip(path,path[1:]): segment(a,b,"w")
        stamp(BOT,21,tip_y-1)
        if strike>0.35:
            for x,y in [(25,4),(24,7),(27,6),(28,8),(28,4),(25,5)]:place(x,y,"l")
    return pixels

def runs(pixels):
    out=[]
    for y in range(HEIGHT):
        x=0
        while x<WIDTH:
            k=pixels.get((x,y))
            if k is None: x+=1; continue
            start=x
            while x<WIDTH and pixels.get((x,y))==k: x+=1
            out.append((start*PIXEL,y*PIXEL,(x-start)*PIXEL,PIXEL,k))
    return out

class Rect(C.Structure):
    _fields_=[("x",C.c_short),("y",C.c_short),("width",C.c_ushort),("height",C.c_ushort)]

class Desktop:
    def __init__(self):
        p,u,i=C.c_void_p,C.c_ulong,C.c_int
        self.x=C.CDLL(find_library("X11") or "libX11.so.6")
        self.s=C.CDLL(find_library("Xext") or "libXext.so.6")
        def bind(lib,name,result,*args):
            f=getattr(lib,name);f.restype=result;f.argtypes=args
        ptr=C.POINTER
        for v in [
            ("XOpenDisplay",p,C.c_char_p),("XDefaultRootWindow",u,p),
            ("XCloseDisplay",i,p),("XInternAtom",u,p,C.c_char_p,i),
            ("XGetWindowProperty",i,p,u,u,C.c_long,C.c_long,i,u,ptr(u),ptr(i),ptr(u),ptr(u),ptr(p)),
            ("XGetGeometry",i,p,u,ptr(u),ptr(i),ptr(i),ptr(C.c_uint),ptr(C.c_uint),ptr(C.c_uint),ptr(C.c_uint)),
            ("XTranslateCoordinates",i,p,u,u,i,i,ptr(i),ptr(i),ptr(u)),
            ("XQueryTree",i,p,u,ptr(u),ptr(u),ptr(p),ptr(C.c_uint)),
            ("XQueryPointer",i,p,u,ptr(u),ptr(u),ptr(i),ptr(i),ptr(i),ptr(i),ptr(C.c_uint)),
            ("XFree",i,p),("XSync",i,p,i),("XRaiseWindow",i,p,u)
        ]: bind(self.x,*v)
        bind(self.s,"XShapeQueryVersion",i,p,ptr(i),ptr(i))
        bind(self.s,"XShapeCombineRectangles",None,p,u,i,i,i,ptr(Rect),i,i,i)
        bind(self.s,"XShapeGetRectangles",ptr(Rect),p,u,i,ptr(i),ptr(i))
        self.handler=C.CFUNCTYPE(i,p,p)(lambda _d,_e:0)
        bind(self.x,"XSetErrorHandler",p,type(self.handler))
        self.x.XSetErrorHandler(self.handler)
        self.display=self.x.XOpenDisplay(None)
        if not self.display: raise RuntimeError("Не удалось открыть X11/XWayland DISPLAY.")
        self.root=self.x.XDefaultRootWindow(self.display)
        ma,mi=i(),i()
        if not self.s.XShapeQueryVersion(self.display,C.byref(ma),C.byref(mi)) or (ma.value,mi.value)<(1,1):
            self.close()
            raise RuntimeError("Для прозрачного маскота нужно расширение X Shape 1.1.")
        self.atoms={a:self.x.XInternAtom(self.display,a.encode(),0)
                    for a in ("_NET_ACTIVE_WINDOW","_NET_WM_NAME","WM_NAME","WM_CLASS")}
    def close(self):
        if self.display: self.x.XCloseDisplay(self.display);self.display=None
    def prop(self,w,name):
        if not w:return None
        u,i,p=C.c_ulong,C.c_int,C.c_void_p
        typ,fmt,num,more,buf=u(),i(),u(),u(),p()
        rc=self.x.XGetWindowProperty(self.display,w,self.atoms[name],0,192,0,0,
                                    C.byref(typ),C.byref(fmt),C.byref(num),C.byref(more),C.byref(buf))
        try:
            if rc or not buf or not num.value:return None
            if fmt.value==32:return C.cast(buf,C.POINTER(u))[0]
            if fmt.value==8:return C.string_at(buf,num.value).decode("utf-8","replace")
        finally:
            if buf:self.x.XFree(buf)
    def parent(self,win):
        root,par=C.c_ulong(),C.c_ulong();children=C.c_void_p();n=C.c_uint()
        rv=self.x.XQueryTree(self.display,win,C.byref(root),C.byref(par),C.byref(children),C.byref(n))
        if children:self.x.XFree(children)
        return par.value if rv and par.value!=self.root else None
    def geometry(self,w):
        if not w:return None
        u,i,j=C.c_ulong,C.c_int,C.c_uint
        root,ch=u(),u();x,y,rx,ry=i(),i(),i(),i()
        width,height,border,depth=j(),j(),j(),j()
        ok=self.x.XGetGeometry(self.display,w,C.byref(root),C.byref(x),C.byref(y),
                               C.byref(width),C.byref(height),C.byref(border),C.byref(depth))
        if not ok or not self.x.XTranslateCoordinates(self.display,w,self.root,0,0,C.byref(rx),C.byref(ry),C.byref(ch)):
            return None
        return rx.value,ry.value,width.value,height.value
    def active(self):
        return self.prop(self.root,"_NET_ACTIVE_WINDOW")
    def agent_window(self):
        w=self.active()
        for prop in ("WM_CLASS","_NET_WM_NAME","WM_NAME"):
            value=self.prop(w,prop)
            if isinstance(value,str) and AGENT.search(value):return w
        return None
    def pointer(self):
        x,y,a,b=C.c_int(),C.c_int(),C.c_int(),C.c_int()
        r,c=C.c_ulong(),C.c_ulong();m=C.c_uint()
        ok=self.x.XQueryPointer(self.display,self.root,C.byref(r),C.byref(c),C.byref(x),C.byref(y),C.byref(a),C.byref(b),C.byref(m))
        return (x.value,y.value) if ok else None
    def shape(self,wins,cells):
        data=(Rect*len(cells))(*(Rect(*r[:4]) for r in cells))
        for w in wins:
            self.s.XShapeCombineRectangles(self.display,w,SHAPE_BOUNDING,0,0,data,len(data),0,0)
            # An empty input region gives mouse events straight to the app underneath.
            self.s.XShapeCombineRectangles(self.display,w,SHAPE_INPUT,0,0,None,0,0,0)
        self.x.XSync(self.display,0)
    def shape_counts(self,w,kind):
        n,o=C.c_int(),C.c_int()
        rects=self.s.XShapeGetRectangles(self.display,w,kind,C.byref(n),C.byref(o))
        if rects:self.x.XFree(C.cast(rects,C.c_void_p))
        return n.value

class Mascot:
    def __init__(self,tk, desktop, no_panel=False):
        self.tk,self.desktop=tk,desktop
        self.root=tk.Tk();self.root.title("Rage Coding · xQc Desktop")
        self.root.configure(bg="#21192f",padx=14,pady=12); self.root.resizable(False,False)
        self.root.protocol("WM_DELETE_WINDOW",self.close)
        self.root.bind("<Escape>",lambda event:self.close())
        self.hint=tk.StringVar()
        self.target_status=tk.StringVar(value="Ожидает окно агента")
        self.mode=tk.StringVar(value="auto")
        tk.Label(self.root,text="xQc DESKTOP",bg="#21192f",fg="#d8ff3f",
                 font=("TkFixedFont",15,"bold")).pack(anchor="w")
        tk.Label(self.root,textvariable=self.target_status,bg="#21192f",fg="white").pack(anchor="w",pady=(4,0))
        tk.Label(self.root,textvariable=self.hint,bg="#21192f",fg="#dbcff3").pack(anchor="w")
        buttons=tk.Frame(self.root,bg="#21192f"); buttons.pack(fill="x",pady=(8,0))
        self.pause_button=tk.Button(buttons,text="Спрятать",command=self.pause); self.pause_button.pack(side="left")
        tk.Button(buttons,text="Выбрать окно (3 с)",command=self.capture).pack(side="left",padx=5)
        tk.Button(buttons,text="Пробный щелчок",command=self.trigger).pack(side="left")
        tk.Button(buttons,text="Выход",command=self.close).pack(side="left",padx=(5,0))
        extra=tk.Frame(self.root,bg="#21192f");extra.pack(fill="x",pady=(4,0))
        for name,value in (("Искать окно агента","auto"),("За курсором","cursor")):
            tk.Radiobutton(extra,text=name,variable=self.mode,value=value,command=self.change_mode,
                           bg="#21192f",fg="white",selectcolor="#412d5d").pack(side="left")
        self.pop=tk.Toplevel(self.root,takefocus=0);self.pop.withdraw(); self.pop.overrideredirect(True)
        try:self.pop.wm_attributes("-topmost",True)
        except tk.TclError:pass
        self.can=tk.Canvas(self.pop,width=WIDTH*PIXEL,height=HEIGHT*PIXEL,highlightthickness=0,bd=0,bg="#111111",takefocus=0)
        self.can.pack()
        self.pop.geometry(f"{WIDTH*PIXEL}x{HEIGHT*PIXEL}+8+8")
        self.root.update_idletasks()
        self.pop.deiconify()
        # Realize and immediately clip the toplevel on the same display.
        self.root.update_idletasks()
        win=self.pop.winfo_id()
        parent=desktop.parent(win)
        self.wins=[win, parent] if parent and (desktop.geometry(parent) or (0,0,0,0))[2:]==(WIDTH*PIXEL,HEIGHT*PIXEL) else [win]
        self.enabled=True; self.dead=False; self.lock=None;self.target=None;self.rect=None
        self.x,self.y=-1.,-1.
        self.last=0;self.aim_time=0;self.facing=1;self.hop_until=0
        self.next_crack=time.monotonic()+random.uniform(4,9);self.last_frame=None
        self.timer=None;self.capture_timer=None;self.start_time=time.monotonic()
        desktop.shape(self.wins,runs(draw_cells(0,False,1,0,False)))
        if no_panel:self.root.iconify()
        self.frame()
    def change_mode(self):
        self.lock=None;self.aim_time=0
    def capture(self):
        self.hint.set("Переключись в окно агента. Запоминаю через 3 секунды.")
        if self.capture_timer is not None:self.root.after_cancel(self.capture_timer)
        self.capture_timer=self.root.after(3000,self.capture_now)
    def capture_now(self):
        self.capture_timer=None
        win=self.desktop.active()
        if not win or win in self.wins or win in (self.root.winfo_id(),self.desktop.parent(self.root.winfo_id())):
            self.lock=None;self.hint.set("Это окно не видно через X11/XWayland.")
        else:
            self.lock=win;self.mode.set("auto");self.hint.set("Окно закреплено. Режим «За курсором» сбрасывает выбор.")
        self.aim_time=0
    def trigger(self):
        self.hop_until=time.monotonic()+.72
        self.next_crack=self.hop_until+random.uniform(6,12)
        if not self.enabled:self.pause()
    def pause(self):
        self.enabled=not self.enabled
        if not self.enabled:self.pop.withdraw()
        else:
            self.pop.deiconify();self.aim_time=0
        self.pause_button.config(text="Спрятать" if self.enabled else "Показать")
    def close(self):
        if self.dead:return
        self.dead=True
        for t in (self.timer,self.capture_timer):
            if t is not None:
                try:self.root.after_cancel(t)
                except self.tk.TclError:pass
        self.desktop.close();self.root.destroy()
    def frame(self):
        if self.dead:return
        now=time.monotonic()
        dt=clamp(now-self.last,.001,.05);self.last=now
        if self.enabled:
            if now>=self.aim_time:
                self.aim_time=now+.34
                self.target=(self.lock or self.desktop.agent_window()) if self.mode.get()=="auto" else None
                self.rect=self.desktop.geometry(self.target)
                self.target_status.set("За окном агента (X11/XWayland)" if self.rect else
                    "За курсором · окно агента не видно из X11" if self.mode.get()=="auto" else "За курсором")
            screenw,screenh=self.root.winfo_screenwidth(),self.root.winfo_screenheight()
            p=self.desktop.pointer() or (screenw//2,screenh//2)
            if self.rect:
                ax,ay,w,h=self.rect
                margin=max(35,min(85,w//8))
                u=(math.sin((now-self.start_time)*.63)+1)*.5
                goal=(ax+margin+u*max(30,w-2*margin-105),ay+h-130+math.sin(now*.55)*24)
            else:
                goal=(p[0]+(34 if p[0]<screenw*.67 else -120),p[1]+28)
            gx=clamp(goal[0],4,screenw-WIDTH*PIXEL-4)
            gy=clamp(goal[1],4,screenh-HEIGHT*PIXEL-42)
            if self.x<0:self.x,self.y=gx,gy
            dx,dy=gx-self.x,gy-self.y
            dist=math.hypot(dx,dy)
            if abs(dx)>10:self.facing=1 if dx>0 else -1
            pace=min(dist,dt*(130+min(160,dist)))
            if dist>2:self.x+=dx/dist*pace;self.y+=dy/dist*pace
            if now>=self.next_crack:
                self.hop_until=now+.72;self.next_crack=self.hop_until+random.uniform(6,12)
            strike=max(0,self.hop_until-now)
            art=runs(draw_cells(now-self.start_time,dist>13,self.facing,strike,dist>110))
            if art!=self.last_frame:
                self.last_frame=art
                self.can.delete("all")
                for x,y,w,h,k in art:self.can.create_rectangle(x,y,x+w,y+h,fill=PALETTE[k],outline="")
                self.desktop.shape(self.wins,art)
            xy=int(self.x),int(self.y)
            if xy!=getattr(self,"last_xy",None):
                self.last_xy=xy;self.pop.geometry(f"+{xy[0]}+{xy[1]}")
        self.timer=self.root.after(32,self.frame)

def self_test():
    assert AGENT.search("Codex — Working") and AGENT.search("Claude Code") and not AGENT.search("MyCodecExternal")
    normal=draw_cells(.3,False,1,0,False);flipped=draw_cells(.3,False,-1,0,False)
    assert {(WIDTH-1-x,y):k for (x,y),k in normal.items()}==flipped
    count=0
    for i in range(100):
        p=draw_cells(i*.043,True,(-1,1)[i%2],.55 if i%7==0 else 0,i%5==0)
        seg=runs(p);assert seg and len(seg)<200 and sum(w*h for _,_,w,h,_ in seg)==len(p)*PIXEL**2
        for x,y,w,h,_ in seg:assert 0<=x<x+w<=WIDTH*PIXEL and 0<=y<y+h<=HEIGHT*PIXEL
        count+=1
    print(f"PASS: {count} pixel frames, mirrored shapes, target-name matching and mask bounds")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("--gui-test",action="store_true",help=argparse.SUPPRESS)
    parser.add_argument("--minimize",action="store_true")
    args=parser.parse_args()
    if args.self_test:self_test();return 0
    try:
        import tkinter as tk
        desktop=Desktop()
        app=Mascot(tk,desktop,args.minimize)
    except (ImportError,OSError,RuntimeError) as e:
        print("Не удалось запустить маскота:",e);return 2
    except tk.TclError as e:
        print("Графический сеанс недоступен:",e);return 3
    if args.gui_test:
        app.root.update()
        assert app.pop.winfo_viewable()
        assert all(desktop.shape_counts(w,SHAPE_BOUNDING)>1 for w in app.wins)
        assert all(desktop.shape_counts(w,SHAPE_INPUT)==0 for w in app.wins)
        app.trigger()
        app.root.update()
        app.pause()
        assert not app.pop.winfo_viewable()
        app.pause()
        assert app.pop.winfo_viewable()
        print("PASS: native visible sprite, transparent mask, click-through and hide/show",flush=True)
        app.close()
    else:
        app.root.mainloop()
    return 0

if __name__=="__main__":
    raise SystemExit(main())
