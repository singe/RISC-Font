#include "filter.h"
static byte hex(unsigned c){return c<10?'0'+c:'a'+c-10;}
TASK(NAME){
    INPUT;
#ifdef PLAIN
    if(!args[0]||args[0][0]!='-'||args[0][1]!='p'||args[0][2]||args[1])return 2;
    unsigned width=30;
#else
    if(!args[0]||!args[1]||!args[2]||args[3])return 2;
    byte *a=args[0],*t=args[1],*v=args[2];
    if(a[0]!='-'||a[1]!='A'||a[2]!='n'||a[3]||t[0]!='-'||t[1]!='t'||t[2]!='x'||t[3]!='1'||t[4]||v[0]!='-'||v[1]!='v'||v[2])return 2;
    unsigned width=16;
#endif
    byte *out=buf+1536;
    unsigned n=0,col=0;
    for(unsigned i=0;i<size;++i){
        byte c=buf[i];
#ifndef PLAIN
        out[n++]=' ';
#endif
        out[n++]=hex(c>>4);
        out[n++]=hex(c&15);
        if(++col==width||i+1==size){out[n++]='\n';write(out,n);n=col=0;}
    }
    return 0;
}
