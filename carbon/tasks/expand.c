#include "filter.h"
TASK(expand){
    FILTER;
    byte *out=buf+1536;
    unsigned col=0,n=0;
    for(unsigned i=0;i<size;++i){
        byte c=buf[i];
        if(c==9){
            do{out[n++]=' ';}while(++col&7);
        }else{
            out[n++]=c;
            col=c=='\n'?0:col+1;
        }
        if(n>248){write(out,n);n=0;}
    }
    if(n)write(out,n);
    return 0;
}
