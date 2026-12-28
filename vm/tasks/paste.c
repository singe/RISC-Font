#include "filter.h"
TASK(paste) {
    INPUT;
    byte *p=*args;
    if(!p||p[0]!='-'||p[1]!='s'||args[1])return 2;
    byte sep=9;
    if(p[2]){
        if(p[2]!='d'||!p[3]||p[4])return 2;
        sep=p[3];
    }
    if(!size||buf[size-1]!='\n')buf[size++]='\n';
    for(unsigned i=0;i+1<size;++i)if(buf[i]=='\n')buf[i]=sep;
    write(buf,size);return 0;
}
