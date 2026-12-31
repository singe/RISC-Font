#include "filter.h"
TASK(unexpand){
    FILTER;
    unsigned k=0,initial=1,spaces=0;
    for(unsigned i=0;i<size;++i){
        byte c=buf[i];
        if(initial&&c==' '){
            if(++spaces==8){buf[k++]=9;spaces=0;}
            continue;
        }
        if(initial&&c==9)spaces=0;
        else{
            while(spaces){buf[k++]=' ';--spaces;}
            initial=c=='\n';
        }
        buf[k++]=c;
    }
    while(spaces){buf[k++]=' ';--spaces;}
    if(k)write(buf,k);
    return 0;
}
