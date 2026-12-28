#include "filter.h"
/* Match a case-sensitive prefix, preserving the input order. */
TASK(look){
    INPUT;
    if(!*args||args[1])return 2;
    unsigned n=0;
    for(unsigned i=0;i<size;){
        unsigned start=i,j=0;
        while(i<size&&buf[i++]!='\n'){}
        while(j<i-start&&args[0][j]&&buf[start+j]==args[0][j])++j;
        if(!args[0][j])while(start<i)buf[n++]=buf[start++];
    }
    if(n)write(buf,n);
    return !n;
}
