#include "filter.h"
/* Space-free format, %s, %% and backslash escapes. Reuse the format. */
TASK(printf) {
    byte *fmt=*args++;
    if(!fmt)return 2;
    unsigned n=0;
    byte **before;
    do {
        before=args;
        for(byte *p=fmt;*p;++p) {
            unsigned c=*p;
            if(c=='%'){
                c=*++p;
                if(c=='s'){
                    if(*args)for(byte *q=*args++;*q;++q)buf[n++]=*q;
                    continue;
                }
                if(c!='%')return 2;
            }else if(c=='\\'){
                c=*++p;
                if(c=='n')c=10;
                else if(c=='t')c=9;
                else if(c!='\\')return 2;
            }
            buf[n++]=c;
        }
        if(n)write(buf,n);
        n=0;
    }while(*args&&before!=args);
    return 0;
}
