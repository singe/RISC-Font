/* Native test oracle; not linked to or executed by the font host. */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define MINI_RV32_RAM_SIZE 0x4800
#define MINIRV32_RAM_IMAGE_OFFSET 0
#define MINIRV32_MMIO_RANGE(n) ((n)==0x4800 || (n)==0x4804 || (n)==0x4808 || (n)==0x480c)
static unsigned char out[4096]; static unsigned used,steps,trapcode,committed;
#define MINIRV32_HANDLE_MEM_STORE_CONTROL(addr,val) do { if((addr)==0x4800 && used<sizeof(out)) out[used++]=(unsigned char)(val); else if((addr)==0x4808 && (val)<=1024 && (val)>=4 && !((val)&3)) memcpy(image+0x2800,image+0x4214,val); else if((addr)==0x480c) committed=(val)==1; else if((addr)!=0x4804) abort(); }while(0)
#define MINIRV32_POSTEXEC(pc,ir,trap) do{steps++;if(trap)trapcode=trap;}while(0)
#define MINIRV32_IMPLEMENTATION
#include "mini-rv32ima.h"
int main(int argc,char**argv){
 if(argc<2||strlen(argv[1])>128)return 2;
 static uint8_t image[MINI_RV32_RAM_SIZE];
 FILE*f=fopen(argc>2?argv[2]:"rom.bin","rb");if(!f)return 3;
 size_t n=fread(image,1,8960,f);fclose(f);if(!n||n==8960)return 4;
 memcpy(image+0x4000,argv[1],strlen(argv[1]));
 if(argc>3){
  f=fopen(argv[3],"rb");if(!f)return 6;
  n=fread(image+0x4204,1,1041,f);fclose(f);if(n>1040)return 7;
  image[0x4200]=(unsigned char)n;image[0x4201]=(unsigned char)(n>>8);
 }
 if(argc>4){
  f=fopen(argv[4],"rb");if(!f)return 8;
  n=fread(image+0x2300,1,2305,f);fclose(f);
  if(n!=0&&n!=2304)return 9;
  image[0x4100]=(n==2304);
 }
 struct MiniRV32IMAState s={0};s.extraflags=3;
 MiniRV32IMAStep(&s,image,0,0,100000);
 if(trapcode!=4){fprintf(stderr,"guest fault %u, pc=%x steps=%u\n",trapcode,s.pc,steps);return 5;}
 if(argc>5&&committed){f=fopen(argv[5],"wb");if(!f)return 10;fwrite(image+0x2300,1,2304,f);fclose(f);}
 fwrite(out,1,used,stdout);fprintf(stderr,"guest_steps=%u\n",steps);return 0;
}
