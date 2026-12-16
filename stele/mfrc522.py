# Pilote minimal du lecteur RFID RC522 (SPI), adapté de wendlers/micropython-mfrc522 (MIT).
# Ne garde que la lecture de l'UID.
from machine import Pin, SPI


class MFRC522:
    OK = 0
    NOTAGERR = 1
    ERR = 2

    def __init__(self, sck, mosi, miso, rst, cs):
        self.rst = Pin(rst, Pin.OUT)
        self.cs = Pin(cs, Pin.OUT)
        self.rst.value(0)
        self.cs.value(1)
        self.spi = SPI(2, baudrate=1000000, polarity=0, phase=0,
                       sck=Pin(sck), mosi=Pin(mosi), miso=Pin(miso))
        self.rst.value(1)
        self._wreg(0x01, 0x0F)  # reset
        self._wreg(0x2A, 0x8D)
        self._wreg(0x2B, 0x3E)
        self._wreg(0x2D, 30)
        self._wreg(0x2C, 0)
        self._wreg(0x15, 0x40)
        self._wreg(0x11, 0x3D)
        self._sflags(0x14, 0x03)  # antenne ON

    def _wreg(self, reg, val):
        self.cs.value(0)
        self.spi.write(bytes([(reg << 1) & 0x7E, val]))
        self.cs.value(1)

    def _rreg(self, reg):
        self.cs.value(0)
        self.spi.write(bytes([((reg << 1) & 0x7E) | 0x80]))
        val = self.spi.read(1)
        self.cs.value(1)
        return val[0]

    def _sflags(self, reg, mask):
        self._wreg(reg, self._rreg(reg) | mask)

    def _cflags(self, reg, mask):
        self._wreg(reg, self._rreg(reg) & ~mask)

    def _tocard(self, send):
        recv = []
        bits = 0
        stat = self.ERR
        irq_en, wait_irq = 0x77, 0x30
        self._wreg(0x02, irq_en | 0x80)
        self._cflags(0x04, 0x80)
        self._sflags(0x0A, 0x80)
        self._wreg(0x01, 0x00)
        for c in send:
            self._wreg(0x09, c)
        self._wreg(0x01, 0x0C)  # transceive
        self._sflags(0x0D, 0x80)
        i = 2000
        while True:
            n = self._rreg(0x04)
            i -= 1
            if i == 0 or (n & 0x01) or (n & wait_irq):
                break
        self._cflags(0x0D, 0x80)
        if i and (self._rreg(0x06) & 0x1B) == 0:
            stat = self.OK
            if n & irq_en & 0x01:
                stat = self.NOTAGERR
            else:
                n = self._rreg(0x0A)
                lbits = self._rreg(0x0C) & 0x07
                bits = (n - 1) * 8 + lbits if lbits else n * 8
                n = min(max(n, 1), 16)
                for _ in range(n):
                    recv.append(self._rreg(0x09))
        return stat, recv, bits

    def lire_uid(self):
        """Renvoie l'UID du badge en hexa (ex: 'A1B2C3D4'), ou None si aucun badge."""
        self._wreg(0x0D, 0x07)
        # 0x52 (WUPA) réveille aussi un badge déjà lu : la lecture reste stable si on le laisse posé
        stat, _, bits = self._tocard([0x52])
        if stat != self.OK or bits != 0x10:
            return None
        self._wreg(0x0D, 0x00)
        stat, uid, _ = self._tocard([0x93, 0x20])
        if stat != self.OK or len(uid) != 5 or uid[0] ^ uid[1] ^ uid[2] ^ uid[3] != uid[4]:
            return None
        return "".join("{:02X}".format(b) for b in uid[:4])
