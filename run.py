import board
import ir_sensor
import leds
import time
from multiprocessing import Process

light_show = {
    ir_sensor.Signal.ZERO: ('Reset', leds.reset),
    ir_sensor.Signal.ONE: ('Solid White', leds.solid),
    ir_sensor.Signal.TWO: ('Rainbow', leds.rainbow)
}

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
        except:
            pass

        previous_signal = signal