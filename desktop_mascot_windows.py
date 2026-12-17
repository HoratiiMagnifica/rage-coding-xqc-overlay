#!/usr/bin/env python3
"""Rage Coding v3.3 · native Windows layered windows, optional Tk controls."""
from __future__ import annotations

import argparse
import ctypes as C
import os
import struct
import sys
import desktop_mascot_linux as shared

PTR=C.c_void_p
INT=C.c_int32
DWORD=C.c_uint32
WORD=C.c_uint16
BYTE=C.c_uint8
WPARAM=C.c_size_t
LPARAM=C.c_ssize_t
LRESULT=C.c_ssize_t
P=C.POINTER
CALLBACK=getattr(C,"WINFUNCTYPE",C.CFUNCTYPE)(LRESULT,PTR,DWORD,WPARAM,LPARAM)

WS_POPUP=0x80000000
WS_EX_TRANSPARENT=0x00000020
WS_EX_TOOLWINDOW=0x00000080
WS_EX_LAYERED=0x00080000
WS_EX_NOACTIVATE=0x08000000
STYLE=WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW
ULW_ALPHA=2
AC_SRC_ALPHA=1
SW_SHOWNOACTIVATE=4
SW_HIDE=0
SWP_NOSIZE=0x0001
SWP_NOMOVE=0x0002
SWP_NOACTIVATE=0x0010
SWP_NOOWNERZORDER=0x0200
HWND_TOPMOST=PTR(-1)
WM_NCHITTEST=0x0084
WM_MOUSEACTIVATE=0x0021
WM_ERASEBKGND=0x0014
HTTRANSPARENT=-1
MA_NOACTIVATE=3


class POINT(C.Structure):
    _fields_=[("x",INT),("y",INT)]


class SIZE(C.Structure):
    _fields_=[("cx",INT),("cy",INT)]


class RECT(C.Structure):
    _fields_=[("left",INT),("top",INT),("right",INT),("bottom",INT)]


class MONITORINFO(C.Structure):
    _fields_=[("cbSize",DWORD),("rcMonitor",RECT),("rcWork",RECT),("dwFlags",DWORD)]


class WNDCLASS(C.Structure):
    _fields_=[("style",DWORD),("proc",CALLBACK),("cbClsExtra",INT),("cbWndExtra",INT),
              ("instance",PTR),("icon",PTR),("cursor",PTR),("background",PTR),
              ("menu",C.c_wchar_p),("name",C.c_wchar_p)]


class BITMAPINFOHEADER(C.Structure):
    _fields_=[("biSize",DWORD),("biWidth",INT),("biHeight",INT),("biPlanes",WORD),
              ("biBitCount",WORD),("biCompression",DWORD),("biSizeImage",DWORD),
              ("biXPelsPerMeter",INT),("biYPelsPerMeter",INT),("biClrUsed",DWORD),("biClrImportant",DWORD)]


class BITMAPINFO(C.Structure):
    _fields_=[("header",BITMAPINFOHEADER),("colors",DWORD*1)]


class BLENDFUNCTION(C.Structure):
    _fields_=[("BlendOp",BYTE),("BlendFlags",BYTE),("SourceConstantAlpha",BYTE),("AlphaFormat",BYTE)]


def css_buffer(cells,w,h,cache):
    """Top-down premultiplied BGRA, exact transparent zero outside the sprite."""
    data=bytearray(w*h*4)
    for x,y,n,_hh,color in shared.spans(cells):
        if not (0<=x<x+n<=w and 0<=y<h):
            raise ValueError("Sprite outside its layered buffer.")
        if color not in cache:
            cache[color]=struct.pack("<I",0xff000000|color)
        start=4*(y*w+x)
        data[start:start+4*n]=cache[color]*n
    return data


class Dpi:
    def __init__(self,mode,coordinate_factor=1):
        self.mode=mode
        self.coordinate_factor=coordinate_factor


