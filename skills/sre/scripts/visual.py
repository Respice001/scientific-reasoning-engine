"""Standalone SVG primitives and two layouts. All coordinates in viewBox units."""
import xml.etree.ElementTree as ET
import unicodedata as ud
from pathlib import Path
ink='#112D43'
teal='#006B61'
orange='#A24112'
slate='#455D72'
def label(s):
    if not isinstance(s,str) or not s.strip() or any(ord(c)<32 or 0xd800<=ord(c)<=0xdfff or ord(c)>=65534 and ord(c)<=65535 for c in s):
        raise ValueError('invalid label')
    return s
def element(parent,name,**kw):
    return ET.SubElement(parent,name,{k.replace('_','-'):str(v) for k,v in kw.items()})
class Canvas:
    def __init__(self,title,desc,h):
        self.h=h
        self.root=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',viewBox=f'0 0 720 {h}',width='720',height=str(h),role='img')
        element(self.root,'title').text=label(title)
        element(self.root,'desc').text=label(desc)
        self.rect(0,0,720,h,'#F6F8FA',0)
    def rect(self,x,y,w,h,color,r=16):
        element(self.root,'rect',x=x,y=y,width=w,height=h,rx=r,fill=color)
    def text(self,x,y,s,size=30,color=ink,bold=True,anchor='start',space=None):
        s=label(str(s))
        length=size*sum(1 if ud.east_asian_width(c) in 'WFA' else .66 for c in s)
        room={'middle':2*min(x,720-x),'start':720-x,'end':x}[anchor]
        if length>min(room,space if space is not None else room) or y<size or y+size*.25>self.h:
            raise ValueError('shorten or split label: '+s)
        element(self.root,'text',x=x,y=y,font_family='Noto Sans CJK JP, Yu Gothic, sans-serif',font_size=size,font_weight=700 if bold else 400,fill=color,text_anchor=anchor).text=s
    def svg(self):
        return ET.tostring(self.root,encoding='unicode')
    def save(self,path):
        data=self.svg()
        ET.fromstring(data)
        Path(path).write_text(data,encoding='utf-8')
def flow(title,steps,caption):
    if not 2<=len(steps)<=5:raise ValueError('2..5 steps')
    c=Canvas(title,' → '.join(steps)+'。'+caption,150*len(steps)+160)
    c.text(36,62,title,38)
    for i,s in enumerate(steps):
        y=96+i*150
        c.rect(34,y,652,98,'#DFEFEE')
        c.text(64,y+61,str(i+1),32,teal)
        c.text(126,y+61,s,30,space=534)
        if i:c.root.append(ET.Element('path',d=f'M356 {y-45}h8v20h10l-14 18 -14 -18h10Z',fill=teal))
    c.text(36,c.h-46,caption,28,slate,False)
    return c
def matrix(title,headers,rows,caption):
    if len(headers)!=2 or not 1<=len(rows)<=5:raise ValueError('two columns')
    c=Canvas(title,' / '.join(headers)+'。'+'。'.join(' / '.join(r) for r in rows)+'。'+caption,238+len(rows)*90)
    c.text(36,62,title,38)
    for j,h in enumerate(headers):
        x=28+340*j
        c.rect(x,94,324,70,teal if j==0 else ink)
        c.text(x+162,140,h,30,'white',True,'middle',304)
        for i,(a,b) in enumerate(rows):
            c.rect(x,172+90*i,324,82,'#E0EFEC' if j==0 else '#E4EBF3')
            c.text(x+162,224+90*i,(a,b)[j],28,ink,False,'middle',304)
    c.text(36,c.h-32,caption,28,slate,False)
    return c
