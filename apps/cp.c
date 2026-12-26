#include "../api.h"
APP_ENTRY int app_main(const struct RiscAPI *api,const char *args){
    char src[8],buf[R_FILE_CAPACITY+1];unsigned n=0;
    while(*args&&*args!=' '&&n<7)src[n++]=*args++;
    src[n]=0;
    if(n&&*args==' '){
        while(*args==' ')args++;
        if(api->read_file(src,buf,sizeof(buf))>=0&&!api->write_file(args,buf))return 0;
    }
    api->puts("ERR\n");return 1;
}
