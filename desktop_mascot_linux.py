#!/usr/bin/env python3
"""Rage Coding v3 · desktop sprites using two click-through X11 windows."""
from __future__ import annotations

import argparse
import bisect
import ctypes as C
from ctypes.util import find_library
from dataclasses import dataclass
import math
import random
import re
import time

# The sprite painter is independent of X11, Tk, Pillow and the machine.
W, H = 136, 136
MID, FLOOR = 68, 109
FX = 240
DARK = 0x20172e
AGENT = re.compile(r'Codex|Claude|ChatGPT|OpenCode|Cursor|Antigravity|Gemini', re.I)
BOUNCE = 2.92
SHOW_MS = 31


def clip(t, lo=0.0, hi=1.0):
    return min(hi, max(lo, t))


def ease(t):
    t = clip(t)
    return t * t * (3 - 2*t)


def mix(a, b, t):
    return a + (b-a)*t


def phase(t, a, b):
    return clip((t-a)/(b-a))


@dataclass(frozen=True)
class Pose:
    run: float = 0
    lift: float = 0
    spin: float = 0
    tuck: float = 0
    brace: float = 0
    surprise: float = 0
    fx: str = ""


class Art:
    def __init__(self, facing, width=W, height=H):
        self.pixels = {}
        self.face = facing
        self.width,self.height=width,height

    def shape(self, pts, ink):
        q = pts if self.face == 1 else [(self.width-x, y) for x,y in pts]
        c = self.pixels
        for y in range(max(0, math.floor(min(y for x,y in q))), min(self.height,math.ceil(max(y for x,y in q)))):
            yy=y+.5
            hits=[]
            for (x0,y0),(x1,y1) in zip(q, q[1:]+q[:1]):
                if (y0<=yy<y1) or (y1<=yy<y0):
                    hits.append(x0+(yy-y0)*(x1-x0)/(y1-y0))
            hits.sort()
            for a,b in zip(hits[::2],hits[1::2]):
                for x in range(max(0, math.ceil(a-.5)),min(self.width,math.ceil(b-.5))):
                    c[x,y]=ink

    def rect(self,x,y,w,h,ink):
        self.shape([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],ink)


