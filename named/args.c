#include "../minicrt.h"
/* Real independent argv consumer, linked after firmware compilation.
   Print each argument on a separate line with its byte length. */
int risc_main(const struct RiscAPI *a,int argc,char **argv){
 for(int i=1;i<argc;i++){
  u32 n=0;while(argv[i][n])n++;
  a->putu(n);a->putc(':');a->puts(argv[i]);a->putc('\n');
 }
 return 0;
}
