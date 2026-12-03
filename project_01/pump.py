"""
--------------------------------------------------------------------------
Pump Control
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

Pump           - one DC pump switched by a 2N2222A transistor (GPIO HIGH = ON).
PumpController - two pumps.  Manual (hold-to-run) or timed dispense where
                 each pump has its own run time.  Never blocks: call
                 update() every main-loop pass.

Hardware connections (per pump):
  GPIO -> 470R-1k resistor -> transistor base   (+ 10k base-to-GND pull-down)
  Transistor emitter -> GND;  collector -> pump (-);  pump (+) -> battery (+)
  Flyback diode and 220uF cap across the pump terminals

"""
import time

import Adafruit_BBIO.GPIO as GPIO

# ------------------------------------------------------------------------
# Constants
# ------------------------------------------------------------------------

DEFAULT_FLOW_ML_PER_SEC = 5.0     # Calibrate: run pump 10 s, ml collected / 10

# ------------------------------------------------------------------------
# Functions / Classes
# ------------------------------------------------------------------------

class Pump():
    """ Pump """
    name       = None
    pin        = None
    ml_per_sec = None
    is_on      = False

    def __init__(self, name, pin, ml_per_sec=DEFAULT_FLOW_ML_PER_SEC):
        """ Initialize variables and make sure the pump is off """
        self.name       = name
        self.pin        = pin
        self.ml_per_sec = ml_per_sec

        GPIO.setup(pin, GPIO.OUT)
        self.off()

    # End def


    def on(self):
        """Turn the pump on."""
        GPIO.output(self.pin, GPIO.HIGH)
        self.is_on = True

    # End def


    def off(self):
        """Turn the pump off."""
        GPIO.output(self.pin, GPIO.LOW)
        self.is_on = False

    # End def


    def seconds_for(self, ml):
        """Run time needed to pump 'ml' milliliters."""
        return ml / self.ml_per_sec

    # End def

# End class


class PumpController():
    """ PumpController """
    pumps      = None
    dispensing = False
    _stop_at   = None

    def __init__(self, pin1, pin2, flow1=DEFAULT_FLOW_ML_PER_SEC,
                                   flow2=DEFAULT_FLOW_ML_PER_SEC):
        """ Initialize both pumps """
        self.pumps    = [Pump("A", pin1, flow1), Pump("B", pin2, flow2)]
        self._stop_at = [None, None]

    # End def


    def set_manual(self, index, run):
        """Hold-to-run control of one pump (ignored during a timed dispense)."""
        if self.dispensing:
            return
        if run:
            self.pumps[index].on()
        else:
            self.pumps[index].off()

    # End def


    def start_dispense(self, ml_a, ml_b):
        """Start both pumps together; each stops when its own volume is done."""
        now = time.monotonic()

        for i, ml in enumerate((ml_a, ml_b)):
            if ml > 0:
                self._stop_at[i] = now + self.pumps[i].seconds_for(ml)
                self.pumps[i].on()
            else:
                self._stop_at[i] = None

        self.dispensing = True

    # End def


    def update(self):
        """Call once per loop.  Returns True while a timed dispense is running."""
        if not self.dispensing:
            return False

        now = time.monotonic()

        for i, pump in enumerate(self.pumps):
            if pump.is_on and self._stop_at[i] is not None and now >= self._stop_at[i]:
                pump.off()

        if not any(p.is_on for p in self.pumps):
            self.dispensing = False

        return self.dispensing

    # End def


    def any_on(self):
        """True if any pump is currently running."""
        return any(p.is_on for p in self.pumps)

    # End def


    def stop_all(self):
        """Immediately stop everything."""
        for pump in self.pumps:
            pump.off()
        self._stop_at   = [None, None]
        self.dispensing = False

    # End def


    def cleanup(self):
        """Stop the pumps."""
        self.stop_all()

    # End def

# End class


# ------------------------------------------------------------------------
# Main script
# ------------------------------------------------------------------------

if __name__ == '__main__':
    # Hardware test + calibration: each pump runs for 10 s.
    # Catch the output in a measuring cup.  ml collected / 10 = ml per second.
    controller = PumpController("P2_02", "P2_08")

    try:
        for i in range(2):
            print("Pump {0} ON for 10 s ...".format(controller.pumps[i].name))
            controller.pumps[i].on()
            time.sleep(10)
            controller.pumps[i].off()
            time.sleep(1)
    finally:
        controller.cleanup()
        GPIO.cleanup()
        print("Done.")
