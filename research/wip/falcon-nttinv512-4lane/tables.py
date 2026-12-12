exec(open('/home/claude/core/model.py').read().split('def ref_core')[0])
Q=12289; C0=1479
assert all(INV[256+2*m+1]==INV[256+2*m]*C0%Q and INV[128+m]==INV[256+2*m]**2%Q for m in range(128))
def ing(m):
    z1=INV[256+2*m]; z3=INV[128+m]; return [z1,z3,z1*z3%Q]
def tile(h,g):  # s1=INV[h+g]
    s1=INV[h+g]; assert INV[h+g+1]==s1*C0%Q and INV[h//2+g//2]==s1*s1%Q
    s3=s1*s1%Q; return [s1, s1*C0%Q, s1*s3%Q, s1*s3*C0%Q, s3]
TILES={4:[tile(64,w0//2) for w0 in range(0,128,4)],16:[tile(16,w0//8) for w0 in range(0,128,16)],64:[tile(4,w0//32) for w0 in (0,64)]}
NINV=12265; CHI=NINV*INV[1]%Q
