#!/usr/bin/env bash
# Gallery v2: 3D + physics in the terminal. Bash 3.2 orchestrates; the system awk (BWK, ships with
# macOS and every Linux) does the float math and renders frames into a char grid. No new deps.
# Usage: bash gallery_v2.sh      (all, Enter between demos)
#        bash gallery_v2.sh 3    (only demo 3)

ESC=$'\033'; R="${ESC}[0m"; B="${ESC}[1m"; D="${ESC}[2m"; G="${ESC}[38;2;53;96;95m"
trap 'printf "%s[?25h%s\n" "$ESC" "$R"; exit' INT TERM
trap 'printf "%s[?25h" "$ESC"' EXIT

read -r -d '' LIB <<'EOF'
function abs(x){ return x<0?-x:x }
function fl(x){ return (x<0 && x!=int(x)) ? int(x)-1 : int(x) }
function cl(v){ return v<0?0:(v>255?255:v) }
function rgb(r,g,b){ return sprintf("\033[38;2;%d;%d;%dm", cl(r), cl(g), cl(b)) }
function bg(r,g,b){ return sprintf("\033[48;2;%d;%d;%dm", cl(r), cl(g), cl(b)) }
function cleargrid(  i){ for(i=0;i<W*H;i++){ ch[i]=" "; co[i]="" } }
function put(x,y,c,col,  i){ x=fl(x+0.5); y=fl(y+0.5); if(x<0||x>=W||y<0||y>=H) return; i=y*W+x; ch[i]=c; co[i]=col }
function puts(x,y,s,col,  k){ for(k=1;k<=length(s);k++) put(x+k-1,y,substr(s,k,1),col) }
function frame(first,  y,x,i,line,last){
  if(!first) printf "\033[%dA", H
  for(y=0;y<H;y++){ line="\r\033[2K  "; last=""
    for(x=0;x<W;x++){ i=y*W+x; if(co[i]!=last){ line=line "\033[0m" co[i]; last=co[i] } line=line ch[i] }
    printf "%s\033[0m\n", line }
  fflush()
}
function nap(s){ fflush(); system("sleep " s) }
EOF

