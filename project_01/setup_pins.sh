#!/bin/sh
# Put every drink-dispenser pin into the right mode.
# Run after each reboot, before drink_dispenser.py:   sudo sh setup_pins.sh

# Buttons: GPIO input with internal pull-up
for p in P2_06 P2_04 P2_10; do
    config-pin $p gpio_pu || config-pin $p gpio
done

# IR sensor input (has its own external pull-up)
config-pin P2_03 gpio

# Pump transistor drivers: GPIO outputs
for p in P2_02 P2_08; do
    config-pin $p gpio
done

# OLED I2C bus 2 (normally already the default)
config-pin P1_26 i2c || true
config-pin P1_28 i2c || true

echo "Pin setup done."
