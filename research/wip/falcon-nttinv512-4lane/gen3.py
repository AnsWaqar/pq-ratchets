import sys
sys.path.insert(0,'/home/claude/core'); from asm import Asm
from sched import compile_ssa
exec(open('tables.py').read())
def lanes(v,n=4,w=64): return sum(v<<(w*i) for i in range(n))
Q2W=lanes(2*Q,8,32); QW=lanes(Q,8,32); K3W=lanes(2*Q*C0,8,32); ME=lanes(0xffff,8,32)
BIAS=lanes(Q<<48); M64=(1<<64)-1
M7=lanes(0x7fff,16,16); B4=lanes(0x8000-Q,16,16); M8=lanes(0x8000,16,16)
MW=16; OUT=0x1120
TL=TILES[64][0]; TH=TILES[64][1]
R8=[x*NINV%Q for x in TL]+[x*NINV%Q for x in TH]+[x*CHI%Q for x in TL]+[x*CHI%Q for x in TH]
a=Asm(); marks={}
def size(): return sum(len(v) if k=='b' else (3 if k=='ref' else 0) for k,v in a.items)
def mark(n): marks[n]=size()
class SSA:
    def __init__(s): s.ops=[]; s.k=0
    def _(s,op,args,name=None):
        s.k+=1; o=name or f'%{s.k}'; s.ops.append((o,op,args)); return o
    def add(s,x,y,n=None): return s._('ADD',[x,y],n)
    def sub(s,x,y,n=None): return s._('SUB',[x,y],n)
    def mul(s,x,y,n=None): return s._('MUL',[x,y],n)
    def band(s,x,y,n=None): return s._('AND',[x,y],n)
    def bor(s,x,y,n=None): return s._('OR',[x,y],n)
    def shr(s,x,sh,n=None): return s._('SHR',[sh,x],n)
    def shl(s,x,sh,n=None): return s._('SHL',[sh,x],n)
    def mload(s,p,n=None): return s._('MLOAD',[p],n)
    def cdl(s,p,n=None): return s._('CALLDATALOAD',[p],n)
    def mstore(s,p,v): s.ops.append((None,'MSTORE',[p,v]))
    def mmf(s,xf,z,op='MULMOD'):
        qq=s._('PUSHC',[Q])
        if op=='MULMOD':
            if isinstance(z,tuple): zz=s.shr(z[0],z[1]) if z[1] else s._('DUPV',[z[0]])
            else: zz=s._('DUPV',[z]) if isinstance(z,str) else s._('PUSHC',[z])
            x=xf(); return s._('MULMOD',[x,zz,qq])
        x=xf(); return s._('MOD',[x,qq])
    def emit(s,live=(),floor=0): compile_ssa(a,s.ops,live_out=live,floor=floor)
def arrange(target):
    n=len(target); assert sorted(map(str,a.st[-n:]))==sorted(map(str,target)),(a.st[-n:],target)
    for i in range(n):
        want=target[i]; pos=len(a.st)-n+i
        if a.st[pos]==want: continue
        cur=a.st.index(want,len(a.st)-n)
        if cur!=len(a.st)-1: a.swap(len(a.st)-1-cur)
        a.swap(len(a.st)-1-pos)
def tile_ssa(S,A,B,C,D,k):   # returns outputs (A'',B'',C'',D'')
    k1,k2,k3,k4,kC=k
    P=S.add(A,B); X=S.sub(A,B); R=S.add(C,D); Y=S.sub(C,D)
    o0=S.add(P,R); o2=S.mul(S.sub(P,R),kC)
    o1=S.add(S.mul(X,k1),S.mul(Y,k2)); o3=S.sub(S.mul(X,k3),S.mul(Y,k4))
    return o0,o1,o2,o3