# ── 1 ── globe ────────────────────────────────────────────────────────────────
read -r -d '' P_GLOBE <<'EOF'
BEGIN{
  pi=3.14159265; Rx=20; Ry=10; cx=37; cy=11; ramp=".:-=+*#%@"
  split("AMZN NVDA AAPL TSLA MSFT GOOGL META NFLX JPM V WMT DIS", tk, " ")
  split("47 -122 37 -122 40 -74 51 0 35 139 -23 -46 19 -99 1 103 48 2 -34 151 28 77 52 13", pl, " ")
  lx=-0.45; ly=-0.55; lz=0.70
  for(f=0; f<FR; f++){
    cleargrid(); a=f*0.055; ca=cos(a); sa=sin(a); t=0.38; ct=cos(t); st=sin(t)
    # orbit path behind the planet first
    for(q=0;q<140;q++){ p=2*pi*q/140+a*0.6; u=1.5*cos(p); Z=1.5*sin(p); v=-st*Z; z=ct*Z
      if(z<0 && u*u+v*v<1) continue; put(cx+u*Rx, cy+v*Ry, (z<0?".":"·"), rgb(45,80,80)) }
    for(y=0;y<H;y++) for(x=0;x<W;x++){
      u=(x-cx)/Rx; v=(y-cy)/Ry; d=u*u+v*v
      if(d>1){ if(d<1.13) put(x,y,".",rgb(40,95,110)); continue }
      z=sqrt(1-d); y1=v*ct+z*st; z1=-v*st+z*ct
      wx=u*ca-z1*sa; wz=u*sa+z1*ca; wy=y1
      lat=atan2(-wy, sqrt(wx*wx+wz*wz)); lon=atan2(wx,wz)
      L=u*lx+v*ly+z*lz; if(L<0.06)L=0.06; if(L>1)L=1
      land=sin(2*lon+0.5)*cos(1.6*lat)+0.6*sin(4*lon+1.3)*sin(3*lat+0.7)+0.3*cos(7*lon)*cos(5*lat)
      if(land>0.42){ k=int(L*8.99)+1; put(x,y,substr(ramp,k,1), rgb(25+75*L, 55+153*L, 35+76*L)) }
      else {
        gl=(abs(lat-(pi/9)*int(lat/(pi/9)+(lat<0?-0.5:0.5)))<0.05) || (abs(lon-(pi/6)*int(lon/(pi/6)+(lon<0?-0.5:0.5)))<0.03)
        if(gl) put(x,y,"·",rgb(60+90*L,110+110*L,130+110*L))
        else put(x,y,(L>0.55?"~":(L>0.25?"-":".")), rgb(15+40*L,45+80*L,80+120*L))
      }
    }
    # news pings on the visible face
    for(p=1;p<=12;p++){ la=pl[2*p-1]*pi/180; lo=pl[2*p]*pi/180
      wy=-sin(la); wx=cos(la)*sin(lo); wz=cos(la)*cos(lo)
      u=wx*ca+wz*sa; z1=-wx*sa+wz*ca; v=ct*wy-st*z1; z=st*wy+ct*z1
      if(z>0.2){ ph=(f+p*5)%16; put(cx+u*Rx, cy+v*Ry, (ph<8?"◉":"●"), rgb(242,102,41))
        if(ph<3){ put(cx+u*Rx-2, cy+v*Ry, "(", rgb(255,180,120)); put(cx+u*Rx+2, cy+v*Ry, ")", rgb(255,180,120)) } } }
    # ticker ring: hidden behind the planet, bright in front
    for(i=1;i<=12;i++){ p=2*pi*(i-1)/12+a*0.6; u=1.5*cos(p); Z=1.5*sin(p); v=-st*Z; z=ct*Z
      if(z<0 && u*u+v*v<1.1) continue
      puts(cx+u*Rx-length(tk[i])/2, cy+v*Ry, tk[i], (z>0 ? "\033[1m" rgb(240,250,245) : rgb(80,105,100))) }
    puts(cx-25, H-1, "12 empresas · noticias de todo el mundo · cada 15 min", rgb(140,150,145))
    frame(f==0); nap(0.03)
  }
}
EOF

