import itertools, sys, build, cadquery as cq
A = build.build(**eval(sys.argv[1]))
items=[]
for ch in A.children:
    sh = ch.obj.val() if hasattr(ch.obj,'val') else ch.obj
    sh = sh.moved(ch.loc)
    items.append((ch.name, sh, sh.BoundingBox()))
bb = cq.Compound.makeCompound([i[1] for i in items]).BoundingBox()
print("ENVELOPE x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f"%(bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax), "size", round(bb.xlen,1), round(bb.ylen,1), round(bb.zlen,1))
def ov(a,b,t=0.05):
    return a.xmin<b.xmax-t and b.xmin<a.xmax-t and a.ymin<b.ymax-t and b.ymin<a.ymax-t and a.zmin<b.zmax-t and b.zmin<a.zmax-t
bad=[]
for (n1,s1,b1),(n2,s2,b2) in itertools.combinations(items,2):
    if not ov(b1,b2): continue
    try:
        v = s1.intersect(s2).Volume()
    except Exception as e:
        v = -1
    if v>0.5 or v<0: bad.append((round(v,1),n1,n2))
for b in sorted(bad, reverse=True): print(b)
print("clashes:",len(bad))
