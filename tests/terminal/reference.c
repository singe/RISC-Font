/* Native test oracle; not linked to or executed by the font host. */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define MINI_RV32_RAM_SIZE 0x8004
#define MINIRV32_RAM_IMAGE_OFFSET 0
#define MINIRV32_MMIO_RANGE(n) ((n)==0x5c00 || (n)==0x5c04 || (n)==0x5c08 || (n)==0x5c0c || (n)==0x5c10)
static unsigned char out[4096]; static unsigned used,steps,trapcode,committed;
/* Test-only native equivalent of the bounded ROM-origin bulk transports. */
#define BANK(n) ((n)==0?0x3100:0x3580+((n)-1)*1024)
#define MINIRV32_HANDLE_MEM_STORE_CONTROL(addr,val) do { \
 if((addr)==0x5c00 && used<sizeof(out)) out[used++]=(unsigned char)(val); \
 else if((addr)==0x5c08 || (addr)==0x5c10){ unsigned bank=(val)>>16,count=(val)&65535; if(bank>3||count<4||count>1024||(count&3))abort(); \
 if((addr)==0x5c08)memcpy(image+BANK(bank),image+0x5614,count); else memcpy(image+0x2800,image+BANK(bank),count); } \
 else if((addr)==0x5c0c) committed=(val); else if((addr)!=0x5c04) abort(); \
}while(0)
/* The optional memory-bus macros preserve the original MMIO addresses.
   The untouched upstream core still executes every RV instruction. */
#define MINIRV32_CUSTOM_MEMORY_BUS
#define MINIRV32_STORE4(ofs,val) do { if(MINIRV32_MMIO_RANGE(ofs)) MINIRV32_HANDLE_MEM_STORE_CONTROL(ofs,val); else *(uint32_t*)(image+(ofs))=(val); }while(0)
#define MINIRV32_STORE1(ofs,val) do { if(MINIRV32_MMIO_RANGE(ofs)) MINIRV32_HANDLE_MEM_STORE_CONTROL(ofs,val); else image[(ofs)]=(uint8_t)(val); }while(0)
#define MINIRV32_STORE2(ofs,val) (*(uint16_t*)(image+(ofs))=(val))
#define MINIRV32_LOAD4(ofs) (*(uint32_t*)(image+(ofs)))
#define MINIRV32_LOAD2(ofs) (*(uint16_t*)(image+(ofs)))
#define MINIRV32_LOAD1(ofs) (image[(ofs)])
#define MINIRV32_LOAD2_SIGNED(ofs) (*(int16_t*)(image+(ofs)))
#define MINIRV32_LOAD1_SIGNED(ofs) ((int8_t)image[(ofs)])
#define MINIRV32_POSTEXEC(pc,ir,trap) do{steps++;if(trap)trapcode=trap;}while(0)
#define MINIRV32_IMPLEMENTATION
#include "mini-rv32ima.h"
int main(int argc,char**argv){
 if(argc<2||strlen(argv[1])>128)return 2;
 static uint8_t image[MINI_RV32_RAM_SIZE];
 FILE*f=fopen(argc>2?argv[2]:"terminal/rom.bin","rb");if(!f)return 3;
 size_t n=fread(image,1,0x8001,f);fclose(f);if(!n||n>0x8000)return 4;
 memcpy(image+0x5400,argv[1],strlen(argv[1]));
 if(argc>3){
  f=fopen(argv[3],"rb");if(!f)return 6;
  n=fread(image+0x5604,1,1041,f);fclose(f);if(n>1040)return 7;
  image[0x5600]=(unsigned char)n;image[0x5601]=(unsigned char)(n>>8);
 }
 if(argc>4){
  f=fopen(argv[4],"rb");if(!f)return 8;
  n=fread(image+0x2c00,1,6337,f);fclose(f);
  if(n!=0&&n!=2304&&n!=5504&&n!=6336)return 9;
  image[0x5500]=n==2304?3:n==5504?4:(n==6336);
 }
 struct MiniRV32IMAState s={0};s.extraflags=3;
 MiniRV32IMAStep(&s,image,0,0,100000);
 if(trapcode!=4){fprintf(stderr,"guest fault %u, pc=%x steps=%u\n",trapcode,s.pc,steps);return 5;}
 if(argc>5&&committed){f=fopen(argv[5],"wb");if(!f)return 10;if(committed==3)memset(image+0x4180,0,0x340);fwrite(image+0x2c00,1,6336,f);fclose(f);}
 fwrite(out,1,used,stdout);fprintf(stderr,"guest_steps=%u\n",steps);return 0;
}