def paint(actor, pose, face, now):
    a=Art(face)
    add=a.shape
    # Ground reference and particles stay still as the entire body rotates.
    width=25-pose.lift*.32
    add([(MID-width,FLOOR),(MID-width+7,FLOOR-4),(MID+width-7,FLOOR-4),(MID+width,FLOOR),(MID+width-7,FLOOR+4),(MID-width+7,FLOOR+4)],0x3d3060)
    if pose.fx in ("dust","pop"):
        age=(now*7)%1
        for i in range(5):
            x=MID-19-i*5-12*age
            a.rect(x,FLOOR-1-i*2-3*age,6-i*.63,max(2,5-i*.55),[0xe9c9b4,0xc0a2dd][i%2])
    if pose.fx=="pop":
        for x,y,w,h in [(25,22,3,8),(33,29,6,3),(96,18,3,7),(103,26,6,3)]:
            a.rect(x,y,w,h,0xffd982)
    sh=0.16*pose.brace
    si,co=math.sin(pose.spin),math.cos(pose.spin)
    center=FLOOR-(42 if actor==0 else 31)-pose.lift+6*pose.brace
    def shape(pts, ink):
        add([(MID+co*x-si*y,center+si*x+co*y) for x,y in pts],ink)
    def rect(x,y,w,h,ink):
        shape([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],ink)
    def limb(points, half, ink):
        for (x,y),(u,v) in zip(points,points[1:]):
            d=max(.01,math.hypot(u-x,v-y)); nx,ny=(v-y)*half/d,(x-u)*half/d
            shape([(x+nx,y+ny),(u+nx,v+ny),(u-nx,v-ny),(x-nx,y-ny)],ink)
        for x,y in points[1:-1]:
            rect(x-half,y-half,half*2,half*2,ink)
    if actor==0:
        q=pose.tuck
        if pose.fx=="pop":
            # A broad coded-cartoon arc attached to the front arm. No real prop.
            flick=math.sin(math.pi*phase(now,1.66,1.88))
            limb([(33,2),(43,-16-10*flick),(52,-26-5*flick),(61,-18),(65,-8)],3.2,0x55254c)
            limb([(33,2),(43,-16-10*flick),(52,-26-5*flick),(61,-18),(65,-8)],1.35,0xff963f)
            rect(63,-14,5,4,0xffe491)
        
        stride=math.sin(pose.run)*17*(1-q)
        up=math.cos(pose.run)
        # Leg joints, rolling tuck and alternating grounded gait.
        k1=(8+stride*.7-13*q,20-10*q)
        k2=(-10-stride*.7+18*q,20-13*q)
        f1=(13+stride-11*q,36-max(0,up)*11-24*q-7*sh)
        f2=(-14-stride+17*q,36+min(0,up)*11-23*q-7*sh)
        deep=0x291e48
        for k,f,s in [(k2,f2,0x563a87),(k1,f1,0x825bbd)]:
            points=[(k[0]*.37,8),k,f]
            limb(points,8,deep);limb(points,5.5,s)
            shape([(f[0]-7,f[1]-4),(f[0]+3,f[1]-4),(f[0]+6,f[1]-1),(f[0]+11,f[1]-1),(f[0]+11,f[1]+6),(f[0]-9,f[1]+6),(f[0]-9,f[1]+1)],DARK)
            rect(f[0]-6,f[1]-1,15,4,0xede0ff if f==f1 else 0xb5a2cf)
        # Hoodie and forearm silhouette.
        shape([(-22,-7),(-14,-17),(12,-18),(22,-9),(23,11),(13,19),(-14,18),(-23,9)],DARK)
        shape([(-18,-6),(-12,-14),(13,-15),(19,-8),(20,9),(12,15),(-13,15),(-19,7)],0x9b65ff)
        shape([(-15,3),(4,5),(16,2),(15,12),(9,14),(-13,14)],0x7444cd)
        limb([(-8,8),(9,8),(13,5)],1.35,0xc3a0ff)
        limb([(5,-11),(4,-2)],1.25,0xf5edff)
        reach=8 if pose.fx in ("pop","crack") else 0
        e=(18-stride*.52-8*q,-1+7*q-4*pose.surprise)
        hand=(23-stride*.58-12*q+reach,6-3*up+8*q-11*pose.surprise)
        limb([(10,-8),e,hand],7.3,DARK);limb([(10,-8),e,hand],4.6,0xc294ff)
        rect(hand[0]-4,hand[1]-3,8,7,0xf8c595)
        # Broad silhouette: blond quiff, visor, cheek and barking mouth.
        hx=3+8*q; hy=-22+5*q
        shape([(hx-20,hy-8),(hx-14,hy-17),(hx+8,hy-18),(hx+12,hy-24),(hx+18,hy-18),(hx+26,hy-13),(hx+22,hy-6),(hx+25,hy+2),(hx+22,hy+14),(hx+11,hy+20),(hx-13,hy+17),(hx-22,hy+8)],DARK)
        shape([(hx-15,hy-3),(hx+18,hy-8),(hx+21,hy+3),(hx+18,hy+12),(hx+10,hy+16),(hx-11,hy+13),(hx-18,hy+6)],0xf4af88)
        shape([(hx-15,hy-4),(hx+15,hy-10),(hx+19,hy-3),(hx+17,hy+6),(hx+8,hy+9),(hx-11,hy+7)],0xffcf97)
        shape([(hx-18,hy-8),(hx-12,hy-14),(hx+9,hy-15),(hx+13,hy-21),(hx+18,hy-15),(hx+22,hy-12),(hx+19,hy-7),(hx+11,hy-9),(hx+4,hy-4),(hx+1,hy-7),(hx-8,hy-3),(hx-17,hy-2)],0xffd367)
        shape([(hx-11,hy-13),(hx+8,hy-14),(hx+14,hy-18),(hx+17,hy-14),(hx+7,hy-11),(hx-12,hy-9)],0xffee92)
        rect(hx-14,hy-2,33,7,0x261835)
        rect(hx+4,hy-.5,5,3,0xfffbda);rect(hx+13,hy-.5,3,3,0xfffbda)
        rect(hx+14,hy+5,4,2,0xe68c7f)
        if pose.surprise>.25:
            rect(hx+8,hy+8,11,7,0x592439);rect(hx+10,hy+9,8,2,0xfff0d7)
        else:
            rect(hx+8,hy+10,10,3,0x973b57)
    else:
        stride=math.sin(pose.run)*11
        s=pose.surprise
        for sign_,step in [(-1,-stride),(1,stride)]:
            hip=sign_*9
            foot=hip+step
            y=26-abs(step)*.12+(1-s)*4
            limb([(hip,14),(foot,23-s*5)],5,DARK)
            rect(foot-8,y-3,16,6,DARK);rect(foot-6,y-2,12,3,0x9ab19f)
        shape([(-19,-11),(-13,-17),(13,-17),(20,-10),(21,12),(14,20),(-15,20),(-22,13),(-22,-8)],DARK)
        shape([(-17,-9),(-12,-14),(12,-14),(16,-9),(17,11),(13,16),(-13,16),(-18,10)],0xc9d2b7)
        shape([(-18,6),(17,6),(17,11),(12,16),(-13,16),(-18,10)],0x829c8c)
        rect(-12,-7,26,14,0x243b37)
        glow=0xffdb74 if s>.35 else 0xe7ff53
        rect(-7,-3,4,5 if s>.35 else 3,glow)
        rect(5,-3,4,5 if s>.35 else 3,glow)
        if s>.35: rect(-1,4,4,2,glow)
        rect(-12,10,3,3,0xecf5d1);rect(10,10,3,3,glow)
        antenna=(-4-8*s,-28+5*s)
        limb([(-4,-15),(-4,-22),antenna],2.7,DARK);rect(antenna[0]-4,antenna[1]-4,8,7,glow)
        for sign_ in (-1,1):
            limb([(sign_*18,2),(sign_*(23+4*s),5-12*s)],5,DARK)
            rect(sign_*(25+4*s)-3,7-13*s,6,6,0x9fbd9f)
    return a.pixels


