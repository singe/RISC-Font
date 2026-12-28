#include "filter.h"
/* xargs with its default echo, printable words separated by whitespace. */
TASK(xargs){
    FILTER;
    unsigned n=0,gap=0;
    for(unsigned i=0;i<size;++i){
        byte c=buf[i];
        if(c=='\\'||c=='\''||c=='"')return 2;
        if(c<=32)gap=n!=0;
        else{
            if(gap)buf[n++]=' ';
            gap=0;
            buf[n++]=c;
        }
    }
    buf[n++]='\n';write(buf,n);return 0;
}
