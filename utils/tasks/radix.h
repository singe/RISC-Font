#include "filter.h"
/* RFC 4648 encoding. The last partial group is zero-filled and padded.
 * Wrap at 76 columns like GNU base32 and base64. */
TASK(NAME){
    FILTER;
    unsigned n=0,total=0,bits=0,acc=0;
    byte *out=buf+1536;
    for(unsigned i=0;i<size;++i){
        acc=(acc<<8)|buf[i];bits+=8;
        while(bits>=WIDTH||(bits&&i+1==size)){
            unsigned c;
            if(bits>=WIDTH){bits-=WIDTH;c=(acc>>bits)&((1<<WIDTH)-1);}
            else{c=(acc<<(WIDTH-bits))&((1<<WIDTH)-1);bits=0;}
#if WIDTH == 6
            out[n++]=c<26?'A'+c:c<52?'a'+c-26:c<62?'0'+c-52:c==62?'+':'/';
#else
            out[n++]=c<26?'A'+c:'2'+c-26;
#endif
            ++total;
            if(n==76){out[n++]='\n';write(out,n);n=0;}
        }
    }
    unsigned mask=WIDTH==6?3:7;
    while(total++ & mask){
        out[n++]='=';
        if(n==76){out[n++]='\n';write(out,n);n=0;}
    }
    if(n){out[n++]='\n';write(out,n);}
    return 0;
}