class Native:
    """Only our windows and their private DIBs are drawn/read by this class."""
    def __init__(self):
        dll=C.WinDLL
        self.u=dll("user32",use_last_error=True)
        self.g=dll("gdi32",use_last_error=True)
        self.k=dll("kernel32",use_last_error=True)
        def bind(l,name,ret,*args):
            f=getattr(l,name);f.restype=ret;f.argtypes=args
        for row in [
          ("RegisterClassW",WORD,P(WNDCLASS)),("UnregisterClassW",INT,C.c_wchar_p,PTR),
          ("CreateWindowExW",PTR,DWORD,C.c_wchar_p,C.c_wchar_p,DWORD,INT,INT,INT,INT,PTR,PTR,PTR,PTR),
          ("DestroyWindow",INT,PTR),("DefWindowProcW",LRESULT,PTR,DWORD,WPARAM,LPARAM),
          ("UpdateLayeredWindow",INT,PTR,PTR,P(POINT),P(SIZE),PTR,P(POINT),DWORD,P(BLENDFUNCTION),DWORD),
          ("SetWindowPos",INT,PTR,PTR,INT,INT,INT,INT,DWORD),("ShowWindow",INT,PTR,INT),
          ("GetCursorPos",INT,P(POINT)),("MonitorFromPoint",PTR,POINT,DWORD),("GetMonitorInfoW",INT,PTR,P(MONITORINFO)),
          ("GetSystemMetrics",INT,INT),("GetForegroundWindow",PTR),("GetWindowRect",INT,PTR,P(RECT)),
          ("GetWindowTextW",INT,PTR,C.c_wchar_p,INT),("GetClassNameW",INT,PTR,C.c_wchar_p,INT)
        ]:bind(self.u,*row)
        for row in [
          ("CreateCompatibleDC",PTR,PTR),("DeleteDC",INT,PTR),
          ("CreateDIBSection",PTR,PTR,P(BITMAPINFO),DWORD,P(PTR),PTR,DWORD),
          ("SelectObject",PTR,PTR,PTR),("DeleteObject",INT,PTR)
        ]:bind(self.g,*row)
        bind(self.k,"GetModuleHandleW",PTR,C.c_wchar_p)
        self.inst=self.k.GetModuleHandleW(None)
        self.name=f"RageCodingMascotV33_{os.getpid()}_{id(self):x}"
        self.handler=CALLBACK(self.wndproc)
        wc=WNDCLASS();wc.proc=self.handler;wc.instance=self.inst;wc.name=self.name
        self.atom=self.u.RegisterClassW(C.byref(wc))
        if not self.atom:self.fail("RegisterClassW")

    def fail(self,what):
        raise OSError(C.get_last_error(),f"{what} не выполнен")

    def wndproc(self,hwnd,msg,wp,lp):
        if msg==WM_NCHITTEST:return HTTRANSPARENT
        if msg==WM_MOUSEACTIVATE:return MA_NOACTIVATE
        if msg==WM_ERASEBKGND:return 1
        return self.u.DefWindowProcW(hwnd,msg,wp,lp)

    def dpi(self):
        # Must run before Tk creates any HWND. Keep DPI fallback behavior explicit.
        try:
            f=self.u.SetProcessDpiAwarenessContext;f.argtypes=[PTR];f.restype=INT
            if f(PTR(-4)):
                return Dpi("per-monitor-v2")
            getctx=self.u.GetThreadDpiAwarenessContext;getctx.argtypes=[];getctx.restype=PTR
            inspect=self.u.GetAwarenessFromDpiAwarenessContext;inspect.argtypes=[PTR];inspect.restype=INT
            if inspect(getctx())==2:
                return Dpi("per-monitor")
        except AttributeError:
            pass
        try:
            f=C.WinDLL("shcore",use_last_error=True).SetProcessDpiAwareness
            f.argtypes=[INT];f.restype=INT
            if f(2)==0:return Dpi("per-monitor-v1")
        except (AttributeError,OSError):
            pass
        try:
            f=self.u.SetProcessDPIAware;f.argtypes=[];f.restype=INT
            if f():return Dpi("system-aware")
        except AttributeError:
            pass
        # APIs continue using their current coordinate space with no hand scaling.
        return Dpi("existing/default")

    def active_monitor(self):
        p=POINT();self.u.GetCursorPos(C.byref(p))
        m=self.u.MonitorFromPoint(p,2)  # MONITOR_DEFAULTTONEAREST
        info=MONITORINFO();info.cbSize=C.sizeof(info)
        if m and self.u.GetMonitorInfoW(m,C.byref(info)):
            r=info.rcMonitor
            return r.left,r.top,r.right,r.bottom
        return 0,0,self.u.GetSystemMetrics(0),self.u.GetSystemMetrics(1)

    def pointer(self):
        p=POINT()
        return (p.x,p.y) if self.u.GetCursorPos(C.byref(p)) else None

    def active(self):
        return self.u.GetForegroundWindow()

    def prop(self,w,key):
        if not w:return None
        b=C.create_unicode_buffer(300)
        n=self.u.GetClassNameW(w,b,300) if key=="WM_CLASS" else self.u.GetWindowTextW(w,b,300)
        return b.value if n else None

    def geometry(self,w):
        r=RECT()
        if w and self.u.GetWindowRect(w,C.byref(r)):
            return r.left,r.top,r.right-r.left,r.bottom-r.top

    def window(self,name,w,h):
        # WS_VISIBLE is deliberately absent. No WM paint creates a white frame.
        uid=self.u.CreateWindowExW(STYLE,self.name,name,WS_POPUP,0,0,w,h,None,None,self.inst,None)
        if not uid:self.fail("CreateWindowExW")
        return uid

    def dib(self,w,h):
        dc=self.g.CreateCompatibleDC(None)
        if not dc:self.fail("CreateCompatibleDC")
        bitmap=None
        try:
            hinfo=BITMAPINFOHEADER(C.sizeof(BITMAPINFOHEADER),w,-h,1,32,0,w*h*4,0,0,0,0)
            info=BITMAPINFO();info.header=hinfo
            pixels=PTR()
            bitmap=self.g.CreateDIBSection(dc,C.byref(info),0,C.byref(pixels),None,0)
            if not bitmap or not pixels:self.fail("CreateDIBSection")
            old=self.g.SelectObject(dc,bitmap)
            if not old or old==C.c_void_p(-1).value:self.fail("SelectObject")
            return dc,bitmap,old,pixels
        except BaseException:
            if bitmap:self.g.DeleteObject(bitmap)
            self.g.DeleteDC(dc)
            raise

    def update(self,win,resource,xy,data,w,h):
        dc,_bitmap,_old,pixels=resource
        buf=(BYTE*len(data)).from_buffer(data)
        C.memmove(pixels,buf,len(data))
        here=POINT(*xy);src=POINT(0,0);size=SIZE(w,h)
        blend=BLENDFUNCTION(0,0,255,AC_SRC_ALPHA)
        # hdcDst=NULL: use default palette, not the desktop pixels.
        if not self.u.UpdateLayeredWindow(win,None,C.byref(here),C.byref(size),dc,C.byref(src),0,C.byref(blend),ULW_ALPHA):
            self.fail("UpdateLayeredWindow")

    def show(self,win):
        flags=SWP_NOSIZE|SWP_NOMOVE|SWP_NOACTIVATE|SWP_NOOWNERZORDER
        if not self.u.SetWindowPos(win,HWND_TOPMOST,0,0,0,0,flags):
            self.fail("SetWindowPos")
        self.u.ShowWindow(win,SW_SHOWNOACTIVATE)

    def hide(self,win):self.u.ShowWindow(win,SW_HIDE)

    def release(self,win,resource):
        if resource:
            dc,bitmap,old,_pixels=resource
            self.g.SelectObject(dc,old)
            self.g.DeleteObject(bitmap)
            self.g.DeleteDC(dc)
        self.u.DestroyWindow(win)

    def close(self):
        if self.atom:
            self.u.UnregisterClassW(self.name,self.inst)
            self.atom=0


