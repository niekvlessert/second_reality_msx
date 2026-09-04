# Lens GRAPHIC2 static dictionary

The lens controller uses eight 768-byte pattern chunks and eight 768-byte colour chunks. They are stored here as the logical 6144-byte GRAPHIC2 pattern and colour dictionaries rather than inherited physical ROM-bank payload. The later v2.52 lens name-frame generator consumes this dictionary at runtime; the exact earlier dictionary-generation revision is not claimed recovered.