# ── 2 ── falling layers ───────────────────────────────────────────────────────
read -r -d '' P_TOWERS <<'EOF'
BEGIN{
  srand(3); GR=H-4; bw=14; gap=3
  split("postgres api airflow frontend", tn, " "); split("3 6 5 7", cnt, " ")
  split("FROM pgvector|initdb|healthy", l1, "|"); split("FROM python|apt deps|uv sync|COPY src|alembic|uvicorn", l2, "|")
  split("FROM airflow|pip install|COPY dags|db migrate|scheduler", l3, "|"); split("FROM node|npm ci|COPY src|next build|standalone|assets|next start", l4, "|")
  split("96 96 191|96 208 111|241 157 56|110 200 205", cs, "|")
  nb=0; for(t=1;t<=4;t++){ split(cs[t], c, " "); cr[t]=c[1]; cg[t]=c[2]; cb[t]=c[3]; x0[t]=2+(t-1)*(bw+gap); hh[t]=0
    for(j=1;j<=cnt[t];j++){ nb++; bt[nb]=t; bj[nb]=j; sp[nb]=(t-1)*7+(j-1)*11+int(rand()*4); by[nb]=-2; bv[nb]=0; s[nb]=0
      lab[nb]=(t==1?l1[j]:(t==2?l2[j]:(t==3?l3[j]:l4[j]))) } }
  spin="⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"; np=0
  for(f=0; f<FR; f++){
    cleargrid()
    for(b=1;b<=nb;b++){ t=bt[b]
      if(s[b]==0 && f>=sp[b]){ s[b]=1; bv[b]=0.3 }
      if(s[b]==1){ bv[b]+=0.32; by[b]+=bv[b]; tg=GR-1-hh[t]
        if(by[b]>=tg){ by[b]=tg
          if(bv[b]>1.3){ bv[b]=-bv[b]*0.38
            for(k=0;k<5;k++){ np++; px[np]=x0[t]+(k%2?bw:-1); py[np]=tg; pvx[np]=(k%2?1:-1)*(0.4+rand()*0.9); pvy[np]=-0.3-rand()*0.5; pl[np]=10; pc[np]="·"; pk[np]=rgb(190,185,175) } }
          else { s[b]=2; hh[t]++; sq[b]=3
            if(hh[t]==cnt[t]){ dn[t]=f; for(k=0;k<12;k++){ np++; px[np]=x0[t]+rand()*bw; py[np]=tg-1; pvx[np]=(rand()-0.5)*1.2; pvy[np]=-0.6-rand()*0.9; pl[np]=16; pc[np]="✦"; pk[np]=rgb(96,208,111) } } } } }
      if(s[b]>0){ yy=fl(by[b]+0.5); sh=0.5+0.5*bj[b]/cnt[t]
        col=bg(cr[t]*sh,cg[t]*sh,cb[t]*sh) rgb(8,36,34); w=bw; xs=x0[t]
        if(sq[b]>0){ w=bw+2; xs=x0[t]-1; sq[b]-- }
        for(k=0;k<w;k++) put(xs+k,yy," ",col)
        puts(xs+int((w-length(lab[b]))/2), yy, lab[b], col)
        if(s[b]==1 && bv[b]>1.5) for(k=2;k<bw-2;k+=3){ put(x0[t]+k,yy-1,"·",rgb(cr[t]*0.5,cg[t]*0.5,cb[t]*0.5)); put(x0[t]+k+1,yy-2,".",rgb(cr[t]*0.3,cg[t]*0.3,cb[t]*0.3)) } } }
    for(k=1;k<=np;k++) if(pl[k]>0){ pvy[k]+=0.1; px[k]+=pvx[k]; py[k]+=pvy[k]; pl[k]--; put(px[k],py[k],pc[k],pk[k]) }
    for(x=0;x<W;x++) put(x,GR,"▔",rgb(120,125,120))
    for(t=1;t<=4;t++){ puts(x0[t]+int((bw-length(tn[t]))/2), GR+1, tn[t], "\033[1m" rgb(230,235,230))
      if(dn[t]){ ts=int(dn[t]*0.9); puts(x0[t]+3, GR+2, sprintf("ok %dm%02ds", int(ts/60), ts%60), rgb(96,208,111)); put(x0[t]+3,GR+2,"✓",rgb(96,208,111)); put(x0[t]+4,GR+2," ","") }
      else { put(x0[t]+3, GR+2, substr(spin, (f%10)*3+1, 3), rgb(241,157,56)); puts(x0[t]+5, GR+2, sprintf("capa %d/%d", hh[t], cnt[t]), rgb(130,140,135)) } }
    frame(f==0); nap(0.03)
  }
}
EOF

