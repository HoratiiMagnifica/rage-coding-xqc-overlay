"""Portable Win32 boundary models that execute the exact production ctypes path."""
import ctypes as C
from unittest.mock import patch
from collections import defaultdict
import desktop_mascot_windows as w
import desktop_mascot_linux as s


class Fn:
    def __init__(self,body):
        self.body=body
        self.argtypes=None
        self.restype=None
    def __call__(self,*args):return self.body(*args)


class FakeLibraries:
    """Track only the Win32 calls the production backend is allowed to perform."""
    def __init__(self,pm=True,aware=1,shcore=0):
        self.history=[]
        self.flags={}
        self.buffers={}
        self.counter=0
        self.layers={}
        self.dpi_config=(pm,aware,shcore)
        self.calls=defaultdict(list)
        self.functions={}

    def __call__(self,lib,**kw):
        assert lib in ("user32","kernel32","gdi32","shcore") and kw=={"use_last_error":True}
        class Dll:
            def __getattr__(self_,name):
                if not hasattr(self,name):raise AttributeError(name)
                key=lib,name
                if key not in self.functions:
                    def f(*a):
                        self.calls[name].append(a)
                        return getattr(self,name)(*a)
                    self.functions[key]=Fn(f)
                return self.functions[key]
        return Dll()

    def new(self):
        self.counter+=1
        return self.counter

    def GetModuleHandleW(self,k):
        assert k is None
        return self.new()

    def RegisterClassW(self,ptr):
        p=ptr._obj
        assert p.instance and p.proc and not p.background and p.name.startswith("RageCodingMascot")
        self.cls=p.name;self.instance=p.instance
        return self.new()

    def UnregisterClassW(self,n,i):
        assert not self.layers and not self.buffers and (n,i)==(self.cls,self.instance)
        return 1

    def DefWindowProcW(self,*a):return 42

    def SetProcessDpiAwarenessContext(self,p):
        assert p.value==C.c_void_p(-4).value
        return self.dpi_config[0]

    def GetThreadDpiAwarenessContext(self):
        return 22

    def GetAwarenessFromDpiAwarenessContext(self,p):
        assert p==22
        return self.dpi_config[1]

    def SetProcessDpiAwareness(self,p):
        assert p==2
        return self.dpi_config[2]

    def SetProcessDPIAware(self):return 1

    def GetCursorPos(self,ptr):
        pt=ptr._obj;pt.x=-550;pt.y=520
        return 1

    def MonitorFromPoint(self,p,f):
        assert p.x==-550 and p.y==520 and f==2
        return 77

    def GetMonitorInfoW(self,monitor,p):
        assert monitor==77 and p._obj.cbSize==C.sizeof(w.MONITORINFO)
        p._obj.rcMonitor=w.RECT(-1920,200,0,1280)
        return 1

    def GetSystemMetrics(self,n):return (1920,1080)[n]

    def GetForegroundWindow(self):return 89

    def GetWindowRect(self,win,p):
        if win in self.layers:
            data=self.layers[win]
            x,y=data.get("xy",(0,0));ww,hh=data['size']
        else:
            assert win==89
            x,y,ww,hh=-980,240,512,600
        p._obj.left,p._obj.top,p._obj.right,p._obj.bottom=x,y,x+ww,y+hh
        return 1

    def GetWindowTextW(self,win,buf,z):
        assert win==89 and z>=11
        buf.value="ChatGPT Work"
        return len(buf.value)

    GetClassNameW=GetWindowTextW

    def CreateWindowExW(self,ex,cls,title,style,x,y,sx,sy,parent,menu,inst,last):
        assert ex==w.STYLE and style==w.WS_POPUP and cls==self.cls
        assert not parent and not menu and not last and inst==self.instance
        win=self.new()
        self.layers[win]={"size":(sx,sy),"shown":False}
        self.history.append(("create",win))
        return win

    def DestroyWindow(self,win):
        assert not self.layers[win]["shown"]
        del self.layers[win]
        self.history.append(("destroy",win))

    def CreateCompatibleDC(self,dc):
        assert dc is None  # never open or read a desktop DC
        return self.new()

    def DeleteDC(self,dc):return 1

    def CreateDIBSection(self,dc,p,kind,pixels,file,offset):
        cfg=p._obj.header
        assert cfg.biSize==40 and cfg.biWidth>0 and cfg.biHeight<0
        assert cfg.biPlanes==1 and cfg.biBitCount==32 and cfg.biCompression==0
        assert cfg.biSizeImage==cfg.biWidth*(-cfg.biHeight)*4
        assert kind==0 and file is None and offset==0
        backing=C.create_string_buffer(cfg.biSizeImage)
        bitmap=self.new()
        self.buffers[bitmap]=backing
        pixels._obj.value=C.addressof(backing)
        return bitmap

    def SelectObject(self,dc,b):
        if b in self.buffers:
            self.flags[dc]=b
            return 888
        assert b==888 and dc in self.flags
        del self.flags[dc]
        return 1

    def DeleteObject(self,b):
        assert b not in self.flags.values()
        del self.buffers[b]
        return 1

    def UpdateLayeredWindow(self,win,dest,point,size,dc,src,c,blend,flags):
        target=self.layers[win]
        assert flags==w.ULW_ALPHA and dest is None and c==0
        assert (point._obj.x,point._obj.y)==(int(point._obj.x),int(point._obj.y))
        assert (size._obj.cx,size._obj.cy)==target["size"]
        assert (src._obj.x,src._obj.y)==(0,0)
        b=blend._obj
        assert (b.BlendOp,b.BlendFlags,b.SourceConstantAlpha,b.AlphaFormat)==(0,0,255,1)
        data=self.buffers[self.flags[dc]].raw
        assert len(data)==size._obj.cx*size._obj.cy*4
        alpha=data[3::4]
        assert set(alpha)<={0,255} and 0 in alpha and 255 in alpha
        assert all(data[i:i+4]==b"\x00"*4 for i in range(0,len(data),4) if not data[i+3])
        target["xy"]=point._obj.x,point._obj.y
        target["pixels"]=data
        self.history.append(("paint",win))
        return 1

    def SetWindowPos(self,win,top,x,y,sx,sy,flags):
        assert top.value==C.c_void_p(-1).value and (x,y,sx,sy)==(0,0,0,0)
        assert flags&w.SWP_NOACTIVATE and self.layers[win].get("pixels")
        self.history.append(("topmost-no-activate",win))
        return 1

    def ShowWindow(self,win,flags):
        if flags==w.SW_HIDE:
            self.layers[win]["shown"]=False;self.history.append(("hide",win))
        else:
            assert flags==w.SW_SHOWNOACTIVATE and self.layers[win]["pixels"]
            self.layers[win]["shown"]=True;self.history.append(("show-no-activate",win))
        return 1


