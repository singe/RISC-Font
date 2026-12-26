#include "../api.h"
#include "parse.h"
APP_ENTRY int app_main(const struct RiscAPI *api,const char *args){
    unsigned a,b;
    if(parse(&args,&a)){
        char op=*args;
        if((op=='+'||op=='-')&&(args++,parse(&args,&b))&&!*args){
            if(op=='+')a+=b;
            else if(a<b){api->putc('-');a=b-a;}
            else a-=b;
            api->putu(a);api->putc('\n');return 0;
        }
    }
    api->puts("ERR\n");return 2;
}