# ---- dispatcher
a.push(0x404); a.op('CALLDATASIZE'); a.op('LT'); a.push(0); a.op('CALLDATALOAD'); a.push(0xe0); a.op('SHR')
a.push(0xd477f5cb); a.op('XOR'); a.op('OR'); a.pushlab('rev'); a.op('JUMPI')
mark('ingest')
a.push(0,'sent')
BN=['kC','k4','k3','k2','k1']+[f'V_{r}' for r in (3,2,1,0)]+['off']
def enc(zs):   # zs[0] used unshifted, zs[i] via >>16i
    t=[0]*len(zs); t[-1]=zs[-1]; hi=zs[-1]
    for i in range(len(zs)-2,-1,-1):
        t[i]=(zs[i]-(1<<16)*hi)%Q; hi=t[i]+(1<<16)*hi
    v=sum(t[i]<<(16*i) for i in range(len(zs)))
    for i in range(len(zs)): assert (v>>(16*i))%Q==zs[i]%Q
    return v
for k in reversed(range(32)):
    k1,k2,k3,k4,kC=TILES[4][k]
    for n,v in zip(BN[:5],(kC,k4,k3,k2,k1)): a.push(v,n)
    for r in (3,2,1,0):
        z1,z3,z13=ing(4*k+r); a.push(enc([z1,z3,z13]),f'V_{r}')
    a.push(4+32*k,'off')
blk=list(a.st)
a.label('ing')
S=SSA()
X=S.cdl('off'); ma=S.shl('off',2)
S.mstore(OUT,S.bor(S.mload(OUT),S.bor(X,S.add(S.band(X,M7),B4))))
O=S.band(S.shr(X,16),ME); E=S.band(X,ME)
Sw=S.add(E,O); D=S.sub(S.add(E,QW),O)
Ss=S.shr(Sw,32); e0w=S.add(Sw,Ss); U2w=S.sub(S.add(Sw,Q2W),Ss)
CD=S.mul(S.shr(D,32),C0); U1w=S.add(D,CD); U3w=S.sub(S.add(D,K3W),CD)
Ws=[]
for r in range(4):
    def ext(w,mask): return S.band(S.shr(w,64*r) if r else w, mask)
    W=ext(e0w,0xffff)
    for w,z,sft in ((U1w,(f'V_{r}',0),64),(U2w,(f'V_{r}',16),128),(U3w,(f'V_{r}',32),192)):
        W=S.add(W,S.shl(S.mmf(lambda: ext(w,0xffffffff),z),sft))
    Ws.append(W)
outs=tile_ssa(S,*Ws,('k1','k2','k3','k4','kC'))
for r,o in enumerate(outs): S.mstore(S.add(ma,32*r) if r else ma, o)
S.emit(floor=len(blk)-10,live=blk[-10:])
assert a.st==blk,a.st[-5:]
for _ in range(10): a.op('POP')
a.dupi(0,'c'); a.pushlab('ing'); a.op('JUMPI')
a.setstack(['sent']); a.op('POP'); a.push(OUT); a.op('MLOAD'); a.push(M8); a.op('AND'); a.pushlab('rev'); a.op('JUMPI')
assert a.st==[],a.st
mark('stage2')
a.push(0,'sent')
for ti,w0 in reversed(list(enumerate(range(0,128,16)))):
    k1,k2,k3,k4,kC=TILES[16][ti]
    for n,v in (('kC',kC),('k4',k4),('k3',k3),('k2',k2),('k1',k1),('pa',MW+32*w0+32*3)): a.push(v,n)