def trajectory(t):
    """Travel distances and poses in world pixels, relative to a launch lane."""
    stride=math.tau*(max(0,t-.16)/.27)
    # Continuous x positions, including recovery and the robot's spring.
    runner=88*ease(phase(t,.08,.51))+164*east_roll(phase(t,.51,1.30))+106*ease(phase(t,1.30,2.60))
    robot=76+111*ease(phase(t,0,.68))+101*ease(phase(t,.60,1.47))+113*ease(phase(t,1.70,2.6))
    roll=phase(t,.54,1.29)
    tuck=math.sin(math.pi*roll)**.34 if roll<1 else 0
    lift=(34+4*math.cos(2*math.pi*roll))*math.sin(math.pi*roll)
    landing=math.sin(math.pi*phase(t,1.22,1.49))
    j=phase(t,1.58,2.20)
    jlift=43*math.sin(math.pi*j) if j<1 else 0
    react=ease(phase(t,1.41,1.62))*(1-ease(phase(t,2.28,2.70)))
    spark=1.66<t<1.88
    flash=1.60<t<1.87
    return (runner,robot,
            Pose(stride*(1 if t<2.64 else .0),lift,roll*math.tau,tuck,landing,1 if flash else 0,
                 "pop" if spark else "dust" if 1.24<t<1.48 else ""),
            Pose(stride+.65,jlift,-.47*math.sin(math.pi*j),0, .85*math.sin(math.pi*phase(t,2.18,2.40)), react,
                 "pop" if spark else "dust" if 2.29<t<2.44 else ""))


def east_roll(p):
    return p*p*(3-2*p)


def lerp_point(a,b,f):
    return mix(a[0],b[0],f),mix(a[1],b[1],f)


class Course:
    """Closed figure eight with constant world-space speed (arc length table)."""
    def __init__(self,w,h,near=None):
        self.w,self.h=w,h
        self.cx,self.cy=w/2,(113+h-32)/2
        self.ax,self.ay=max(2,w/2-73),max(2,(h-145)/2)
        pts=[self.path(i*math.tau/1300) for i in range(1301)]
        self.points=pts
        self.dist=[0.]
        for a,b in zip(pts,pts[1:]):
            self.dist.append(self.dist[-1]+math.dist(a,b))
        self.length=self.dist[-1]
        near=near or (w*.48,h*.57)
        i=min(range(1300),key=lambda i:math.dist(near,pts[i]))
        self.origin=self.dist[i]

    def path(self,u):
        return self.cx+self.ax*math.sin(u),self.cy+self.ay*math.sin(u*2+1.24)

    def xy(self,distance):
        d=distance%self.length
        i=min(len(self.dist)-2,bisect.bisect_right(self.dist,d)-1)
        return lerp_point(self.points[i],self.points[i+1],(d-self.dist[i])/(self.dist[i+1]-self.dist[i]))

    def direction(self,direction_t,previous):
        dx=self.xy(direction_t+4)[0]-self.xy(direction_t-4)[0]
        return previous if abs(dx)<.32 else 1 if dx>0 else -1


WHIP_PERIOD=1.48
WHIP_AT=.54
WHIP_LENGTH=.38


def body_point(actor,pose,face,xy):
    """Anchors are the painter's hand and robot torso, including rotation."""
    if actor==0:
        q=pose.tuck
        stride=math.sin(pose.run)*17*(1-q)
        up=math.cos(pose.run)
        x=23-stride*.58-12*q+(8 if pose.fx in ("pop","crack") else 0)
        y=6-3*up+8*q-11*pose.surprise
    else:
        x,y=0,3
    cs,sn=math.cos(pose.spin),math.sin(pose.spin)
    vx=cs*x-sn*y
    vy=sn*x+cs*y
    return (xy[0]+face*vx,xy[1]-(42 if actor==0 else 31)-pose.lift+6*pose.brace+vy)


def surface_origin(xy,w,h):
    return (int(clip(round(xy[0])-MID,0,w-W)),int(clip(round(xy[1])-FLOOR,0,h-H)))


