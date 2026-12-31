#include "../../minicrt.h"

/* Two independent cursors and two distinct records use the same windows. */
APP_ENTRY int app_main(const struct RiscAPI *a,const char *args) {
    char b[4];
    int f=r_open(a,"/tmp/big",R_O_RDWR);
    int g=r_open(a,"/data/big",R_O_RDONLY);
    int h=r_open(a,"/tmp/big",R_O_RDONLY);
    if(f<0 || g<0 || h<0 || r_size(a,f)!=8192) return 1;
    if(r_seek(a,f,8192,R_SEEK_SET)!=8192 || r_read(a,f,b,1)!=0 ||
       r_write(a,f,"!",1)!=-1 || r_seek(a,f,8193,R_SEEK_SET)!=-1) return 2;
    if(r_seek(a,f,-8192,R_SEEK_END) || r_seek(a,f,-1,R_SEEK_CUR)!=-1) return 3;
    if(r_seek(a,f,1523,R_SEEK_SET)!=1523 || r_write(a,f,"A\0BC",4)!=4) return 4;
    if(r_seek(a,h,1523,R_SEEK_SET)!=1523 || r_read(a,h,b,4)!=4 ||
       b[0]!='A' || b[1] || b[2]!='B' || b[3]!='C') return 5;
    if(r_read(a,g,b,1)!=1 || b[0]!='S' || r_write(a,g,b,1)!=-1) return 6;
    if(r_seek(a,f,-1,R_SEEK_END)!=8191 || r_write(a,f,"xx",2)!=-1 ||
       r_write(a,f,"Z",1)!=1) return 7;
    if(r_seek(a,h,8191,R_SEEK_SET)!=8191 || r_read(a,h,b,4)!=1 || b[0]!='Z') return 8;
    a->puts("Edges OK\n");
    return 0;
}