class Desktop:
    def __init__(self,api=None):
        self.api=Native() if api is None else api
        self.dpi=self.api.dpi()
        self.bounds=self.api.active_monitor()
        self.x=self  # compatibility shim for the pure shared Mascot controller
        self.d=None

    def XFlush(self,_d):pass

    def size(self):
        a,b,c,d=self.bounds
        return c-a,d-b

    def abs_position(self,where):
        return where[0]+self.bounds[0],where[1]+self.bounds[1]

    def pointer(self):
        p=self.api.pointer()
        if p:return p[0]-self.bounds[0],p[1]-self.bounds[1]

    def geometry(self,win):
        g=self.api.geometry(win)
        if g:return g[0]-self.bounds[0],g[1]-self.bounds[1],g[2],g[3]

    def active(self):return self.api.active()
    def prop(self,win,key):return self.api.prop(win,key)
    def close(self):self.api.close()


class LayeredSurface:
    def __init__(self,desktop,name,width=shared.W,height=shared.H):
        self.desktop=desktop
        self.w,self.h=width,height
        self.cache={}
        self.win=desktop.api.window(name,width,height)
        try:
            self.resource=desktop.api.dib(width,height)
        except BaseException:
            desktop.api.release(self.win,None)
            raise
        self.mapped=False
        self.closed=False

    def present(self,cells,xy):
        if not cells:self.hide();return
        data=css_buffer(cells,self.w,self.h,self.cache)
        self.desktop.api.update(self.win,self.resource,self.desktop.abs_position(xy),data,self.w,self.h)
        if not self.mapped:
            self.desktop.api.show(self.win)
            self.mapped=True

    def hide(self):
        if self.mapped:
            self.desktop.api.hide(self.win)
            self.mapped=False

    def close(self):
        if self.closed:return
        self.hide()
        self.desktop.api.release(self.win,self.resource)
        self.closed=True


