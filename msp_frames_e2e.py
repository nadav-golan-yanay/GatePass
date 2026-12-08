"""Exercise the real SITL MSP handler and flash persistence over TCP."""
import socket, struct, subprocess, time
from pathlib import Path

ROOT=Path('/var/tmp/codex-osd/work/betaflight')
RUN=ROOT/'obj/pages-frames-e2e'
RUN.mkdir(exist_ok=True)
BINARY=ROOT/'obj/betaflight_2026.6.2_SITL'

def crc(data):
    c=0
    for b in data:
        c^=b
        for _ in range(8): c=((c<<1)^ (0xD5 if c&128 else 0))&255
    return c

def read(n):
    out=b''
    while len(out)<n:
        more=sock.recv(n-len(out))
        assert more, 'TCP closed'
        out+=more
    return out

def request(cmd, data=b'', error=False):
    header=struct.pack('<BHH',0,cmd,len(data))
    sock.sendall(b'$X<'+header+data+bytes([crc(header+data)]))
    start=read(3)
    assert start in (b'$X>',b'$X!'), start
    hdr=read(5)
    flags, code, size=struct.unpack('<BHH',hdr)
    payload=read(size)
    assert code==cmd and read(1)[0]==crc(hdr+payload)
    assert (start==b'$X!') == error, (cmd,start,payload)
    return payload

def start():
    global proc,sock
    log=open(RUN/'runtime.log','ab')
    proc=subprocess.Popen([str(BINARY)],cwd=RUN,stdout=log,stderr=log)
    for _ in range(100):
        try:
            sock=socket.create_connection(('127.0.0.1',5761),.2)
            sock.settimeout(5)
            return
        except OSError: time.sleep(.1)
    raise RuntimeError('SITL did not start')

def stop():
    sock.close(); proc.terminate(); proc.wait(timeout=5)

# Fresh configuration, separate from other tests.
script=RUN/'defaults.txt'; script.write_text('defaults nosave\nsave\n')
subprocess.run([str(BINARY),'--config',str(script)],cwd=RUN,capture_output=True,check=True,timeout=30)
start()
try:
    info=request(0x3f00)
    assert info[:4]==b'OP\x01\xff' and len(info)==12
    count=int.from_bytes(info[4:6],'little'); size=(count+7)//8
    legacy=request(84)
    for page in (4,150,255):
        fallback=request(0x3f01,bytes([page]))
        assert fallback[1]==0 and any(fallback[4:])
    expected={}
    rectangles={}
    for page in (1,150,255):
        rect=request(0x3f04,bytes([page]))
        assert len(rect)==6 and rect[0]==page and rect[1]==0

    for page in range(1,256):
        bits=bytearray(size)
        if page!=150:
            for item in range(count):
                if (item+page)%7==0: bits[item//8]|=1<<(item%8)
        expected[page]=bytes([page,1])+struct.pack('<H',count)+bits
        request(0x3f02,bytes([page])+struct.pack('<H',count)+bits)
        assert request(0x3f01,bytes([page]))==expected[page]
    for page in range(1,256):
        rect=bytes([page,page%8,page%3,2+page%20,4])
        request(0x3f05,rect)
        rectangles[page]=rect[:1]+b'\x01'+rect[1:]
        assert request(0x3f04,bytes([page]))==rectangles[page]
    for data in (b'',bytes([0,0,0,4,4]),bytes([150,29,0,4,4]),bytes([150,0,15,4,4]),bytes([150,0,0,1,4])):
        request(0x3f05,data,error=True)
        assert request(0x3f04,bytes([150]))==rectangles[150]
    assert request(84)==legacy, 'Extended pages altered legacy layouts'
    for data in (b'',b'\x00',b'\xff\x00'):
        request(0x3f01,data,error=True)
    valid=bytes([255])+struct.pack('<H',count)+bytes(size)
    for data in (valid[:-1],valid+b'\x00',b'\x00'+valid[1:],b'\xff\x00\x00'+valid[3:]):
        request(0x3f02,data,error=True)
        assert request(0x3f01,b'\xff')==expected[255]
    request(0x3f03,bytes([1,150,5,1,255]))
    for data in (bytes([2,1,5,1,255]),bytes([1,1,255,1,255]),bytes([1,255,5,0,3]),bytes([1,1,5,2,255])):
        request(0x3f03,data,error=True)
    assert request(0x3f00)[6:10]==bytes([150,5,1,255])
    request(250) # EEPROM write
finally: stop()
start()
try:
    assert request(0x3f00)[6:10]==bytes([150,5,1,255])
    for page in range(1,256):
        assert request(0x3f01,bytes([page]))==expected[page]
        assert request(0x3f04,bytes([page]))==rectangles[page]
    assert request(84)==legacy
finally: stop()
print(f'PASS: independent rectangles and all 255 pages, {count} items; fallback, explicit empty, malformed requests, legacy isolation and EEPROM restart')
