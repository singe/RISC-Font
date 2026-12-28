#include "filter.h"
/* Text mode. A lone carriage return is preserved. */
TASK(dos2unix){
    FILTER;
    unsigned n=0;
    buf[size]=0;
    for(unsigned i=0;i<size;++i)
        if(buf[i]!=13||buf[i+1]!=10)buf[n++]=buf[i];
    if(n)write(buf,n);
    return 0;
}
