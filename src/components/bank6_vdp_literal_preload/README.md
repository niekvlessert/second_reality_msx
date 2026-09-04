# Bank 6 VDP literal preloads

The first four bytes are two little-endian pointers. Both point to complete literal
VDP streams consumed by kernel routine `$4640`: `VRAM address:u16le`, `length:u8`,
then `length` literal bytes; a zero length terminates the stream. The two CSV files
are canonical logical records. The mapper-bank image and pointer placement are build output.
