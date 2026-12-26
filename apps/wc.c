#include "../api.h"
APP_ENTRY int app_main(const struct RiscAPI *api,const char *args){
    char buf[24];int n=api->read_file(args,buf,sizeof(buf));
    if(n<0){api->puts("ERR\n");return 1;}
    api->putu((unsigned)n);api->puts(" bytes\n");return 0;
}
