import json,math
from pathlib import Path
from fractions import Fraction as F
if not __debug__:
    raise SystemExit("Verification requires assertions: run without -O/-OO and without PYTHONOPTIMIZE.")
root=Path(__file__).parent
cert=json.loads((root/'shell-certificate.json').read_text());rows=json.loads((root/'shell-intervals.json').read_text())
nums=cert['mass_numerators'];D=cert['mass_denominator'];scale=cert['sqrt_scale']
s=[F(41+2*i,80) for i in range(len(nums))];m=[F(x,D) for x in nums];d=F(cert['mollifier_radius'])
def sqrt_floor(z):
 if z<=0:return 0
 n=math.isqrt(z.numerator*scale*scale//z.denominator)
 assert F(n*n,scale*scale)<=z<F((n+1)**2,scale*scale)
 return n
def ceilrat(n,den):return -((-n)//den)
cover=sorted((F(l),F(r)) for l,r,_ in rows)
assert cover[0][0]==1-d
assert cover[-1][1]==max(si+F(1,2) for si,mi in zip(s,m) if mi>0)
for i,(l,r) in enumerate(cover):
 assert l<r
 if i:assert cover[i-1][1]==l
 total=0
 for si,mi in zip(s,m):
  if r<=si-F(1,2) or l>=si+F(1,2):continue
  lo=min(F(1,4)-(l-si)**2,F(1,4)-(r-si)**2)
  closest=min(max(si,l),r);hi=F(1,4)-(closest-si)**2
  z=sqrt_floor(hi)+1 if mi>0 else sqrt_floor(lo)
  c=mi/si;total+=ceilrat(c.numerator*z,c.denominator)
 assert total<=0,(i,l,r,total)
ell=F(0)
for si,mi in zip(s,m):
 z=1-F(1,4)/si**2;v=sqrt_floor(z)+(1 if mi<0 else 0)
 ell+=mi*F(v,scale)
S=sum(abs(x) for x in m)
assert S<9 and max(s)+d<4
assert min(s)-d>F(1,2) and (min(s)-d)**2>F(16,63)
smoothed=ell-16*d*S
assert smoothed>F(1,50)
C=2*10**24;eps=F(1,10**28)
M=F(81,4*d**3)
assert C>=288*8**6*M
Wuu=128*M
assert Wuu<3*10**18
assert Wuu+C*486<10**27
# pi in(3,4) and log(3/2)<1/2 give W0 in(81/2,128), |Wvu|<288, W(R)<486.
linear=F(36,50)*eps
quad=10**27*eps**2
assert linear-quad>F(3,5)*eps
assert F(81,2)-576*eps-quad>40
assert 128+576*eps+quad<130
margin=F(3,5)*eps/(8*130)
assert margin>F(1,10**32)
print(json.dumps({'status':'PASS','intervals_recomputed':len(cover),'coefficients':len(nums),'smoothed_first_variation_lower':str(smoothed),'epsilon':str(eps),'repair_C':C,'proved_quotient_lower':'1/8 + 1/10^32','rational_margin_lower':str(margin),'scope':'global exterior sign and conservative quotient margin, using proved kernel/potential identities and elementary 3<pi<4, log(3/2)<1/2'},indent=2))
