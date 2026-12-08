"""
--------------------------------------------------------------------------
Push Button / Debounced Input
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

Debounced inputs for the drink dispenser.

  DebouncedInput - base class: only changes state once the pin has been
                   stable for debounce_s seconds.
  PushButton     - active-LOW button (one leg to GPIO, other leg to GND,
                   internal pull-up).  Tracks press / release / hold time.

Unlike the class button library, nothing here blocks: call update() once
per main-loop pass and then read the attributes.

Software setup:
  sudo pip3 install Adafruit_BBIO

"""
import time

import Adafruit_BBIO.GPIO as GPIO

# ------------------------------------------------------------------------
# Constants
# ------------------------------------------------------------------------

DEFAULT_DEBOUNCE_S = 0.03

# ------------------------------------------------------------------------
# Functions / Classes
# ------------------------------------------------------------------------

class DebouncedInput():
    """ DebouncedInput """
    pin          = None
    debounce_s   = None
    state        = None
    changed_at   = None
    _raw         = None
    _raw_since   = None

    def __init__(self, pin, debounce_s=DEFAULT_DEBOUNCE_S):
        """ Initialize variables (subclass sets up the GPIO first) """
        self.pin        = pin
        self.debounce_s = debounce_s
        self._raw       = self._read_raw()
        self._raw_since = time.monotonic()
        self.state      = self._raw
        self.changed_at = time.monotonic()

    # End def


    def _read_raw(self):
        """Return the un-debounced logical state (True / False)."""
        raise NotImplementedError

    # End def


    def _step(self):
        """Sample the pin.  Returns +1 on a new True, -1 on a new False, else 0."""
        now = time.monotonic()
        raw = self._read_raw()

        if raw != self._raw:
            self._raw       = raw
            self._raw_since = now

        if raw != self.state and (now - self._raw_since) >= self.debounce_s:
            self.state      = raw
            self.changed_at = now
            return 1 if raw else -1

        return 0

    # End def

# End class


class PushButton(DebouncedInput):
    """ PushButton """
    just_pressed  = False
    just_released = False

    def __init__(self, pin, debounce_s=DEFAULT_DEBOUNCE_S):
        """ Initialize the pin (internal pull-up) and variables """
        try:
            GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        except SystemError:
            # Library could not set the pull-up itself.  setup_pins.sh sets it
            # with config-pin (gpio_pu), so a plain input is fine here.
            GPIO.setup(pin, GPIO.IN)
        super().__init__(pin, debounce_s)

    # End def


    def _read_raw(self):
        """Pressed == pin pulled LOW."""
        return GPIO.input(self.pin) == GPIO.LOW

    # End def


    @property
    def pressed(self):
        """True while the button is held down (debounced)."""
        return self.state

    # End def


    def update(self):
        """Call once per loop.  Refreshes pressed / just_pressed / just_released."""
        edge = self._step()
        self.just_pressed  = (edge == 1)
        self.just_released = (edge == -1)

    # End def


    def held_for(self):
        """Seconds the button has been held down (0.0 if not pressed)."""
        if self.state:
            return time.monotonic() - self.changed_at
        return 0.0

    # End def


    def cleanup(self):
        """Nothing to do per-pin; GPIO.cleanup() is called once by the main program."""
        pass

    # End def

# End class


# ------------------------------------------------------------------------
# Main script
# ------------------------------------------------------------------------

if __name__ == '__main__':
    # Hardware test: press the three buttons and watch the output.
    buttons = [PushButton("P2_6"), PushButton("P2_4"), PushButton("P2_10")]

    try:
        while True:
            for b in buttons:
                b.update()
            print("B1={0} B2={1} B3={2}".format(*[int(b.pressed) for b in buttons]), end="\r")
            time.sleep(0.02)
    except KeyboardInterrupt:
        GPIO.cleanup()
        print("\nDone.")
