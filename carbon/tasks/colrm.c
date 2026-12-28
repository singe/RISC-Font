#include "filter.h"
/* Printable byte columns, optionally through the end of each line. */
TASK(colrm){
    INPUT;
    unsigned lo=0,hi=~0u;
    for(unsigned k=0;args[k];++k){
        if(k>1)return 2;
        unsigned n=0;
        for(byte *p=args[k];*p;++p){
            if(*p<'0'||*p>'9')return 2;
            n=n*10+*p-'0';
            if(n>1524)return 2;
        }
        if(!n)return 2;
        if(k)hi=n;else lo=n;
    }
    if(!lo||hi<lo)return 2;
    unsigned col=0,n=0;
    for(unsigned i=0;i<size;++i){
        byte c=buf[i];
        col=c=='\n'?0:col+1;
        if(col<lo||col>hi)buf[n++]=c;
    }
    if(n)write(buf,n);
    return 0;
}
