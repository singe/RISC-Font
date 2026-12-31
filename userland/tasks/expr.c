#include "filter.h"
/* expr length WORD. The editor limits the entire command to 128 bytes. */
TASK(expr){
    byte *p=args[0];
    if(!p||!args[1]||args[2]||p[0]!='l'||p[1]!='e'||p[2]!='n'||
       p[3]!='g'||p[4]!='t'||p[5]!='h'||p[6])return 2;
    unsigned units=0,tens=0,hundreds=0,i=0;
    for(p=args[1];*p;++p){
        if(++units==10){
            units=0;
            if(++tens==10){tens=0;++hundreds;}
        }
    }
    if(hundreds)buf[i++]='1';
    if(hundreds||tens)buf[i++]='0'+tens;
    buf[i++]='0'+units;buf[i++]='\n';
    write(buf,i);return 0;
}
