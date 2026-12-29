/* bdosprof.c - where the BDOS spends its time, in Z80 cycles by address (tests/bdosprof.py runs it)
 *
 *   bdosprof BDOS.BIN PROG.COM FILES      a RAM disk laid out as our 1581, FILES small files before BIG (200K)
 *
 * The program calls the BIOS's LIST to start and to stop the count. The BIOS's own time is not in it, only how often it is
 * called. The cycles are right for 8080 code and LDIR; the C128's waits for the video chip are not there. */
#define main z80run_main
#include "z80run.c"
#undef main
#define SPT 40
#define OFF 4
#define TR 170
static u8 D[TR][128*SPT]; static int nent; static unsigned long long at[65536], tot, bc[20], stp[20];
static u8 *sec(int blk,int i){int s=blk*16+i;return D[OFF+s/SPT]+s%SPT*128;}
static void ent(const char*n,int ex,int rc,int blk){u8*p=sec(0,0)+0;p=sec(nent/64,nent/4%16)+nent%4*32;nent++;memset(p,0,32);memcpy(p+1,n,11);p[12]=ex;p[15]=rc;for(int i=0;i<(rc+15)/16;i++){p[16+2*i]=blk+i;p[17+2*i]=(blk+i)>>8;}}
static int tm_(u16 pc,u8 op,int tk){int x=op>>6,y=op>>3&7,z=op&7;
 if(x==1)return op==0x76?4:(y==6||z==6)?7:4; if(x==2)return z==6?7:4;
 if(x==0)switch(z){case 0:return y<2?4:y==2?(tk?13:8):y==3?12:(tk?12:7);case 1:return y&1?11:10;case 2:return y<4?7:y<6?16:13;case 3:return 6;case 4:case 5:return y==6?11:4;case 6:return y==6?10:7;default:return 4;}
 switch(z){case 0:return tk?11:5;case 1:return !(y&1)?10:y==1?10:y==3?4:y==5?4:6;case 2:return 10;case 3:return y==0?10:y==1?((M[pc+1]&7)==6?((M[pc+1]>>6)==1?12:15):8):y==4?19:4;case 4:return tk?17:10;case 5:if(!(y&1))return 11;if(y==1)return 17;return 15;default:return z==6?7:11;}}
int main(int c,char**v){FILE*h;int on=0,t=0,s=0;u16 dma=0x80;static const u8 dpb[15]={SPT,0,4,15,0,384&255,384>>8,255,0,0xF0,0,64,0,OFF,0};
 memset(D,0xE5,sizeof D);int nd=atoi(v[3]);char n[12];
 for(int i=0;i<nd;i++){sprintf(n,"F%03d    TXT",i);ent(n,0,8,200+i);}
 for(int e=0;e<13;e++)ent("BIG        ",e,e<12?128:64,4+e*8);
 h=fopen(v[1],"rb");if(!h)return 2;fread(M+0xDA00,1,3584,h);fclose(h);h=fopen(v[2],"rb");if(!h)return 2;fread(M+0x100,1,0xC000,h);fclose(h);
 memcpy(M+0xF100,dpb,15);ww(0xF008,0xF200);ww(0xF00A,0xF100);ww(0xF00C,0xF300);ww(0xF00E,0xF400);
 M[0]=0xC3;ww(1,0xE803);M[5]=0xC3;ww(6,0xDA06);PC=0x100;SP=0xD000;
 for(;;){
  if(PC==0||PC==0xE803)break;
  if(PC>=0xE800&&PC<0xE833){int f=(PC-0xE800)/3;u16 b=BC;if(f==5)on=!on;else if(on)bc[f]++;
   switch(f){case 2:r[7]=0;break;case 4:break;case 8:t=0;break;case 9:if(r[1])s16(2,0);else s16(2,0xF000);break;case 10:t=b;break;case 11:s=b;break;case 12:dma=b;break;
   case 13:memcpy(M+dma,D[t]+s*128,128);r[7]=0;break;case 14:memcpy(D[t]+s*128,M+dma,128);r[7]=0;break;case 16:s16(2,b);break;}
   PC=pop();continue;}
  u16 pc=PC;u8 op=M[pc];int len=1;{int x=op>>6,z=op&7,y=op>>3&7;if(x==0&&(z==6||(z==0&&y>1)))len=2;}
  if(op==0xED||op==0xDD||op==0xFD){unsigned long long b=cyc;u16 bc0=BC;step();u8 o=M[pc+1];int k=o==0xB0||o==0xB8||o==0xB1?21*(u16)(bc0-BC)-5:15;if(op!=0xED)k=15;if(on&&pc>=0xDA00&&pc<0xE800){at[pc]+=k;tot+=k;}continue;}
  step();int tk=len==2&&op!=6?PC!=(u16)(pc+2):((op&0xC7)==0xC0)?PC!=(u16)(pc+1):((op&0xC7)==0xC4)?PC!=(u16)(pc+3):0;
  if(on&&pc>=0xDA00&&pc<0xE800){int k=tm_(pc,op,tk);at[pc]+=k;tot+=k;}
 }
 printf("T %llu\n",tot);for(int i=0;i<17;i++)if(bc[i])printf("B %d %llu\n",i,bc[i]);for(int i=0xDA00;i<0xE800;i++)if(at[i])printf("A %04X %llu\n",i,at[i]);return 0;}
