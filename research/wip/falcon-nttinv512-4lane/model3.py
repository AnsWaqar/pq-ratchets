import random
exec(open('tables.py').read())
M=(1<<256)-1; T=1<<64; M64=T-1
def lanes(c): return sum(c[i]<<(64*i) for i in range(4))
BIAS=lanes([Q<<48]*4)
TL=TILES[64][0]; TH=TILES[64][1]
R8=[x*NINV%Q for x in TL]+[x*NINV%Q for x in TH]+[x*CHI%Q for x in TL]+[x*CHI%Q for x in TH]
def model(a):
    W=[0]*128
    for m in range(128):
        A,B,C,D=a[4*m:4*m+4]; z1,z3,z13=ing(m)
        P,R=A+B,C+D; X,Y=A-B+Q,C-D+Q
        W[m]=lanes([P+R,(X+C0*Y)*z1%Q,(P-R+2*Q)*z3%Q,(X+2*Q*C0-C0*Y)*z13%Q])
    for t in (4,16):
        dw=t//4
        for ti,w0 in enumerate(range(0,128,4*dw)):
            k1,k2,k3,k4,kC=TILES[t][ti]
            for o in range(dw):
                A,B,C,D=[W[w0+o+k*dw] for k in range(4)]
                P,X,R,Y=(A+B)&M,(A-B)&M,(C+D)&M,(C-D)&M
                W[w0+o]=(P+R)&M; W[w0+o+2*dw]=((P-R)*kC)&M
                W[w0+o+dw]=(X*k1+Y*k2)&M; W[w0+o+3*dw]=(X*k3-Y*k4)&M
    n1,n2,n3,n4,nC,m1,m2,m3,m4,mC,h1,h2,h3,h4,hC,g1,g2,g3,g4,gC=R8
    for o in range(16):
        A,B,C,D=[W[o+16*k] for k in range(4)]; E,F,G,H=[W[64+o+16*k] for k in range(4)]
        P1,X1,R1,Y1=A+B,A-B,C+D,C-D; P2,X2,R2,Y2=E+F,E-F,G+H,G-H
        S1,S2=P1+R1,P2+R2; D1,D2=P1-R1,P2-R2
        W[o]=((S1+S2)*NINV)&M; W[o+64]=((S1-S2)*CHI)&M
        W[o+32]=(D1*nC+D2*mC)&M; W[o+96]=(D1*hC-D2*gC)&M
        W[o+16]=(X1*n1+Y1*n2+X2*m1+Y2*m2)&M; W[o+80]=(X1*h1+Y1*h2-X2*g1-Y2*g2)&M
        W[o+48]=(X1*n3-Y1*n4+X2*m3-Y2*m4)&M; W[o+112]=(X1*h3-Y1*h4-X2*g3+Y2*g4)&M
    out=[0]*512
    for w in range(128):
        x=(W[w]+BIAS)&M
        for l in range(4):
            v=(x>>(64*l))&M64; assert v<(1<<63); out[4*w+l]=v%Q
    return out
if __name__=='__main__':
    random.seed(7)
    for tr in range(5):
        a=[random.randrange(Q) for _ in range(512)] if tr<3 else [Q-1 if tr==3 else 0]*512
        print(model(a)==ref_inv(a))
