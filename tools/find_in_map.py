"""Find rooms in a Celeste map .bin whose elements mention any of the given words (for test teleports).

usage: find_in_map.py <Content/Maps/X.bin> word [word ...]
   e.g. find_in_map.py .../2-OldSite.bin theo payphone   ->  "lvl_end_2 npc {npc: theo_02_campfire}"
Teleport with DebugRC: http://localhost:32270/tp?area=Celeste/2-OldSite&side=A&level=end_2 (drop the lvl_ prefix).
"""
import struct,sys
b=open(sys.argv[1],'rb').read(); p=0
def u8():
    global p; v=b[p]; p+=1; return v
def i16():
    global p; v=struct.unpack_from('<h',b,p)[0]; p+=2; return v
def i32():
    global p; v=struct.unpack_from('<i',b,p)[0]; p+=4; return v
def f32():
    global p; v=struct.unpack_from('<f',b,p)[0]; p+=4; return v
def s():
    global p; n=sh=0
    while True:
        c=b[p]; p+=1; n|=(c&0x7f)<<sh; sh+=7
        if not c&0x80: break
    v=b[p:p+n].decode('utf-8','replace'); p+=n; return v
s(); s()
look=[s() for _ in range(i16())]
def walk(path,room):
    name=look[i16()]; attrs={}
    for _ in range(u8()):
        k=look[i16()]; t=u8()
        if t==0: v=bool(u8())
        elif t==1: v=u8()
        elif t==2: v=i16()
        elif t==3: v=i32()
        elif t==4: v=f32()
        elif t==5: v=look[i16()]
        elif t==6: v=s()
        elif t==7:
            n=i16(); v='<rle>'; globals()['p']+=n
        attrs[k]=v
    if name=='level': room=attrs.get('name')
    txt=' '.join(str(v) for v in attrs.values()).lower()
    if any(w in (name+' '+txt).lower() for w in sys.argv[2:]): print(room,name,{k:v for k,v in attrs.items() if k not in('width','height','id','originX','originY')})
    for _ in range(i16()): walk(path+[name],room)
walk([],None)
