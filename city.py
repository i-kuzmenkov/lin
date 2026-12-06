import tkinter as tk, math, random
W, H, CELL, ROAD_W, RING_W, GRID = 800, 600, 440.0, 130.0, 170.0, 20
cx_pos, cy_pos, angle, speed = 4620.0, 4650.0, 0.0, 0.0
keys, frame, blink, turn_acc, wanted_t, arrest_t, busted_t, grace_t = set(), 0, None, 0.0, 0, 0, 0, 0
def on_p(e):
    global blink, turn_acc
    k = e.keysym.lower(); keys.add(k)
    if k in ("q","й"): blink, turn_acc = (None if blink=="L" else "L"), 0.0
    elif k in ("e","у"): blink, turn_acc = (None if blink=="R" else "R"), 0.0
def on_r(e): keys.discard(e.keysym.lower())
def is_ring(cx, cy): return 0<=cx<20 and 0<=cy<20 and (cx in (0,19) or cy in (0,19))
def h2d(x, y, s=0): return (((((x*374761393+y*668265263+s*1442695041)&0xFFFFFFFF)^((x*374761393+y*668265263+s*1442695041)>>13))*1274126177)&0xFFFFFFFF)/4294967296.0
def edge_r(cx, cy):
    if not (0<=cx<19 and 0<=cy<20): return False
    if cy in (0,19) or (cy==10 and cx in (9,10,11)): return True
    if (cx in (0,18) and cy%3==1) or (cy==10 and cx==12): return cx in (0,18)
    return h2d(cx//2, cy//2, 10) < 0.65
def edge_d(cx, cy):
    if not (0<=cx<20 and 0<=cy<19): return False
    if cx in (0,19) or (cx==12 and cy in (10,11)): return True
    if (cy in (0,18) and cx%3==1) or (cx==10 and cy==10): return cy in (0,18)
    return h2d(cx//2, cy//2, 30) < 0.65
def conns(cx, cy): return edge_d(cx,cy-1), edge_r(cx,cy), edge_d(cx,cy), edge_r(cx-1,cy)
DV, DA = ((1,0),(0,1),(-1,0),(0,-1)), (0.0,90.0,180.0,270.0)
def lane_pt(cx, cy, d):
    off = 34.0 if is_ring(cx,cy) else 26.0; dx, dy = DV.__getitem__(d)
    return cx*CELL+220.0-dy*off, cy*CELL+220.0+dx*off
rng, traffic = random.Random(42), []
rcells = []
for cx in range(20):
    for cy in range(20):
        t_, r_, b_, l_ = conns(cx, cy)
        ds = [d for d, ok in enumerate((r_, b_, l_, t_)) if ok]
        if len(ds) > 0: rcells.append((cx, cy, ds))
cols = ("#3b82f6", "#10b981", "#f97316", "#ef4444", "#a855f7", "#06b6d4", "#e5e7eb")
for i in range(45):
    if i < 4:
        cx, cy, d = 10, 10, (0 if i % 2 == 0 else 2)
        x, y = lane_pt(cx, cy, d)
        x += (i - 1) * 160.0
        pol = (i == 0)
    else:
        cx, cy, ds = rng.choice(rcells)
        d = rng.choice(ds)
        x, y = lane_pt(cx, cy, d)
        pol = (i < 10)
    traffic.append({"x": x, "y": y, "d": d, "a": DA.__getitem__(d), "cell": (cx, cy), "pol": pol, "col": "#f8fafc" if pol else rng.choice(cols), "spd": 6.4 if pol else rng.uniform(5.2, 6.6)})

def rot(pts, cx, cy, ang):
    r = math.radians(ang); ca, sa = math.cos(r), math.sin(r)
    return [v for px, py in pts for v in (cx+px*ca-py*sa, cy+px*sa+py*ca)]
def draw_car(c, sx, sy, ang, col, roof, brk=False, plr=False, pol=False, blk=None):
    c.create_polygon(rot(((-25,-14),(27,-14),(27,17),(-25,17)),sx,sy,ang),fill="#111",outline="")
    for wx,wy in ((-16,-15),(15,-15),(-16,15),(15,15)):
        c.create_polygon(rot(((wx-5,wy-2),(wx+5,wy-2),(wx+5,wy+2),(wx-5,wy+2)),sx,sy,ang),fill="#090a0d",outline="")
    c.create_polygon(rot(((-26,-13),(-21,-15),(20,-15),(26,-12),(26,12),(20,15),(-21,15),(-26,13)),sx,sy,ang),fill=col,outline="#0f172a",width=2)
    c.create_polygon(rot(((-12,-11),(6,-11),(6,11),(-12,11)),sx,sy,ang),fill=roof,outline="")
    c.create_polygon(rot(((-4,-7),(3,-7),(3,7),(-4,7)),sx,sy,ang),fill="#1e293b",outline="#0f172a")
    c.create_polygon(rot(((6,-11),(16,-10),(16,10),(6,11)),sx,sy,ang),fill="#1e293b",outline="")
    c.create_polygon(rot(((-19,-10),(-12,-11),(-12,11),(-19,10)),sx,sy,ang),fill="#1e293b",outline="")
    c.create_polygon(rot(((7,-18),(11,-18),(11,-15),(7,-15)),sx,sy,ang),fill=col,outline="#0f172a")
    c.create_polygon(rot(((7,15),(11,15),(11,18),(7,18)),sx,sy,ang),fill=col,outline="#0f172a")
    if plr:
        for sx2,ex2 in ((16,25),(-25,-19)):
            c.create_polygon(rot(((sx2,-5),(ex2,-5),(ex2,-2),(sx2,-2)),sx,sy,ang),fill="#141619",outline="")
            c.create_polygon(rot(((sx2,2),(ex2,2),(ex2,5),(sx2,5)),sx,sy,ang),fill="#141619",outline="")
    if pol:
        c.create_polygon(rot(((16,-13),(24,-11),(24,11),(16,13)),sx,sy,ang),fill="#1d4ed8",outline="")
        rc = "#ef4444" if (frame//5)%2==0 else "#3b82f6"
        c.create_polygon(rot(((-4,-9),(0,-9),(0,0),(-4,0)),sx,sy,ang),fill=rc,outline="")
        c.create_polygon(rot(((-4,0),(0,0),(0,9),(-4,9)),sx,sy,ang),fill=("#3b82f6" if (frame//5)%2==0 else "#ef4444"),outline="")
    if blk and (frame//7)%2==0:
        ys = (-16,-12) if blk=="L" else (12,16)
        c.create_polygon(rot(((22,ys.__getitem__(0)),(26,ys.__getitem__(0)),(26,ys.__getitem__(1)),(22,ys.__getitem__(1))),sx,sy,ang),fill="#ff9900",outline="")
        c.create_polygon(rot(((-26,ys.__getitem__(0)),(-22,ys.__getitem__(0)),(-22,ys.__getitem__(1)),(-26,ys.__getitem__(1))),sx,sy,ang),fill="#ff9900",outline="")
    c.create_polygon(rot(((24,-12),(27,-11),(27,-7),(24,-7)),sx,sy,ang),fill="#fef08a",outline="")
    c.create_polygon(rot(((24,7),(27,7),(27,11),(24,12)),sx,sy,ang),fill="#fef08a",outline="")
    c.create_polygon(rot(((-27,-12),(-24,-12),(-24,-6),(-27,-6)),sx,sy,ang),fill=("#ff1a1a" if brk else "#7f1d1d"),outline="")
    c.create_polygon(rot(((-27,6),(-24,6),(-24,12),(-27,12)),sx,sy,ang),fill=("#ff1a1a" if brk else "#7f1d1d"),outline="")

def draw_map(c):
    sc, ec = int((cx_pos-400)//CELL)-1, int((cx_pos+400)//CELL)+1
    sr, er = int((cy_pos-300)//CELL)-1, int((cy_pos+300)//CELL)+1
    for cx in range(sc, ec+1):
        for cy in range(sr, er+1):
            bx, by = cx*CELL-cx_pos+400, cy*CELL-cy_pos+300
            if not (0<=cx<20 and 0<=cy<20): c.create_rectangle(bx,by,bx+CELL,by+CELL,fill="#1a2e22",outline=""); continue
            c.create_rectangle(bx,by,bx+CELL,by+CELL,fill="#4b5262",outline="#64748b")
            t_, r_, b_, l_ = conns(cx, cy); hr = 85.0 if is_ring(cx,cy) else 65.0; rl, rr, rt, rb = bx+220-hr, bx+220+hr, by+220-hr, by+220+hr
            if t_ or r_ or b_ or l_: c.create_rectangle(rl,rt,rr,rb,fill="#262930",outline="")
            if t_: c.create_rectangle(rl,by,rr,rt,fill="#262930",outline="")
            if b_: c.create_rectangle(rl,rb,rr,by+CELL,fill="#262930",outline="")
            if l_: c.create_rectangle(bx,rt,rl,rb,fill="#262930",outline="")
            if r_: c.create_rectangle(rr,rt,bx+CELL,rb,fill="#262930",outline="")
            for idx, (qx,qy) in enumerate(((bx+14,by+14),(rr+14,by+14),(bx+14,rb+14),(rr+14,rb+14))):
                qw = 220-hr-28
                if qw>30:
                    if cx==10 and cy==10 and idx==0: c.create_rectangle(qx,qy,qx+qw,qy+qw,fill="#1d4ed8",outline="#93c5fd",width=2); c.create_text(qx+qw/2,qy+qw/2,text="POLICE",fill="#fff",font=("Arial",9,"bold"))
                    else: c.create_rectangle(qx,qy,qx+qw,qy+qw,fill="#334155",outline="#0f172a",width=2)
from collections import deque
def find_next_step(sx, sy, tx, ty):
    if (sx, sy) == (tx, ty): return None
    q = deque(((sx, sy, None),))
    seen = {(sx, sy)}
    while q:
        cx, cy, first_d = q.popleft()
        t_, r_, b_, l_ = conns(cx, cy)
        for d, ok in enumerate((r_, b_, l_, t_)):
            if not ok: continue
            dx, dy = DV.__getitem__(d)
            nx, ny = cx + dx, cy + dy
            if (nx, ny) not in seen and 0 <= nx < 20 and 0 <= ny < 20:
                nd = d if first_d is None else first_d
                if (nx, ny) == (tx, ty): return nd
                seen.add((nx, ny))
                q.append((nx, ny, nd))
    return None

def can_drive(px, py):
    cx, cy = int(px//CELL), int(py//CELL)
    if not (0<=cx<20 and 0<=cy<20): return False
    t_, r_, b_, l_ = conns(cx, cy)
    hr = (85.0 if is_ring(cx,cy) else 65.0) - 10.0
    lx, ly = px - cx*CELL, py - cy*CELL
    return (t_ or r_ or b_ or l_) and ((abs(lx-220)<=hr and abs(ly-220)<=hr) or (t_ and abs(lx-220)<=hr and ly<=220) or (b_ and abs(lx-220)<=hr and ly>=220) or (l_ and abs(ly-220)<=hr and lx<=220) or (r_ and abs(ly-220)<=hr and lx>=220))

def draw_ui():
    canvas.delete("all"); draw_map(canvas)
    for v in traffic:
        sx,sy=v["x"]-cx_pos+400,v["y"]-cy_pos+300
        if -50<=sx<=850 and -50<=sy<=650: draw_car(canvas,sx,sy,v["a"],v["col"],("#e2e8f0" if v["pol"] else v["col"]),pol=v["pol"])
    draw_car(canvas,400,300,angle,"#f2b705","#c99400",brk=(any(k in keys for k in ("down","s","ы","space"))),plr=True,blk=blink)
    canvas.create_rectangle(660,545,785,585,fill="#0f172a",outline="#334155",width=2); canvas.create_text(722,565,text=f"{int(abs(speed)*12)} км/ч",fill="#38bdf8",font=("Arial",13,"bold"))
    ms, mx, my = 140.0, 15.0, 445.0
    canvas.create_rectangle(mx-4,my-4,mx+ms+4,my+ms+4,fill="#0f172a",outline="#334155",width=2)
    sc = ms / 20.0
    for rcx in range(20):
        for rcy in range(20):
            t_,r_,b_,l_ = conns(rcx,rcy)
            cxm, cym = mx + (rcx+0.5)*sc, my + (rcy+0.5)*sc
            if t_: canvas.create_line(cxm, cym, cxm, my+rcy*sc, fill="#475569", width=2)
            if b_: canvas.create_line(cxm, cym, cxm, my+(rcy+1)*sc, fill="#475569", width=2)
            if l_: canvas.create_line(cxm, cym, mx+rcx*sc, cym, fill="#475569", width=2)
            if r_: canvas.create_line(cxm, cym, mx+(rcx+1)*sc, cym, fill="#475569", width=2)
    for v in traffic:
        vx, vy = mx + (v["x"]/8800.0)*ms, my + (v["y"]/8800.0)*ms
        if v["pol"]:
            chs = wanted_t>0 and math.hypot(cx_pos-v["x"],cy_pos-v["y"])<2400.0
            canvas.create_oval(vx-3,vy-3,vx+3,vy+3,fill=(("#ef4444" if (frame//5)%2==0 else "#3b82f6") if chs else "#38bdf8"),outline="")
        else:
            canvas.create_oval(vx-2,vy-2,vx+2,vy+2,fill="#e2e8f0",outline="")
    px, py = mx + (cx_pos/8800.0)*ms, my + (cy_pos/8800.0)*ms
    canvas.create_oval(px-4,py-4,px+4,py+4,fill="#f2b705",outline="#111")
    if wanted_t>0: wc="#ef4444" if (frame//5)%2==0 else "#2563eb"; canvas.create_rectangle(250,12,550,40,fill="#0f172a",outline=wc,width=2); canvas.create_text(400,26,text=f"★ РОЗЫСК ({wanted_t//30+1}с) ★",fill=wc,font=("Arial",11,"bold"))
    if arrest_t>0: canvas.create_rectangle(260,46,540,68,fill="#0f172a",outline="#ef4444",width=2); canvas.create_rectangle(262,48,262+int(276*(arrest_t/30.0)),66,fill="#ef4444"); canvas.create_text(400,57,text="ЗАДЕРЖАНИЕ...",fill="#fff",font=("Arial",9,"bold"))
    if busted_t>0: canvas.create_rectangle(210,160,590,220,fill="#0f172a",outline="#3b82f6",width=3); canvas.create_text(400,190,text="ВЫ ДОСТАВЛЕНЫ В ПОЛИЦЕЙСКИЙ УЧАСТОК",fill="#f8fafc",font=("Arial",12,"bold"))

root=tk.Tk(); root.title("2D Город: Полиция и погоня"); root.resizable(False,False); canvas=tk.Canvas(root,width=W,height=H,bg="#1a2e22",highlightthickness=0); canvas.pack()
root.bind("<KeyPress>",on_p); root.bind("<KeyRelease>",on_r); loop(); root.mainloop()
def loop():
    global cx_pos,cy_pos,angle,speed,frame,blink,turn_acc,wanted_t,arrest_t,busted_t,grace_t
    frame+=1; wanted_t=max(0,wanted_t-1); busted_t=max(0,busted_t-1); grace_t=max(0,grace_t-1)
    up=any(k in keys for k in ("up","w","ц")); dn=any(k in keys for k in ("down","s","ы"))
    lt=any(k in keys for k in ("left","a","ф")); rt=any(k in keys for k in ("right","d","в"))
    speed=min(speed+0.36,14.0) if up else (max(0.0,speed-0.9) if (dn and speed>0.2) else (max(speed-0.36,-4.5) if dn else speed*0.94))
    if abs(speed)>0.1 and (lt or rt):
        speed*=0.96; angle+=(7.0 if rt else -7.0)*(1 if speed>0 else -1)
        if (lt and blink=="L") or (rt and blink=="R"): turn_acc+=7.0
    elif turn_acc>65: blink,turn_acc=None,0.0
    if "space" in keys: speed=0.0 if abs(speed)<0.8 else speed*0.7
    rad=math.radians(angle); nx,ny=cx_pos+math.cos(rad)*speed,cy_pos+math.sin(rad)*speed
    if can_drive(nx,ny): cx_pos,cy_pos=nx,ny
    else: speed=-speed*0.45
    near_cop=False; pcx,pcy=max(0,min(19,int(cx_pos//CELL))),max(0,min(19,int(cy_pos//CELL)))
    for v in traffic:
        vcx,vcy=max(0,min(19,int(v["x"]//CELL))),max(0,min(19,int(v["y"]//CELL)))
        dp=math.hypot(cx_pos-v["x"],cy_pos-v["y"]); chs=v["pol"] and wanted_t>0 and dp<2800.0
        if chs and dp<78.0 and abs(speed)<6.5: near_cop=True
        if (vcx,vcy)!=v["cell"] or (chs and abs((v["x"]%CELL)-220)<45 and abs((v["y"]%CELL)-220)<45 and frame%15==0):
            v["cell"]=(vcx,vcy); t_,r_,b_,l_=conns(vcx,vcy); cs,opp=(r_,b_,l_,t_),(v["d"]+2)%4
            if chs:
                bd=find_next_step(vcx,vcy,pcx,pcy)
                if bd is not None: v["d"]=bd
                else:
                    ch=[d for d in range(4) if cs[d]]
                    if ch: v["d"]=random.choice(ch)
            else:
                ch=[d for d in range(4) if cs[d] and d!=opp]
                v["d"]=random.choice(ch) if ch else (opp if cs[opp] else v["d"])
        tx,ty=lane_pt(vcx,vcy,v["d"]); dx_d,dy_d=DV.__getitem__(v["d"])
        tgx,tgy=(v["x"]+dx_d*65.0,ty) if dx_d!=0 else (tx,v["y"]+dy_d*65.0)
        df=(math.degrees(math.atan2(tgy-v["y"],tgx-v["x"]))-v["a"]+180)%360-180
        v["a"]+=max(-8.0,min(8.0,df*0.35)); fx,fy=math.cos(math.radians(v["a"])),math.sin(math.radians(v["a"]))
        blk_v=False
        if not chs:
            if dp<110.0 and ((cx_pos-v["x"])*fx+(cy_pos-v["y"])*fy)>35.0: blk_v=True
            for o in traffic:
                if o is not v and math.hypot(o["x"]-v["x"],o["y"]-v["y"])<90.0 and ((o["x"]-v["x"])*fx+(o["y"]-v["y"])*fy)>40.0: blk_v=True; break
        sp=0.0 if blk_v else (10.2 if chs else v["spd"])
        nxv,nyv=v["x"]+(tx-v["x"])*0.14+fx*sp,v["y"]+(ty-v["y"])*0.14+fy*sp
        if can_drive(nxv,nyv): v["x"],v["y"]=nxv,nyv
        elif can_drive(nxv,v["y"]): v["x"]=nxv
        elif can_drive(v["x"],nyv): v["y"]=nyv
        cdx,cdy=v["x"]-cx_pos,v["y"]-cy_pos; cd=math.hypot(cdx,cdy)
        if 0.1<cd<46.0:
            ps=(46.0-cd)*0.7; pxv,pyv=v["x"]+(cdx/cd)*ps,v["y"]+(cdy/cd)*ps
            if can_drive(pxv,pyv): v["x"],v["y"]=pxv,pyv
            bx,by=cx_pos-(cdx/cd)*ps*1.1,cy_pos-(cdy/cd)*ps*1.1
            if can_drive(bx,by): cx_pos,cy_pos=bx,by
            speed=-speed*0.55 if abs(speed)>1.5 else -2.2
            if v["pol"] and grace_t==0: wanted_t=650
    if near_cop:
        arrest_t+=1
        if arrest_t>=30:
            cx_pos,cy_pos,angle,speed,wanted_t,arrest_t,busted_t,grace_t=4620.0,4650.0,0.0,0.0,0,0,75,90
            for ov in traffic:
                if math.hypot(ov["x"]-cx_pos,ov["y"]-cy_pos)<380.0: ov["x"],ov["y"]=lane_pt(2,2,0); ov["cell"]=(2,2)
    else: arrest_t=max(0,arrest_t-2)
    draw_ui(); root.after(33,loop)
def loop():
    global cx_pos,cy_pos,angle,speed,frame,blink,turn_acc,wanted_t,arrest_t,busted_t,grace_t
    frame+=1; wanted_t=max(0,wanted_t-1); busted_t=max(0,busted_t-1); grace_t=max(0,grace_t-1)
    up=any(k in keys for k in ("up","w","ц")); dn=any(k in keys for k in ("down","s","ы"))
    lt=any(k in keys for k in ("left","a","ф")); rt=any(k in keys for k in ("right","d","в"))
    speed=min(speed+0.36,14.0) if up else (max(0.0,speed-0.9) if (dn and speed>0.2) else (max(speed-0.36,-4.5) if dn else speed*0.94))
    if abs(speed)>0.1 and (lt or rt):
        speed*=0.96; angle+=(7.0 if rt else -7.0)*(1 if speed>0 else -1)
        if (lt and blink=="L") or (rt and blink=="R"): turn_acc+=7.0
    elif turn_acc>65: blink,turn_acc=None,0.0
    if "space" in keys: speed=0.0 if abs(speed)<0.8 else speed*0.7
    rad=math.radians(angle); nx,ny=cx_pos+math.cos(rad)*speed,cy_pos+math.sin(rad)*speed
    if can_drive(nx,ny): cx_pos,cy_pos=nx,ny
    else: speed=-speed*0.45
    near_cop=False; pcx,pcy=max(0,min(19,int(cx_pos//CELL))),max(0,min(19,int(cy_pos//CELL)))
    for v in traffic:
        vcx,vcy=max(0,min(19,int(v["x"]//CELL))),max(0,min(19,int(v["y"]//CELL)))
        dp=math.hypot(cx_pos-v["x"],cy_pos-v["y"]); chs=v["pol"] and wanted_t>0 and dp<2800.0
        if chs and dp<78.0 and abs(speed)<6.5: near_cop=True
        if (vcx,vcy)!=v["cell"] or (chs and abs((v["x"]%CELL)-220)<45 and abs((v["y"]%CELL)-220)<45 and frame%15==0):
            v["cell"]=(vcx,vcy); t_,r_,b_,l_=conns(vcx,vcy); cs,opp=(r_,b_,l_,t_),(v["d"]+2)%4
            if chs:
                bd=find_next_step(vcx,vcy,pcx,pcy)
                if bd is not None: v["d"]=bd
                else:
                    ch=[d for d in range(4) if cs[d]]
                    if ch: v["d"]=random.choice(ch)
            else:
                ch=[d for d in range(4) if cs[d] and d!=opp]
                v["d"]=random.choice(ch) if ch else (opp if cs[opp] else v["d"])
        tx,ty=lane_pt(vcx,vcy,v["d"]); dx_d,dy_d=DV.__getitem__(v["d"])
        tgx,tgy=(v["x"]+dx_d*65.0,ty) if dx_d!=0 else (tx,v["y"]+dy_d*65.0)
        df=(math.degrees(math.atan2(tgy-v["y"],tgx-v["x"]))-v["a"]+180)%360-180
        v["a"]+=max(-8.0,min(8.0,df*0.35)); fx,fy=math.cos(math.radians(v["a"])),math.sin(math.radians(v["a"]))
        sp=10.2 if chs else v["spd"]
        nxv,nyv=v["x"]+(tx-v["x"])*0.14+fx*sp,v["y"]+(ty-v["y"])*0.14+fy*sp
        if can_drive(nxv,nyv): v["x"],v["y"]=nxv,nyv
        elif can_drive(nxv,v["y"]): v["x"]=nxv
        elif can_drive(v["x"],nyv): v["y"]=nyv
        cdx,cdy=v["x"]-cx_pos,v["y"]-cy_pos; cd=math.hypot(cdx,cdy)
        if 0.1<cd<46.0:
            ps=(46.0-cd)*0.7; pxv,pyv=v["x"]+(cdx/cd)*ps,v["y"]+(cdy/cd)*ps
            if can_drive(pxv,pyv): v["x"],v["y"]=pxv,pyv
            bx,by=cx_pos-(cdx/cd)*ps*1.1,cy_pos-(cdy/cd)*ps*1.1
            if can_drive(bx,by): cx_pos,cy_pos=bx,by
            speed=-speed*0.55 if abs(speed)>1.5 else -2.2
            if v["pol"] and grace_t==0: wanted_t=650
    if near_cop:
        arrest_t+=1
        if arrest_t>=30:
            cx_pos,cy_pos,angle,speed,wanted_t,arrest_t,busted_t,grace_t=4620.0,4650.0,0.0,0.0,0,0,75,90
            for ov in traffic:
                if math.hypot(ov["x"]-cx_pos,ov["y"]-cy_pos)<380.0: ov["x"],ov["y"]=lane_pt(2,2,0); ov["cell"]=(2,2)
    else: arrest_t=max(0,arrest_t-2)
    draw_ui(); root.after(33,loop)

