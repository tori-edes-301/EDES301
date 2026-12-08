# Drink Dispenser

PocketBeagle two-pump drink dispenser: IR cup sensor, SSD1306 OLED, three
buttons, user-adjustable mix ratio and a "roulette" mode.

## Software setup
```
sudo pip3 install Adafruit_BBIO adafruit-circuitpython-ssd1306 pillow
```
(Blinka / busio are already set up from class.)  `font5x8.bin` must stay
in this folder - the OLED text routine needs it.

## Run
```
cd project_01
sudo python3 drink_dispenser.py
```

## Test one part at a time
```
sudo python3 push_button.py     # buttons
sudo python3 cup_sensor.py      # IR beam
sudo python3 pump.py            # each pump 10 s (use to calibrate ml/s)
sudo python3 drink_display.py   # OLED
```

## Operation
- Pumps only run while a cup blocks the IR beam.
- Hold Button 1 / Button 2: pump drink A / B.
- Tap Button 3: dispense a mix (fixed ratio, or random in ROULETTE mode).
- Hold Button 3 for 1 s: settings. Button 1 = minus, Button 2 = plus,
  Button 3 = next item / save (ratio, volume, mode).

Build photos and parts list: https://www.hackster.io/tori301/edes301-drink-dispenser-c23433 
