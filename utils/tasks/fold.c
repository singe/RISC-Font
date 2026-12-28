#include "filter.h"
TASK(fold){
    INPUT;
    unsigned w=80;
    if(*args){
        byte *p=*args;
        if(p[0]!='-'||p[1]!='w'||args[1])return 2;
        w=0;
        for(p+=2;*p;++p){
            if(*p<'0'||*p>'9')return 2;
            w=w*10+*p-'0';
            if(w>1524)return 2;
        }
        if(!w)return 2;
    }
    unsigned pos=0,k=0;
    byte *out=buf+1536;
    for(unsigned i=0;i<size;++i){
        byte c=buf[i];
        if(c=='\n')pos=0;
        else{
            if(pos==w){out[k++]='\n';pos=0;}
            ++pos;
        }
        out[k++]=c;
        if(k>=255){write(out,k);k=0;}
    }
    if(k)write(out,k);
    return 0;
}