class ChaseLoop:
    def __init__(self,width,height,near=None):
        self.width,self.height=width,height
        self.course=Course(width,height,near)
        self.t=0.0
        self.speed=clip(self.course.length/14.5,160,590)
        self.distance=self.course.origin
        self.facing=[1,1]

    def step(self,dt,lane=0.0):
        self.t+=dt
        self.distance+=dt*self.speed
        beat=self.t%WHIP_PERIOD
        f=phase(beat,WHIP_AT,WHIP_AT+WHIP_LENGTH)
        q=phase(beat,.07,.45)
        fs=math.sin(math.pi*q)
        # One somersault per attack phrase; then attack during the running step.
        roll=math.tau*q
        flash=WHIP_AT<beat<WHIP_AT+WHIP_LENGTH
        jump=phase(beat,WHIP_AT+.13,WHIP_AT+.56)
        spring=math.sin(math.pi*jump)
        hand_pose=Pose(self.t*math.tau*3.1,22*fs,roll,.8*fs,0,.62 if flash else 0,
                        "crack" if flash else "dust" if .42<beat<.49 else "")
        robot_pose=Pose(self.t*math.tau*3.8+.65,37*spring,-.32*spring,0,0,.92*spring)
        lead=107+24*math.sin(self.t*1.35)
        positions=[]
        for i,d in enumerate((self.distance,self.distance+lead)):
            x,y=self.course.xy(d)
            # A very mild optional vertical bias keeps both extremes accessible.
            y=clip(y+lane,111,self.height-30)
            self.facing[i]=self.course.direction(d,self.facing[i])
            positions.append((x,y))
        p0,p1=positions;d0,d1=self.facing
        if not flash:return p0,p1,hand_pose,robot_pose,d0,d1,None
        sh=surface_origin(p0,self.width,self.height);sr=surface_origin(p1,self.width,self.height)
        # Match the actual clamped paint origin, not the float route sample.
        p0c=(sh[0]+MID,sh[1]+FLOOR);p1c=(sr[0]+MID,sr[1]+FLOOR)
        hand=body_point(0,hand_pose,d0,p0c)
        hit=body_point(1,robot_pose,d1,p1c)
        return p0,p1,hand_pose,robot_pose,d0,d1,(hand,hit,f)


def whip_pixels(hand,hit,f,screen_w,screen_h):
    """Local compact FX bitmap; visible pixels only, never a screen overlay."""
    dx,dy=hit[0]-hand[0],hit[1]-hand[1]
    mag=max(1,math.hypot(dx,dy))
    normal=(dy/mag,-dx/mag) if dx>=0 else (-dy/mag,dx/mag)
    lift=(34+16*math.sin(math.pi*f))*clip(mag/56,.45,1)
    bend=(hand[0]+dx*.60+normal[0]*lift,hand[1]+dy*.53+normal[1]*lift)
    origin=(round(clip((hand[0]+hit[0])/2-FX/2,0,screen_w-FX)),
            round(clip((hand[1]+hit[1])/2-FX/2,0,screen_h-FX)))
    left,top=origin
    a=Art(1,FX,FX)
    reaches=.25<=f<=.76
    extend=ease(f/.34) if f<.34 else 1 if f<=.68 else 1-ease((f-.68)/.34)
    if f<.34: reaches=extend>=.98
    if .68<f: reaches=extend>=.98
    if reaches:extend=1.
    coords=[]
    for i in range(23):
        u=extend*i/22
        one=lerp_point(hand,bend,u);two=lerp_point(bend,hit,u)
        x,y=lerp_point(one,two,u)
        coords.append((x-left,y-top))
    for half,color in [(3.5,0x542d4e),(2,0xffa45d),(.75,0xffe491)]:
        for (x,y),(u,v) in zip(coords,coords[1:]):
            dd=max(.001,math.hypot(u-x,v-y));nx,ny=(v-y)*half/dd,(x-u)*half/dd
            a.shape([(x+nx,y+ny),(u+nx,v+ny),(u-nx,v-ny),(x-nx,y-ny)],color)
            if half<2:a.rect(x-.6,y-.6,1.2,1.2,color)
    if reaches:
        x,y=hit[0]-left,hit[1]-top
        a.rect(x-2,y-2,5,5,0xfff0a2)
        for k in range(7):
            an=k*math.tau/7+.22
            r=5+23*f+(k%2)*4
            a.rect(x+math.cos(an)*r-1.6,y+math.sin(an)*r-1.6,4,4,0xffd98b if k%2 else 0xffae68)
    return a.pixels,origin,reaches


def spans(cells):
    """Identical pixel source for both copy paint and ShapeBounding."""
    rows={}
    for (x,y),ink in cells.items():
        rows.setdefault(y,[]).append((x,ink))
    for y,row in sorted(rows.items()):
        row.sort()
        x0,ink=row[0]
        end=x0
        for x,v in row[1:]:
            if x!=end+1 or v!=ink:
                yield x0,y,end+1-x0,1,ink
                x0,ink=x,v
            end=x
        yield x0,y,end+1-x0,1,ink


class Rect(C.Structure):
    _fields_=[("x",C.c_short),("y",C.c_short),("w",C.c_ushort),("h",C.c_ushort)]


