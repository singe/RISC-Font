#include "../../minicrt.h"

/* Deliberately exit without consuming the input. */
APP_ENTRY int app_main(const struct RiscAPI *api, const char *args) {
    api->puts(args);
    api->putc(' ');
    api->putu(143);
    api->putc('\n');
    return 0;
}