# ── 3 ── funnel ───────────────────────────────────────────────────────────────
read -r -d '' P_FUNNEL <<'EOF'
function lxw(y){ return 5+(y-2)*(cx-3-5)/8 }
function rxw(y){ return W-6-(y-2)*((W-6)-(cx+3))/8 }
function eject(k){ st[k]=1; vx[k]=(rand()<0.5?-1:1)*(0.8+rand()*0.6); vy[k]=-0.7 }
BEGIN{
  srand(11); cx=35; N=150; n=0; good=0; dup=0; irr=0; gmax=N*0.25; sc=2810/N
  for(f=0; f<FR; f++){
    cleargrid()
    for(y=2;y<=10;y++){ put(lxw(y),y,"\\",rgb(150,150,140)); put(rxw(y),y,"/",rgb(150,150,140)) }
    for(y=11;y<=17;y++){ put(cx-3,y,"│",rgb(150,150,140)); put(cx+3,y,"│",rgb(150,150,140)) }
    for(x=cx-2;x<=cx+2;x++){ put(x,13,"┄",rgb(242,102,41)); put(x,16,"┄",rgb(120,120,115)) }
    puts(cx-15,13,"duplicados ->",rgb(242,102,41)); puts(cx-15,16,"relevancia ->",rgb(150,150,140))
    for(y=18;y<=22;y++){ put(cx-10,y,"│",rgb(150,150,140)); put(cx+10,y,"│",rgb(150,150,140)) }
    put(cx-10,23,"└",rgb(150,150,140)); put(cx+10,23,"┘",rgb(150,150,140)); for(x=cx-9;x<=cx+9;x++) put(x,23,"─",rgb(150,150,140))
    lv=good/gmax*4.3
    for(x=cx-9;x<=cx+9;x++){ hgt=lv+(lv>0.2?0.25*sin(x*0.7+f*0.25):0); if(hgt<0)hgt=0
      fu=int(hgt); for(r=0;r<fu;r++) put(x,22-r,"█",rgb(241,157,56)); fr=hgt-fu
      if(fr>0.12) put(x,22-fu,substr("▁▂▃▄▅▆▇",int(fr*7)*3+1,3),rgb(241,157,56)) }
    if(n<N && rand()<0.9){ n++; x=lxw(2)+2+rand()*(rxw(2)-lxw(2)-4); px[n]=x; py[n]=0; vx[n]=(rand()-0.5)*0.6; vy[n]=0; st[n]=0
      r=rand(); ty[n]=(r<0.19?1:(r<0.76?2:0)) }
    for(k=1;k<=n;k++){ if(st[k]==2) continue
      vy[k]+=0.1; if(st[k]==0 && vy[k]>1.0) vy[k]=1.0; px[k]+=vx[k]; py[k]+=vy[k]; y=py[k]
      if(st[k]==1){ if(y>=H||px[k]<0||px[k]>=W){ st[k]=2; continue } put(px[k],y,"•",(ty[k]==1?rgb(242,102,41):rgb(120,120,115))); continue }
      if(y>=2 && y<11){ l=lxw(y)+1; rr=rxw(y)-1; if(px[k]<l){px[k]=l; vx[k]=abs(vx[k])*0.5+0.3; vy[k]*=0.8} if(px[k]>rr){px[k]=rr; vx[k]=-abs(vx[k])*0.5-0.3; vy[k]*=0.8} }
      else if(y>=11 && y<18){ if(px[k]<cx-2){px[k]=cx-2; vx[k]=abs(vx[k])*0.4} if(px[k]>cx+2){px[k]=cx+2; vx[k]=-abs(vx[k])*0.4} vx[k]*=0.9 }
      else if(y>=18){ if(!sp[k]){ sp[k]=1; vx[k]=(rand()-0.5)*1.4 } if(px[k]<cx-9){px[k]=cx-9; vx[k]=abs(vx[k])} if(px[k]>cx+9){px[k]=cx+9; vx[k]=-abs(vx[k])} }
      if(ty[k]==1 && y>=13){ eject(k); dup++; continue }
      if(ty[k]==2 && y>=16){ eject(k); irr++; continue }
      if(ty[k]==0 && y>=22-lv){ st[k]=2; good++; continue }
      put(px[k],y,"•",(ty[k]==0 && y>=16 ? rgb(96,208,111) : rgb(212,255,254))) }
    puts(49,18,sprintf("traidos      %5d",n*sc),rgb(212,255,254)); puts(49,19,sprintf("duplicados   %5d",dup*sc),rgb(242,102,41))
    puts(49,20,sprintf("irrelevantes %5d",irr*sc),rgb(150,150,140)); puts(49,21,sprintf("noticias     %5d",good*sc),"\033[1m" rgb(241,157,56))
    puts(2,18,"cada punto es",rgb(130,140,135)); puts(2,19,"un articulo",rgb(130,140,135))
    frame(f==0); nap(0.03)
  }
}
EOF

