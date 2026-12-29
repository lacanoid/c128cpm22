"""Where the BDOS spends its time: DRI's and ZSDOS (docs/SPEED.md "The BDOS's own time").

  python3 tests/bdosprof.py [FILES]      after `make cpm22 zsys`; FILES small files on the disk (120)"""
import bisect
import os
import re
import subprocess
import sys
import tempfile

R=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","")
D=tempfile.mkdtemp()+"/"
os.environ["AS_MSGPATH"]=R+"tools/bin"
subprocess.run(["cc","-O2","-w","-o",D+"prof",R+"tests/bdosprof.c"],check=True)
lab=[]
for l in open(R+"build/bdos.lst",errors="replace"):
    m=re.match(r"\s*\d+/([0-9A-F]{4}) : (?:[0-9A-F ]{0,20}|\[\d+\]\s*)\s*(\w+):",l)
    if m: lab.append((int(m[1],16),m[2]))
lab.sort(); ad=[a for a,_ in lab]
W=[("function 2, a character",1,4000),("function 9, a character",2,4000),("read in order, a record",3,1600),("write a new file, a record",4,800),("open the last of the directory",5,20),("read at random, a record",6,1000),("disk reset, a drive logged in",7,10),("function 11, is there a key",8,200)]
BN={2:"CONST",4:"CONOUT",8:"HOME",9:"SELDSK",10:"SETTRK",11:"SETSEC",12:"SETDMA",13:"READ",14:"WRITE",16:"SECTRAN"}
for name,t,n in W:
    subprocess.run([R+"tools/bin/asl","-q","-D","T=%d"%t,"-o",D+"t%d.p"%t,R+"tests/bdosprof.asm"],check=True); subprocess.run([R+"tools/bin/p2bin","-q","-r","$100-$2ff",D+"t%d.p"%t,D+"t%d.com"%t],check=True)
    for which,b in (("DRI",R+"build/bdos.bin"),("ZSDOS",R+"build/zsys/bdos.bin")):
        o=subprocess.run([D+"prof",b,D+"t%d.com"%t,sys.argv[1] if len(sys.argv)>1 else "120"],capture_output=True,text=True,check=True).stdout.split("\n")
        tot=int(o[0].split()[1]); f={}
        for l in o:
            if l[:1]=="A":
                _,a,k=l.split(); a=int(a,16); i=bisect.bisect_right(ad,a)-1; f[lab[i][1] if i>=0 else "?"]=f.get(lab[i][1],0)+int(k)
        bios=", ".join("%s %.2f"%(BN[int(l.split()[1])],int(l.split()[2])/n) for l in o if l[:1]=="B")
        print(f"{name} [{which}]: {tot/n:.0f} cycles; {bios}")
        if which=="DRI": print("     "," ".join("%s %d%%"%(k,round(100*x/tot)) for k,x in sorted(f.items(),key=lambda z:-z[1])[:9]))
