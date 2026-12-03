"""
--------------------------------------------------------------------------
Drink Display (OLED wrapper)
--------------------------------------------------------------------------
License:   
Copyright 2026 Tori Barrera

Redistribution and use in source and binary forms, with or without 
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this 
list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice, 
this list of conditions and the following disclaimer in the documentation 
and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its contributors 
may be used to endorse or promote products derived from this software without 
specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" 
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE 
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE 
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE 
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL 
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR 
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER 
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, 
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE 
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
--------------------------------------------------------------------------

Thin wrapper around the professor's oled_display.py (adafruit_ssd1306).
Shows up to six short lines of text (21 characters per line on the
128x64 OLED) and only redraws when the text changes, because I2C is slow.

If the OLED cannot be initialised, the lines are printed to the terminal so
the rest of the program still runs while you debug the wiring.

Hardware connections (4-pin 0.96" SSD1306 module):
  GND -> GND;  VCC -> 3.3V;  SCL -> P1_28;  SDA -> P1_26   (I2C bus 2)

Software setup:
  sudo pip3 install adafruit-circuitpython-ssd1306 pillow
  font5x8.bin must be in the same folder as this file (needed by text()).

"""
import os

import oled_display as OLED

# ------------------------------------------------------------------------
# Constants
# ------------------------------------------------------------------------

FONT_PATH   = os.path.join(os.path.dirname(os.path.abspath(__file__)), "font5x8.bin")
LINE_HEIGHT = 10     # 8 px font + 2 px gap  -> 6 lines on a 64 px display
MAX_LINES   = 6
MAX_CHARS   = 21     # 128 px / 6 px per character

# ------------------------------------------------------------------------
# Functions / Classes
# ------------------------------------------------------------------------

class DrinkDisplay():
    """ DrinkDisplay """
    oled  = None
    debug = None
    _last = None

    def __init__(self, i2c_bus=2, i2c_address=0x3C, width=128, height=64, debug=False):
        """ Initialize the OLED (falls back to terminal output on failure) """
        self.debug = debug
        self._last = None

        try:
            self.oled = OLED.OLEDDisplay(i2c_bus, i2c_address, width, height)
            self.oled.set_mode_raw()
        except Exception as err:
            print("OLED init failed ({0}) - printing to terminal instead.".format(err))
            self.oled = None

    # End def


    def show(self, *lines):
        """Show up to six lines of text."""
        lines = tuple(str(line)[:MAX_CHARS] for line in lines[:MAX_LINES])

        if lines == self._last:
            return
        self._last = lines

        if self.oled is None:
            print(" | ".join(lines))
            return

        display = self.oled.display
        display.fill(0)

        for i, text in enumerate(lines):
            try:
                display.text(text, 0, i * LINE_HEIGHT, 1, font_name=FONT_PATH)
            except TypeError:
                display.text(text, 0, i * LINE_HEIGHT, 1)

        display.show()

    # End def


    def clear(self):
        """Blank the display."""
        self._last = None
        if self.oled is not None:
            self.oled.display.fill(0)
            self.oled.display.show()

    # End def


    def cleanup(self):
        """Blank the display."""
        self.clear()

    # End def

# End class


# ------------------------------------------------------------------------
# Main script
# ------------------------------------------------------------------------

if __name__ == '__main__':
    import time

    display = DrinkDisplay(debug=True)
    display.show("Drink Dispenser", "OLED test", "Line 3", "123456789012345678901")
    time.sleep(3)
    display.cleanup()