# ── 4 ── database cylinder ────────────────────────────────────────────────────
read -r -d '' P_DB <<'EOF'
function plot(x,y,z,nx,ny,nz,s,  x1,z1,y2,z2,nx1,nz1,ny2,nz2,sx,sy,i,L,k,m,fz){
  x1=x*cA+z*sA; z1=-x*sA+z*cA; y2=y*cT-z1*sT; z2=y*sT+z1*cT
  nx1=nx*cA+nz*sA; nz1=-nx*sA+nz*cA; ny2=ny*cT-nz1*sT; nz2=ny*sT+nz1*cT
  sx=int(cx+x1*Kx+0.5); sy=int(cy-y2*Ky+0.5)
  if(sx<0||sx>=W||sy<0||sy>=H) return
  i=sy*W+sx; if(z2<=zb[i]) return; zb[i]=z2
  L=nx1*lx+ny2*ly+nz2*lz; if(L<0.08)L=0.08; if(L>1)L=1
  k=int(L*(nr-1))+1; ch[i]=substr(ramp,k,1)
  if(on[s]){ m=0.25+0.85*L; fz=fla[s]*140; co[i]=rgb(br[s]*m+fz, bgc[s]*m+fz, bb[s]*m+fz) }
  else { m=0.3+0.7*L; co[i]=rgb(70*m,80*m,80*m) }
}
BEGIN{
  pi=3.14159265; cx=22; cy=11; Kx=14; Ky=7.5; T=0.45; cT=cos(T); sT=sin(T)
  ramp=".,-~:;=!*#$@"; nr=length(ramp); lx=-0.35; ly=0.55; lz=0.76; segH=0.42; gp=0.3
  split("214 140 80|200 205 210|241 190 60", cs, "|")
  for(s=1;s<=3;s++){ split(cs[s],c," "); br[s]=c[1]; bgc[s]=c[2]; bb[s]=c[3]; act[s]=15+(s-1)*30 }
  split("bronze|silver|gold", nm, "|"); split("JSON crudo|articulos unicos|hechos + tono", ds, "|")
  split("0001-0002|0003-0004|0005-0006", mg, "|")
  nt=150; for(i=0;i<nt;i++){ CT[i]=cos(2*pi*i/nt); STt[i]=sin(2*pi*i/nt) }
  for(f=0; f<FR; f++){
    cleargrid(); for(i=0;i<W*H;i++) zb[i]=-99
    A=f*0.06; cA=cos(A); sA=sin(A)
    for(s=1;s<=3;s++){ y0=-0.93+(s-1)*(segH+gp); y1=y0+segH; on[s]=(f>=act[s]); d=f-act[s]; fla[s]=(d>=0&&d<7)?(7-d)/7:0
      for(i=0;i<nt;i++) for(hh=y0;hh<=y1+0.001;hh+=0.05) plot(CT[i],hh,STt[i],CT[i],0,STt[i],s)
      for(r=0;r<=1.0;r+=0.04) for(i=0;i<nt;i++) plot(r*CT[i],y1,r*STt[i],0,1,0,s)
      row=int(cy-((y0+segH/2)*cT-sT*0.5)*Ky+0.5)
      if(on[s]){ put(46,row,"✓",rgb(96,208,111)); puts(48,row,nm[s],"\033[1m" rgb(br[s],bgc[s],bb[s])); puts(56,row,ds[s],rgb(180,185,180)); puts(48,row+1,"migraciones " mg[s],rgb(110,120,115)) }
      else { put(46,row,substr("⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏",(f%10)*3+1,3),rgb(110,120,115)); puts(48,row,nm[s],rgb(90,100,95)) } }
    if(f>act[3]+10) puts(10,H-1,"Postgres 17 + pgvector listo · 0006 migraciones aplicadas",rgb(150,160,155))
    frame(f==0); nap(0.02)
  }
}
EOF

