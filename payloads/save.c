#include "../api.h"
APP_ENTRY int app_main(const struct RiscAPI *api,const char *args){
 return api->write_file("note",args)?1:0;
}
