"""Cut the pictures of the official Band A sample test (SC-TOP) out of its PDFs into assets/exam_img/.

Usage: python3 tools/extract_exam_img.py . path/to/pdf   (needs listen_a_1.pdf and read_a_1.pdf, pip install pymupdf)
Each picture is matched to its question number by position on the page, then saved as <id>.jpg for tt/data/official/A1.json.
"""
import io, json, os, re, sys

import pymupdf as fitz
from PIL import Image
def qmap(fn):
    d=fitz.open(fn); out={}
    for pi,p in enumerate(d):
        rs=[fitz.Rect(i["bbox"]) for i in p.get_image_info()]
        rs=[r for r in rs if 40<r.width<500 and r.height>40]
        labs=[(int(w[4][:-1]),w[0],w[1]) for w in p.get_text("words") if re.fullmatch(r"\d{1,2}\.",w[4]) and w[0]<130]
        for r in rs:
            cand=[l for l in labs if l[2]<=r.y0+15]
            if not cand: continue
            q=max(cand,key=lambda l:l[2])
            out.setdefault(q[0],[]).append((pi,r))
    for k in out: out[k].sort(key=lambda t:(t[1].x0))
    return d,out
root=sys.argv[1] if len(sys.argv)>1 else "."; PDF=sys.argv[2] if len(sys.argv)>2 else "exam/pdf"; out=f"{root}/assets/exam_img"
os.makedirs(out,exist_ok=True)
A=json.load(open(f"{root}/tt/data/official/A1.json"))
def save(doc,pi,r,iid):
    p=doc[pi]
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3),clip=r+(-2,-2,2,2),annots=False)
    im=Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
    im.thumbnail((480,480)); im.save(f"{out}/{iid}.jpg",quality=85)
n=0
for sec,fn in (("listening","listen_a_1"),("reading","read_a_1")):
    doc,m=qmap(f"{PDF}/{fn}.pdf")
    num=0
    for part in A[sec]["parts"]:
        for it in part.get("items",[]):
            num+=1
            if it.get("o_img"):
                rs=m[num]
                if len(rs)>len(it["o_img"]):
                    last=max(pi for pi,_ in rs); rs=[x for x in rs if x[0]==last]
                assert len(rs)==len(it["o_img"]),(sec,num,len(rs))
                for (pi,r),x in zip(rs,it["o_img"]): save(doc,pi,r,x["id"]); n+=1
            if it.get("img") and part["type"]!="gap":
                pi,r=m[num][-1]; save(doc,pi,r,it["img"]["id"]); n+=1
    if sec=="reading":
        for gid,key in (("A1R-G1","31."),("A1R-G2","36.")):
            for pi,p in enumerate(doc):
                if any(w[4]==key for w in p.get_text("words")):
                    rs=[fitz.Rect(i["bbox"]) for i in p.get_image_info() if fitz.Rect(i["bbox"]).width>150]
                    u=rs[0]
                    for r in rs[1:]: u|=r
                    save(doc,pi,u,gid); n+=1; break
print("saved",n)