# ── 5 ── spring checklist ─────────────────────────────────────────────────────
read -r -d '' P_SPRING <<'EOF'
BEGIN{
  n=split("Docker instalado|Docker corriendo|Docker Compose v2|Memoria para Docker|Disco libre|Puerto 3000 (frontend)|Puerto 8000 (api)|Puerto 8080 (airflow)", it, "|")
  split("27.3.1|colima|v2.29|6 GB|41 GB|ocupado por node|libre|libre", inf, "|")
  hint="  -> uso FRONTEND_HOST_PORT=3001 automaticamente"
  for(i=1;i<=n;i++){ x[i]=50; v[i]=0; s0[i]=(i-1)*4; set[i]=-1 }
  for(f=0; f<FR; f++){
    cleargrid(); puts(0,0,"Chequeando tu maquina",  "\033[1m" rgb(230,235,230))
    for(i=1;i<=n;i++){ if(f<s0[i]) continue
      if(set[i]<0){ a=-0.16*x[i]-0.26*v[i]; v[i]+=a; x[i]+=v[i]; if(abs(x[i])<0.3 && abs(v[i])<0.2){ x[i]=0; set[i]=f } }
      k=(set[i]<0)?-1:f-set[i]; off=x[i]; bad=(i==6)
      if(bad && k>=0 && k<22) off=2.6*sin(k*1.9)*exp(-k*0.17)
      y=1+i; xs=3+off
      if(k<0) ic="○"; else if(k<2) ic="●"; else ic=(bad?"✗":"✓")
      icc=(k<2?rgb(150,150,140):(bad?rgb(242,102,41):rgb(96,208,111)))
      if(k>=2 && k<4) icc=(bad?bg(90,30,10):bg(25,70,35)) icc
      put(xs,y,ic,icc); puts(xs+2,y,it[i],(bad&&k>=2?rgb(242,102,41):rgb(225,230,225)))
      if(k>=2) puts(xs+26,y,inf[i],(bad?rgb(242,102,41):rgb(120,130,125))) }
    if(set[6]>=0 && f-set[6]>24){ m=int((f-set[6]-24)*1.5); puts(3,n+2,substr(hint,1,m),rgb(130,140,135)) }
    frame(f==0); nap(0.03)
  }
}
EOF

# ── 6 ── warp starfield ───────────────────────────────────────────────────────
read -r -d '' P_WARP <<'EOF'
BEGIN{
  srand(5); cx=W/2; cy=H/2; N=110; Kx=18; Ky=8; spin="⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
  for(i=0;i<N;i++){ X[i]=rand()*2-1; Y[i]=rand()*2-1; Z[i]=0.05+rand()*0.95 }
  for(f=0; f<FR; f++){
    cleargrid(); spd=0.004+(f<60?f:60)/60*0.03
    for(i=0;i<N;i++){ Z[i]-=spd
      if(Z[i]<=0.03){ X[i]=rand()*2-1; Y[i]=rand()*2-1; Z[i]=1; continue }
      sx=cx+X[i]/Z[i]*Kx; sy=cy+Y[i]/Z[i]*Ky; pz=Z[i]+spd*2.5; qx=cx+X[i]/pz*Kx; qy=cy+Y[i]/pz*Ky
      if(sx<0||sx>=W||sy<0||sy>=H){ X[i]=rand()*2-1; Y[i]=rand()*2-1; Z[i]=1; continue }
      tb=0.25+spd*18; for(q=1;q<=3;q++){ tt=q/4; put(qx+(sx-qx)*tt, qy+(sy-qy)*tt, "·", rgb(40*tb+20,80*tb+30,80*tb+30)) }
      if(Z[i]>0.6) put(sx,sy,"·",rgb(100,120,120)); else if(Z[i]>0.3) put(sx,sy,"•",rgb(170,205,205)); else put(sx,sy,"✦","\033[1m" rgb(212,255,254)) }
    bx=cx-19; by=cy-2; bc=bg(8,36,34)
    for(y=by;y<=by+4;y++) for(x=bx;x<bx+38;x++) put(x,y," ",bc)
    put(bx+2,by+1,substr(spin,(f%10)*3+1,3),bc rgb(241,157,56)); puts(bx+4,by+1,"construyendo imagenes",bc "\033[1m" rgb(230,235,230))
    p=f/(FR-1); fw=int(p*26); for(k=0;k<26;k++) put(bx+2+k,by+2,(k<fw?"█":"░"),bc (k<fw?rgb(96,208,111):rgb(40,70,65)))
    puts(bx+30,by+2,sprintf("%3d%%",p*100),bc rgb(200,210,205)); ts=int(f*0.6)
    puts(bx+2,by+3,sprintf("api · airflow · frontend     %dm%02ds",int(ts/60),ts%60),bc rgb(130,150,145))
    frame(f==0); nap(0.03)
  }
}
EOF

