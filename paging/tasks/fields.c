#include "filter.h"
/* fields [-s] [-dX] [-oY] LIST. LIST is a union of 1-based
 * numbers and closed/open ranges, in input order. Up to 128 columns. */
static __attribute__((noinline)) unsigned parse(byte **args,byte *keep);
TASK(fields){
    INPUT;
    byte *keep=buf+1536;
    if(!parse(args,keep))return 2;
    unsigned d=keep[129], join=keep[130], skip=keep[131];
    unsigned i=0,out=0;
    while(i<size){
        unsigned col=1, first=1;
        for(;;){
            unsigned a=i;
            while(i<size && buf[i]!=d && buf[i]!='\n')++i;
            unsigned end=i==size || buf[i]=='\n';
            if(col==1 && end){
                if(skip)break;
            }else if(col>128 || !keep[col]){
                if(end)break;
                ++col;++i;continue;
            }
            if(!first)buf[out++]=join;
            first=0;
            while(a<i)buf[out++]=buf[a++];
            if(end)break;
            ++col;++i;
        }
        if(col>1 || !skip)buf[out++]='\n';
        ++i;
    }
    if(out)write(buf,out);
    return 0;
}
static __attribute__((noinline)) unsigned parse(byte **args,byte *keep){
    unsigned delim=':',join=0,skip=0;
    for(unsigned i=0;i<=128;i++)keep[i]=0;
    byte *p;
    while((p=*args++)!=0 && *p=='-'){
        if(p[1]=='s' && !p[2])skip=1;
        else if(!p[1] || !p[2] || p[3])return 0;
        else if(p[1]=='d')delim=p[2];
        else if(p[1]=='o')join=p[2];
        else return 0;
    }
    if(!p || *args)return 0;
    for(;;){
        unsigned lo=0,hi=0;
        while(*p>='0' && *p<='9'){
            lo=lo*10+*p++-'0';
            if(lo>128)return 0;
        }
        if(!lo)return 0;
        if(*p=='-'){
            ++p;
            if(!*p||*p==',')hi=128;
            else while(*p>='0' && *p<='9'){
                hi=hi*10+*p++-'0';
                if(hi>128)return 0;
            }
            if(hi<lo)return 0;
        }else hi=lo;
        for(unsigned j=lo;j<=hi;++j)keep[j]=1;
        if(!*p)break;
        if(*p++!=',')return 0;
    }
    keep[129]=delim;keep[130]=join?join:delim;keep[131]=skip;
    return 1;
}
