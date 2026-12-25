BG="#f6f4ee"; INK="#1b1b1b"; MUT="#7a766c"; RED="#c2362b"; GRN="#1c8a4d"; RING="#cfcabd"; LINE="#e2ded3"
HEAD='''<!doctype html><html><head><meta charset="utf-8"><style>
body{margin:0;background:%s}
text{font-family:-apple-system,"SF Pro Text","Helvetica Neue",Arial,sans-serif}
.serif{font-family:Charter,"New York",Georgia,serif}
.cap{letter-spacing:.14em;font-size:14px;font-weight:600}
</style></head><body><svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900"><rect width="1600" height="900" fill="%s"/>''' % (BG,BG)
FOOT='</svg></body></html>'
def T(x,y,s,size=18,fill=INK,w=400,anchor="start",cls=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{w}" text-anchor="{anchor}" class="{cls}">{s}</text>'

# ---------- image 1: the combinations ----------
cols=[("NO FLEX","the agent says “done”"),("FLEX GATE","proofs written up front"),("FLEX GATE","+ proofs for measured escapes"),("FLEX GATE","+ measured blind spots closed")]
rows=[("WITHOUT RATTLE","the agent writes","all the code"),("WITH RATTLE","a formally proved core","is shipped to the agent")]
# (wrong, right, nothing)
data=[[(12,0,0),(9,0,3),(8,0,16),(0,0,24)],
      [(12,0,0),(5,0,7),(0,0,24),(0,1,23)]]
s=[HEAD]
s.append(T(90,92,"Who stops a wrong “done”?",46,INK,700,cls="serif"))
s.append(T(90,134,"144 runs of a coding agent building a voice payment bot. Each dot is one run, judged by independent checks.",20,MUT))
X0=380; CW=298; P=38; R=13
for j,(a,b) in enumerate(cols):
    x=X0+j*CW
    s.append(f'<text x="{x}" y="212" class="cap" fill="{INK}">{a}</text>')
    s.append(T(x,236,b,16,MUT))
s.append(f'<line x1="90" y1="258" x2="1510" y2="258" stroke="{LINE}" stroke-width="1.5"/>')
for i,(a,b,c) in enumerate(rows):
    y=300+i*262
    s.append(f'<text x="90" y="{y+18}" class="cap" fill="{INK}">{a}</text>')
    s.append(T(90,y+44,b,16,MUT)); s.append(T(90,y+66,c,16,MUT))
    for j,(w,r,n) in enumerate(data[i]):
        x=X0+j*CW; tot=w+r+n; k=0
        for kind,cnt in (("w",w),("r",r),("n",n)):
            for _ in range(cnt):
                cx=x+R+(k%6)*P; cy=y+R+(k//6)*P; k+=1
                if kind=="w": s.append(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="{RED}"/>')
                elif kind=="r": s.append(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="{GRN}"/><path d="M{cx-6} {cy} l4 5 l8 -10" stroke="#fff" stroke-width="2.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
                else: s.append(f'<circle cx="{cx}" cy="{cy}" r="{R-1}" fill="none" stroke="{RING}" stroke-width="2"/>')
        yy=y+4*P+34
        if w: s.append(f'<text x="{x}" y="{yy}" font-size="19"><tspan font-weight="700" fill="{RED}">{w} of {tot}</tspan><tspan fill="{INK}"> shipped wrong</tspan></text>')
        elif r: s.append(f'<text x="{x}" y="{yy}" font-size="19"><tspan font-weight="700" fill="{INK}">0 wrong</tspan><tspan fill="{INK}"> · </tspan><tspan font-weight="700" fill="{GRN}">1 shipped right</tspan></text>')
        else: s.append(f'<text x="{x}" y="{yy}" font-size="19"><tspan font-weight="700" fill="{INK}">0 wrong</tspan><tspan fill="{MUT}"> · nothing shipped</tspan></text>')
    if i==0: s.append(f'<line x1="90" y1="{y+232}" x2="1510" y2="{y+232}" stroke="{LINE}" stroke-width="1.5"/>')
ly=812
s.append(f'<circle cx="103" cy="{ly-6}" r="9" fill="{RED}"/>'+T(120,ly,"shipped, and wrong",16,INK))
s.append(f'<circle cx="303" cy="{ly-6}" r="9" fill="{GRN}"/>'+T(320,ly,"shipped, and right",16,INK))
s.append(f'<circle cx="493" cy="{ly-6}" r="8" fill="none" stroke="{RING}" stroke-width="2"/>'+T(510,ly,"nothing shipped",16,INK))
s.append(T(90,852,"Two small hosted models, one task, exploratory pilots (Dec 2026). “Wrong” = shipped and failing at least one independent check we hold. First gate: 9 and 5 become 6 and 2 if six wording-dependent checks are set aside.",13.5,MUT))
s.append(T(90,872,"The strongest model tested shipped a right bot every time, in every cell. Rattle statements are ours; the gaps are ours, not the tool’s.",13.5,MUT))
s.append(T(1510,ly,"Flex · github.com/ImadeBenToumAI/Flex",16,INK,600,"end"))
s.append(FOOT); open('chart-1-combinations.html','w').write("".join(s))

# ---------- image 2: the green build, rule by rule ----------
names=["Greets, asks the account","Account check digits","Amount within limits","3 bad accounts: hang up","Reads back, then pays","Pays only after that yes","A no keeps the account","New amount replaces old","Pays at most once","Failed payment ends call","Silence: repeat, hang up","Goodbye: no payment","Nothing after the hang-up","No account in the log","Anything else: ask again"]
st={1:'b',2:'h',3:'h',4:'b',5:'h',6:'h',7:'b',8:'h',9:'b',10:'b',11:'b',12:'b',13:'b',14:'n',15:'h'}
AMB="#d98a00"
s=[HEAD]
s.append(T(90,92,"The build was green.",46,INK,700,cls="serif"))
s.append(T(90,146,"7 of the 15 rules were not held by the proof.",46,RED,700,cls="serif"))
s.append(T(90,190,"A formally proved dialogue core, tested rule by rule: we put a deliberately wrong machine in the code and in the specification together, and rebuilt.",19,MUT))
W=272; H=138; G=15; x0=90; y0=236
for k in range(15):
    x=x0+(k%5)*(W+G); y=y0+(k//5)*(H+G); v=st[k+1]
    if v=='b':
        s.append(f'<rect x="{x}" y="{y}" width="{W}" height="{H}" rx="10" fill="#fff" stroke="{LINE}" stroke-width="1.5"/>')
        tag=("PROOF BITES",GRN); note="wrong machine rejected"
    elif v=='h':
        s.append(f'<rect x="{x}" y="{y}" width="{W}" height="{H}" rx="10" fill="#fbf1dc" stroke="{AMB}" stroke-width="2"/>')
        tag=("HOLE",AMB); note="wrong machine still builds"
    else:
        s.append(f'<rect x="{x}" y="{y}" width="{W}" height="{H}" rx="10" fill="none" stroke="{MUT}" stroke-width="2" stroke-dasharray="7 6"/>')
        tag=("NEVER STATED",MUT); note="no statement to test"
    s.append(f'<text x="{x+20}" y="{y+34}" class="cap" fill="{MUT}">RULE {k+1}</text>')
    s.append(f'<text x="{x+W-20}" y="{y+34}" class="cap" fill="{tag[1]}" text-anchor="end">{tag[0]}</text>')
    s.append(T(x+20,y+78,names[k],19,INK,600))
    s.append(T(x+20,y+108,note,16,MUT))
s.append(f'<text x="90" y="760" font-size="22" fill="{INK}"><tspan font-weight="700" fill="{GRN}">8</tspan> rules where the proof bites   ·   <tspan font-weight="700" fill="{AMB}">6</tspan> where a wrong machine still builds   ·   <tspan font-weight="700" fill="{MUT}">1</tspan> never stated</text>')
s.append(T(90,800,"Nothing in a green build tells them apart. A second version of the same core rejected all 22 wrong machines: the tool can do it, our statements did not.",19,INK))
s.append(T(90,860,"Core written and proved in Rattle; 22 wrong machines over the 14 rules that have a statement. A rule counts as a hole when at least one wrong machine for it is accepted.",13.5,MUT))
s.append(T(1510,860,"Flex · github.com/ImadeBenToumAI/Flex",16,INK,600,"end"))
s.append(FOOT); open('chart-2-green-build.html','w').write("".join(s))

# ---------- image 3: architecture, isometric ----------
BLUE="#2f5fd0"
s=[HEAD]
s.append(T(90,88,"Where Flex and Rattle sit when an agent builds a product",42,INK,700,cls="serif"))
s.append(T(90,126,"Three layers, and the map between them. Example: a voice payment bot with 15 rules.",20,MUT))
TS=44; G=10; PAD=16
PW=5*TS+4*G+2*PAD; PH=3*TS+2*G+2*PAD
def iso(u,v,cx,cy): return (cx+(u-v)*0.866, cy+(u+v)*0.5)
def poly(pts,fill,stroke="none",sw=0,dash=""):
    return f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in pts)}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-dasharray="{dash}" stroke-linejoin="round"/>'
CX=410; CYS=[176,376,576]; TH=14
def plate(cy,top,side1,side2):
    a=iso(0,0,CX,cy); b=iso(PW,0,CX,cy); c=iso(PW,PH,CX,cy); d=iso(0,PH,CX,cy)
    o=[]
    o.append(poly([d,c,(c[0],c[1]+TH),(d[0],d[1]+TH)],side1))
    o.append(poly([b,c,(c[0],c[1]+TH),(b[0],b[1]+TH)],side2))
    o.append(poly([a,b,c,d],top,"#d9d4c7",1.5))
    return "".join(o)
def tile_center(k,cy):
    u=PAD+(k%5)*(TS+G)+TS/2; v=PAD+(k//5)*(TS+G)+TS/2
    return iso(u,v,CX,cy)
def tile(k,cy,fill,stroke,sw=1.5,dash=""):
    u=PAD+(k%5)*(TS+G); v=PAD+(k//5)*(TS+G)
    return poly([iso(u,v,CX,cy),iso(u+TS,v,CX,cy),iso(u+TS,v+TS,CX,cy),iso(u,v+TS,CX,cy)],fill,stroke,sw,dash)
# draw bottom to top so upper plates overlap connectors correctly: connectors first for lower gaps
order=[2,1,0]
layers={}
for li in order:
    cy=CYS[li]; o=[plate(cy,"#ffffff","#d6d0c2","#e6e1d5")]
    for k in range(15):
        v=st[k+1]
        if li==0: o.append(tile(k,cy,"#eef2fc",BLUE))
        elif li==1:
            if v=='b': o.append(tile(k,cy,"#dff1e6",GRN))
            elif v=='h': o.append(tile(k,cy,"#fbf1dc",AMB,2))
            else: o.append(tile(k,cy,"none",MUT,1.8,"5 4"))
        else: o.append(tile(k,cy,"#f1efe9","#b9b3a5"))
        x,y=tile_center(k,cy)
        if li==0 or (li==1 and v=="n"): o.append(f'<text x="{x:.1f}" y="{y+4.5:.1f}" font-size="12.5" font-weight="600" text-anchor="middle" fill="{BLUE if li==0 else MUT}">{k+1}</text>')
        elif li==1: o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{GRN if v=="b" else AMB}"/>')
        else: o.append(f'<path d="M{x-5:.1f} {y:.1f} l3.5 4 l7 -8" stroke="{BLUE}" stroke-width="2.2" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    layers[li]="".join(o)
def conn(k,l0,l1,color,dash="",w=2):
    x0,y0=tile_center(k,CYS[l0]); x1,y1=tile_center(k,CYS[l1])
    return f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{color}" stroke-width="{w}" stroke-dasharray="{dash}" stroke-linecap="round" opacity=".9"/>'
s.append(layers[2])
# link proved core -> delivered product (one bold link)
x0,y0=iso(PW/2,PH/2,CX,CYS[1]); x1,y1=iso(PW/2,PH/2,CX,CYS[2])
s.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{BLUE}" stroke-width="5" stroke-linecap="round"/>')
s.append(layers[1])
for k in range(15):
    v=st[k+1]
    if v=='b': s.append(conn(k,0,1,GRN))
    elif v=='h': s.append(conn(k,0,1,AMB,"3 6",2.4))
s.append(layers[0])
# redraw upper ends as dots on the contract plate
for k in range(15):
    v=st[k+1]; x,y=tile_center(k,CYS[0])
# Flex gate bracket on the left: contract -> delivered product
bx=iso(0,PH,CX,CYS[0])[0]-34
yA=iso(0,PH,CX,CYS[0])[1]; yB=iso(0,PH,CX,CYS[2])[1]
s.append(f'<path d="M{bx+18:.0f} {yA:.0f} H{bx:.0f} V{yB:.0f} H{bx+18:.0f}" fill="none" stroke="{BLUE}" stroke-width="2.5" stroke-linejoin="round"/>')
s.append(f'<text transform="translate({bx-14:.0f},{(yA+yB)/2:.0f}) rotate(-90)" text-anchor="middle" class="cap" fill="{BLUE}">FLEX GATE · 15 CHECKS ON WHAT SHIPS</text>')
# right column text
RX=800
def block(y,n,cap,color,title,lines):
    o=[f'<circle cx="{RX+17}" cy="{y-6}" r="17" fill="{color}"/>',T(RX+17,y,str(n),17,"#fff",700,"middle"),
       f'<text x="{RX+50}" y="{y-1}" class="cap" fill="{color}">{cap}</text>',T(RX+50,y+30,title,23,INK,600)]
    for i,l in enumerate(lines): o.append(T(RX+50,y+58+i*24,l,17,MUT))
    return "".join(o)
s.append(block(190,1,"PRODUCT LAYER · FLEX",BLUE,"The contract: the 15 rules of the product",["Written once, readable by people and by agents.","It says what must be true of what ships."]))
s.append(block(322,2,"THE MAP",AMB,"Rule by rule: is it really proved?",["Each rule becomes a formal statement, then is attacked","with a deliberately wrong machine. Here: 8 hold,","6 let a wrong machine build, 1 was never stated."]))
s.append(block(478,3,"FORMAL LAYER · RATTLE",GRN,"The proved core",["A small machine proved for every input,","for exactly what its statements say."]))
s.append(block(606,4,"THE LINK",BLUE,"Is the shipped code the proved core?",["A Flex check replays calls on both and compares.","Without it, 19 bots shipped “on a proved core”: 0 behaved like it."]))
s.append(block(736,5,"DELIVERY",INK,"The agent’s code, checked before it ships",["One check per rule on the delivered product:","ship, or refuse with a diagnosis."]))
# legend under stack
ly=868
s.append(f'<line x1="90" y1="{ly-5}" x2="124" y2="{ly-5}" stroke="{GRN}" stroke-width="2.5"/>'+T(132,ly,"statement holds",14.5,INK))
s.append(f'<line x1="262" y1="{ly-5}" x2="296" y2="{ly-5}" stroke="{AMB}" stroke-width="2.5" stroke-dasharray="3 6" stroke-linecap="round"/>'+T(304,ly,"wrong machine still builds",14.5,INK))
s.append(f'<rect x="506" y="{ly-14}" width="16" height="16" rx="3" fill="none" stroke="{MUT}" stroke-width="1.8" stroke-dasharray="4 3"/>'+T(530,ly,"never stated",14.5,INK))
s.append(T(1510,868,"Flex · github.com/ImadeBenToumAI/Flex",16,INK,600,"end"))
s.append(FOOT); open('chart-3-architecture.html','w').write("".join(s))