# ── 7 ── newton cradle loader ─────────────────────────────────────────────────
read -r -d '' P_CRADLE <<'EOF'
BEGIN{
  cx=W/2; Lr=5; split("-8 -4 0 4 8", bx, " ")
  for(f=0; f<FR; f++){
    cleargrid(); s=sin(f*0.2)
    for(x=cx-12;x<=cx+12;x++) put(x,0,"━",rgb(150,150,140))
    for(b=1;b<=5;b++){ ang=0; if(b==1 && s<0) ang=s*0.75; if(b==5 && s>0) ang=s*0.75
      ox=cx+bx[b]; ex=ox+sin(ang)*Lr*2; ey=cos(ang)*Lr
      for(q=1;q<=4;q++){ tt=q/5; put(ox+(ex-ox)*tt, ey*tt, "·", rgb(110,115,110)) }
      put(ex,ey,"●",(b==1||b==5)?rgb(96,208,111):rgb(53,140,120)) }
    if(abs(s)<0.12){ put(cx-10,Lr,"*",rgb(241,157,56)); put(cx+10,Lr,"*",rgb(241,157,56)) }
    puts(cx-17,Lr+2,"esperando que arranque el scheduler",rgb(200,205,200)); ts=int(f*0.3)
    puts(cx-4,Lr+3,sprintf("%dm%02ds",int(ts/60),ts%60),rgb(120,130,125))
    frame(f==0); nap(0.03)
  }
}
EOF

# ── 8 ── fireworks ────────────────────────────────────────────────────────────
read -r -d '' P_FIRE <<'EOF'
BEGIN{
  srand(9); split("0 12 22 34 44 54", lt, " "); split("96 208 111|242 102 41|241 157 56|212 255 254|96 96 191|255 205 156", cs, "|")
  nr=0; np=0; msg="Todo listo  -  http://localhost:3000"; msg2="abriendo el dashboard..."
  for(f=0; f<FR; f++){
    cleargrid()
    for(i=1;i<=6;i++) if(f==lt[i]){ nr++; rx[nr]=10+rand()*(W-20); ry[nr]=H-1; rvy[nr]=-(1.15+rand()*0.35); rvx[nr]=(rand()-0.5)*0.3; ra[nr]=1; rc[nr]=i }
    for(r=1;r<=nr;r++) if(ra[r]){ rvy[r]+=0.03; rx[r]+=rvx[r]; ry[r]+=rvy[r]
      put(rx[r],ry[r]+1,"·",rgb(241,157,56)); put(rx[r],ry[r],"•",rgb(255,230,190))
      if(rvy[r]>=-0.1){ ra[r]=0; split(cs[rc[r]],c," ")
        for(k=0;k<48;k++){ np++; an=6.2832*k/48+rand()*0.1; sp=0.35+rand()*0.55; px[np]=rx[r]; py[np]=ry[r]
          pvx[np]=cos(an)*sp*2; pvy[np]=sin(an)*sp; pm[np]=22+rand()*14; pl[np]=pm[np]; pr[np]=c[1]; pg[np]=c[2]; pb[np]=c[3] } } }
    for(k=1;k<=np;k++) if(pl[k]>0){ pvx[k]*=0.94; pvy[k]=pvy[k]*0.94+0.035; px[k]+=pvx[k]; py[k]+=pvy[k]; pl[k]--; q=pl[k]/pm[k]
      c1=(q>0.75?"✦":(q>0.5?"*":(q>0.3?"+":(q>0.15?"·":".")))); m=0.3+0.7*q; put(px[k],py[k],c1,rgb(pr[k]*m,pg[k]*m,pb[k]*m)) }
    if(f>=70){ m=int((f-70)*1.5); x=int((W-length(msg)-2)/2); put(x,int(H/2),"✓","\033[1m" rgb(96,208,111)); puts(x+2,int(H/2),substr(msg,1,m),"\033[1m" rgb(240,245,240))
      if(m>length(msg)) puts(int((W-length(msg2))/2),int(H/2)+1,substr(msg2,1,m-length(msg)),rgb(140,150,145)) }
    frame(f==0); nap(0.03)
  }
}
EOF

