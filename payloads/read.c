#include "../api.h"
APP_ENTRY int app_main(const struct RiscAPI *api,const char *args){
 char b[24];if(api->read_file(args,b,sizeof(b))<0)return 1;
 api->puts(b);api->putc('\n');return 0;
}
