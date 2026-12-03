"""
--------------------------------------------------------------------------
User Settings (saved to settings.json)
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

Holds the user-adjustable mix ratio, drink volume and mode, and saves them
to settings.json next to this file so they survive a reboot.

"""
import json
import os

# ------------------------------------------------------------------------
# Constants
# ------------------------------------------------------------------------

DEFAULT_RATIO_A_PCT = 50      # % of a mixed drink that is drink A (pump 1)
DEFAULT_TOTAL_ML    = 30      # total volume of one mixed drink
RATIO_STEP_PCT      = 5
VOLUME_STEP_ML      = 5
MIN_VOLUME_ML       = 5
MAX_VOLUME_ML       = 100

MODE_MIX            = "MIX"
MODE_ROULETTE       = "ROULETTE"
MODES               = (MODE_MIX, MODE_ROULETTE)

SETTINGS_FILE       = os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json")

# ------------------------------------------------------------------------
# Functions / Classes
# ------------------------------------------------------------------------

class Settings():
    """ Settings """
    ratio_a_pct = None
    total_ml    = None
    mode        = None
    path        = None

    def __init__(self, path=SETTINGS_FILE):
        """ Initialize defaults, then load any saved values """
        self.path        = path
        self.ratio_a_pct = DEFAULT_RATIO_A_PCT
        self.total_ml    = DEFAULT_TOTAL_ML
        self.mode        = MODE_MIX
        self.load()

    # End def


    @property
    def ratio_b_pct(self):
        """Drink B is whatever is left of 100 %."""
        return 100 - self.ratio_a_pct

    # End def


    def adjust_ratio(self, direction):
        """direction = +1 / -1 : more / less of drink A."""
        value = self.ratio_a_pct + direction * RATIO_STEP_PCT
        self.ratio_a_pct = max(0, min(100, value))

    # End def


    def adjust_volume(self, direction):
        """direction = +1 / -1 : larger / smaller drink."""
        value = self.total_ml + direction * VOLUME_STEP_ML
        self.total_ml = max(MIN_VOLUME_ML, min(MAX_VOLUME_ML, value))

    # End def


    def toggle_mode(self):
        """Switch between MIX and ROULETTE."""
        self.mode = MODES[(MODES.index(self.mode) + 1) % len(MODES)]

    # End def


    def load(self):
        """Load saved values (keeps defaults on first run / bad file)."""
        try:
            with open(self.path) as f:
                data = json.load(f)
            self.ratio_a_pct = max(0, min(100, int(data.get("ratio_a_pct", self.ratio_a_pct))))
            self.total_ml    = max(MIN_VOLUME_ML, min(MAX_VOLUME_ML, int(data.get("total_ml", self.total_ml))))
            if data.get("mode") in MODES:
                self.mode = data["mode"]
        except (OSError, ValueError, TypeError):
            pass

    # End def


    def save(self):
        """Save current values."""
        try:
            with open(self.path, "w") as f:
                json.dump({"ratio_a_pct": self.ratio_a_pct,
                           "total_ml":    self.total_ml,
                           "mode":        self.mode}, f)
        except OSError as err:
            print("Could not save settings: {0}".format(err))

    # End def

# End class


# ------------------------------------------------------------------------
# Main script
# ------------------------------------------------------------------------

if __name__ == '__main__':
    s = Settings()
    print("Loaded: A={0}% B={1}% {2} ml {3}".format(s.ratio_a_pct, s.ratio_b_pct, s.total_ml, s.mode))