tblk=list(a.st)
a.label('t2'); a.label('t2i')
S=SSA()
pB=S.add('pa',128); pC=S.add('pa',256); pD=S.add('pa',384)
outs=tile_ssa(S,S.mload('pa'),S.mload(pB),S.mload(pC),S.mload(pD),('k1','k2','k3','k4','kC'))
S.mstore('pa',outs[0]); S.mstore(pB,outs[1]); S.mstore(pC,outs[2]); S.mstore(pD,outs[3])
pan=S.sub('pa',32,'pa_n'); cond=S.band(S.add(pan,32-MW),127,'cond')
S.emit(live=['kC','k4','k3','k2','k1','pa_n','cond'],floor=len(tblk)-6)
arrange(['kC','k4','k3','k2','k1','pa_n','cond']); a.st[-2]='pa'
a.pushlab('t2i'); a.op('JUMPI')
assert a.st==tblk
for _ in range(6): a.op('POP')
a.dupi(0,'c'); a.pushlab('t2'); a.op('JUMPI'); a.setstack(['sent']); a.op('POP')
mark('stage3')
n1,n2,n3,n4,nC,m1,m2,m3,m4,mC,h1,h2,h3,h4,hC,g1,g2,g3,g4,gC=R8
a.push(MW+32*15,'pa')
a.label('t3')
S=SSA()
ad=[S.add('pa',512*k) if k else 'pa' for k in range(8)]
A,B,C,D,E,F,G,H=[S.mload(p) for p in ad]
P1=S.add(A,B); X1=S.sub(A,B); R1=S.add(C,D); Y1=S.sub(C,D)
P2=S.add(E,F); X2=S.sub(E,F); R2=S.add(G,H); Y2=S.sub(G,H)
S1=S.add(P1,R1); S2=S.add(P2,R2); D1=S.sub(P1,R1); D2=S.sub(P2,R2)
res={}
res[0]=S.mul(S.add(S1,S2),NINV); res[4]=S.mul(S.sub(S1,S2),CHI)
res[2]=S.add(S.mul(D1,nC),S.mul(D2,mC)); res[6]=S.sub(S.mul(D1,hC),S.mul(D2,gC))
res[1]=S.add(S.add(S.mul(X1,n1),S.mul(Y1,n2)),S.add(S.mul(X2,m1),S.mul(Y2,m2)))
res[5]=S.sub(S.add(S.mul(X1,h1),S.mul(Y1,h2)),S.add(S.mul(X2,g1),S.mul(Y2,g2)))
res[3]=S.add(S.sub(S.mul(X1,n3),S.mul(Y1,n4)),S.sub(S.mul(X2,m3),S.mul(Y2,m4)))
res[7]=S.sub(S.sub(S.mul(X1,h3),S.mul(Y1,h4)),S.sub(S.mul(X2,g3),S.mul(Y2,g4)))
for k in range(8): S.mstore(S.add('pa',512*k) if k else 'pa', res[k])
pan=S.sub('pa',32,'pa_n'); cond=S._('LT',[pan,MW+32*16],'cond')
S.emit(live=['pa_n','cond'])
arrange(['pa_n','cond']); a.st[-2]='pa'
a.pushlab('t3'); a.op('JUMPI'); a.op('POP')
assert a.st==[],a.st
mark('egress')
a.push(MW+128*31,'pu'); a.push(OUT+32*31,'po')
a.label('eg')
S=SSA()
for wo in range(4):
    x=S.add(S.mload(S.add('pu',32*wo) if wo else 'pu'),BIAS)
    acc=None
    for l in (3,2,1,0):
        if acc is not None: acc=S.shl(acc,16)
        vf=(lambda: S.band(x,M64)) if l==0 else ((lambda l=l: S.band(S.shr(x,64*l),M64)) if l<3 else (lambda: S.shr(x,192)))
        o=S.mmf(vf,None,op='MOD')
        acc=o if acc is None else S.add(acc,o)
    S.mstore(S.sub('po',8*wo) if wo else 'po', acc)
pun=S.sub('pu',128,'pu_n'); pon=S.sub('po',32,'po_n'); cond=S._('LT',[pun,MW+4096],'cond')
S.emit(live=['pu_n','po_n','cond'])
arrange(['pu_n','po_n','cond']); a.st[-3]='pu'; a.st[-2]='po'
a.pushlab('eg'); a.op('JUMPI'); a.op('POP'); a.op('POP')
assert a.st==[],a.st
a.push(1024); a.push(OUT); a.op('RETURN')
a.label('rev'); a.push(0); a.push(0); a.op('REVERT')
mark('end')
code,pos=a.assemble()
open('inv4.hex','w').write(code.hex())
import json; print(json.dumps(marks)); print('size',len(code))
