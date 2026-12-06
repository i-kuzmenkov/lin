def loop():
    global cx_pos,cy_pos,angle,speed,steer,frame,blink,turn_acc,wanted_timer,arrest_timer,busted_msg,grace_timer
    frame+=1; wanted_timer=max(0,wanted_timer-1); busted_msg=max(0,busted_msg-1); grace_timer=max(0,grace_timer-1)
    up=any(k in keys for k in ("up","w","ц")); dn=any(k in keys for k in ("down","s","ы"))
    lt=any(k in keys for k in ("left","a","ф")); rt=any(k in keys for k in ("right","d","в"))
    speed=min(speed+0.34,14.0) if up else (max(0.0,speed-0.85) if (dn and speed>0.2) else (max(speed-0.34,-4.5) if dn else speed*0.94))
    steer+=(((-1.0 if lt else 0.0)+(1.0 if rt else 0.0))-steer)*0.3
    if abs(speed)>0.1 and (lt or rt): speed*=0.96; angle+=(6.2 if rt else -6.2)*(1 if speed>0 else -1)
    if "space" in keys: speed*=0.72
    rad=math.radians(angle); nx,ny=cx_pos+math.cos(rad)*speed,cy_pos+math.sin(rad)*speed
    if can_drive(nx,ny): cx_pos,cy_pos=nx,ny
    else: speed*=-0.3
    near_cop=False
    for v in traffic:
        vcx,vcy=max(0,min(19,int(v["x"]//CELL))),max(0,min(19,int(v["y"]//CELL)))
        dp=math.hypot(cx_pos-v["x"],cy_pos-v["y"]); chs=v["pol"] and wanted_timer>0 and dp<2400.0
        if chs and dp<78.0 and abs(speed)<6.5: near_cop=True
        if (vcx,vcy)!=v["cell"]:
            v["cell"]=(vcx,vcy); t_,r_,b_,l_=conns(vcx,vcy); cs,opp=(r_,b_,l_,t_),(v["d"]+2)%4
            ch=[d for d in range(4) if cs[d] and (d!=opp or chs)]
            if chs and ch: ch.sort(key=lambda d: math.hypot(cx_pos-(vcx*CELL+220+DV.__getitem__(d).__getitem__(0)*220),cy_pos-(vcy*CELL+220+DV.__getitem__(d).__getitem__(1)*220))); v["d"]=ch.__getitem__(0)
            else: v["d"]=random.choice(ch) if ch else opp
        tx,ty=lane_pt(vcx,vcy,v["d"]); v["a"]=DA.__getitem__(v["d"]); fx,fy=math.cos(math.radians(v["a"])),math.sin(math.radians(v["a"]))
        sp=12.0 if chs else v["spd"]
        v["x"]+=(tx-v["x"])*0.15+fx*sp; v["y"]+=(ty-v["y"])*0.15+fy*sp
        cdx,cdy=v["x"]-cx_pos,v["y"]-cy_pos; cd=math.hypot(cdx,cdy)
        if 0.1<cd<50.0:
            ps=(50.0-cd)*0.65; v["x"]+=(cdx/cd)*ps; v["y"]+=(cdy/cd)*ps
            bx,by=cx_pos-(cdx/cd)*ps*1.1,cy_pos-(cdy/cd)*ps*1.1
            if can_drive(bx,by): cx_pos,cy_pos=bx,by
            speed=-speed*0.55 if abs(speed)>1.5 else -2.2
            if v["pol"] and grace_timer==0: wanted_timer=650
    if near_cop:
        arrest_timer+=1
        if arrest_timer>=30:
            cx_pos,cy_pos,angle,speed,wanted_timer,arrest_timer,busted_msg,grace_timer=4620.0,4650.0,0.0,0.0,0,0,75,90
            for ov in traffic:
                if math.hypot(ov["x"]-cx_pos,ov["y"]-cy_pos)<380.0: ov["x"],ov["y"]=lane_pt(2,2,0); ov["cell"]=(2,2)
    else: arrest_timer=max(0,arrest_timer-2)
    canvas.delete("all"); render_world(canvas); draw_cockpit(canvas)
    if wanted_timer>0: wc="#ef4444" if (frame//5)%2==0 else "#2563eb"; canvas.create_rectangle(250,12,550,40,fill="#0f172a",outline=wc,width=2); canvas.create_text(400,26,text=f"★ РОЗЫСК ({wanted_timer//30+1}с) ★",fill=wc,font=("Arial",11,"bold"))
    if arrest_timer>0: canvas.create_rectangle(260,46,540,68,fill="#0f172a",outline="#ef4444",width=2); canvas.create_rectangle(262,48,262+int(276*(arrest_timer/30.0)),66,fill="#ef4444"); canvas.create_text(400,57,text="ЗАДЕРЖАНИЕ...",fill="#fff",font=("Arial",9,"bold"))
    if busted_msg>0: canvas.create_rectangle(210,160,590,220,fill="#0f172a",outline="#3b82f6",width=3); canvas.create_text(400,190,text="ВЫ ДОСТАВЛЕНЫ В ПОЛИЦЕЙСКИЙ УЧАСТОК",fill="#f8fafc",font=("Arial",12,"bold"))
    root.after(33,loop)
root=tk.Tk(); root.title("3D Город"); canvas=tk.Canvas(root,width=800,height=600,bg="#0f172a"); canvas.pack()
root.bind("<KeyPress>",on_press); root.bind("<KeyRelease>",on_rel); loop(); root.mainloop()
