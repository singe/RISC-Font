#include "filter.h"
TASK(basename) {
    byte *p=args[0];
    if(!p||args[1])return 2;
    unsigned n=length(p);
    while(n>1&&p[n-1]=='/')--n;
    unsigned i=n;
    while(i&&p[i-1]!='/')--i;
    if(i==n)i=0;
    line(write,p+i,n-i,buf);
    return 0;
}