def self_test():
    assert C.sizeof(w.POINT)==8 and C.sizeof(w.RECT)==16 and C.sizeof(w.BITMAPINFOHEADER)==40 and C.sizeof(w.BLENDFUNCTION)==4
    s.self_test()
    fake=FakeLibraries()
    with patch.object(C,"WinDLL",fake,create=True):
        d=w.Desktop()
        assert d.dpi.mode=="per-monitor-v2" and d.dpi.coordinate_factor==1
        assert d.bounds==(-1920,200,0,1280) and d.size()==(1920,1080)
        assert d.pointer()==(1370,320)
        assert d.active()==89 and d.geometry(89)==(940,40,512,600) and "ChatGPT" in d.prop(89,"_NET_WM_NAME")
        assert d.api.wndproc(None,w.WM_NCHITTEST,0,0)==w.HTTRANSPARENT
        assert d.api.wndproc(None,w.WM_MOUSEACTIVATE,0,0)==w.MA_NOACTIVATE
        assert d.api.wndproc(None,w.WM_ERASEBKGND,0,0)==1
        assert d.api.wndproc(None,1234,0,0)==42
        assert w.STYLE==(0x8000000|0x80000|0x20|0x80)
        surfaces=[w.LayeredSurface(d,"test xQc"),w.LayeredSurface(d,"test Robot"),w.LayeredSurface(d,"test whip",s.FX,s.FX)]
        assert all(not q.mapped for q in surfaces)
        d.XFlush(d.d)
        t=s.ChaseLoop(*d.size())
        fx=0
        for n in range(52):
            pos0,pos1,p0,p1,d0,d1,strike=t.step(.033)
            for i,(p,direction,pos) in enumerate(((p0,d0,pos0),(p1,d1,pos1))):
                surf=surfaces[i]
                where=s.surface_origin(pos,*d.size())
                cells=s.paint(i,p,direction,t.t)
                surf.present(cells,where)
                assert fake.layers[surf.win]["xy"]==d.abs_position(where)
                x,y=next(iter(cells))
                px=int.from_bytes(fake.layers[surf.win]["pixels"][4*(x+y*s.W):4*(x+y*s.W+1)],"little")
                assert px==0xff000000|cells[x,y]
            assert surfaces[0].mapped and surfaces[1].mapped
            if strike:
                px,origin,hit=s.whip_pixels(*strike,*d.size())
                surfaces[2].present(px,origin)
                fx+=int(hit)
            else:surfaces[2].hide()
        assert fx>=4 and not surfaces[2].mapped
        for surface in surfaces:
            win=surface.win
            h=[event for event,id_ in fake.history if id_==win]
            assert h[:4]==["create","paint","topmost-no-activate","show-no-activate"]
            surface.hide()
            surface.close()
            surface.close()
        d.close()
        assert not fake.layers and not fake.buffers and not fake.flags
    for cfg,expected in [((False,2,0),"per-monitor"),((False,0,0),"per-monitor-v1"),((False,0,-1),"system-aware")]:
        with patch.object(C,"WinDLL",FakeLibraries(*cfg),create=True):
            d=w.Desktop()
            assert d.dpi.mode==expected and d.dpi.coordinate_factor==1
            d.close()
    print("PASS Windows mock: true BGRA alpha, first paint before show, no focus/input, three surfaces, hit, native cleanup, DPI/negative monitor offsets.")