run() { printf '%s[?25l' "$ESC"; awk -v W="$1" -v H="$2" -v FR="$3" "$LIB
$4"; printf '%s[?25h' "$ESC"; }
title() { printf '\n%s%s[%s]%s %s%s%s\n%s  %s%s\n\n' "$B" "$G" "$1" "$R" "$B" "$2" "$R" "$D" "$3" "$R"; }

d1() { title 1 "Planeta 3D" "Intro. Esfera con luz, continentes y meridianos; pings de noticias; los 12 tickers orbitan y se ocultan detrás."; run 76 23 160 "$P_GLOBE"; }
d2() { title 2 "Capas que caen con gravedad" "Build. Cada capa Docker cae, rebota con amortiguación, se aplasta al tocar y levanta polvo; torre completa = chispas."; run 70 18 140 "$P_TOWERS"; }
d3() { title 3 "Embudo de partículas" "Primeros datos. Cada punto es un artículo: rebota en las paredes, los duplicados y los irrelevantes salen expulsados, las noticias llenan el balde."; run 70 24 240 "$P_FUNNEL"; }
d4() { title 4 "Base de datos 3D" "Migraciones. Cilindro con z-buffer y luz; cada capa medallion se enciende con un destello cuando su migración termina."; run 76 23 120 "$P_DB"; }
d5() { title 5 "Checklist con resorte" "Chequeos. Cada línea entra con física de resorte (rebote y asentamiento); el error tiembla y muestra cómo lo arregla."; run 70 12 96 "$P_SPRING"; }
d6() { title 6 "Hiperespacio" "Espera larga. Campo de estrellas 3D con perspectiva y estelas que acelera; arriba, la tarjeta de progreso."; run 72 19 170 "$P_WARP"; }
d7() { title 7 "Péndulo de Newton" "Spinner para esperas cortas (scheduler, health checks)."; run 40 10 130 "$P_CRADLE"; }
d8() { title 8 "Fuegos artificiales" "Cierre. Partículas con gravedad y fricción del aire que se apagan; después aparecen el mensaje y la URL."; run 72 22 140 "$P_FIRE"; }

DEMOS=(d1 d2 d3 d4 d5 d6 d7 d8)
if [ -n "$1" ]; then "${DEMOS[$(($1 - 1))]}"; exit; fi
for i in "${!DEMOS[@]}"; do
  "${DEMOS[$i]}"
  if [ -t 0 ] && ((i < ${#DEMOS[@]} - 1)); then printf '\n  %sEnter → siguiente (%d/%d)%s' "$D" $((i + 2)) ${#DEMOS[@]} "$R"; read -r _; fi
done
printf '\n'
