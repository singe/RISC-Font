// Native reference runner. Only this verification executable, not the font renderer,
// uses the original mini-rv32ima C emulator. Guest I/O is bounded.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define MINI_RV32_RAM_SIZE 768
#define MINIRV32_RAM_IMAGE_OFFSET 0
#define MINIRV32_MMIO_RANGE(n) ((n)==768)
static unsigned char output[8];
static int used, halted, guest_trap, steps;
#define MINIRV32_HANDLE_MEM_STORE_CONTROL(addr, val) do { if ((addr)==768 && used<8) output[used++]=(unsigned char)(val); else abort(); } while(0)
#define MINIRV32_POSTEXEC(pc, ir, trap) do { steps++; if (trap) { guest_trap=(trap); halted=(trap)==4; } } while(0)
#define MINIRV32_IMPLEMENTATION
#include "mini-rv32ima.h"
int main(int argc,char **argv) {
  if (argc<2 || strlen(argv[1])>8) return 2;
  uint8_t image[MINI_RV32_RAM_SIZE]={0};
  FILE *p=fopen(argc>2?argv[2]:"guest.bin","rb");
  if(!p)return 3;
  size_t n=fread(image,1,512,p); fclose(p); if(n==0 || n>=512)return 4;
  memcpy(image+512,argv[1],strlen(argv[1]));
  if (!strlen(argv[1])) memcpy(image+512,"sum 5",5);
  struct MiniRV32IMAState state={0};
  state.extraflags=3; // machine-mode; EBREAK is handled by POSTEXEC
  MiniRV32IMAStep(&state,image,0,0,128);
  if (!halted) { fprintf(stderr,"Guest did not halt: trap=%d steps=%d\n",guest_trap,steps);return 5;}
  fwrite(output,1,used,stdout);
  fprintf(stderr,"guest_steps=%d\n",steps);
  return 0;
}
