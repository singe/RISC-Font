#include "../../api.h"

/* Count space-delimited words in the guest argument string. */
APP_ENTRY int app_main(const struct RiscAPI *api, const char *args) {
    unsigned words = 0, inside = 0;
    for (; *args; ++args) {
        if (*args == ' ') {
            inside = 0;
        } else if (!inside) {
            ++words;
            inside = 1;
        }
    }
    api->puts("Words: ");
    api->putu(words);
    api->putc('\n');
    return words ? 0 : 1;
}
