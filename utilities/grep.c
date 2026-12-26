/* Original literal substring line filter; case-sensitive, not regex. */
#include "stream.h"
int risc_main(const struct RiscAPI *a,int argc,char **argv){
 if(argc<2||argc>3||!argv[1][0])return 2;
 const char *pat=argv[1];u8 buf[R_FILE_CAPACITY];
 int n=read_source(a,argc==3?argv[2]:0,buf,sizeof(buf));if(n<0)return 2;
 int matched=0;
 for(int start=0;start<n;){
  int end=start;while(end<n&&buf[end]!='\n')end++;
  int next=end+(end<n);
  for(int j=start;j<end;j++){
   int k=0;while(j+k<end&&pat[k]&&(u8)pat[k]==buf[j+k])k++;
   if(!pat[k]){
    if(r_write(a,R_STDOUT,buf+start,(u32)(next-start))!=next-start)return 2;
    matched=1;break;
   }
  }
  start=next;
 }
 return matched?0:1;
}
