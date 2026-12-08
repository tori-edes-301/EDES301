"""
--------------------------------------------------------------------------
Drink Dispenser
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

Use the following hardware components to make a two-drink dispenser:
  - Two DC pumps (each switched by a 2N2222A transistor)
  - Three buttons
  - IR break-beam sensor (cup detector)
  - 0.96" SSD1306 OLED (I2C)

Requirements:
  - Hardware:
    - Cup in beam (beam blocked): buttons work normally
    - No cup (beam clear):        every pump stops immediately; buttons ignored
    - Button 1 held:              pump 1 (drink A) runs while held
    - Button 2 held:              pump 2 (drink B) runs while held
    - Button 3 tapped:            dispenses a mix
        MIX mode:      user-set ratio and volume
        ROULETTE mode: random ratio, user-set volume
    - Button 3 held >= 1 s:       SETTINGS menu
        Button 1 = decrease; Button 2 = increase; Button 3 = next item
        Items: ratio, volume, mode.  Saved when leaving the menu.
    - OLED shows status, ratio, volume and mode

Uses:
  - push_button.py   : debounced buttons
  - cup_sensor.py    : IR break-beam
  - pump.py          : pump control / timed dispensing
  - drink_display.py : OLED text (wraps the professor's oled_display.py)
  - settings.py      : saved user settings

"""
import random
import time

import Adafruit_BBIO.GPIO as GPIO

import push_button   as PUSH_BUTTON
import cup_sensor    as CUP_SENSOR
import pump          as PUMP
import drink_display as DISPLAY
import settings      as SETTINGS

# ------------------------------------------------------------------------
# Constants
# ------------------------------------------------------------------------

STATE_IDLE         = "IDLE"
STATE_SETTINGS     = "SETTINGS"
STATE_DISPENSING   = "DISPENSING"
STATE_DONE         = "DONE"

SETTING_ITEMS      = ("RATIO", "VOLUME", "MODE")

# Set to False to ignore the IR sensor (pumps then run with no cup check!)
USE_CUP_SENSOR     = False

LOOP_PERIOD_S      = 0.02
LONG_PRESS_S       = 1.0      # Hold button 3 this long to open settings
MAX_MANUAL_SECONDS = 10.0     # Failsafe: hold-to-pump buttons cut off after this
DONE_SHOW_S        = 2.0
ROULETTE_SPIN_S    = 2.0
ROULETTE_MIN_PCT   = 10       # Roulette: drink A is randomly 10..90 %
ROULETTE_MAX_PCT   = 90

# Calibrate with "sudo python3 pump.py": ml collected in 10 s / 10
PUMP1_ML_PER_SEC   = 15.0
PUMP2_ML_PER_SEC   = 15.0

# ------------------------------------------------------------------------
# Functions / Classes
# ------------------------------------------------------------------------

