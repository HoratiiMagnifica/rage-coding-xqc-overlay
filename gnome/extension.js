import Cairo from 'cairo';
import GLib from 'gi://GLib';
import St from 'gi://St';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import {W,H,S,colors,agentName,clamp,approach,frame} from './motion.js';

const palette=Object.fromEntries(Object.entries(colors).map(([k,v])=>[k,
  [parseInt(v.slice(1,3),16)/255,parseInt(v.slice(3,5),16)/255,parseInt(v.slice(5,7),16)/255]]));
const mono=()=>GLib.get_monotonic_time()/1000000;

export default class RageMascot extends Extension{
  enable(){
    this.sprite=new St.DrawingArea({width:W*S,height:H*S,reactive:false,can_focus:false,
      track_hover:false,visible:false,accessible_name:'Пиксельный персонаж xQc'});
    Main.uiGroup.add_child(this.sprite);
    this.repaintId=this.sprite.connect('repaint',()=>this.paint());
    this.panel=new PanelMenu.Button(0,'xQc Mascot',false);
    this.panel.add_child(new St.Label({text:'xQc',style:'font-weight: bold; color: #d8ff3f; padding: 2px 6px;'}));
    this.on=new PopupMenu.PopupSwitchMenuItem('Показывать на рабочем столе',true);
    this.panel.menu.addMenuItem(this.on);
    this.panel.menu.addAction('Закрепить окно через 3 секунды',()=>this.capture());
    this.panel.menu.addAction('Автоматически выбирать окно агента',()=>this.resetTarget());
    this.panel.menu.addAction('Пробный щелчок',()=>{this.manualUntil=mono()+2.5;this.crackUntil=mono()+0.75;});
    Main.panel.addToStatusArea(this.uuid,this.panel);
    this.captureId=0;this.position=null;this.lock=null;this.positionKey=null;
    this.last=mono();this.begin=this.last;this.crackUntil=0;this.manualUntil=0;
    this.nextCrack=this.last+4;this.direction=1;this.pixels=new Map();
    this.timer=GLib.timeout_add(GLib.PRIORITY_DEFAULT,32,()=>this.tick());
    this.tick();
  }
  disable(){
    this.resetTarget();
    if(this.timer)GLib.Source.remove(this.timer);
    this.timer=0;
    if(this.sprite){
      if(this.repaintId)this.sprite.disconnect(this.repaintId);
      this.sprite.destroy();
    }
    this.sprite=null;this.repaintId=0;
    this.panel?.destroy();this.panel=null;this.on=null;this.pixels=null;
  }
  resetTarget(){
    if(this.captureId)GLib.Source.remove(this.captureId);
    this.captureId=0;this.lock=null;
  }
  capture(){
    this.resetTarget();
    this.captureId=GLib.timeout_add(GLib.PRIORITY_DEFAULT,3000,()=>{
      this.captureId=0;
      const w=global.display.focus_window;
      if(w&&!w.is_hidden()&&!w.minimized){
        const id=w.get_id();
        if(Number.isFinite(id))this.lock=id;
      }
      return GLib.SOURCE_REMOVE;
    });
  }
  target(){
    const w=global.display.focus_window;
    if(!w||w.is_hidden()||w.minimized)return null;
    if(this.lock!==null)return w.get_id()===this.lock?w:null;
    return agentName.test(w.get_wm_class()??'')||agentName.test(w.get_title()??'')?w:null;
  }
  tick(){
    const now=mono(),dt=clamp(now-this.last,.001,.05);this.last=now;
    let target=null;
    if(this.on.state&&!Main.overview.visible&&!Main.sessionMode.isLocked)
      target=this.target();
    const canDemo=this.on.state&&now<this.manualUntil&&!Main.overview.visible&&!Main.sessionMode.isLocked;
    if(!target&&!canDemo){
      this.sprite.hide();this.position=null;this.positionKey=null;
      return GLib.SOURCE_CONTINUE;
    }
    const rect=target?.get_frame_rect()??Main.layoutManager.primaryMonitor;
    const monitor=Main.layoutManager.monitors[target?.get_monitor()??Main.layoutManager.primaryIndex]??Main.layoutManager.primaryMonitor;
    if(!rect||!monitor)return GLib.SOURCE_CONTINUE;
    const key=target?.get_id()??-1, elapsed=now-this.begin;
    const fromX=Math.max(rect.x,monitor.x), fromY=Math.max(rect.y,monitor.y);
    const toX=Math.min(rect.x+rect.width,monitor.x+monitor.width), toY=Math.min(rect.y+rect.height,monitor.y+monitor.height);
    if(toX-fromX<W*S+2||toY-fromY<H*S+2){this.sprite.hide();return GLib.SOURCE_CONTINUE;}
    const v=(Math.sin(elapsed*.67)+1)*.5;
    const gx=clamp(fromX+30+v*Math.max(10,toX-fromX-160),fromX+2,toX-W*S-2);
    const gy=clamp(toY-H*S-24+Math.sin(elapsed*.7)*18,fromY+2,toY-H*S-2);
    if(key!==this.positionKey||!this.position){this.positionKey=key;this.position=[gx,gy];}
    const m=approach(this.position,[gx,gy],dt);
    if(Math.abs(m.dx)>9)this.direction=m.dx>0?1:-1;
    this.position=[m.x,m.y];
    if(now>=this.nextCrack){this.crackUntil=now+.73;this.nextCrack=now+6+8*Math.random();}
    this.pixels=frame(elapsed,m.dist,this.direction,Math.max(0,this.crackUntil-now));
    this.sprite.set_position(Math.round(m.x),Math.round(m.y));
    this.sprite.show();this.sprite.queue_repaint();
    return GLib.SOURCE_CONTINUE;
  }
  paint(){
    const cr=this.sprite.get_context();
    cr.setOperator(Cairo.Operator.CLEAR);cr.paint();cr.setOperator(Cairo.Operator.OVER);
    cr.setAntialias(Cairo.Antialias.NONE);
    for(const [index,k] of this.pixels){
      cr.setSourceRGB(...palette[k]);cr.rectangle((index%W)*S,Math.floor(index/W)*S,S,S);cr.fill();
    }
    cr.$dispose();
  }
}