class Mascot(shared.Mascot):
    def capture_now(self):
        self.capture_timer=None
        win=self.desktop.active()
        if win and win not in (*self.wins,self.fx_win) and win!=self.root.winfo_id():
            self.lock=win;self.target_check=0;self.mode.set("auto")
            self.hint.set("Окно закреплено. «За курсором» сбрасывает выбор.")
        else:
            self.hint.set("Не удалось выбрать активное окно Windows.")


def native_smoke():
    """Win32 calls on hidden private windows; no focus, screen reads or UI test."""
    desk=Desktop();api=desk.api
    if C.sizeof(PTR)==8:
        get_long=api.u.GetWindowLongPtrW
        get_long.restype=LPARAM
    else:
        get_long=api.u.GetWindowLongW
        get_long.restype=INT
    get_long.argtypes=[PTR,INT]
    visible=api.u.IsWindowVisible;visible.restype=INT;visible.argtypes=[PTR]
    hi=[]
    try:
        for index,name in enumerate(("Smoke xQc","Smoke Robot","Smoke Whip")):
            n=shared.FX if index==2 else shared.W
            s=LayeredSurface(desk,name,n,n);hi.append(s)
            ex=get_long(s.win,-20)&0xffffffff
            style=get_long(s.win,-16)&0xffffffff
            assert ex&STYLE==STYLE and style&WS_POPUP==WS_POPUP
            assert not visible(s.win)
            xy=desk.abs_position((24+18*index,33+11*index))
            test_cells={(i+n//4,n//4):0xeab577 for i in range(n//4)}
            api.update(s.win,s.resource,xy,css_buffer(test_cells,n,n,{}),n,n)
            assert api.geometry(s.win)==(*xy,n,n)
            assert not visible(s.win)
        print(f"PASS native Win32 hidden smoke: layered styles, three BGRA DIB uploads, monitor-relative positions, DPI {desk.dpi.mode}.")
    finally:
        for s in hi:s.close()
        desk.close()
    return 0


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("--minimize",action="store_true")
    parser.add_argument("--native-smoke",action="store_true",help="test native Win32 on hidden windows")
    args=parser.parse_args()
    if args.self_test:
        from test_windows import self_test
        self_test()
        return 0
    if sys.platform!="win32":
        print("Для этого запуска нужен Windows 10 или 11.");return 2
    if args.native_smoke:return native_smoke()
    try:
        import tkinter as tk
    except ImportError as e:
        print("Не удалось открыть панель. Нужен Tk:",e);return 2
    desktop=None
    try:
        desktop=Desktop()
        shared.Surface=LayeredSurface
        app=Mascot(tk,desktop,args.minimize)
        app.root.mainloop()
    except (OSError,ValueError,RuntimeError,tk.TclError) as e:
        if desktop:desktop.close()
        print("Не удалось запустить маскота:",e);return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
