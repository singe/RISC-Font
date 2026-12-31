#include "../../api.h"
/* Count ASCII vowels in the argument, including upper case. */
APP_ENTRY int app_main(const struct RiscAPI *api, const char *args) {
    unsigned n = 0;
    while (*args) {
        char c = *args++ | 32;
        if (c == 'a' || c == 'e' || c == 'i' || c == 'o' || c == 'u') ++n;
    }
    api->puts("Vowels: ");
    api->putu(n);
    api->putc('\n');
    return 0;
}
