#!/usr/bin/env python3
"""Rage Overlay: local, fan-made pixel animation. No agent integration."""
import argparse
import math
import random
import time

BG = "#1a1428"
INK = "#f4ecff"
LIME = "#d8ff3f"
MUTED = "#c8b9dd"
REPLIES = ("МЫ КОМПИЛИМ!", "ЭТО ФИЧА!", "НЕ ТРОГАЙ БИЛД!")
DELAY = (15_000, 40_000)
DURATION = 2.45


def next_spot(width, height, popup_w, popup_h, rng=random):
    max_x, max_y = max(0, width - popup_w), max(0, height - popup_h)
    def pick(limit):
        pad = min(20, limit // 2)
        return rng.randint(pad, limit - pad)
    return pick(max_x), pick(max_y)


def draw(canvas, elapsed, line, side, scale=1):
    canvas.delete("all")
    def box(x, y, w, h, color):
        canvas.create_rectangle(x*scale, y*scale, (x+w)*scale, (y+h)*scale,
                                fill=color, outline="")
    def text(x, y, word, color, size=11):
        canvas.create_text(x*scale, y*scale, text=word, anchor="nw", fill=color,
                           font=("TkFixedFont", max(8,int(size*scale)), "bold"))
    def stroke(points, color, width=2):
        canvas.create_line(*(v*scale for pair in points for v in pair), fill=color,
                           width=max(1,int(width*scale)))
    box(1,1,374,172,"#624b83")
    box(3,3,370,168,BG)
    box(8,8,360,20,"#2b1f40")
    text(15,10,"RAGE CODING / CAMEO",LIME)
    text(259,10,"ПАРОДИЯ",MUTED,10)
    box(9,124,358,37,"#261b3b")
    stroke([(9,124),(367,124)],"#826ba5")
    for x in range(16, 368, 24):
        stroke([(x,145),(x+12,145)],"#44315c",1)
    target=252 if side==1 else 124
    crack=.72 <= elapsed < 1.24
    flutter=int(elapsed*18)%2
    for i, x in enumerate((124,252)):
        touch=crack and target==x
        box(x-41,99,82,24,"#1d2136")
        box(x-42,98,84,3,"#6b528a")
        box(x-36,71,35,23,"#12101d")
        box(x-33,74,29,17,"#29374c")
        for j in range(3): box(x-30,77+j*4,11+((j*4+flutter*7)%12),1,"#a1ebfd")
        robot_y=57-(3*flutter if touch else 0)
        box(x+2,robot_y,27,24,"#766398")
        box(x+5,robot_y+3,21,17,"#27213b")
        box(x+8,robot_y+8,4,4,LIME); box(x+19,robot_y+8,4,4,LIME)
        box(x+13,robot_y+16,7,2,MUTED)
        box(x+14,robot_y-8,3,8,MUTED);box(x+12,robot_y-9,7,3,"#dbaf55")
        box(x+7,robot_y+24,18,14,"#55416f")
        box(x+2,robot_y+26+flutter*3,11,4,"#9f87c4")
        box(x+21,robot_y+27,15,4,"#9f87c4")
        text(x-25,106,("ASTRA","CLAUDE")[i], "#b5d3ff",9)

    returning=elapsed>=1.38
    phase=(elapsed-1.38)/1.07 if returning else elapsed/1.38
    direction=-side if returning else side
    q=max(0,min(1,(phase-.08)/.82))
    u=q*q*(3-2*q)
    tuck=math.sin(math.pi*q)**.60
    land=math.sin(math.pi*max(0,min(1,(phase-.88)/.11)))
    squat=math.sin(math.pi*min(1,phase/.08)) if phase<.08 else 0
    hop=math.sin(math.pi*q)*8+abs(math.sin(u*math.pi*2))*tuck*4
    center=48+146*(1-u if returning else u)
    px=center if side==1 else 376-center
    py=126-hop
    angle=direction*u*math.tau*2-direction*squat*.23
    cs,sn=math.cos(angle),math.sin(angle)
    if tuck>.25 or land>.28:
        for i in range(4):
            box(px-direction*(18+i*9+(elapsed*24)%9),143-i*2,6-i,2,"#b798bd")
    def part(x,y,w,h,color):
        corners=((x,y),(x+w,y),(x+w,y+h),(x,y+h))
        pts=[]
        for a,b in corners:
            a*=direction*(1-.05*tuck+.12*land)
            b=b*(1-.16*tuck-.15*land)+4*squat
            pts.extend(((px+a*cs-b*sn)*scale,(py+a*sn+b*cs)*scale))
        canvas.create_polygon(*pts,fill=color,outline="")
    # Original cartoon sprite. No real footage.
    part(-20+6*tuck,6,14,12,"#4d395f");part(-23+8*tuck,15-7*tuck,13,6,"#82669e")
    part(8,2,15-4*tuck,10,"#453350");part(18-7*tuck,9-4*tuck,10,7,"#b2a1c8")
    part(-13,-12,28,21,"#a373ff");part(-10,1,24,7,"#714bbc")
    part(6,-12,17,5,"#c0a0ff");part(22,-12,5,5,"#efb985")
    part(-9,-25,19,15,"#efb98e");part(-12,-27,12,10,"#e8c252")
    part(-8,-31,19,6,"#fbd463");part(-12,-22,5,9,"#d49c52")
    part(-2,-22,14,5,"#241b31");part(0,-21,5,2,"#f7f4cb");part(8,-21,4,2,"#f7f4cb")
    text(int(px)-12,149,"xQc",INK,9)
    if crack:
        tip=target+15
        stroke([(px+side*12,114),(px+side*34,77),
                ((px+tip)/2,40),(tip,49)],"#4e2f5e",5)
        stroke([(px+side*12,114),(px+side*34,77),
                ((px+tip)/2,40),(tip,49)],"#ffd38b")
        box(tip-2,47,5,5,LIME)
        text(12,35,line,"#ffe5ac",11)


class Overlay:
    def __init__(self, tk):
        self.tk = tk
        self.root = tk.Tk()
        self.root.title("Rage Coding | оверлей")
        self.root.configure(bg=BG,padx=16,pady=14)
        self.root.resizable(False,False)
        self.root.protocol("WM_DELETE_WINDOW",self.close)
        self.timer = self.frame = None
        self.popup = None
        self.armed = False
        self.last_spot = None
        self.tk.Label(self.root,text="RAGE CODING",bg=BG,fg=LIME,
                      font=("TkFixedFont",17,"bold")).pack(anchor="w")
        self.status=tk.StringVar(value="Выключен · агентам ничего не отправляется")
        tk.Label(self.root,textvariable=self.status,bg=BG,fg=INK).pack(anchor="w",pady=(4,9))
        buttons=tk.Frame(self.root,bg=BG);buttons.pack(fill="x")
        self.toggle=tk.Button(buttons,text="Запустить",command=self.switch)
        self.toggle.pack(side="left")
        tk.Button(buttons,text="Показать сейчас",command=self.show).pack(side="left",padx=6)
        tk.Button(buttons,text="Выход",command=self.close).pack(side="left")
        self.root.bind("<Escape>",lambda event:self.stop())
    def cancel(self, attr):
        current=getattr(self,attr)
        if current is not None:
            self.root.after_cancel(current)
            setattr(self,attr,None)
    def schedule(self):
        self.cancel("timer")
        if self.armed:
            self.timer=self.root.after(random.randint(*DELAY),self.tick)
    def tick(self):
        self.timer=None
        if self.armed:
            self.show()
            self.schedule()
    def switch(self):
        if self.armed:
            self.stop()
        else:
            self.armed=True
            self.toggle.config(text="Стоп")
            self.status.set("Включён · появляется каждые 15–40 секунд")
            self.schedule()
    def stop(self):
        self.armed=False
        self.cancel("timer")
        self.hide()
        self.toggle.config(text="Запустить")
        self.status.set("Выключен · агентам ничего не отправляется")
    def close(self):
        self.stop()
        self.root.destroy()
    def hide(self):
        self.cancel("frame")
        if self.popup is not None:
            self.popup.destroy()
            self.popup=None
    def show(self):
        self.hide()
        tk=self.tk
        sw,sh=self.root.winfo_screenwidth(),self.root.winfo_screenheight()
        scale=min(1.0,sw/392,sh/194)
        w,h=round(376*scale),round(174*scale)
        x,y=next_spot(sw,sh,w,h)
        for _ in range(3):
            if self.last_spot is None or math.dist((x,y),self.last_spot)>65: break
            x,y=next_spot(sw,sh,w,h)
        self.last_spot=(x,y)
        top=tk.Toplevel(self.root,takefocus=0);top.withdraw()
        self.popup=top
        top.overrideredirect(True)
        try:
            top.wm_attributes("-topmost",True)
        except tk.TclError:
            pass
        top.geometry(f"{w}x{h}+{x}+{y}")
        can=tk.Canvas(top,width=w,height=h,highlightthickness=0,background=BG,
                      takefocus=0); can.pack()
        can.bind("<Button-1>",lambda event:self.hide())
        top.bind("<Escape>",lambda event:self.hide())
        quote=random.choice(REPLIES)
        side=random.choice((-1,1))
        start=time.monotonic()
        top.deiconify()
        def frame():
            self.frame=None
            elapsed=time.monotonic()-start
            if self.popup is not top or elapsed>=DURATION:
                if self.popup is top: self.hide()
                return
            draw(can,elapsed,quote,side,scale)
            self.frame=self.root.after(28,frame)
        frame()
    def run(self):
        self.root.mainloop()


def self_test():
    class Canvas:
        def __init__(self):self.ops=0;self.labels=[]
        def delete(self,*a):self.ops+=1
        def create_text(self,*a,text,**kw):self.labels.append(text)
        def __getattr__(self,key):
            assert key in ("create_rectangle","create_polygon","create_line"), key
            def emit(*values,**kw):
                assert all(math.isfinite(x) for x in values),values
                self.ops+=1
            return emit
    for w,h in ((1920,1080),(640,480),(320,240)):
        s=min(1,w/392,h/194);bw,bh=round(376*s),round(174*s)
        locations={next_spot(w,h,bw,bh,random.Random(i)) for i in range(80)}
        assert len(locations)>45
        assert all(0<=x<=w-bw and 0<=y<=h-bh for x,y in locations)
        for side in (-1,1):
            for t in (0,.5,.75,1,1.3,1.8,2.4):
                c=Canvas();draw(c,t,REPLIES[0],side,s)
                assert c.ops>32 and "xQc" in c.labels and "ASTRA" in c.labels
                assert (REPLIES[0] in c.labels)==(.72<=t<1.24)
    assert DELAY==(15000,40000) and DURATION<3
    class TestRoot:
        def __init__(self):self.actions={};self.seq=0
        def after(self,delay,action):
            self.seq+=1;self.actions[self.seq]=(delay,action);return self.seq
        def after_cancel(self,key):del self.actions[key]
        def step(self):
            assert len(self.actions)==1
            _key,(ms,action)=self.actions.popitem()
            assert DELAY[0]<=ms<=DELAY[1]
            action()
    class Sink:
        def config(self,**kwargs):pass
        def set(self,msg):pass
    state=Overlay.__new__(Overlay)
    state.root=TestRoot();state.toggle=state.status=Sink()
    state.armed=False;state.timer=None;state.frame=None;state.popup=None
    observed=[];state.show=lambda:observed.append("cameo")
    assert not state.root.actions
    state.switch();state.root.step();state.root.step()
    assert observed==["cameo","cameo"] and len(state.root.actions)==1
    state.stop();assert not state.root.actions and state.timer is None and not state.armed
    print("PASS: random position bounds, 42 frames, timer re-arm/stop, both directions, whip phase")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("--gui-test",action="store_true",help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    try:
        import tkinter as tk
    except ImportError:
        print("Не найден tkinter. Проверьте: python3 -m tkinter")
        return 2
    try:
        app=Overlay(tk)
    except tk.TclError as e:
        print(f"Графический сеанс недоступен: {e}")
        return 3
    if args.gui_test:
        app.switch(); assert app.armed and app.timer
        app.cancel("timer"); app.tick(); top=app.popup
        assert top is not None and app.frame and app.timer
        app.root.update()
        assert top.winfo_viewable() and len(top.winfo_children()[0].find_all())>30
        app.stop(); assert not app.armed and app.popup is None and app.timer is None and app.frame is None
        app.close()
        print("PASS: scheduled GUI cameo, visible first frame, timer, instant stop")
    else:
        app.run()
    return 0


if __name__=="__main__":
    raise SystemExit(main())