class XAttr(C.Structure):
    _fields_=[("background_pixmap",C.c_ulong),("background_pixel",C.c_ulong),
              ("border_pixmap",C.c_ulong),("border_pixel",C.c_ulong),
              ("bit_gravity",C.c_int),("win_gravity",C.c_int),("backing_store",C.c_int),
              ("backing_planes",C.c_ulong),("backing_pixel",C.c_ulong),
              ("save_under",C.c_int),("event_mask",C.c_long),("do_not_propagate_mask",C.c_long),
              ("override_redirect",C.c_int),("colormap",C.c_ulong),("cursor",C.c_ulong)]


class Desktop:
    BOUNDING, INPUT = 0, 2
    def __init__(self):
        p,u,i,j=C.c_void_p,C.c_ulong,C.c_int,C.c_uint
        P=C.POINTER
        self.x=C.CDLL(find_library("X11") or "libX11.so.6")
        self.s=C.CDLL(find_library("Xext") or "libXext.so.6")
        def bind(l,n,r,*a):
            f=getattr(l,n);f.argtypes=a;f.restype=r
        for row in [
          ("XOpenDisplay",p,C.c_char_p),("XDefaultRootWindow",u,p),("XDefaultScreen",i,p),
          ("XDefaultDepth",i,p,i),("XDisplayWidth",i,p,i),("XDisplayHeight",i,p,i),
          ("XDefaultColormap",u,p,i),("XAllocColor",i,p,u,p),("XCloseDisplay",i,p),
          ("XCreateWindow",u,p,u,i,i,j,j,j,i,j,p,u,P(XAttr)),
          ("XCreatePixmap",u,p,u,j,j,j),("XFreePixmap",i,p,u),
          ("XCreateGC",p,p,u,u,p),("XFreeGC",i,p,p),("XSetForeground",i,p,p,u),
          ("XFillRectangle",i,p,u,p,i,i,j,j),("XFillRectangles",i,p,u,p,P(Rect),i),
          ("XSetWindowBackgroundPixmap",i,p,u,u),("XClearWindow",i,p,u),
          ("XMapRaised",i,p,u),("XUnmapWindow",i,p,u),("XDestroyWindow",i,p,u),
          ("XMoveWindow",i,p,u,i,i),("XStoreName",i,p,u,C.c_char_p),
          ("XFlush",i,p),("XSync",i,p,i),("XFree",i,p),("XInternAtom",u,p,C.c_char_p,i),
          ("XGetWindowProperty",i,p,u,u,C.c_long,C.c_long,i,u,P(u),P(i),P(u),P(u),P(p)),
          ("XGetGeometry",i,p,u,P(u),P(i),P(i),P(j),P(j),P(j),P(j)),
          ("XTranslateCoordinates",i,p,u,u,i,i,P(i),P(i),P(u)),
          ("XQueryPointer",i,p,u,P(u),P(u),P(i),P(i),P(i),P(i),P(j))
        ]: bind(self.x,*row)
        bind(self.s,"XShapeQueryVersion",i,p,P(i),P(i))
        bind(self.s,"XShapeCombineRectangles",None,p,u,i,i,i,P(Rect),i,i,i)
        bind(self.s,"XShapeGetRectangles",P(Rect),p,u,i,P(i),P(i))
        # A window can disappear between active-window observation and geometry lookup.
        self.handler=C.CFUNCTYPE(i,p,p)(lambda d,e:0)
        bind(self.x,"XSetErrorHandler",p,type(self.handler))
        self.x.XSetErrorHandler(self.handler)
        self.d=self.x.XOpenDisplay(None)
        if not self.d: raise RuntimeError("Нужен графический сеанс X11 или XWayland.")
        self.root=self.x.XDefaultRootWindow(self.d);self.screen=self.x.XDefaultScreen(self.d)
        self.depth=self.x.XDefaultDepth(self.d,self.screen);self.cmap=self.x.XDefaultColormap(self.d,self.screen)
        self.palette={}
        ma,mi=i(),i()
        if not self.s.XShapeQueryVersion(self.d,C.byref(ma),C.byref(mi)) or (ma.value,mi.value)<(1,1):
            self.close()
            raise RuntimeError("Графическому сеансу нужен X Shape 1.1.")
        self.atoms={a:self.x.XInternAtom(self.d,a.encode(),0) for a in ("_NET_ACTIVE_WINDOW","_NET_WM_NAME","WM_NAME","WM_CLASS")}

    def size(self):
        return self.x.XDisplayWidth(self.d,self.screen), self.x.XDisplayHeight(self.d,self.screen)

    def color(self,val):
        if val not in self.palette:
            class XColor(C.Structure):
                _fields_=[("pixel",C.c_ulong),("r",C.c_ushort),("g",C.c_ushort),("b",C.c_ushort),("flags",C.c_byte),("pad",C.c_byte)]
            rgb=XColor(0,((val>>16)&255)*257,((val>>8)&255)*257,(val&255)*257,7,0)
            if not self.x.XAllocColor(self.d,self.cmap,C.byref(rgb)):
                raise RuntimeError("Не удалось выделить цвет X11.")
            self.palette[val]=rgb.pixel
        return self.palette[val]

    def close(self):
        if self.d:
            self.x.XCloseDisplay(self.d)
            self.d=None

    def active(self):
        return self.prop(self.root,"_NET_ACTIVE_WINDOW")

    def prop(self,w,name):
        if not w:return None
        u,i,p=C.c_ulong,C.c_int,C.c_void_p
        typ,fmt,num,more,buf=u(),i(),u(),u(),p()
        rc=self.x.XGetWindowProperty(self.d,w,self.atoms[name],0,192,0,0,C.byref(typ),C.byref(fmt),C.byref(num),C.byref(more),C.byref(buf))
        try:
            if rc or not buf or not num.value:return None
            if fmt.value==32:return C.cast(buf,C.POINTER(u))[0]
            if fmt.value==8:return C.string_at(buf,num.value).decode("utf-8","replace")
        finally:
            if buf:self.x.XFree(buf)

    def geometry(self,w):
        if not w:return None
        u,i,j=C.c_ulong,C.c_int,C.c_uint
        root,ch=u(),u();x,y,rx,ry=i(),i(),i(),i()
        width,height,border,depth=j(),j(),j(),j()
        ok=self.x.XGetGeometry(self.d,w,C.byref(root),C.byref(x),C.byref(y),C.byref(width),C.byref(height),C.byref(border),C.byref(depth))
        if not ok or not self.x.XTranslateCoordinates(self.d,w,self.root,0,0,C.byref(rx),C.byref(ry),C.byref(ch)):return None
        return rx.value,ry.value,width.value,height.value

    def pointer(self):
        x,y,a,b=C.c_int(),C.c_int(),C.c_int(),C.c_int()
        r,c=C.c_ulong(),C.c_ulong();m=C.c_uint()
        return (x.value,y.value) if self.x.XQueryPointer(self.d,self.root,C.byref(r),C.byref(c),C.byref(x),C.byref(y),C.byref(a),C.byref(b),C.byref(m)) else None

    def shape(self,w,kind,rr):
        self.s.XShapeCombineRectangles(self.d,w,kind,0,0,rr,len(rr) if rr is not None else 0,0,0)

    def inspect_shape(self,w,kind):
        n,o=C.c_int(),C.c_int()
        rr=self.s.XShapeGetRectangles(self.d,w,kind,C.byref(n),C.byref(o))
        res=[Rect(*[getattr(rr[i],v) for v in ("x","y","w","h")]) for i in range(n.value)]
        if rr:self.x.XFree(C.cast(rr,C.c_void_p))
        return res


