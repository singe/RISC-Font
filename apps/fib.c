#include "../api.h"
#include "parse.h"
APP_ENTRY int app_main(const struct RiscAPI *api,const char *args){
    unsigned n,a=0,b=1;
    if(!parse(&args,&n)||*args||n<1||n>15){api->puts("ERR\n");return 2;}
    while(n--){api->putu(a);if(n)api->putc(' ');unsigned c=a+b;a=b;b=c;}
    api->putc('\n');return 0;
}
