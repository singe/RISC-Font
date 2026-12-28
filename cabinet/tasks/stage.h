/* Common Language v1. A task is a freestanding RV32I/ILP32 function.
 * read(dst, n) returns 0 at EOF. write(src, n) consumes the entire span.
 * argv excludes the command name and file operands and ends with NULL.
 * scratch[0..1791] is private. Drain stdin before returning, even on error.
 * The return code of the final stage becomes the shell status. */
typedef unsigned char byte;
typedef unsigned (*stream)(byte *, unsigned);
typedef unsigned (*stage)(stream, stream, byte **, byte *);
