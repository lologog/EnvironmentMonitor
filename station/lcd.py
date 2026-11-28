from time import sleep_ms, sleep_us

class LCD:
    RS = 0x01
    ENABLE = 0x04
    BACKLIGHT = 0x08

    def __init__(self, i2c, address):
        self.i2c = i2c
        self.address = address

        sleep_ms(50)

        # Initialize 4-bit mode
        self._write_nibble(0x30)
        sleep_ms(5)

        self._write_nibble(0x30)
        sleep_us(150)

        self._write_nibble(0x30)
        self._write_nibble(0x20)

        self.command(0x28)
        self.command(0x0C)
        self.command(0x06)
        self.clear()

    def _write(self, value):
        self.i2c.writeto(
            self.address,
            bytes([value | self.BACKLIGHT])
        )

    def _write_nibble(self, value):
        self._write(value)
        self._write(value | self.ENABLE)
        sleep_us(1)
        self._write(value)
        sleep_us(50)

    def _send(self, value, mode=0):
        self._write_nibble((value & 0xF0) | mode)
        self._write_nibble(((value << 4) & 0xF0) | mode)

    def command(self, value):
        self._send(value)

    def clear(self):
        self.command(0x01)
        sleep_ms(2)

    def move_to(self, column, row):
        offset = 0x40 if row == 1 else 0x00
        self.command(0x80 | (offset + column))

    def write(self, text):
        for char in text:
            self._send(ord(char), self.RS)
