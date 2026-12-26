#include "../api.h"
APP_ENTRY int app_main(const struct RiscAPI *api,const char *args){
 unsigned n=0;
 if(*args<'0'||*args>'9'||args[1])return 2;
 for(volatile unsigned i=*args-'0';i;i--)n+=i;
 api->putu(n);api->putc('\n');return 0;
}
