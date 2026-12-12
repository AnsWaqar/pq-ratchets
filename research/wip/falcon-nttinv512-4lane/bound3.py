import numpy as np, math
exec(open('tables.py').read())
def tile(V,t):
    dw=t//4; out=list(V)
    for ti,w0 in enumerate(range(0,128,4*dw)):
        k1,k2,k3,k4,kC=TILES[t][ti]
        for o in range(dw):
            A,B,C,D=[V[w0+o+k*dw] for k in range(4)]
            P,X,R,Y=A+B,A-B,C+D,C-D
            out[w0+o]=P+R; out[w0+o+2*dw]=(P-R)*kC; out[w0+o+dw]=X*k1+Y*k2; out[w0+o+3*dw]=X*k3-Y*k4
    return out
def r8(V):
    out=list(V); k1,k2,k3,k4,kC=TILES[64][0]; l1,l2,l3,l4,lC=TILES[64][1]
    for o in range(16):
        A,B,C,D=[V[o+16*k] for k in range(4)]; E,F,G,H=[V[64+o+16*k] for k in range(4)]
        P1,X1,R1,Y1=A+B,A-B,C+D,C-D; P2,X2,R2,Y2=E+F,E-F,G+H,G-H
        # low: NINV*(U+V), high: CHI*(U-V)
        S1,S2=P1+R1,P2+R2; D1,D2=P1-R1,P2-R2
        out[o]      =(S1+S2)*NINV
        out[o+64]   =(S1-S2)*CHI
        out[o+32]   =D1*(kC*NINV%Q)+D2*(lC*NINV%Q)
        out[o+96]   =D1*(kC*CHI%Q)-D2*(lC*CHI%Q)
        out[o+16]   =X1*(k1*NINV%Q)+Y1*(k2*NINV%Q)+X2*(l1*NINV%Q)+Y2*(l2*NINV%Q)
        out[o+80]   =X1*(k1*CHI%Q)+Y1*(k2*CHI%Q)-X2*(l1*CHI%Q)-Y2*(l2*CHI%Q)
        out[o+48]   =X1*(k3*NINV%Q)-Y1*(k4*NINV%Q)+X2*(l3*NINV%Q)-Y2*(l4*NINV%Q)
        out[o+112]  =X1*(k3*CHI%Q)-Y1*(k4*CHI%Q)-X2*(l3*CHI%Q)+Y2*(l4*CHI%Q)
    return out
def bnd(V,lo,hi):
    m=0
    for v in V:
        pos=sum(c for c in v if c>0); neg=sum(c for c in v if c<0); m=max(m,abs(pos*hi+neg*lo),abs(pos*lo+neg*hi))
    return math.log2(m)
V=[np.zeros(128,dtype=object) for _ in range(128)]
for w in range(128): V[w][w]=1
V=tile(V,4); print('s1',bnd(V,0,4*Q)); V=tile(V,16); print('s2',bnd(V,0,4*Q)); V=r8(V); print('final',bnd(V,0,4*Q))
# verify math: compare with model via linear map on random input words
