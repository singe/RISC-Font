#include "filter.h"
TASK(dirname) {
    byte *p=args[0];
    if(!p||args[1])return 2;
    unsigned n=length(p);
    while(n&&p[n-1]=='/')--n;
    while(n&&p[n-1]!='/')--n;
    if(!n){buf[0]=p[0]=='/'?'/':'.';p=buf;n=1;}
    while(n>1&&p[n-1]=='/')--n;
    line(write,p,n,buf);
    return 0;
}
