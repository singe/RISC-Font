/* Native test oracle; not linked to or executed by the font host. */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define MINI_RV32_RAM_SIZE 0x4100
#define MINIRV32_RAM_IMAGE_OFFSET 0
#define MINIRV32_MMIO_RANGE(n) ((n)==0x4100)
static unsigned char out[4096]; static unsigned used,steps,trapcode;
#define MINIRV32_HANDLE_MEM_STORE_CONTROL(addr,val) do { if((addr)==0x4100 && used<sizeof(out)) out[used++]=(unsigned char)(val); else abort(); }while(0)
#define MINIRV32_POSTEXEC(pc,ir,trap) do{steps++;if(trap)trapcode=trap;}while(0)
#define MINIRV32_IMPLEMENTATION
#include "mini-rv32ima.h"
int main(int argc,char**argv){
 if(argc<2||strlen(argv[1])>64)return 2;
 static uint8_t image[MINI_RV32_RAM_SIZE];
 FILE*f=fopen(argc>2?argv[2]:"shell.bin","rb");if(!f)return 3;
 size_t n=fread(image,1,4096,f);fclose(f);if(!n||n==4096)return 4;
 memcpy(image+0x4000,argv[1],strlen(argv[1]));
 struct MiniRV32IMAState s={0};s.extraflags=3;
 MiniRV32IMAStep(&s,image,0,0,100000);
 if(trapcode!=4){fprintf(stderr,"guest fault %u, pc=%x steps=%u\n",trapcode,s.pc,steps);return 5;}
 fwrite(out,1,used,stdout);fprintf(stderr,"guest_steps=%u\n",steps);return 0;
}