class DrinkDispenser():
    """ DrinkDispenser """
    button1        = None
    button2        = None
    button3        = None
    cup            = None
    pumps          = None
    display        = None
    settings       = None
    debug          = None

    state          = None
    setting_index  = 0
    btn3_long_done = False
    manual_locked  = None
    message        = ""
    result_text    = ""
    done_until     = 0.0

    def __init__(self, button1="P2_6", button2="P2_4", button3="P2_10",
                       beam="P2_3", beam_broken_level=0,
                       pump1="P2_2", pump2="P2_8",
                       i2c_bus=2, i2c_address=0x3C,
                       use_cup_sensor=USE_CUP_SENSOR, debug=False):
        """ Initialize variables and set up the hardware """

        self.button1  = PUSH_BUTTON.PushButton(button1)
        self.button2  = PUSH_BUTTON.PushButton(button2)
        self.button3  = PUSH_BUTTON.PushButton(button3)
        self.cup      = CUP_SENSOR.CupSensor(beam, broken_level=beam_broken_level)
        self.pumps    = PUMP.PumpController(pump1, pump2, PUMP1_ML_PER_SEC, PUMP2_ML_PER_SEC)
        self.display  = DISPLAY.DrinkDisplay(i2c_bus, i2c_address, debug=debug)
        self.settings = SETTINGS.Settings()
        self.debug    = debug
        self.use_cup_sensor = use_cup_sensor

        self._setup()

    # End def


    def _setup(self):
        """Setup the program state."""
        self.state         = STATE_IDLE
        self.manual_locked = [False, False]

        # Pumps / OLED / buttons / sensor are all initialized by their libraries

    # End def


    def _cup_present(self):
        """True if a cup is in the beam (always True when the sensor is disabled)."""
        return self.cup.cup_present or not self.use_cup_sensor

    # End def


    # ---------------------------------------------------------------- IDLE

    def _do_idle(self):
        """Idle: manual pumps on buttons 1 / 2, dispense / settings on button 3."""
        s = self.settings

        if not self._cup_present():
            self.display.show("Place cup in beam", "",
                              "Mix: {0}% A / {1}% B".format(s.ratio_a_pct, s.ratio_b_pct),
                              "{0}ml {1}".format(s.total_ml, s.mode),
                              self.message)
            return

        self.message = ""

        # Manual pumps (hold to run) with a failsafe timeout
        for i, button in enumerate((self.button1, self.button2)):
            if not button.pressed:
                self.manual_locked[i] = False
            elif button.held_for() > MAX_MANUAL_SECONDS:
                self.manual_locked[i] = True
            self.pumps.set_manual(i, button.pressed and not self.manual_locked[i])

        # Button 3: long press = settings; short tap = dispense
        if self.button3.pressed and not self.btn3_long_done and self.button3.held_for() >= LONG_PRESS_S:
            self.btn3_long_done = True
            self.pumps.stop_all()
            self.setting_index = 0
            self.state = STATE_SETTINGS
            return

        if self.button3.just_released:
            if self.btn3_long_done:
                self.btn3_long_done = False
            elif not (self.button1.pressed or self.button2.pressed):
                self._start_dispense()
                return

        self.display.show("Ready",
                          "B1 = A    B2 = B",
                          "B3 tap = {0}".format(s.mode),
                          "A {0}%  B {1}%".format(s.ratio_a_pct, s.ratio_b_pct),
                          "{0} ml  B3 hold=menu".format(s.total_ml))

    # End def


    # ----------------------------------------------------------- DISPENSE

    def _start_dispense(self):
        """Work out the A / B split and start both pumps."""
        s = self.settings

        if s.mode == SETTINGS.MODE_ROULETTE:
            self._spin_animation()
            pct_a = random.randint(ROULETTE_MIN_PCT, ROULETTE_MAX_PCT)
        else:
            pct_a = s.ratio_a_pct

        ml_a = s.total_ml * pct_a / 100.0
        ml_b = s.total_ml - ml_a

        self.result_text = "A {0}%  B {1}%".format(pct_a, 100 - pct_a)

        if self.debug:
            print("Dispense: A={0:.1f} ml  B={1:.1f} ml".format(ml_a, ml_b))

        self.pumps.start_dispense(ml_a, ml_b)
        self.state = STATE_DISPENSING
        self.display.show("Dispensing...", self.result_text, "{0} ml total".format(s.total_ml))

    # End def


    def _spin_animation(self):
        """Roulette flourish.  Pumps are off, so blocking here is safe."""
        end = time.monotonic() + ROULETTE_SPIN_S

        while time.monotonic() < end:
            fake = random.randint(ROULETTE_MIN_PCT, ROULETTE_MAX_PCT)
            self.display.show("ROULETTE!", "Spinning...", "A {0}%  B {1}%".format(fake, 100 - fake))
            time.sleep(0.1)

    # End def


    def _do_dispensing(self):
        """Wait for the timed dispense to finish."""
        if not self.pumps.update():
            self.state      = STATE_DONE
            self.done_until = time.monotonic() + DONE_SHOW_S

    # End def


    def _do_done(self):
        """Show the result briefly, then go back to idle."""
        self.display.show("Done! Enjoy", self.result_text, "Remove cup")

        if time.monotonic() >= self.done_until:
            self.state = STATE_IDLE

    # End def


    # ----------------------------------------------------------- SETTINGS

    def _do_settings(self):
        """Settings menu: B1 = decrease, B2 = increase, B3 = next / save."""
        s    = self.settings
        item = SETTING_ITEMS[self.setting_index]

        direction = int(self.button2.just_pressed) - int(self.button1.just_pressed)

        if direction:
            if item == "RATIO":
                s.adjust_ratio(direction)
            elif item == "VOLUME":
                s.adjust_volume(direction)
            elif item == "MODE":
                s.toggle_mode()

        if self.button3.just_released:
            if self.btn3_long_done:          # release of the hold that opened the menu
                self.btn3_long_done = False
            else:
                self.setting_index += 1
                if self.setting_index >= len(SETTING_ITEMS):
                    s.save()
                    self.state = STATE_IDLE
                    return

        item  = SETTING_ITEMS[self.setting_index]
        value = {"RATIO":  "A {0}%  B {1}%".format(s.ratio_a_pct, s.ratio_b_pct),
                 "VOLUME": "{0} ml".format(s.total_ml),
                 "MODE":   s.mode}[item]

        self.display.show("SETTINGS {0}/{1}".format(self.setting_index + 1, len(SETTING_ITEMS)),
                          item, value, "B1 -    B2 +", "B3 = next / save")

    # End def


    # --------------------------------------------------------------- loop

    def _safety_check(self):
        """No cup -> everything off immediately."""
        if not self._cup_present() and self.state in (STATE_IDLE, STATE_DISPENSING):
            if self.pumps.any_on():
                self.pumps.stop_all()
                self.message = "Cup removed!"
            if self.state == STATE_DISPENSING:
                self.state = STATE_IDLE

    # End def


    def step(self):
        """Run one pass of the main loop."""
        for device in (self.button1, self.button2, self.button3, self.cup):
            device.update()

        self._safety_check()

        if self.state == STATE_IDLE:
            self._do_idle()
        elif self.state == STATE_SETTINGS:
            self._do_settings()
        elif self.state == STATE_DISPENSING:
            self._do_dispensing()
        elif self.state == STATE_DONE:
            self._do_done()

    # End def


    def run(self):
        """Execute the main program."""
        while(1):
            self.step()
            time.sleep(LOOP_PERIOD_S)

    # End def


    def cleanup(self):
        """Cleanup the hardware components."""
        self.pumps.cleanup()
        self.display.show("done")
        self.display.cleanup()
        self.button1.cleanup()
        self.button2.cleanup()
        self.button3.cleanup()
        self.cup.cleanup()
        GPIO.cleanup()

    # End def

# End class


# ------------------------------------------------------------------------
# Main script
# ------------------------------------------------------------------------

if __name__ == '__main__':

    print("Program Start")

    # Create instantiation of the dispenser
    dispenser = DrinkDispenser(debug=True)

    try:
        # Run the dispenser
        dispenser.run()

    except KeyboardInterrupt:
        # Clean up hardware when exiting
        dispenser.cleanup()

    print("Program Complete")
