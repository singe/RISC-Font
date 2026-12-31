#include "filter.h"
TASK(strings) {
    INPUT;
    unsigned min=4,start=0,out=0;
    if(*args){
        byte *p=*args;
        if(p[0]!='-'||p[1]<'1'||p[1]>'9'||p[2]||args[1])return 2;
        min=p[1]-'0';
    }
    buf[size]=0;
    for(unsigned i=0;i<=size;i++){
        unsigned c=buf[i];
        if(c==9||(c>=32&&c<=126))continue;
        if(i-start>=min){
            while(start<i)buf[out++]=buf[start++];
            buf[out++]='\n';
        }
        start=i+1;
    }
    if(out)write(buf,out);
    return 0;
}