class Surface:
    def __init__(self,desktop,name,width=W,height=H):
        self.x=desktop; d=desktop.d; x=desktop.x
        self.width,self.height=width,height
        a=XAttr();a.override_redirect=1;a.background_pixel=desktop.color(DARK)
        # No Tk wrapper / root render on the sprite path.
        self.win=x.XCreateWindow(d,desktop.root,0,0,width,height,0,0,1,None,(1<<1)|(1<<9),C.byref(a))
        self.pix=[x.XCreatePixmap(d,self.win,width,height,desktop.depth) for _ in range(2)]
        if not all([self.win,*self.pix]):raise RuntimeError("Не удалось создать поверхность X11.")
        self.gc=x.XCreateGC(d,self.pix[0],0,None)
        self.buf=0;self.mapped=False;self.xy=None
        x.XStoreName(d,self.win,name.encode())
        self.x.shape(self.win,Desktop.INPUT,None)
        self.x.shape(self.win,Desktop.BOUNDING,None)

    def hide(self):
        if self.mapped:
            self.x.x.XUnmapWindow(self.x.d,self.win)
            self.mapped=False

    def present(self, cells, xy):
        if not cells: self.hide();return
        d=self.x.d;x=self.x.x
        parts=list(spans(cells))
        rr=(Rect*len(parts))(*(Rect(*r[:4]) for r in parts))
        by={}
        for *r,c in parts:by.setdefault(c,[]).append(Rect(*r))
        self.buf^=1; pix=self.pix[self.buf]
        x.XSetForeground(d,self.gc,self.x.color(DARK))
        x.XFillRectangle(d,pix,self.gc,0,0,self.width,self.height)
        for color,rs in by.items():
            x.XSetForeground(d,self.gc,self.x.color(color))
            x.XFillRectangles(d,pix,self.gc,(Rect*len(rs))(*rs),len(rs))
        x.XSetWindowBackgroundPixmap(d,self.win,pix)
        self.x.shape(self.win,Desktop.BOUNDING,rr)
        if self.xy!=xy: x.XMoveWindow(d,self.win,*xy);self.xy=xy
        # The complete Pixmap is the background for Map and later Expose.
        if not self.mapped: x.XMapRaised(d,self.win);self.mapped=True
        else: x.XClearWindow(d,self.win)

    def close(self):
        x=self.x.x;d=self.x.d
        self.hide();x.XDestroyWindow(d,self.win);x.XFreeGC(d,self.gc)
        for pix in self.pix:x.XFreePixmap(d,pix)


