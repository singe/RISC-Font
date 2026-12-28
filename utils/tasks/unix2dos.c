#include "filter.h"
TASK(unix2dos){
    FILTER;
    byte *out=buf+1536;
    unsigned n=0,last=0;
    for(unsigned i=0;i<size;++i){
        if(buf[i]==10&&last!=13)out[n++]=13;
        out[n++]=last=buf[i];
        if(n>=255){write(out,n);n=0;}
    }
    if(n)write(out,n);
    return 0;
}
