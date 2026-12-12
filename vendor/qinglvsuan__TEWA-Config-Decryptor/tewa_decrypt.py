import os
import zlib
import struct
import argparse
from Cryptodome.Cipher import AES

def parse_zte_chunk(data, offset):
    """
    Parses a single ZLIB chunk in the ZTE Type 0 payload format.
    A ZTE payload chunk header is 12 bytes:
      - 4 bytes: Decompressed size
      - 4 bytes: Compressed size
      - 4 bytes: More chunks flag (0 = last chunk)
    """
    if offset + 12 > len(data):
        raise ValueError(f"Unexpected end of data at offset {offset}")
        
    dec_sz, comp_sz, more = struct.unpack(">3I", data[offset : offset + 12])
    offset += 12
    
    if offset + comp_sz > len(data):
        raise ValueError(f"Chunk size {comp_sz} exceeds remaining data at offset {offset}")
        
    chunk_data = data[offset : offset + comp_sz]
    offset += comp_sz
    
    return chunk_data, more, offset

def decrypt_tewa(input_path, output_path):
    print(f"[*] Reading encrypted configuration: {input_path}")
    
    with open(input_path, 'rb') as f:
        data = f.read()

    if len(data) < 72:
        raise ValueError("File is too small to be a valid TEWA configuration file.")

    # Check Outer Magic
    magic = data[0:4]
    if magic != b'\x01\x02\x03\x04':
        raise ValueError("Invalid magic bytes. Not a recognized ZTE/TEWA configuration file.")
        
    # The payload chunk size is at offset 64
    outer_chk_sz = struct.unpack(">I", data[64:68])[0]
    outer_payload_offset = 72
    
    if outer_payload_offset + outer_chk_sz > len(data):
        raise ValueError("Outer chunk size exceeds file size. File might be corrupted.")

    print("[*] Extracting AES-ECB encrypted outer payload...")
    outer_payload = data[outer_payload_offset : outer_payload_offset + outer_chk_sz]
    
    # TEWA custom AES-ECB encryption with 16 null bytes
    key = b'\x00' * 16
    cipher = AES.new(key, AES.MODE_ECB)
    
    print("[*] Decrypting outer payload...")
    decrypted_outer = cipher.decrypt(outer_payload)
    
    # Now decrypted_outer contains the inner ZTE Type 0 payload
    inner_magic = decrypted_outer[0:4]
    if inner_magic != b'\x01\x02\x03\x04':
        raise ValueError("Inner payload magic mismatch! Decryption likely failed.")
        
    # Inner payload has a 60-byte header, followed by standard chunks
    inner_offset = 60
    uncompressed_data = bytearray()
    
    print("[*] Decompressing inner ZLIB payload chunks...")
    chunk_count = 0
    while inner_offset < len(decrypted_outer):
        try:
            chunk_data, more, inner_offset = parse_zte_chunk(decrypted_outer, inner_offset)
        except Exception as e:
            print(f"[!] Warning: Chunk parsing failed at offset {inner_offset}: {e}")
            break
            
        try:
            decomp = zlib.decompress(chunk_data)
            uncompressed_data.extend(decomp)
            chunk_count += 1
        except zlib.error as e:
            print(f"[!] Warning: Zlib decompression failed at chunk {chunk_count}: {e}")
            break
            
        if more == 0:
            break
            
    if len(uncompressed_data) == 0:
        raise ValueError("Failed to extract any uncompressed XML data.")
        
    print(f"[*] Successfully extracted {chunk_count} chunk(s).")
    print(f"[*] Total uncompressed size: {len(uncompressed_data)} bytes.")
    
    with open(output_path, 'wb') as f:
        f.write(uncompressed_data)
        
    print(f"[+] Decrypted XML saved to: {output_path}")

def main():
    parser = argparse.ArgumentParser(description="TEWA Series (e.g. TEWA-1102G) db_user_cfg.xml Decryptor")
    parser.add_argument("-i", "--input", required=True, help="Path to the encrypted db_user_cfg.xml file")
    parser.add_argument("-o", "--output", required=True, help="Path to save the decrypted XML file")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input):
        print(f"[-] Error: Input file '{args.input}' does not exist.")
        return
        
    try:
        decrypt_tewa(args.input, args.output)
    except Exception as e:
        print(f"[-] Decryption failed: {e}")

if __name__ == '__main__':
    main()
