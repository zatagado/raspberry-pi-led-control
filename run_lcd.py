# sudo -E python3 run.py &

import board
import digitalio
import adafruit_character_lcd.character_lcd as character_lcd
import ir_sensor
import leds
import time
from multiprocessing import Process

light_show = {
    ir_sensor.Signal.ZERO: ('Reset', leds.reset),
    ir_sensor.Signal.ONE: ('Solid White', leds.solid),
    ir_sensor.Signal.TWO: ('Rainbow', leds.rainbow)
}

lcd_rs = digitalio.DigitalInOut(board.D26)
lcd_en = digitalio.DigitalInOut(board.D19)
lcd_d7 = digitalio.DigitalInOut(board.D11)
lcd_d6 = digitalio.DigitalInOut(board.D5)
lcd_d5 = digitalio.DigitalInOut(board.D6)
lcd_d4 = digitalio.DigitalInOut(board.D13)
lcd_backlight = digitalio.DigitalInOut(board.D15)

lcd_columns = 16
lcd_rows = 2

lcd = character_lcd.Character_LCD_Mono(lcd_rs, lcd_en, lcd_d4, lcd_d5, lcd_d6, lcd_d7, lcd_columns, lcd_rows, lcd_backlight)
sensor = ir_sensor.IrSensor(data_pin=board.D17)

light_show_process = None
previous_signal = None

for raw_signal in sensor:
    signal = ir_sensor.Signal(raw_signal)
    
    if signal != previous_signal and signal != ir_sensor.Signal.UNKNOWN:
        if light_show_process is not None and light_show_process.is_alive():
            light_show_process.kill()
            time.sleep(0.01)

        try:
            light_show_function = light_show[signal][1]
            light_show_process = Process(
                target=light_show[signal][1], name="light_show", daemon=True
            )
            light_show_process.start()

            lcd.clear()
            lcd.message = light_show[signal][0]
        except:
            pass

        previous_signal = signal