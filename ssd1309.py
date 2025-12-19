import framebuf
import time
from machine import Pin


class SSD1309_SPI(framebuf.FrameBuffer):
    def __init__(self, width, height, spi, dc, res, cs, *, col_offset=0):
        self.width = width
        self.height = height
        self.pages = height // 8
        self.buffer = bytearray(self.pages * self.width)
        super().__init__(self.buffer, self.width, self.height, framebuf.MONO_VLSB)

        self.spi = spi
        self.dc = dc if isinstance(dc, Pin) else Pin(dc, Pin.OUT)
        self.res = res if isinstance(res, Pin) else Pin(res, Pin.OUT)
        self.cs = cs if isinstance(cs, Pin) else Pin(cs, Pin.OUT)
        self.col_offset = col_offset & 0x1F  # 0..31

        # Shadow buffer to track last-shown content and a flag for initial full refresh
        self._prev = bytearray(self.pages * self.width)
        self._dirty_all = True

        self.dc.init(Pin.OUT, value=0)
        self.cs.init(Pin.OUT, value=1)
        self.res.init(Pin.OUT, value=1)
        self._hard_reset()
        self._init()

    def _hard_reset(self):
        self.res(0)
        time.sleep_ms(10)
        self.res(1)
        time.sleep_ms(10)

    def _cmd(self, *cmds):
        self.cs(0)
        self.dc(0)
        for c in cmds: self.spi.write(bytes([c]))
        self.cs(1)

    def _data(self, buf):
        self.cs(0)
        self.dc(1)
        self.spi.write(buf)
        self.cs(1)

    def _init(self):
        for c in (
                0xAE,  # display off
                0x20, 0x00,  # memory mode: horizontal
                0xA8, 0x3F,  # multiplex 1/64
                0xD3, 0x00,  # display offset
                0x40,  # start line = 0
                0xA1,  # segment remap (try 0xA0 to flip)
                0xC8,  # COM scan dec (try 0xC0 to flip)
                0xDA, 0x12,  # COM pins config for 128x64
                0x81, 0x7F,  # contrast
                0xD5, 0x80,  # clock divide
                0xD9, 0xF1,  # pre-charge
                0xDB, 0x40,  # VCOM detect
                0xA4,  # resume to RAM content
                0xA6,  # normal display (A7=invert)
                0xAF  # display on
        ):
            self._cmd(c)
        self.fill(0);
        self.show()

    def show(self):
        # Column start address (handles boards that need an offset)
        low = 0x00 | (self.col_offset & 0x0F)
        high = 0x10 | ((self.col_offset >> 4) & 0x0F)

        if self._dirty_all:
            # First-time: push entire frame then sync shadow buffer
            for page in range(self.pages):
                self._cmd(0xB0 | page, low, high)
                start = page * self.width
                end = start + self.width
                self._data(self.buffer[start:end])
            # Sync shadow buffer and clear flag
            self._prev[:] = self.buffer
            self._dirty_all = False
            return

        # Update only pages that changed compared to previous frame
        for page in range(self.pages):
            start = page * self.width
            end = start + self.width
            if self._prev[start:end] != self.buffer[start:end]:
                self._cmd(0xB0 | page, low, high)
                self._data(self.buffer[start:end])
                # Sync shadow for this page
                self._prev[start:end] = self.buffer[start:end]
