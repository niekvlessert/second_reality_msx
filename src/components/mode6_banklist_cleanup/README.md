# Mode-6 redundant terminator-bank cleanup

Frames 3, 6, 16 and 18 retained two-bank lists from the pre-scaled legacy stream. After the v2.52L geometry regeneration, their second banks (154,159,170,173) contain only the three-byte zero-length terminator followed by FF. The preceding bank already contains the complete delta and its own zero-length terminator. v0.11 changes only the four bank-list count bytes from 2 to 1 and leaves those four second banks blank.
