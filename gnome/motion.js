export const W=31,H=25,S=4;
export const colors={h:'#ffd46a',k:'#e5a84e',s:'#f4bc93',d:'#a06c68',q:'#211a31',
  a:'#fff4b0',v:'#ae83ff',p:'#8051d0',n:'#493974',f:'#baa6d8',w:'#ffd28b',b:'#a68bcb',r:'#6b558b',l:'#d8ff3f'};
export const agentName=/(^|[^a-z0-9])(codex|chatgpt|claude|opencode|cursor|windsurf|copilot)(?=$|[^a-z0-9])/i;
export const clamp=(n,lo,hi)=>Math.min(Math.max(lo,n),Math.max(lo,hi));
export function approach(from,to,dt){
  const dx=to[0]-from[0],dy=to[1]-from[1],d=Math.hypot(dx,dy);
  const a=d>1?Math.min(1,dt*(130+Math.min(180,d))/d):0;
  return {x:from[0]+a*dx,y:from[1]+a*dy,dist:d,dx};
}
export function frame(t, dist, sign, strike){
  const pix=new Map();
  function set(x,y,k){
    if(sign<0)x=W-1-x;
    if(x>=0&&x<W&&y>=0&&y<H&&colors[k])pix.set(y*W+x,k);
  }
  function box(x,y,w,h,k){for(let j=y;j<y+h;j++)for(let i=x;i<x+w;i++)set(i,j,k);}
  function stamp(x,y,rows){rows.forEach((row,j)=>[...row].forEach((k,i)=>set(x+i,y+j,k)));}
  function line(a,b,k){
    const dx=b[0]-a[0],dy=b[1]-a[1],n=2*Math.max(1,Math.abs(dx),Math.abs(dy));
    for(let i=0;i<=n;i++)set(Math.round(a[0]+dx*i/n),Math.round(a[1]+dy*i/n),k);
  }
  if(dist>100&&!strike){
    for(let y=8;y<21;y++)for(let x=1;x<16;x++)
      if(((x-8)/7)**2+((y-14)/6)**2<1)set(x,y,y>14?'p':'v');
    const rad=t*2.7*Math.PI*2;
    stamp(Math.round(4+3*Math.cos(rad)),Math.round(11+4*Math.sin(rad)),
      ['..hhh..','.hhskk.','hssqqs.','hsaass.','.ssss..','..dd...']);
    box(2,20,3,1,'f');set(0,20,'b');set(1,22,'b');
  }else{
    const walking=dist>12,step=walking&&(Math.floor(t*10)%2)?1:0, y=3-step;
    stamp(0,y,['....hhh.....','..hhhhhh....','.hhkhhhhhh..','hhhhhhhhhh..',
      'khkssssshh..','kkssqqqqss..','.kssqaaqss..','.sssssssds..','..ssssdds...','...ssss.....']);
    box(3,y+9,9,7,'p');box(4,y+9,6,6,'v');box(6,y+10,1,5,'f');
    box(2,y+11,3,4,'n');box(11,y+10,strike?4:2,2,'v');box(strike?14:12,y+10,2,2,'s');
    box(4-step,y+16,3,3,'n');box(3-step*2,y+18,5,2,'f');box(8+step,y+15+step,3,4,'q');box(8+step*2,y+18,5,2,'b');
    if(strike){
      const tip=strike>.42?11:13, p=[[15,y+10],[18,9],[20,6],[23,6],[25,8],[26,tip]];
      for(let j=1;j<p.length;j++)line(p[j-1],p[j],'w');
      stamp(21,tip-1,['....l....','....r....','..rrrrr..','.rrqqqrr.','.rqlqlqr.','.rrqqqrr.','..rrrrr..','...b.b...']);
      if(strike>.35)for(const [a,b] of [[25,4],[24,7],[27,6],[28,8],[28,4],[25,5]])set(a,b,'l');
    }
  }
  return pix;
}
