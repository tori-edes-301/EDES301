"""
--------------------------------------------------------------------------
Cup Sensor (IR Break-Beam)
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

IR break-beam used as a cup detector.  A cup sitting in the beam blocks it,
which means "safe to pump".  No cup (beam clear) means every pump must stop.

Hardware connections:
  Receiver VCC    -> 3.3V   (NEVER 5V: the PocketBeagle GPIO is 3.3V only)
  Receiver GND    -> GND
  Receiver signal -> GPIO (add a 10k pull-up to 3.3V if the output is open-collector)

broken_level is the GPIO level read while the beam is BLOCKED (most
receivers: 0).  If the pumps run with no cup in place, use broken_level=1.

"""
import time

import Adafruit_BBIO.GPIO as GPIO

import push_button as PUSH_BUTTON

# ------------------------------------------------------------------------
# Constants
# ------------------------------------------------------------------------

DEFAULT_DEBOUNCE_S = 0.05

# ------------------------------------------------------------------------
# Functions / Classes
# ------------------------------------------------------------------------

class CupSensor(PUSH_BUTTON.DebouncedInput):
    """ CupSensor """
    broken_level = None

    def __init__(self, pin, broken_level=0, debounce_s=DEFAULT_DEBOUNCE_S):
        """ Initialize the pin and variables """
        GPIO.setup(pin, GPIO.IN)
        self.broken_level = broken_level
        super().__init__(pin, debounce_s)

    # End def


    def _read_raw(self):
        """True when the beam is blocked."""
        return GPIO.input(self.pin) == self.broken_level

    # End def


    @property
    def cup_present(self):
        """True while a cup is blocking the beam (debounced)."""
        return self.state

    # End def


    def update(self):
        """Call once per loop."""
        self._step()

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
    # Hardware test: block / clear the beam and watch the output.
    sensor = CupSensor("P2_03")

    try:
        while True:
            sensor.update()
            print("Cup present: {0}  ".format(sensor.cup_present), end="\r")
            time.sleep(0.02)
    except KeyboardInterrupt:
        GPIO.cleanup()
        print("\nDone.")
