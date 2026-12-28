#include "filter.h"
TASK(test) {
    byte *a=args[0];
    if(!a)return 1;
    byte *b=args[1];
    if(!b)return !*a;
    byte *c=args[2];
    if(!c){
        if(a[0]=='!'&&!a[1])return !!*b;
        if(*a=='-'&&a[1]&&!a[2]){
            if(a[1]=='n')return !*b;
            if(a[1]=='z')return !!*b;
        }
        return 2;
    }
    if(args[3])return 2;
    unsigned invert=*b=='!';
    if(b[invert]!='='||b[invert+1])return 2;
    while(*a&&*a==*c){++a;++c;}
    return (*a!=*c)^invert;
}
