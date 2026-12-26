#include "../api.h"
APP_ENTRY int app_main(const struct RiscAPI *api,const char *args){
 if(api->version!=RISC_API_VERSION)return 99;
 api->puts("HELLO ");api->puts(args);api->putc('\n');return 23;
}