class Mascot:
    """Tk only controls the application. Neither visible sprite is a Tk widget."""
    def __init__(self,tk, desktop, no_panel=False):
        self.tk,self.desktop=tk,desktop
        self.root=tk.Tk();self.root.title("Rage Coding · xQc Desktop")
        self.root.configure(bg="#21192f",padx=14,pady=12); self.root.resizable(False,False)
        self.root.protocol("WM_DELETE_WINDOW",self.close)
        self.root.bind("<Escape>",lambda event:self.close())
        self.hint=tk.StringVar()
        self.target_status=tk.StringVar(value="Погоня за нарисованным роботом")
        self.mode=tk.StringVar(value="auto")
        tk.Label(self.root,text="xQc / RAGE DESKTOP",bg="#21192f",fg="#d8ff3f",
                 font=("TkFixedFont",15,"bold")).pack(anchor="w")
        tk.Label(self.root,textvariable=self.target_status,bg="#21192f",fg="white").pack(anchor="w",pady=(4,0))
        tk.Label(self.root,textvariable=self.hint,bg="#21192f",fg="#dbcff3").pack(anchor="w")
        actions=tk.Frame(self.root,bg="#21192f"); actions.pack(fill="x",pady=(8,0))
        self.pause_button=tk.Button(actions,text="Спрятать",command=self.pause); self.pause_button.pack(side="left")
        tk.Button(actions,text="Погоня",command=self.start_chase).pack(side="left",padx=6)
        tk.Button(actions,text="Выбрать окно (3 с)",command=self.capture).pack(side="left")
        tk.Button(actions,text="Выход",command=self.close).pack(side="left",padx=(6,0))
        switches=tk.Frame(self.root,bg="#21192f");switches.pack(fill="x",pady=(4,0))
        for name,value in (("Искать окно агента","auto"),("За курсором","cursor")):
            tk.Radiobutton(switches,text=name,variable=self.mode,value=value,command=self.change_mode,
                           bg="#21192f",fg="white",selectcolor="#412d5d").pack(side="left")
        self.sprites=[Surface(desktop,"Rage Coding: xQc Sprite"),Surface(desktop,"Rage Coding: Robot Sprite")]
        self.fx=Surface(desktop,"Rage Coding: Whip Sprite",FX,FX)
        self.wins=[s.win for s in self.sprites]
        self.fx_win=self.fx.win
        self.env=desktop.size()
        w,h=self.env
        pointer=desktop.pointer()
        self.actor_x=clip((pointer[0] if pointer else w*.45),80,w-80)
        self.actor_y=clip((pointer[1]+116 if pointer else h*.69),150,h-36)
        self.facing=1 if self.actor_x<w/2 else -1
        self.last_ms=time.monotonic()
        self.enabled=True;self.dead=False;self.lock=None;self.target_check=0
        self.target=None;self.timer=None;self.capture_timer=None
        self.lane=0.0
        self.chase=ChaseLoop(w,h,(self.actor_x,self.actor_y))
        if no_panel:self.root.after_idle(self.root.iconify)
        self.frame()

    def change_mode(self):
        self.lock=None;self.target_check=0

    def capture(self):
        self.hint.set("Переключись в окно. Запоминаю через 3 секунды.")
        if self.capture_timer is not None:self.root.after_cancel(self.capture_timer)
        self.capture_timer=self.root.after(3000,self.capture_now)

    def capture_now(self):
        self.capture_timer=None
        win=self.desktop.active()
        if win and win not in (*self.wins,self.fx_win) and win!=self.root.winfo_id():
            self.lock=win;self.target_check=0;self.mode.set("auto")
            self.hint.set("Окно закреплено. «За курсором» сбрасывает выбор.")
        else:
            self.hint.set("XWayland не видит это окно.")

    def start_chase(self):
        if not self.enabled:
            self.pause()
        else:
            self.hint.set("Погоня уже идёт.")

    def pause(self):
        self.enabled=not self.enabled
        if self.enabled:
            self.pause_button.configure(text="Спрятать")
            self.last_ms=time.monotonic()
            self.target_status.set("Погоня за нарисованным роботом")
        else:
            self.pause_button.configure(text="Показать")
            self.target_status.set("Погоня скрыта")
            for s in [*self.sprites,self.fx]:s.hide()
            self.desktop.x.XFlush(self.desktop.d)

    def close(self):
        if self.dead:return
        self.dead=True
        for t in (self.timer,self.capture_timer):
            if t is not None:self.root.after_cancel(t)
        for s in [*self.sprites,self.fx]:s.close()
        self.desktop.close();self.root.destroy()

    def place(self,index,cells,wx,wy):
        w,h=self.env
        xx,yy=surface_origin((wx,wy),w,h)
        self.sprites[index].present(cells,(xx,yy))

    def chase_lane(self,dt,t):
        w,h=self.env
        mode=self.mode.get()
        if t>=self.target_check:
            self.target_check=t+.38
            self.target=None
            if mode=="auto":
                candidate=self.lock or self.desktop.active()
                if self.lock or candidate and any(AGENT.search(self.desktop.prop(candidate,p) or "") for p in ("WM_CLASS","_NET_WM_NAME","WM_NAME")):
                    self.target=self.desktop.geometry(candidate)
        bias=0.
        if self.target and mode=="auto":
            _x,y,_tw,th=self.target
            bias=clip((y+th/2-h*.5)*.11,-25,25)
        elif mode=="cursor":
            pt=self.desktop.pointer()
            if pt:bias=clip((pt[1]-h*.5)*.11,-25,25)
        self.lane=lerp_point((0,self.lane),(0,bias),min(1,dt*1.35))[1]

    def frame(self):
        if self.dead:return
        t=time.monotonic()
        dt=clip(t-self.last_ms,.007,.06);self.last_ms=t
        if self.enabled:
            self.chase_lane(dt,t)
            pos0,pos1,p0,p1,d0,d1,strike=self.chase.step(dt,self.lane)
            self.actor_x,self.actor_y=pos0
            self.place(0,paint(0,p0,d0,t),*pos0)
            self.place(1,paint(1,p1,d1,t),*pos1)
            if strike:
                # The stroke and sparks are the only mapped area in this layer.
                pixels,origin,_=whip_pixels(*strike,*self.env)
                self.fx.present(pixels,origin)
            else:
                self.fx.hide()
            self.desktop.x.XFlush(self.desktop.d)
        self.timer=self.root.after(SHOW_MS,self.frame)


