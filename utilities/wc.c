/* Small original Unix-style wc: counts lines, words, bytes in one guest file. */
#include "stream.h"
int risc_main(const struct RiscAPI *a,int argc,char **argv){
 if(argc>2)return 2;
 char buf[R_FILE_CAPACITY];
 int n=read_source(a,argc==2?argv[1]:0,buf,sizeof(buf));if(n<0)return 1;
 u32 lines=0,words=0,in=0;
 for(int i=0;i<n;i++){
  char c=buf[i];if(c=='\n')lines++;
  if(c==' '||c=='\n'||c=='\t'||c=='\r')in=0;
  else if(!in){words++;in=1;}
 }
 a->putu(lines);a->putc(' ');a->putu(words);a->putc(' ');a->putu((u32)n);a->putc('\n');return 0;
}