def self_test():
    for d in (-1,1):
        for i in range(83):
            t=i*BOUNCE/82
            a,b,pa,pb=trajectory(t)
            assert a<b
            for actor,p in [(0,pa),(1,pb)]:
                c=paint(actor,p,d,t)
                rr=list(spans(c));rec={}
                for x,y,w,h,ink in rr:
                    rec.update({(a,b):ink for a in range(x,x+w) for b in range(y,y+h)})
                assert len(c)>650 and len(set(c.values()))>=9 and c==rec
                assert all(0<=x<W and 0<=y<H for x,y in c)
                assert all(k!=0xffffff for k in c.values())
    print("PASS: 332 sprite poses; matching paint/mask pixels, both directions.")
    for w,h in [(420,320),(1280,720),(1920,1080),(3440,1440)]:
        test=ChaseLoop(w,h,(w*.16,h*.74))
        traces=[[],[]];strikes=hits=0;last=None
        frames=math.ceil(test.course.length/test.speed/.033)+20
        for i in range(frames):
            a,b,p0,p1,d0,d1,strike=test.step(.033)
            for k,c in enumerate((a,b)):
                traces[k].append(c)
                assert 68<=c[0]<=w-68 and 107<=c[1]<=h-30
                if last: assert math.dist(c,last[k])<=test.speed*.033+2
            last=a,b
            if strike:
                strikes+=1
                cells,(x,y),reach=whip_pixels(*strike,w,h)
                assert len(cells)<FX*FX*.06 and cells
                hand,robot,_=strike
                if reach:
                    hx,hy=round(robot[0]-x),round(robot[1]-y)
                    assert any((hx+u,hy+v) in cells for u in (-1,0,1) for v in (-1,0,1))
                    hits+=1
                assert 0<=x<=w-FX and 0<=y<=h-FX
        for seq in traces:
            xx,yy=zip(*seq)
            assert max(xx)-min(xx)>=w*.65 if w<500 else max(xx)-min(xx)>=w*.70
            assert max(yy)-min(yy)>=h*.54 if h<400 else max(yy)-min(yy)>=h*.55
        assert strikes>20 and hits>8
    print("PASS: four screen sizes; continuous two-sprite track and exact whip endpoints, only local pixels.")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("--minimize",action="store_true")
    args=parser.parse_args()
    if args.self_test:
        self_test();return 0
    import sys
    if not sys.platform.startswith("linux"):
        print("Этот вариант использует Linux X11/XWayland.");return 2
    try:
        import tkinter as tk
    except ImportError as e:
        print("Не удалось открыть панель. Нужен Tk:",e);return 2
    try:
        desktop=Desktop()
        app=Mascot(tk,desktop,args.minimize)
        app.root.mainloop()
    except (OSError,RuntimeError,tk.TclError) as e:
        print("Не удалось запустить маскота:",e);return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
